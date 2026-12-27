# Measurement contract

The extract spans 182 days in IST. W1 starts Monday 6 April 2026. W21 runs 24–30 August. ISO week numbers would refer to different dates. Calendar months April and October are partial. Population totals use pooled numerators and denominators. A zero denominator has no defined ratio.

## Model and data dictionary

| Model | Key and grain | Meaning and relationships |
|---|---|---|
| restaurants | restaurant_id | Restaurant name, canonical city, cuisine, 5-point rating, typical price, onboarding. Early identifies Bengaluru, Hyderabad, Pune and Chennai. Launch dates come from the brief. |
| campaigns | campaign_id | Restaurant FK, objective, CPC bid in rupees, daily budget, inclusive start/end. Active means scheduled on that date. An advertiser actually ran Boost if it recorded paid clicks. All 411 campaigns map to distinct sellers. |
| calendar | city, date | Millimetres of rain and festival flag/name. |
| sessions | city, date, platform, app_version | Visit counts, joined to calendar by city and date. No user-level session keys. |
| orders | order_id | One attempt. Restaurant FK, optional customer ID, timestamp, platform, version, payment method, items, fee, discount, status. GMV counts delivered items only. |
| clicks | click_id | Paid click, customer, campaign and restaurant FKs, time, platform, actual CPC in INR. |
| impressions | campaign_id, date | Served and viewable counts. Campaign FK. Never join daily impressions directly to individual clicks. |
| matches | order_id | Delivered order to most recent eligible click. Carries click and order timestamps, restaurant, customer and credited GMV. |
| weekly | restaurant_id, w | Dense seller-week mart. Each fact aggregated independently before joining. Four empty order cells are absent observations and contribute zero volume. |
| panel, funnel | city, w | City outcomes, ad spend and revenue. Funnel adds traffic, delivered orders/session and order value. |
| incident | week, platform, version, payment method | Kolkata W20–22 attempts, failures, deliveries, delivered and failed item values. |

### Audit decisions

1. 813,135 exported attempts reduce to 811,935 unique IDs. 1,195 rows are full duplicates. Resolve repeated IDs by preferring a present customer then earliest timestamp. 400 missing customer fields before deduplication become 397 after. Keep their outcomes, exclude from matching. The 766,975 deliveries, 32,060 cancellations and 12,900 payment failures reconcile.
2. Use the restaurant dimension throughout. Order labels include Bangalore (85), Bombay (81), Calcutta (100) and New Delhi (102). Retain all 368 alias rows. Do not force distinct customers to be distinct across cities by summing city counts.
3. Keep 368 pre-start clicks (₹3,560.54) as recorded charges. Flag for billing review. The causal sensitivity drops weeks 8 and 16 to exclude these boundary exposures.
4. Start with gross item value before discount, excluding delivery and failed/cancelled attempts. Funding of discounts is unknown. Net item value is ₹425,555,587 if every discount is seller-funded. Neither measure is profit or platform revenue.
5. Served CTR = clicks / served. Viewable denominator sensitivity 3.5242%. CVR = unique converting clicks / paid clicks. Counting deliveries per click instead gives 5.2396%. Session conversion uses deliveries / sessions, including all channels.
6. Use the most recent same-customer, same-restaurant click in the preceding 24 hours, including zero lag and excluding exactly 24 hours. Resolve ties by descending click ID. A click can precede multiple orders. Attribute ad revenue to click week, GMV to order week. Clicks at the end of the extract have incomplete follow-up. No click ID on orders means the sales definition is a reconstruction. One hour yields only ₹985,220 in attributed GMV, so attribution is window-sensitive.
7. Attributed ROAS = matched delivered GMV / actual click spend. Incremental ROAS = rollout-induced delivered GMV / early-city spend during weeks 9–16. Same currency, different questions. See metrics.yaml for the SQL expressions used by the service.
8. Post-launch AOV compares pooled seller groups after each city's launch, including weeks before individual activation. Self-selection prevents a causal interpretation. Top decile takes ceiling of 411/10 and breaks ties by seller ID. Q15 uses 24 hours, with 43,177 distinct customers under unrestricted later ordering.

## Identification and diagnostics

Estimate the intention-to-treat effect of making Boost available to a market. Using all restaurants captures displacement between sellers within a city. It cannot measure the private benefit to a single advertiser. The five later cities are valid controls only before 27 July. Never use already-treated cities as controls.

For each city subtract the W1–8 weekly mean from the W9–16 weekly mean. Subtract the mean change in the five later cities from that in the four early cities. The contrast is +59.106 deliveries and ₹28,823.37 per early city-week. Multiply by 32 treated city-weeks. Divide GMV lift and its interval by fixed observed spend of ₹1,905,952.83.

| Check | Orders | GMV (INR) |
|---|---:|---:|
| Difference in pre-period slopes per week | +1.48 (p .786) | +3,043 (p .332) |
| Placebo contrast W5–8 vs W1–4 | +13.11 (p .717) | +15,093 (p .497) |
| Total lift | +1,891 | +922,348 |
| Approximate 95% interval | −290 to 4,072 | −633,575 to 2,478,271 |
| W9–15 vs W1–7, scaled to 28 cells | +1,515 | +862,731 |
| Leave one city out, standardized to 32 cells | 1,411 to 2,508 | 507,798 to 1,325,792 |
| Two-sided fraction of 126 city assignments as extreme | .095 | .254 |

Welch t intervals use one change per independent city, allowing unequal variances and avoiding false precision from repeated weeks. The intervals are approximate with four and five units. Permutations are a sensitivity diagnostic because launch dates were not randomized. Pre-trends cannot establish the unobserved counterfactual. Differential festival demand, weather, selection into rollout, spillovers or anticipation could bias the estimate. With no untreated comparison after W16, do not extrapolate this estimate across six months. Inspect trends.csv and panel.csv.

## Incident investigation

The identity is sessions × deliveries per session × item value per delivery. Hold later factors at W20 values and replace each in sequence. The W21 change of −₹396,176 consists of −₹27,176 traffic, −₹335,507 conversion and −₹33,493 basket. Rounded components preserve the total. The decline in conversion is 3.05 percentage points. India rose ₹114,736 while the rest of India excluding Kolkata gained ₹510,912.

The same-week Android UPI comparison implies 606 − 940 × 9/583 = 591.49 excess failures. Apply ₹356,833 / 606 per failed basket and 551/574 delivered conditional on avoiding payment failure to obtain ₹334,333 at risk. The estimate overlaps the funnel bridge. Comparing all failed baskets to expected deliveries assumes comparable checkout intent and no successful retries. W20 and W22 Android UPI failure rates were 1.43% each. On W21 Android 7.4.0 the other methods failed on 12 of 434 attempts. Heavy rain is plausible for traffic, but does not explain that narrow pattern on its own. Inspect provider traces, version release dates and retries before assigning engineering fault.

## Extras

- alerts.csv flags city × version × platform × payment method weeks with at least 100 attempts and over 10% failures. One observed alert. This retrospective rule should be calibrated on daily volumes for operational use.
- The next-week forecast uses the last four national weekly GMVs. Rolling one-step MAE ₹193,236 vs ₹215,677 for persistence over 22 predictions. The 90% empirical interval uses the 21st smallest absolute error of 22 (ceiling of 23 × 0.90). Serial dependence and seasonality limit coverage.
- The budget control maximizes modeled credited sales under fixed total spend and symmetric per-city caps. Transfer from lowest to highest W23–26 attributed return until a city reaches its cap, then advance that side. Linear response is a planning assumption. Test transfers with randomized holdouts before adoption.
