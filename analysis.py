"""Core calculations for the Seller Fulfillment Planner.

Everything is computed from the Olist CSVs in data/. The unit of analysis for
seller metrics is an order-seller pair: one row per (order, seller), because a
few orders contain items from more than one seller.
"""
from pathlib import Path
from statistics import NormalDist
from urllib.request import urlopen
import gzip
import shutil

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
DATA_FILES = (
    "olist_customers_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
)
DATA_MIRROR = "https://raw.githubusercontent.com/labzinho/dataset-olist/main/data"


def ensure_data(data_dir=DATA_DIR):
    """Use local Olist CSVs or retrieve the missing files from the public mirror."""
    d = Path(data_dir)
    d.mkdir(parents=True, exist_ok=True)
    for name in DATA_FILES:
        target = d / name
        if target.is_file():
            continue
        compressed_name = f"{name}.gz"
        url = f"{DATA_MIRROR}/{compressed_name}"
        try:
            with urlopen(url, timeout=60) as response, gzip.GzipFile(fileobj=response) as source:
                with target.open("wb") as output:
                    shutil.copyfileobj(source, output)
        except Exception as exc:
            target.unlink(missing_ok=True)
            raise RuntimeError(
                f"Could not download {name} from the public Olist data mirror. "
                "Check your internet connection or place the CSV in the data/ folder."
            ) from exc

# TikTok Shop seller standards used as benchmarks
MAX_LDR = 0.04       # Late Dispatch Rate at or below 4%
MAX_CANCEL = 0.025   # Seller Fault Cancellation Rate at or below 2.5%
MIN_OTDR = 0.80      # On-Time Delivery Rate at least 80%

MIN_ORDERS = 30      # sellers with fewer orders are not judged (too noisy)

# Sept-Oct 2018 contain only 20 orders, so the last full month is the "today"
# used by the restock planner.
ANALYSIS_END = pd.Timestamp("2018-08-31")

DATE_COLS = [
    "order_purchase_timestamp",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]


def load_data(data_dir=DATA_DIR):
    """Read the Olist CSVs into a dict of DataFrames."""
    d = Path(data_dir)
    ensure_data(d)
    orders = pd.read_csv(d / "olist_orders_dataset.csv", parse_dates=DATE_COLS)
    items = pd.read_csv(d / "olist_order_items_dataset.csv", parse_dates=["shipping_limit_date"])
    reviews = pd.read_csv(d / "olist_order_reviews_dataset.csv")
    sellers = pd.read_csv(d / "olist_sellers_dataset.csv")
    customers = pd.read_csv(d / "olist_customers_dataset.csv")
    products = pd.read_csv(d / "olist_products_dataset.csv")
    names = pd.read_csv(d / "product_category_name_translation.csv", encoding="utf-8-sig")
    products = products.merge(names, on="product_category_name", how="left")
    return {"orders": orders, "items": items, "reviews": reviews, "sellers": sellers,
            "customers": customers, "products": products}


def build_order_sellers(data):
    """One row per (order, seller) with dispatch, delivery and cancellation flags."""
    pairs = (data["items"]
             .groupby(["order_id", "seller_id"], as_index=False)
             .agg(shipping_limit_date=("shipping_limit_date", "min"),
                  n_items=("order_item_id", "count")))
    df = pairs.merge(data["orders"], on="order_id", how="left")

    df["dispatched"] = df["order_delivered_carrier_date"].notna()
    df["late_dispatch"] = df["dispatched"] & (df["order_delivered_carrier_date"] > df["shipping_limit_date"])
    df["dispatch_delay_days"] = ((df["order_delivered_carrier_date"] - df["shipping_limit_date"])
                                 .dt.total_seconds() / 86400).clip(lower=0)

    df["delivered"] = (df["order_status"] == "delivered") & df["order_delivered_customer_date"].notna()
    # The estimated date has no time of day, so compare calendar dates.
    df["on_time"] = df["delivered"] & (
        df["order_delivered_customer_date"].dt.normalize() <= df["order_estimated_delivery_date"])

    # Olist does not say who caused a cancellation, so any canceled or
    # unavailable order counts against the seller (a proxy for SFCR).
    df["canceled"] = df["order_status"].isin(["canceled", "unavailable"])
    return df


def overall_rates(os_df):
    """Platform-wide LDR, OTDR and cancellation proxy across all order-seller pairs."""
    return {
        "ldr": os_df["late_dispatch"].sum() / os_df["dispatched"].sum(),
        "otdr": os_df["on_time"].sum() / os_df["delivered"].sum(),
        "cancel_rate": os_df["canceled"].mean(),
    }


