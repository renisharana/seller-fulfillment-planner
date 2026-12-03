"""Streamlit app: streamlit run app.py"""
import altair as alt
import pandas as pd
import streamlit as st

import analysis as a
import review_themes as rt

st.set_page_config(page_title="Seller Fulfillment Planner", layout="wide")

st.markdown("""
<style>
:root {
  --sfp-ink: #1d1d1f;
  --sfp-muted: #6e6e73;
  --sfp-line: #d2d2d7;
  --sfp-paper: #f5f5f7;
  --sfp-blue: #0071e3;
}
html, body, [class*="st-"], button, input {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", sans-serif;
}
/* Keep Streamlit's Material Symbols ligatures from inheriting the UI font. */
[data-testid="stIconMaterial"] {
  font-family: "Material Symbols Rounded" !important;
}
[data-testid="stAppViewContainer"] { background: var(--sfp-paper); color: var(--sfp-ink); }
[data-testid="stSidebar"] { background: #fbfbfd; border-right: 1px solid var(--sfp-line); }
[data-testid="stMetric"] {
  background: #fff;
  border: 1px solid var(--sfp-line);
  border-radius: 18px;
  padding: 18px 20px;
}
[data-testid="stAlert"] { border-radius: 16px; }
[data-testid="stCaptionContainer"] { color: var(--sfp-muted); }
h1, h2, h3 { color: var(--sfp-ink); letter-spacing: -0.025em; }
[data-testid="stRadio"] [aria-checked="true"] { color: var(--sfp-blue); }
</style>
""", unsafe_allow_html=True)

# Sept-Dec 2016 has only 329 orders (none in November), so monthly charts start in 2017.
CHART_START = "2017-01-01"
# Set to the project's GitHub URL to show a link in the footer.
REPO_URL = "https://github.com/renisharana/seller-fulfillment-planner"
STANDARD_COLOR = "#d62728"

THEME_NAMES = {
    "late_or_missing_delivery": "Late or missing delivery",
    "wrong_item": "Wrong item",
    "incomplete_order": "Incomplete order",
    "damaged_or_defective": "Damaged or defective",
    "poor_quality": "Poor quality",
}


@st.cache_data
def load():
    data = a.load_data()
    os_df = a.build_order_sellers(data)
    return data, os_df


@st.cache_data
def load_themes():
    data, _ = load()
    summary = rt.theme_summary(data["reviews"])
    return summary, summary.attrs["low_score_commented"], rt.tag_reviews(data["reviews"])


def short(seller_or_product_id):
    return f"{seller_or_product_id[:8]}…"


def pct(x):
    return f"{x:.1%}"


def info_metric(col, label, value, note):
    """Metric with a grey note under it (no arrow, no colour)."""
    col.metric(label, value, note, delta_color="off", delta_arrow="off", border=True)


def standard_rule(value, axis="y"):
    """Dashed red line marking an analysis benchmark, explained below each chart."""
    enc = {axis: alt.Y("v:Q") if axis == "y" else alt.X("v:Q")}
    return alt.Chart(pd.DataFrame({"v": [value]})).mark_rule(strokeDash=[5, 4], color=STANDARD_COLOR,
                                                             strokeWidth=2).encode(**enc)


def monthly_ldr_chart(dispatched):
    """Monthly Late Dispatch Rate with the reference benchmark line."""
    monthly = (dispatched.set_index("order_purchase_timestamp").resample("ME")["late_dispatch"].mean()
               .loc[CHART_START:a.ANALYSIS_END].rename("ldr").rename_axis("month").reset_index())
    line = alt.Chart(monthly).mark_line(point=True).encode(
        x=alt.X("month:T", title="Purchase month", axis=alt.Axis(format="%b %Y")),
        y=alt.Y("ldr:Q", title="Late Dispatch Rate", axis=alt.Axis(format="%")),
        tooltip=[alt.Tooltip("month:T", title="Month", format="%b %Y"),
                 alt.Tooltip("ldr:Q", title="Late Dispatch Rate", format=".1%")])
    st.altair_chart(line + standard_rule(a.MAX_LDR), width="stretch")
    st.caption(f"Red dashed line: the {a.MAX_LDR:.0%} analysis benchmark.")


def footer():
    st.divider()
    text = (f"Data: [Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) "
            f"(CC BY-NC-SA 4.0), Sept 2016 to Oct 2018. Reference benchmarks: Late Dispatch Rate "
            f"≤ {a.MAX_LDR:.0%}, cancellation ≤ {a.MAX_CANCEL:.1%}, On-Time Delivery Rate ≥ {a.MIN_OTDR:.0%}. "
            "These are analysis benchmarks, not verified current policy. Findings are associations in historical data, "
            "not causal effects.")
    if REPO_URL:
        text += f" Method, findings and limitations: [README on GitHub]({REPO_URL})."
    st.caption(text)


