# Tomato Boost | Is restaurant advertising incremental?

**Stop promising 3× incremental sales.** In the same eight-week early-market window, sales attribution gives 3.00× while the rollout estimate gives 0.48× (approximate 95% interval −0.33× to 1.30×). The evidence is compatible with zero lift. Keep a randomized holdout and test lower bids before scaling.

[Live dashboards and analyst](https://tomato-boost-insights-nkb.nimblemanatee8.chatgpt.site/) · [Two-page CFO memo](https://tomato-boost-insights-nkb.nimblemanatee8.chatgpt.site/report.pdf) · [Measurement choices and dictionary](METHODS.md) · [Answers with executed SQL](answers.csv)

## Business answers

The six-month extract has 1,656,881 input rows across seven tables. The cleaned analysis uses delivered merchandise before discount, excludes delivery fees, and credits the last same-restaurant click within 24 hours. [Every query](answers.sql) runs against the [DuckDB models](models.sql).

| # | Question | Result |
|---|---|---|
| 1 | Delivered GMV | ₹440,228,493 |
| 2 | Restaurants that ran Boost | 411 |
| 3 | CTR | 2.2937% of served impressions |
| 4 | Clicks with at least one delivered order | 42,146 of 804,876 (5.2363%) |
| 5 | Click spend | ₹7,774,394.02 |
| 6 | Reconstructed sales ROAS | ₹24,286,927 credited / spend = 3.124× |
| 7 | Highest city CTR | Ahmedabad, 3.3280% |
| 8 | Highest cuisine conversion | Pizza, 5.9557% |
| 9 | Post-launch AOV | ₹573.55 for advertisers vs ₹573.92 for others. Difference of −₹0.36 before rounding, economically small. |
| 10 | Kolkata low | W21, ₹1,498,844, down ₹396,176 (20.91%) vs W20 |
| 11 | Attempt outcomes | 3.9486% cancelled, 1.5888% failed payment |
| 12 | Biggest buyer | RCHE093, Che Street Food Kitchen 93, ₹40,783.67 |
| 13 | Top 10% of advertisers | Top 42 account for 19.2562% of spend |
| 14 | India W20 to W21 | ₹17,249,386 to ₹17,364,122, up ₹114,736 (0.6652%) |
| 15 | Distinct matched customers | 34,479 within 24 hours or 43,177 with unlimited follow-up within the extract |

## Why the numbers differ

Four cities launched on 1 June and five on 27 July. [Difference-in-differences](analysis.py) compares city-wide changes through 26 July, before all cities were treated. Estimated incremental deliveries are 1,891 (−290 to 4,072). The [pre-trend checks](trends.csv), placebo and [leave-one-out checks](sensitivity.py) help assess the assumptions. Nine cities leave substantial uncertainty.

Kolkata's loss came mainly from lower orders per session. [Android 7.4.0 UPI](incident.csv) recorded 606 failed payments in 940 attempts versus 9 in 583 on other Android builds that week. Applying the peer failure rate suggests about ₹334,333 at risk. A release issue is the leading explanation. Confirm with payment logs and retry data.

## Use the app

- **Ads team** filters weekly results by city and cuisine. The rollout card, alert, national forecast and budget simulation explicitly retain their own scopes.
- **Restaurant** compares a selected advertiser with peers and models break-even at a chosen contribution margin. This public demo uses aggregate seller results and has no tenant authentication.
- **Ask analyst** accepts plain English and shows a number or label, chart and SQL. Try “CTR by city”, “Kolkata GMV in week 21”, “What was spend in Pune in August?” or “Which cuisine converts clicks best?”

~~~bash
curl -X POST 'https://tomato-boost-insights-nkb.nimblemanatee8.chatgpt.site/api/ask' \
  -H 'Content-Type: application/json' -d '{"question":"Which city has the highest CTR?"}'
~~~

The public endpoint returns exactly **answer**, **value**, **sql**. The UI requests chart data with the optional query string ?chart=1. The [semantic parser](analyst.mjs) uses phrase rules and character-trigram nearest neighbours over [YAML metric examples](metrics.yaml). It compiles permitted dimensions, filters and expressions into SELECT queries executed on Cloudflare D1. No external LLM or API key is required. The ?1 parameter is a JSON array of aggregate rows from the relevant cube at /data. No user text is executed as SQL. Study estimates and distinct customers are precomputed upstream because they cannot be summed across slices.

**20/20 regression checks passed on the [public endpoint](live_results.json)**, including one write refusal and one clarification. This is a development set overlapping the brief. Hidden accuracy is unknown. The parser is limited to supported wording and aggregate dimensions. It can miss unfamiliar filters. Restaurant figures cover the whole period. Payment-method drilldown covers Kolkata W20–22. The app reflects this fixed snapshot.

**Failure reviewed:** “How many restaurants ran Boost at least once?” originally returned a single restaurant with zero because “least” triggered bottom ranking. Normalizing “at least once” before classifying the intent now returns 411. A second issue pooled AOV across all dates. An explicit post-launch cohort query now returns both groups.

## Reproduce

Use Python 3.12 and Node 24. Clone into a dedicated working directory with the supplied seven CSVs and questions.md in a sibling directory named data. Generated Parquet files and public.json are written one level above this repository. Keep that parent directory private. Raw data and customer identifiers are excluded from version control.

~~~bash
python -m pip install -r requirements.txt
python build.py
python analysis.py
python sensitivity.py
python package_app.py
node test.mjs
python live_test.py
~~~

build.py checks uniqueness, non-null keys, relationships and reconciliation. analysis.py writes the answer table, analysis extracts, alert and rolling backtest. report.py optionally redraws the checked-in memo with DejaVu Sans (set FONT_DIR if needed). package_app.py embeds the UI, aggregate data, metric definitions and PDF into web/worker/index.js. The deployed service is a custom JavaScript Worker with a D1 binding named DB. Run node local.mjs after packaging to use SQLite locally. The read-only database needs no seeded tables.

[Forecast backtest](backtest.csv) · [Anomaly alerts](alerts.csv) · [City funnel](funnel.csv) · [Local evaluation](evaluation.json)
