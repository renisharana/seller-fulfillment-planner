"""Print the headline numbers and save the seller scorecard to outputs/."""
from pathlib import Path

import analysis as a
import review_themes as rt


def pct(x):
    return f"{x:.1%}"


def main():
    data = a.load_data()
    os_df = a.build_order_sellers(data)
    orders = data["orders"]

    print("DATASET")
    print(f"  Orders:              {len(orders):,}")
    print(f"  Order-seller pairs:  {len(os_df):,}")
    print(f"  Sellers:             {data['sellers']['seller_id'].nunique():,}")
    per_order = data["items"].groupby("order_id")["seller_id"].nunique()
    print(f"  Multi-seller orders: {(per_order > 1).sum():,} of {len(per_order):,} orders with items "
          f"({pct((per_order > 1).mean())})")
    print(f"  Purchase dates:      {orders['order_purchase_timestamp'].min():%Y-%m-%d} "
          f"to {orders['order_purchase_timestamp'].max():%Y-%m-%d}")

    r = a.overall_rates(os_df)
    print("\nPLATFORM-WIDE RATES (all order-seller pairs)")
    print(f"  Late Dispatch Rate:       {pct(r['ldr'])}   (standard <= {pct(a.MAX_LDR)})")
    print(f"  On-Time Delivery Rate:    {pct(r['otdr'])}   (standard >= {pct(a.MIN_OTDR)})")
    print(f"  Cancellation proxy:       {pct(r['cancel_rate'])}   (standard <= {pct(a.MAX_CANCEL)})")

    sc = a.seller_scorecard(os_df)
    print(f"\nSELLER SCORECARD (sellers with >= {a.MIN_ORDERS} orders)")
    print(f"  Sellers judged:           {len(sc):,}")
    print(f"  Fail LDR:                 {(~sc['meets_ldr']).sum():,}")
    print(f"  Fail OTDR:                {(~sc['meets_otdr']).sum():,}")
    print(f"  Fail cancellation proxy:  {(~sc['meets_cancel']).sum():,}")
    print(f"  At risk (fail any):       {sc['at_risk'].sum():,} ({pct(sc['at_risk'].mean())})")

    att = a.late_delivery_attribution(os_df)
    print("\nLATE DELIVERY ATTRIBUTION (delivered orders)")
    print(f"  Delivered orders:         {att['delivered_orders']:,}")
    print(f"  Late deliveries:          {att['late_deliveries']:,}")
    print(f"  ...also dispatched late:  {att['late_from_dispatch']:,} ({pct(att['share_from_dispatch'])})")

    imp = a.late_dispatch_impact(data, os_df)
    print("\nLATE DISPATCH vs ON-TIME DISPATCH (delivered pairs; association, not cause)")
    for name, row in imp.iterrows():
        print(f"  {name:<20} {int(row['pairs']):>6,} pairs   on time {pct(row['otdr'])}   "
              f"1-2 star reviews {pct(row['low_score_share'])}")

    g = a.gmv_by_seller_group(data, os_df, sc)
    print("\nREVENUE AT STAKE (item price in BRL, excl. freight and canceled/unavailable orders)")
    print(f"  All sellers:              R$ {g['total']:,.0f}")
    print(f"  Judged sellers:           R$ {g['judged']:,.0f} ({pct(g['judged'] / g['total'])})")
    print(f"  At-risk sellers:          R$ {g['at_risk']:,.0f} ({pct(g['at_risk'] / g['total'])})")
    print(f"  Late-dispatched orders:   R$ {g['late_dispatched']:,.0f} ({pct(g['late_dispatched'] / g['total'])})")

    fbt = a.fbt_estimate(os_df, sc)
    print("\nFBT OPPORTUNITY (at-risk sellers, dispatch delay removed)")
    print(f"  At-risk sellers:          {fbt['at_risk_sellers']:,}")
    print(f"  Their delivered pairs:    {fbt['delivered_pairs']:,}")
    print(f"  OTDR now:                 {pct(fbt['otdr_now'])}")
    print(f"  OTDR with FBT:            {pct(fbt['otdr_fbt'])}")
    print(f"  Sellers below 80% OTDR:   {fbt['sellers_below_otdr_now']} now -> "
          f"{fbt['sellers_below_otdr_fbt']} with FBT")

    half = a.fbt_estimate(os_df, sc, fix_share=0.5)
    print("\nFBT SENSITIVITY (FBT removes only half of each dispatch delay)")
    print(f"  OTDR with FBT (half fix): {pct(half['otdr_fbt'])}   (full fix: {pct(fbt['otdr_fbt'])}, now: {pct(fbt['otdr_now'])})")
    print(f"  Sellers below 80% OTDR:   {half['sellers_below_otdr_fbt']} with half fix")

    cat = a.ldr_by_category(data, os_df)
    print(f"\nLATE DISPATCH RATE BY CATEGORY ({len(cat)} categories with >= 1,000 dispatched pairs)")
    for name, row in cat.iterrows():
        print(f"  {name:<26} {pct(row['ldr']):>6}   ({int(row['late']):,} of {int(row['dispatched']):,}, {int(row['sellers'])} sellers)")

    themes = rt.theme_summary(data["reviews"])
    print(f"\nCOMPLAINT THEMES ({themes.attrs['low_score_commented']:,} commented 1-2 star reviews)")
    for theme, row in themes.iterrows():
        print(f"  {theme:<26} {int(row['reviews']):>6,}  ({pct(row['share_of_low_score'])})")

    top_seller = os_df["seller_id"].value_counts().index[0]
    plan = a.restock_plan(data, top_seller, top_n=3)
    print(f"\nRESTOCK EXAMPLE (busiest seller {top_seller[:8]}..., 7-day lead time, 95% service, "
          f"as of {a.ANALYSIS_END:%Y-%m-%d})")
    for _, p in plan.iterrows():
        print(f"  {p['product_id'][:8]}... {str(p['product_category_name_english']):<22} "
              f"avg {p['avg_daily']:.2f}/day, std {p['std_daily']:.2f} -> reorder at {p['reorder_point']:.1f} units")

    out = Path(__file__).parent / "outputs"
    out.mkdir(exist_ok=True)
    sc.to_csv(out / "seller_scorecard.csv")
    print(f"\nSaved {out / 'seller_scorecard.csv'}")


if __name__ == "__main__":
    main()