data, os_df = load()

st.sidebar.title("Seller Fulfillment Planner")
st.sidebar.caption("Marketplace sellers scored against reference fulfillment benchmarks.")
view = st.sidebar.radio("View", ["Overview", "Seller scorecard", "Late dispatch by category", "Seller detail",
                                 "FBT opportunity", "Restock planner", "Complaint themes"])
min_orders = st.sidebar.number_input("Minimum orders to judge a seller", 1, 500, a.MIN_ORDERS,
                                     help="Sellers with fewer orders are left out of the scorecard as too noisy.")
sc = a.seller_scorecard(os_df, min_orders)
seller_label = {s: f"{short(s)} ({n:,} orders)" for s, n in sc["orders"].items()}

if view == "Overview":
    st.title("Seller Fulfillment Planner")
    st.write(f"How {data['sellers']['seller_id'].nunique():,} marketplace sellers compare with reference thresholds "
             f"for a TikTok Shop fulfillment product, and where Fulfilled by TikTok (FBT) could help. Built on "
             f"{len(data['orders']):,} orders from the Olist marketplace.")
    st.caption(f"Reference benchmarks: LDR ≤ {a.MAX_LDR:.0%}, cancellation proxy ≤ {a.MAX_CANCEL:.1%}, and "
               f"OTDR ≥ {a.MIN_OTDR:.0%}. These are analysis cutoffs, not verified current TikTok Shop policy.")

    gmv = a.gmv_by_seller_group(data, os_df, sc)
    fbt = a.fbt_estimate(os_df, sc)
    att = a.late_delivery_attribution(os_df)
    c1, c2, c3 = st.columns(3)
    info_metric(c1, "Sellers failing late dispatch", f"{(~sc['meets_ldr']).sum():,} of {len(sc):,}",
                f"vs {(~sc['meets_otdr']).sum():,} failing on-time delivery")
    info_metric(c2, "Revenue held by at-risk sellers", pct(gmv["at_risk"] / gmv["total"]),
                f"R$ {gmv['at_risk'] / 1e6:.1f}M of R$ {gmv['total'] / 1e6:.1f}M")
    info_metric(c3, "On-time delivery lift with FBT", f"{100 * (fbt['otdr_fbt'] - fbt['otdr_now']):+.1f} pts",
                f"{pct(fbt['otdr_now'])} → {pct(fbt['otdr_fbt'])} for at-risk sellers")
    st.info(f"**Sellers fail on dispatch, not delivery.** FBT's case is dispatch compliance, not speed: "
            f"{pct(1 - att['share_from_dispatch'])} of late deliveries left the seller on time and were delayed "
            "in transit.")

    st.subheader("Platform-wide rates")
    r = a.overall_rates(os_df)
    c1, c2, c3 = st.columns(3)
    info_metric(c1, "Late Dispatch Rate", pct(r["ldr"]), f"standard ≤ {a.MAX_LDR:.0%}")
    info_metric(c2, "On-Time Delivery Rate", pct(r["otdr"]), f"standard ≥ {a.MIN_OTDR:.0%}")
    info_metric(c3, "Cancellation proxy", pct(r["cancel_rate"]), f"standard ≤ {a.MAX_CANCEL:.1%}")

    st.subheader("Late Dispatch Rate by purchase month")
    st.caption(f"{att['late_deliveries']:,} of {att['delivered_orders']:,} delivered orders arrived late; "
               f"{att['late_from_dispatch']:,} ({pct(att['share_from_dispatch'])}) were also dispatched late.")
    monthly_ldr_chart(os_df[os_df["dispatched"]])
    st.caption("Use the sidebar to explore sellers, categories, the FBT estimate, restock planning and complaints.")

