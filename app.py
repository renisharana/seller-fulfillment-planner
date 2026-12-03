"""Streamlit app: streamlit run app.py"""
import pandas as pd
import streamlit as st

import analysis as a
import review_themes as rt

st.set_page_config(page_title="Seller Fulfillment Planner", layout="wide")

# Sept-Dec 2016 has only 329 orders (none in November), so monthly charts start in 2017.
CHART_START = "2017-01-01"


@st.cache_data
def load():
    data = a.load_data()
    os_df = a.build_order_sellers(data)
    return data, os_df


data, os_df = load()

st.sidebar.title("Seller Fulfillment Planner")
view = st.sidebar.radio("View", ["Overview", "Seller scorecard", "Seller detail",
                                 "FBT opportunity", "Restock planner", "Complaint themes"])
min_orders = st.sidebar.number_input("Minimum orders to judge a seller", 1, 500, a.MIN_ORDERS)
sc = a.seller_scorecard(os_df, min_orders)

if view == "Overview":
    st.header("Platform overview")
    r = a.overall_rates(os_df)
    c1, c2, c3 = st.columns(3)
    c1.metric("Late Dispatch Rate", f"{r['ldr']:.1%}", f"standard <= {a.MAX_LDR:.0%}", delta_color="off", delta_arrow="off")
    c2.metric("On-Time Delivery Rate", f"{r['otdr']:.1%}", f"standard >= {a.MIN_OTDR:.0%}", delta_color="off", delta_arrow="off")
    c3.metric("Cancellation proxy", f"{r['cancel_rate']:.1%}", f"standard <= {a.MAX_CANCEL:.1%}", delta_color="off", delta_arrow="off")

    att = a.late_delivery_attribution(os_df)
    st.subheader("Where do late deliveries come from?")
    st.write(f"{att['late_deliveries']:,} of {att['delivered_orders']:,} delivered orders arrived late. "
             f"{att['late_from_dispatch']:,} ({att['share_from_dispatch']:.1%}) were also dispatched late by the seller.")

    monthly = (os_df[os_df["dispatched"]]
               .set_index("order_purchase_timestamp")
               .resample("ME")["late_dispatch"].mean()
               .loc[CHART_START:a.ANALYSIS_END])
    st.subheader("Late Dispatch Rate by purchase month")
    st.line_chart(monthly.rename("LDR"), x_label="Purchase month", y_label="Late Dispatch Rate")