def seller_scorecard(os_df, min_orders=MIN_ORDERS):
    """Per-seller metrics and pass/fail against the standards, for sellers with enough orders."""
    g = os_df.groupby("seller_id")
    sc = pd.DataFrame({
        "orders": g.size(),
        "dispatched": g["dispatched"].sum(),
        "late_dispatches": g["late_dispatch"].sum(),
        "delivered": g["delivered"].sum(),
        "on_time": g["on_time"].sum(),
        "canceled": g["canceled"].sum(),
    })
    sc = sc[sc["orders"] >= min_orders].copy()
    sc["ldr"] = sc["late_dispatches"] / sc["dispatched"]
    sc["otdr"] = sc["on_time"] / sc["delivered"]
    sc["cancel_rate"] = sc["canceled"] / sc["orders"]
    sc["meets_ldr"] = sc["ldr"] <= MAX_LDR
    sc["meets_otdr"] = sc["otdr"] >= MIN_OTDR
    sc["meets_cancel"] = sc["cancel_rate"] <= MAX_CANCEL
    sc["at_risk"] = ~(sc["meets_ldr"] & sc["meets_otdr"] & sc["meets_cancel"])
    return sc.sort_values("orders", ascending=False)


def late_delivery_attribution(os_df):
    """Of delivered orders that arrived late, how many were also dispatched late by a seller."""
    orders = (os_df[os_df["delivered"]]
              .groupby("order_id")
              .agg(on_time=("on_time", "first"), late_dispatch=("late_dispatch", "any")))
    late = orders[~orders["on_time"]]
    return {
        "delivered_orders": len(orders),
        "late_deliveries": len(late),
        "late_from_dispatch": int(late["late_dispatch"].sum()),
        "share_from_dispatch": late["late_dispatch"].mean(),
    }


def fbt_estimate(os_df, scorecard, fix_share=1.0):
    """Estimate at-risk sellers' OTDR if platform fulfillment removed their dispatch delays.

    fix_share is the share of each dispatch delay that FBT removes: 1.0 removes
    all of it, 0.5 removes half.

    For each delivered order-seller pair of an at-risk seller, the delivery date
    is moved earlier by the dispatch delay (time past the shipping limit). Carrier
    transit time is left unchanged: platform fulfillment fixes picking and
    handover, not the road. Only late-dispatched orders can change.
    """
    at_risk_ids = scorecard.index[scorecard["at_risk"]]
    df = os_df[os_df["seller_id"].isin(at_risk_ids) & os_df["delivered"]].copy()
    shift = pd.to_timedelta(fix_share * df["dispatch_delay_days"].fillna(0), unit="D")
    adjusted = df["order_delivered_customer_date"] - shift
    df["on_time_fbt"] = adjusted.dt.normalize() <= df["order_estimated_delivery_date"]

    per_seller = df.groupby("seller_id").agg(otdr_now=("on_time", "mean"),
                                             otdr_fbt=("on_time_fbt", "mean"))
    return {
        "at_risk_sellers": len(at_risk_ids),
        "delivered_pairs": len(df),
        "otdr_now": df["on_time"].mean(),
        "otdr_fbt": df["on_time_fbt"].mean(),
        "sellers_below_otdr_now": int((per_seller["otdr_now"] < MIN_OTDR).sum()),
        "sellers_below_otdr_fbt": int((per_seller["otdr_fbt"] < MIN_OTDR).sum()),
        "per_seller": per_seller,
    }


def late_dispatch_impact(data, os_df):
    """Compare delivered pairs dispatched late vs on time: on-time rate and share of 1-2 star reviews.

    This shows association, not cause. Each order's first review is used.
    """
    df = os_df[os_df["delivered"] & os_df["dispatched"]]
    reviews = data["reviews"].drop_duplicates("order_id")[["order_id", "review_score"]]
    df = df.merge(reviews, on="order_id", how="left")
    out = df.groupby("late_dispatch").agg(
        pairs=("on_time", "size"),
        otdr=("on_time", "mean"),
        low_score_share=("review_score", lambda s: (s.dropna() <= 2).mean()))
    return out.rename(index={False: "dispatched_on_time", True: "dispatched_late"})