elif view == "Seller scorecard":
    st.header(f"Seller scorecard: {len(sc):,} sellers with at least {min_orders} orders")
    c1, c2, c3, c4 = st.columns(4)
    info_metric(c1, "At risk", f"{sc['at_risk'].sum():,}", f"{sc['at_risk'].mean():.0%} of sellers fail a standard")
    info_metric(c2, "Fail late dispatch", f"{(~sc['meets_ldr']).sum():,}", f"LDR above {a.MAX_LDR:.0%}")
    info_metric(c3, "Fail on-time delivery", f"{(~sc['meets_otdr']).sum():,}", f"OTDR below {a.MIN_OTDR:.0%}")
    info_metric(c4, "Fail cancellation", f"{(~sc['meets_cancel']).sum():,}", f"proxy above {a.MAX_CANCEL:.1%}")
    only_risk = st.checkbox("Show at-risk sellers only")
    table = sc[sc["at_risk"]] if only_risk else sc
    table = pd.DataFrame({
        "Seller": table.index.map(short),
        "Orders": table["orders"].values,
        "Late Dispatch Rate": table["ldr"].values,
        "On-Time Delivery Rate": table["otdr"].values,
        "Cancellation rate": table["cancel_rate"].values,
        "At risk": table["at_risk"].values,
    })
    st.dataframe(table.style.format({"Orders": "{:,}", "Late Dispatch Rate": "{:.1%}", "On-Time Delivery Rate": "{:.1%}",
                                     "Cancellation rate": "{:.1%}"}), width="stretch", hide_index=True)

elif view == "Late dispatch by category":
    st.header("Late Dispatch Rate by product category")
    min_dispatched = st.slider("Minimum dispatched orders per category", 100, 5000, 1000, step=100)
    cat = a.ldr_by_category(data, os_df, min_dispatched).reset_index()
    cat = cat[cat["product_category_name_english"] != "unknown"]
    cat["category"] = cat["product_category_name_english"].str.replace("_", " ").str.capitalize()
    st.caption(f"{len(cat)} categories shown. Products without a category are left out.")
    bars = alt.Chart(cat).mark_bar().encode(
        x=alt.X("ldr:Q", title="Late Dispatch Rate", axis=alt.Axis(format="%")),
        y=alt.Y("category:N", title=None, sort="-x", axis=alt.Axis(labelLimit=250)),
        tooltip=[alt.Tooltip("category:N", title="Category"),
                 alt.Tooltip("ldr:Q", title="Late Dispatch Rate", format=".1%"),
                 alt.Tooltip("late:Q", title="Late dispatches", format=","),
                 alt.Tooltip("dispatched:Q", title="Dispatched", format=","),
                 alt.Tooltip("sellers:Q", title="Sellers")])
    st.altair_chart((bars + standard_rule(a.MAX_LDR, axis="x")).properties(height=24 * len(cat) + 40),
                    width="stretch")
    st.caption(f"Red dashed line: the {a.MAX_LDR:.0%} analysis benchmark. Hover over a bar for counts.")

elif view == "Seller detail":
    st.header("Seller detail")
    seller = st.selectbox("Seller (sorted by orders)", sc.index, format_func=seller_label.get)
    row = sc.loc[seller]
    c1, c2, c3, c4 = st.columns(4)
    info_metric(c1, "Orders", f"{row['orders']:,}", "at risk" if row["at_risk"] else "meets all standards")
    info_metric(c2, "Late Dispatch Rate", pct(row["ldr"]), "pass" if row["meets_ldr"] else "fail")
    info_metric(c3, "On-Time Delivery Rate", pct(row["otdr"]), "pass" if row["meets_otdr"] else "fail")
    info_metric(c4, "Cancellation rate", pct(row["cancel_rate"]), "pass" if row["meets_cancel"] else "fail")
    mine = os_df[(os_df["seller_id"] == seller) & os_df["dispatched"]]
    st.subheader("Monthly Late Dispatch Rate")
    monthly_ldr_chart(mine)
    st.subheader("Late dispatches, most recent first")
    late = mine[mine["late_dispatch"]].sort_values("shipping_limit_date", ascending=False)
    st.dataframe(pd.DataFrame({
        "Order": late["order_id"].map(short).values,
        "Ship-by limit": late["shipping_limit_date"].values,
        "Handed to carrier": late["order_delivered_carrier_date"].values,
        "Days late": late["dispatch_delay_days"].round(1).values,
        "Delivered on time": late["on_time"].values,
    }), width="stretch", hide_index=True)