elif view == "Seller scorecard":
    st.header(f"Seller scorecard ({len(sc):,} sellers with >= {min_orders} orders)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("At risk", f"{sc['at_risk'].sum():,}", f"{sc['at_risk'].mean():.0%} of sellers", delta_color="off", delta_arrow="off")
    c2.metric("Fail LDR", f"{(~sc['meets_ldr']).sum():,}")
    c3.metric("Fail OTDR", f"{(~sc['meets_otdr']).sum():,}")
    c4.metric("Fail cancellation", f"{(~sc['meets_cancel']).sum():,}")
    only_risk = st.checkbox("Show at-risk sellers only")
    table = sc[sc["at_risk"]] if only_risk else sc
    st.dataframe(table[["orders", "ldr", "otdr", "cancel_rate", "at_risk"]].style.format(
        {"ldr": "{:.1%}", "otdr": "{:.1%}", "cancel_rate": "{:.1%}"}), width="stretch")

elif view == "Seller detail":
    st.header("Seller detail")
    seller = st.selectbox("Seller (sorted by orders)", sc.index)
    row = sc.loc[seller]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Orders", f"{row['orders']:,}")
    c2.metric("LDR", f"{row['ldr']:.1%}", "pass" if row["meets_ldr"] else "fail", delta_color="off", delta_arrow="off")
    c3.metric("OTDR", f"{row['otdr']:.1%}", "pass" if row["meets_otdr"] else "fail", delta_color="off", delta_arrow="off")
    c4.metric("Cancellation", f"{row['cancel_rate']:.1%}", "pass" if row["meets_cancel"] else "fail",
              delta_color="off", delta_arrow="off")
    mine = os_df[(os_df["seller_id"] == seller) & os_df["dispatched"]]
    st.subheader("Monthly Late Dispatch Rate")
    st.line_chart(mine.set_index("order_purchase_timestamp").resample("ME")["late_dispatch"].mean()
                  .loc[CHART_START:a.ANALYSIS_END].rename("LDR"), x_label="Purchase month", y_label="Late Dispatch Rate")
    st.subheader("Late dispatches (most recent first)")
    st.dataframe(mine[mine["late_dispatch"]]
                 [["order_id", "shipping_limit_date", "order_delivered_carrier_date", "dispatch_delay_days", "on_time"]]
                 .sort_values("shipping_limit_date", ascending=False), width="stretch", hide_index=True)

elif view == "FBT opportunity":
    st.header("FBT opportunity: at-risk sellers if dispatch delay were removed")
    st.caption("Moves each late-dispatched delivery earlier by its dispatch delay. Carrier transit time is unchanged.")
    fbt = a.fbt_estimate(os_df, sc)
    c1, c2, c3 = st.columns(3)
    c1.metric("At-risk sellers", f"{fbt['at_risk_sellers']:,}")
    c2.metric("OTDR now", f"{fbt['otdr_now']:.1%}")
    c3.metric("OTDR with FBT", f"{fbt['otdr_fbt']:.1%}", f"{100 * (fbt['otdr_fbt'] - fbt['otdr_now']):+.1f} pts")
    st.write(f"Sellers below the 80% OTDR standard: {fbt['sellers_below_otdr_now']} now, "
             f"{fbt['sellers_below_otdr_fbt']} with FBT.")
    per = fbt["per_seller"].assign(gain=lambda d: d["otdr_fbt"] - d["otdr_now"]).sort_values("gain", ascending=False)
    st.dataframe(per.style.format("{:.1%}"), width="stretch")

elif view == "Restock planner":
    st.header("Restock planner")
    st.caption(f"Demand as of {a.ANALYSIS_END:%Y-%m-%d}. Forecast = average daily units over the window. "
               "Olist has no stock levels, so this shows the reorder point, not whether to reorder now.")
    seller = st.selectbox("Seller (sorted by orders)", sc.index)
    c1, c2, c3 = st.columns(3)
    lead = c1.slider("Lead time (days)", 1, 30, 7)
    service = c2.select_slider("Service level", [0.90, 0.95, 0.975, 0.99], 0.95)
    window = c3.slider("Forecast window (days)", 7, 90, 28)
    plan = a.restock_plan(data, seller, 10, lead, service, window)
    if plan.empty:
        st.info("This seller sold nothing in the forecast window.")
    else:
        st.dataframe(plan[["product_id", "product_category_name_english", "avg_daily", "std_daily",
                           "safety_stock", "reorder_point"]].style.format(
            {"avg_daily": "{:.2f}", "std_daily": "{:.2f}", "safety_stock": "{:.1f}", "reorder_point": "{:.1f}"}),
            width="stretch", hide_index=True)
        pid = st.selectbox("Product demand history", plan["product_id"])
        st.bar_chart(a.daily_demand(data, seller, pid).rename("units"))

elif view == "Complaint themes":
    st.header("Complaint themes in 1-2 star reviews")
    themes = rt.theme_summary(data["reviews"])
    st.write(f"{themes.attrs['low_score_commented']:,} low-score reviews have a comment. Keyword matching, "
             "so check precision before relying on exact counts.")
    st.bar_chart(themes["share_of_low_score"], horizontal=True, sort="-share_of_low_score",
                 x_label="", y_label="Share of commented 1-2 star reviews")
    st.dataframe(themes.style.format({"share_of_low_score": "{:.1%}"}), width="stretch")
    theme = st.selectbox("Example comments for theme", list(rt.THEMES))
    tagged = rt.tag_reviews(data["reviews"])
    examples = tagged[tagged[theme] & (tagged["review_score"] <= 2)]
    st.dataframe(examples[["review_score", "review_comment_message"]].head(20), width="stretch", hide_index=True)
