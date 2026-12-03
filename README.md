# Seller Fulfillment Planner

A seller-operations dashboard and product proposal built on the public [Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). It helps marketplace teams identify seller dispatch risk, separate dispatch delays from transit delays, and decide where to start with seller tooling and platform fulfillment.

[Open the live dashboard →](https://seller-fulfillment-planner-renisha.streamlit.app) · [Read the product brief](PRODUCT_BRIEF.md)

## The decision in brief

The dataset contains 100,010 order–seller pairs from 99,441 orders and 3,095 sellers. Against the reference thresholds used in this analysis, 356 of 634 sellers with at least 30 orders miss the late-dispatch benchmark, while only 9 miss the on-time-delivery benchmark. That points to a seller-visibility problem.

But seller dispatch is only part of the buyer problem: 1,814 of 6,534 late deliveries were also dispatched late (27.8%). Most late deliveries in this dataset followed an on-time seller handoff. The product recommendation is therefore to give sellers earlier dispatch visibility, target platform fulfillment where the dispatch gap is highest, and investigate carrier performance for the larger set of transit delays.

For at-risk sellers, a modeled scenario that removes dispatch delay while leaving transit unchanged moves on-time delivery from 92.2% to 93.4% (+1.1 points). This is a counterfactual estimate, not a measured FBT outcome.

> The 4% late-dispatch, 2.5% cancellation-proxy, and 80% on-time-delivery thresholds are analysis benchmarks. This project does not verify them as current TikTok Shop policy.

## Product direction

| Product decision | Why it follows from the analysis | How to measure it |
|---|---|---|
| Give sellers a ship-by countdown and dispatch scorecard | Late dispatch is the most common benchmark failure among judged sellers | Late Dispatch Rate (LDR) |
| Offer platform fulfillment selectively to sellers with persistent dispatch risk | The modeled delivery improvement is modest overall, while fulfillment may help sellers meet dispatch expectations | LDR and On-Time Delivery Rate (OTDR), measured in a controlled pilot |
| Add a restock planner for participating sellers | Fulfillment depends on inventory reaching the warehouse before it runs out | Stockout rate and cancellations |
| Investigate carrier lanes and transit performance | Most late deliveries followed an on-time seller handoff | OTDR by carrier and route |

The first product step is seller visibility. A controlled pilot can then test whether fulfillment adds value beyond alerts alone. The product brief includes the proposed prioritization, pilot design, guardrails, and open questions.

## Analysis visuals

The app puts the analysis into six views: marketplace overview, seller scorecard, seller detail, fulfillment opportunity, restock planning, and complaint themes. These figures summarize the product decision behind the dashboard.

### Seller dispatch risk

![Seller risk summary](figures/seller-risk.svg)

### Fulfillment scenario

![Fulfillment counterfactual](figures/fulfillment-scenario.svg)

### Late-delivery attribution

![Late-delivery attribution](figures/late-delivery-attribution.svg)

## How the analysis works

Seller metrics use one row per order–seller pair. This avoids counting a multi-seller order as if it belonged to just one seller.

| Metric | Definition |
|---|---|
| Late Dispatch Rate (LDR) | Dispatched order–seller pairs handed to the carrier after the shipping limit, divided by dispatched pairs |
| On-Time Delivery Rate (OTDR) | Delivered pairs received on or before the estimated calendar date, divided by delivered pairs |
| Cancellation proxy | Canceled or unavailable order–seller pairs divided by all pairs; Olist does not identify who caused the cancellation |
| At-risk seller | Seller with at least 30 orders who misses one or more analysis benchmarks |
| Fulfillment scenario | Moves each at-risk seller's delivery earlier by the dispatch delay; carrier transit time is unchanged |
| Revenue at stake | Item price, excluding freight, on orders not canceled or unavailable |
| Reorder point | Average daily demand × lead time + z × daily-demand standard deviation × √lead time. The forecast uses the last 28 days; defaults use a 7-day lead time and 95% service level. |

## Run locally

Use Python 3 and install the dependencies. If the seven Olist CSVs are not present in `data/`, the app downloads the compressed files on first run from a public mirror of Olist's Kaggle dataset, so the first start may take longer. The data are kept out of this Git repository and remain under Olist's CC BY-NC-SA 4.0 licence. The mirror's README documents the source and file-level attribution: [dataset mirror](https://github.com/labzinho/dataset-olist).

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python report.py
streamlit run app.py
```

The dataset originates from [Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The `report.py` command prints the headline metrics and writes the seller scorecard under `outputs/`.

## Repository guide

- `app.py` — Streamlit dashboard
- `analysis.py` — seller metrics, late-delivery attribution, fulfillment scenario, and restock calculations
- `review_themes.py` — keyword-based review-theme classification
- `validate_themes.py` — labelled-sample precision check for complaint themes
- `report.py` — reproducible headline report
- `PRODUCT_BRIEF.md` — feature priorities, pilot design, success measures, and risks

## Limitations

- Olist is a Brazilian marketplace from 2016–2018. Its sellers, delivery estimates, and carrier mix may not represent another marketplace.
- The thresholds are project benchmarks, not a verified statement of current platform policy.
- Dispatch and buyer outcomes are associated in historical data; the analysis does not establish causality.
- The fulfillment scenario is an assumption-based counterfactual. It does not model warehouse capacity, inventory availability, or changes in carrier transit.
- Cancellations are not attributed to sellers or buyers, so the cancellation measure is a proxy.
- Complaint themes use keyword matching. Precision is checked on a labelled sample; recall is not measured.
- Olist has no inventory levels. The restock view estimates reorder points, not live stock alerts.

## Data licence

The Olist dataset is licensed under CC BY-NC-SA 4.0. Dataset CSVs are excluded from this repository.