elif view == "FBT opportunity":
    st.header("FBT opportunity: at-risk sellers without dispatch delay")
    st.caption("Moves each late-dispatched delivery earlier by the share of its dispatch delay that FBT removes. "
               "Carrier transit time is unchanged.")
    share = st.slider("Share of each dispatch delay FBT removes", 0, 100, 100, step=10, format="%d%%")
    fbt = a.fbt_estimate(os_df, sc, share / 100)
    c1, c2, c3 = st.columns(3)
    info_metric(c1, "At-risk sellers", f"{fbt['at_risk_sellers']:,}", f"{fbt['delivered_pairs']:,} delivered orders")
    info_metric(c2, "On-time delivery now", pct(fbt["otdr_now"]),
                f"{fbt['sellers_below_otdr_now']} sellers below {a.MIN_OTDR:.0%}")
    c3.metric("On-time delivery with FBT", pct(fbt["otdr_fbt"]),
              f"{100 * (fbt['otdr_fbt'] - fbt['otdr_now']):+.1f} pts, "
              f"{fbt['sellers_below_otdr_fbt']} sellers below {a.MIN_OTDR:.0%}", border=True)
    st.subheader("Gain by seller")
    per = fbt["per_seller"].assign(gain=lambda d: 100 * (d["otdr_fbt"] - d["otdr_now"]))
    per = per.sort_values("gain", ascending=False)
    st.dataframe(pd.DataFrame({
        "Seller": per.index.map(short),
        "On-time now": per["otdr_now"].values,
        "On-time with FBT": per["otdr_fbt"].values,
        "Gain (pts)": per["gain"].values,
    }).style.format({"On-time now": "{:.1%}", "On-time with FBT": "{:.1%}", "Gain (pts)": "{:+.1f}"}),
        width="stretch", hide_index=True)

elif view == "Restock planner":
    st.header("Restock planner")
    st.caption(f"When an FBT seller should send more stock to the warehouse. Demand as of "
               f"{a.ANALYSIS_END:%d %b %Y}; forecast = average daily units over the window. Olist has no stock "
               "levels, so this gives the reorder point, not whether to reorder now.")
    seller = st.selectbox("Seller (sorted by orders)", sc.index, format_func=seller_label.get)
    c1, c2, c3 = st.columns(3)
    lead = c1.slider("Lead time (days)", 1, 30, 7)
    service = c2.select_slider("Service level", [0.90, 0.95, 0.975, 0.99], 0.95,
                               format_func=lambda s: f"{s:.1%}".replace(".0%", "%"))
    window = c3.slider("Forecast window (days)", 7, 90, 28)
    st.caption("Reorder point = average daily demand × lead time + z × daily demand std × √lead time")
    plan = a.restock_plan(data, seller, 10, lead, service, window)
    if plan.empty:
        st.info("This seller sold nothing in the forecast window.")
    else:
        st.dataframe(pd.DataFrame({
            "Product": plan["product_id"].map(short),
            "Category": plan["product_category_name_english"].fillna("unknown").str.replace("_", " ").str.capitalize(),
            "Avg units/day": plan["avg_daily"],
            "Std units/day": plan["std_daily"],
            "Safety stock": plan["safety_stock"],
            "Reorder point": plan["reorder_point"],
        }).style.format({"Avg units/day": "{:.2f}", "Std units/day": "{:.2f}", "Safety stock": "{:.1f}",
                         "Reorder point": "{:.1f}"}), width="stretch", hide_index=True)
        pid = st.selectbox("Product demand history (last 90 days)", plan["product_id"], format_func=short)
        st.bar_chart(a.daily_demand(data, seller, pid).rename("Units sold"), x_label="Date", y_label="Units sold")

elif view == "Complaint themes":
    st.header("Complaint themes in 1-2 star reviews")
    themes, n_low, tagged = load_themes()
    st.caption(f"{n_low:,} low-score reviews have a comment. Themes come from keyword matching on the Portuguese "
               "text; precision was checked on labelled samples (see the README).")
    chart_df = themes.rename(index=THEME_NAMES).rename_axis("theme").reset_index()
    st.altair_chart(alt.Chart(chart_df).mark_bar().encode(
        x=alt.X("share_of_low_score:Q", title="Share of commented 1-2 star reviews", axis=alt.Axis(format="%")),
        y=alt.Y("theme:N", title=None, sort="-x", axis=alt.Axis(labelLimit=250)),
        tooltip=[alt.Tooltip("theme:N", title="Theme"), alt.Tooltip("reviews:Q", title="Reviews", format=","),
                 alt.Tooltip("share_of_low_score:Q", title="Share", format=".1%")]).properties(height=220),
        width="stretch")
    theme = st.selectbox("Example comments for theme", list(rt.THEMES), format_func=THEME_NAMES.get)
    examples = tagged[tagged[theme] & (tagged["review_score"] <= 2)]
    st.dataframe(examples[["review_score", "review_comment_message"]].head(20)
                 .rename(columns={"review_score": "Stars", "review_comment_message": "Comment (Portuguese)"}),
                 width="stretch", hide_index=True)

footer()
