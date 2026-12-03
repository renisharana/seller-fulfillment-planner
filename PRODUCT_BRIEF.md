# Product Brief: Seller Fulfillment Features

## Problem

Against the reference thresholds used in this analysis, many established sellers miss the dispatch benchmark, and the at-risk group carries half the marketplace's revenue. Of 634 sellers with at least 30 orders, 368 (58.0%) fail at least one standard, and 356 of them fail the 4% Late Dispatch Rate. Buyers notice: orders dispatched late arrive on time less often and draw twice the share of 1-2 star reviews. But dispatch is only part of late delivery. Most late orders left the seller on time and were delayed in transit.

## Who it's for

- **Primary:** at-risk sellers with at least 30 orders who fail the dispatch benchmark (356 sellers). They need to see the problem early and have a way to fix it.
- **Secondary:** the fulfillment team deciding which sellers to bring into FBT first.

## Evidence

- Platform-wide Late Dispatch Rate is 9.0% against a 4% standard; On-Time Delivery Rate is 93.3% against 80%. Only 9 sellers fail OTDR.
- At-risk sellers account for R$ 6.7M of R$ 13.5M in item revenue (49.7%).
- Orders dispatched late arrive on time 79.3% of the time vs 94.7% when dispatched on time, with 24.0% vs 12.2% 1-2 star reviews (association, not cause).
- Of 6,534 late deliveries, 1,814 (27.8%) were also dispatched late. Late or missing delivery is the top complaint (38.9% of commented 1-2 star reviews).
- Removing at-risk sellers' dispatch delay lifts their OTDR from 92.2% to 93.4% (+1.1 pts); with only half the delay removed, +0.6 pts.

## Prioritized features

| Priority | Feature | Metric it moves | Why this rank |
|---|---|---|---|
| 1 | **Ship-by alerts and dispatch scorecard in Seller Center.** Countdown to each order's shipping limit, a warning before it passes, and the seller's own LDR against the 4% bar | LDR | Reaches all 356 failing sellers at low cost. Sellers can't fix a problem they can't see |
| 2 | **Targeted FBT invitations.** Invite at-risk sellers in categories with high late dispatch, starting with high-LDR categories such as telephony (9.7%) and computer accessories (10.1%); validate storage cost and physical size before selecting sellers | LDR, then OTDR | Removes seller dispatch entirely, but costs warehouse space, so it should go where the gap is largest and storage is cheapest (storage cost is an assumption to validate) |
| 3 | **FBT restock planner.** Reorder points (demand × lead time + safety stock) telling FBT sellers when to send stock to the warehouse | FBT stockouts, cancellations | FBT fails if the warehouse runs out. Needed once #2 scales, not before |
| 4 | **Carrier performance monitoring.** Track transit time by carrier and route, and flag slow lanes | OTDR | 72.2% of late deliveries left the seller on time. Most late deliveries followed an on-time seller handoff; investigate carrier and route performance before claiming an intervention effect |

## Success metrics

- **Primary:** Late Dispatch Rate of sellers in the pilot vs a control group.
- **Secondary:** On-Time Delivery Rate and share of 1-2 star reviews.
- **Guardrails:** cancellation rate (sellers must not cancel orders to avoid late dispatches), FBT stockout rate, and seller churn.

## Pilot design

Randomly split eligible at-risk sellers in two pilot categories: half receive the FBT invitation and Seller Center alerts, half receive alerts only. Run for at least one full restock cycle and compare LDR, OTDR and the guardrails. This separates the effect of FBT from the effect of visibility alone.

## Risks and open questions

- The 4% LDR, 2.5% cancellation-proxy, and 80% OTDR thresholds are analysis benchmarks; this project does not verify them as current TikTok Shop policy.

- The numbers come from a 2016-2018 Brazilian marketplace with generous delivery estimates. TikTok Shop's promises and carrier mix differ.
- The FBT estimate assumes perfect warehouse dispatch and ignores closer warehouses shortening transit, so it may be too high or too low.
- Seller-fault cancellations can't be measured here: the cancellation proxy (0.5%) misses orders canceled before items were attached.
- Warehouse cost per category is unknown, and it decides which sellers FBT should take first.

## Out of scope

- Changing the standards themselves.
- Carrier contracts and routing (feature 4 only measures; it doesn't fix).
- Demand forecasting beyond a moving average.
