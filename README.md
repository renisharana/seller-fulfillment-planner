# Seller Fulfillment Planner

**[Open the live app](https://seller-fulfillment-planner-renisha.streamlit.app/) · [Read the product brief](PRODUCT_BRIEF.md)**

A seller-operations decision-support prototype built on the public [Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). It helps marketplace teams find dispatch risk, separate seller handoff delays from downstream delivery delays, and evaluate where platform fulfillment could help.

The data covers 99,441 orders from 3,095 sellers, from Sept 2016 to Oct 2018. This is historical Olist data, not live TikTok Shop data. The 4% Late Dispatch Rate, 2.5% cancellation-proxy, and 80% On-Time Delivery Rate cutoffs are analysis benchmarks; this project does not verify them as current TikTok Shop policy.

## The problem, in simple words

**Sellers hand parcels to the courier late, and buyers feel it. But on-time delivery can make performance look healthy.**

- 93.3% of delivered order–seller pairs were on time overall; only 9 of 634 judged sellers miss the 80% On-Time Delivery Rate benchmark.
- 9.0% of dispatched order–seller pairs were handed to the courier late; 356 of those 634 sellers miss the 4% Late Dispatch Rate benchmark.
- When a pair was dispatched late, it arrived on time 79.3% of the time, versus 94.7% when dispatched on time. These groups had 1–2 star review rates of 24.0% and 12.2%.
- The 368 at-risk sellers account for 49.7% of item revenue. At risk means missing one or more of the analysis benchmarks.

The gap between dispatch and delivery performance suggests that Olist's delivery estimates can absorb some late handoffs. It does not show that estimates were intentionally padded, or prove that dispatch delays caused a poor review.

## The gap this product addresses

I can't verify what TikTok Shop's Seller Center shows today, so this project does not claim that current tools lack these features. It uses historical marketplace data to demonstrate a decision-support gap:

- **A score without context:** connect seller dispatch performance with delivery outcomes and review patterns.
- **A delivery metric that can hide a handoff issue:** of 6,534 late deliveries, 1,814 (27.8%) were also dispatched late. The remaining late deliveries were handed off on time, so they need a separate downstream investigation.
- **A fulfillment decision without a scenario:** compare seller and category risk, then estimate how on-time delivery changes when some or all dispatch delay is removed.

## What the product does

- **Seller scorecard and detail:** show which benchmark a seller misses, how often, and which late dispatches need attention.
- **Category view:** rank categories by Late Dispatch Rate and compare them with the analysis benchmark.
- **Fulfillment opportunity:** let a user vary the share of dispatch delay removed. For at-risk sellers, the full-fix scenario moves On-Time Delivery Rate from 92.2% to 93.4%; the half-fix scenario reaches 92.8%. This is a counterfactual estimate, not a measured FBT outcome.
- **Restock planner:** estimate reorder points for an FBT seller using recent product demand, lead time, and service level.
- **Complaint themes:** summarize common topics in low-score Portuguese reviews and show example comments.

**Product direction:** start with seller visibility, then test targeted fulfillment against an alerts-only control. Investigate downstream delivery delays separately. The [product brief](PRODUCT_BRIEF.md) lays out the proposed pilot, success measures, and guardrails.

## Screenshots

![Overview](screenshots/1_overview.png)

![FBT opportunity](screenshots/2_fbt_opportunity.png)

![Late dispatch by category](screenshots/3_late_dispatch_by_category.png)

## How the analysis works

Seller metrics use one row per order–seller pair, because 1,278 of the 98,666 orders with items (1.3%) contain items from more than one seller.

| Metric | Definition |
|---|---|
| Late Dispatch Rate | Dispatched pairs handed to the carrier after the shipping limit, divided by dispatched pairs |
| On-Time Delivery Rate | Delivered pairs received on or before the estimated calendar date, divided by delivered pairs |
| Cancellation proxy | Canceled or unavailable pairs divided by all pairs; Olist does not identify who caused a cancellation |
| At-risk seller | A seller with at least 30 orders who misses one or more analysis benchmarks |
| Fulfillment scenario | Moves each at-risk seller's delivery earlier by some or all of its dispatch delay; carrier transit time is unchanged |
| Revenue at stake | Item price, excluding freight, on orders not canceled or unavailable |
| Reorder point | Average daily demand × lead time + z × daily-demand standard deviation × √lead time. The default lead time is 7 days and the default service level is 95% |

## Run locally

Install the dependencies, then run the report or app. If the Olist CSVs are not present in `data/`, the loader downloads the compressed files from a [public Olist data mirror](https://github.com/labzinho/dataset-olist) on first run. The CSVs and generated outputs are excluded from this repository.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python report.py
streamlit run app.py
```

## Limitations

- Olist is a historical Brazilian marketplace dataset, not TikTok Shop data. The thresholds are analysis benchmarks, not verified current platform policy.
- The analysis shows association, not causation. Olist does not identify the responsible party for cancellations or provide carrier-level attribution.
- The fulfillment estimate assumes dispatch delay is removed while transit time stays unchanged. It does not measure a real FBT pilot or include warehouse capacity and cost.
- Olist has no inventory levels, so the restock planner estimates reorder points rather than live stock alerts.
- Complaint themes use keyword matching. Precision was checked against labelled examples; recall is not measured.

## One-line interview version

> Headline delivery performance looked healthy, but 356 of 634 sellers missed the dispatch benchmark and at-risk sellers held 49.7% of item revenue. I built a decision-support tool that makes the handoff problem visible, separates it from downstream delivery delays, and helps prioritize fulfillment experiments.

## Data licence

The Olist dataset is distributed under the Creative Commons Attribution-NonCommercial-ShareAlike license. The dataset files are not included in this repository.