def gmv_by_seller_group(data, os_df, scorecard):
    """Item revenue (price, excluding freight and canceled/unavailable orders) by seller group, in BRL."""
    valid = data["orders"].loc[~data["orders"]["order_status"].isin(["canceled", "unavailable"]), "order_id"]
    items = data["items"][data["items"]["order_id"].isin(valid)]
    by_seller = items.groupby("seller_id")["price"].sum()
    pair_gmv = items.groupby(["order_id", "seller_id"], as_index=False)["price"].sum()
    late = pair_gmv.merge(os_df[["order_id", "seller_id", "late_dispatch"]], on=["order_id", "seller_id"])
    total = by_seller.sum()
    return {
        "total": total,
        "judged": by_seller[by_seller.index.isin(scorecard.index)].sum(),
        "at_risk": by_seller[by_seller.index.isin(scorecard.index[scorecard["at_risk"]])].sum(),
        "late_dispatched": late.loc[late["late_dispatch"], "price"].sum(),
    }


def ldr_by_category(data, os_df, min_dispatched=1000):
    """Late Dispatch Rate per product category.

    An order-seller pair is counted once in each category it contains.
    Categories with fewer than `min_dispatched` dispatched pairs are left out.
    """
    cats = (data["items"][["order_id", "seller_id", "product_id"]]
            .merge(data["products"][["product_id", "product_category_name_english"]], on="product_id", how="left")
            .fillna({"product_category_name_english": "unknown"})
            .drop_duplicates(["order_id", "seller_id", "product_category_name_english"]))
    df = cats.merge(os_df[os_df["dispatched"]], on=["order_id", "seller_id"])
    out = df.groupby("product_category_name_english").agg(
        dispatched=("late_dispatch", "size"),
        late=("late_dispatch", "sum"),
        sellers=("seller_id", "nunique"))
    out = out[out["dispatched"] >= min_dispatched]
    out["ldr"] = out["late"] / out["dispatched"]
    return out.sort_values("ldr", ascending=False)


# ---------------------------------------------------------------- restock planner

def daily_demand(data, seller_id, product_id, end=ANALYSIS_END, days=90):
    """Units of one product sold by one seller per day, over `days` days ending at `end` (zeros included)."""
    orders = data["orders"]
    valid = orders.loc[~orders["order_status"].isin(["canceled", "unavailable"]),
                       ["order_id", "order_purchase_timestamp"]]
    items = data["items"]
    mine = items[(items["seller_id"] == seller_id) & (items["product_id"] == product_id)]
    sold = mine.merge(valid, on="order_id")  # one item row = one unit
    day = sold["order_purchase_timestamp"].dt.normalize()
    index = pd.date_range(end - pd.Timedelta(days=days - 1), end, freq="D")
    return day.value_counts().reindex(index, fill_value=0).sort_index()


def reorder_point(demand, lead_time_days=7, service_level=0.95, window=28):
    """Reorder point from a moving-average forecast of daily demand.

    Forecast: average units per day over the last `window` days.
    ROP = avg daily demand x lead time + z x daily demand std x sqrt(lead time).
    """
    recent = demand.tail(window)
    avg = recent.mean()
    std = recent.std(ddof=1)
    z = NormalDist().inv_cdf(service_level)
    safety = z * std * np.sqrt(lead_time_days)
    return {"avg_daily": avg, "std_daily": std, "z": z,
            "safety_stock": safety, "reorder_point": avg * lead_time_days + safety}


def restock_plan(data, seller_id, top_n=10, lead_time_days=7, service_level=0.95, window=28):
    """Reorder points for a seller's best-selling products in the last `window` days.

    Olist has no stock levels, so this gives the level at which to reorder,
    not whether to reorder today.
    """
    start = ANALYSIS_END - pd.Timedelta(days=window - 1)
    recent = data["items"].merge(data["orders"][["order_id", "order_purchase_timestamp", "order_status"]],
                                 on="order_id")
    recent = recent[(recent["seller_id"] == seller_id)
                    & ~recent["order_status"].isin(["canceled", "unavailable"])
                    & (recent["order_purchase_timestamp"].dt.normalize().between(start, ANALYSIS_END))]
    top = recent["product_id"].value_counts().head(top_n).index
    rows = []
    for pid in top:
        rp = reorder_point(daily_demand(data, seller_id, pid), lead_time_days, service_level, window)
        rows.append({"product_id": pid, **rp})
    plan = pd.DataFrame(rows)
    if plan.empty:
        return plan
    cats = data["products"][["product_id", "product_category_name_english"]]
    return plan.merge(cats, on="product_id", how="left")
