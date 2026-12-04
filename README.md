# Marketing Campaign ROI: A/B Test, Incremental Revenue and Uplift Targeting

![CI](https://github.com/abhiram-naik/marketing-campaign-roi/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
![scikit-learn](https://img.shields.io/badge/scikit--learn-uplift%20model-F7931E?logo=scikitlearn&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-dashboard-F2C811?logo=powerbi&logoColor=black)

A retailer sent **64,000 customers** into a randomised test: a third got a men's merchandise e-mail, a
third a women's merchandise e-mail, and a third nothing. This project measures what each e-mail
actually **caused**, whether it paid for itself, and whether a model can pick better customers to e-mail.

**Headline:** both e-mails worked. The men's e-mail lifted visits by **7.7 points** (18.3% vs 10.6%),
more than **doubled the purchase rate**, and earned **$0.77 extra revenue per e-mail** (95% CI $0.49 to
$1.05). But only **48% of the revenue from e-mailed customers was caused by the e-mails**: last-touch
reporting would have credited them with about **twice** their real effect. At an assumed 40% margin and
$0.10 per e-mail the men's e-mail returns **208% ROI** and breaks even up to **$0.31 per e-mail**. An
uplift model found a top 10% that responds about twice as strongly, yet **no targeting rule beat "send
the men's e-mail to everyone"** on profit, because e-mail is cheap.

> Stack: Python (pandas) for cleaning, **SQL (DuckDB)** for segment analysis, hand-written **A/B test
> statistics** (z-tests, Welch, Bonferroni, sample-ratio check), **scikit-learn** for a T-learner uplift
> model, inverse propensity weighting to compare targeting policies, matplotlib charts, **Power BI**
> dashboard, pytest + GitHub Actions for tests and a reproducibility check.

---

## Key findings

All numbers below are computed by the code in this repo. The full, auto-generated write-up is in
[`reports/FINDINGS.md`](reports/FINDINGS.md).

| # | Finding | Evidence |
|---|---|---|
| 1 | **The test is valid:** group sizes match equal thirds (sample-ratio p = 0.90) and all 11 pre-campaign attributes are balanced (largest standardised difference 0.014) | `stats.py`, `sql/analysis/02` |
| 2 | **Men's e-mail:** visits 18.3% vs 10.6%, purchases 1.25% vs 0.57%, revenue per customer $1.42 vs $0.65. All significant after Bonferroni | `sql/analysis/01`, `03`, `stats.py` |
| 3 | **Women's e-mail** also works (+4.5 points of visits, +$0.42 per customer) but less. Men's beats women's on visits and purchases; on revenue the $0.35 gap is not significant after adjustment (p = 0.27) | `stats.py` |
| 4 | **Only 48% of revenue from e-mailed customers was incremental** ($25.5K of $53.3K). Naive ROI 469% vs true 208% for the men's e-mail | `roi.py` |
| 5 | **Break-even cost per e-mail: $0.31** (men's) and $0.17 (women's) at 40% margin. ROI sensitivity over margin 30-50% and cost $0.01-1.00 | `roi.py` |
| 6 | **Women's e-mail barely moves men's-only buyers** (+1.1 points of visits) while the men's e-mail lifts every group; **customers who bought both lines respond most** (+13.4 points) | `sql/analysis/04` |
| 7 | **E-mails create more orders, not bigger ones**: average order value is ~$114-122 in every group | `sql/analysis/10` |
| 8 | **Uplift model:** decile 1 shows +13.2 points of visit uplift vs +5.6 to +8.8 elsewhere, but **no targeting policy beat e-mailing everyone**, and if contacts cost $0.50+ sending nothing beats every policy | `uplift.py`, `sql/analysis/11` |

**Recommendations:** keep the men's e-mail on the whole list while it costs well under $0.31; measure
every campaign against a permanent holdout group instead of last-touch revenue; stop sending the women's
e-mail to men's-only buyers; save costlier offers for customers who bought both lines; and collect more
purchase data before trying to target an expensive channel.

## Charts

| | |
|---|---|
| ![Results by group](reports/figures/01_results_by_arm.png) | ![Lift by buyer type](reports/figures/02_lift_by_buyer_type.png) |
| ![Naive vs incremental](reports/figures/03_naive_vs_incremental.png) | ![Break-even cost](reports/figures/04_break_even_cost.png) |
| ![Uplift deciles](reports/figures/05_uplift_deciles.png) | ![Targeting vs cost](reports/figures/06_targeting_vs_cost.png) |

## Power BI dashboard

A 3-page Power BI report ([`powerbi/MarketingCampaignROI.pbix`](powerbi/MarketingCampaignROI.pbix)) built on the
aggregated tables in `reports/tables/`. Data model, pages and refresh steps are in
[`powerbi/DASHBOARD_SPEC.md`](powerbi/DASHBOARD_SPEC.md); the DAX is in [`powerbi/measures.dax`](powerbi/measures.dax).

**1. Experiment results: did the e-mail campaign work?**

![Experiment results](powerbi/screenshots/page1_experiment_results.png)

**2. ROI and attribution: was it worth the money?**

![ROI and attribution](powerbi/screenshots/page2_roi_attribution.png)

**3. Uplift targeting: should we target, or e-mail everyone?**

![Uplift targeting](powerbi/screenshots/page3_uplift_targeting.png)

## Method

### 1. Check the experiment before trusting it
- **Sample ratio mismatch (SRM):** chi-square test that the groups are the intended equal thirds. A
  failed SRM usually means a bug in how users were assigned, and makes every result untrustworthy.
- **Balance:** standardised mean difference of 11 pre-campaign attributes between each e-mail group and
  control. All are below 0.02 (the usual threshold is 0.1).

### 2. Measure the lift (A/B tests)
- Visit and purchase rates: **two-proportion z-test**, 95% CI with an unpooled standard error.
- Revenue per customer: **Welch test** (99% of customers spend $0, so the data is very skewed; with
  ~21,000 per group the normal approximation still holds).
- 9 comparisons in total, so p-values are **Bonferroni-adjusted**.
- All formulas are in [`campaign_roi/stats.py`](campaign_roi/stats.py) using only `math` and `numpy`, so
  each step can be explained.

### 3. Turn lift into money (ROI)
The data has revenue, not cost. ROI therefore uses two stated **assumptions** (40% gross margin, $0.10
per e-mail), and the repo also reports what needs only one assumption: the **break-even cost per
e-mail** = margin × incremental revenue per e-mail. A sensitivity grid shows ROI for other values.

### 4. Uplift model and targeting policies
- **T-learner:** on a random 50% of customers, fit one logistic regression per group predicting a
  website visit. Predicted uplift = P(visit | e-mail) − P(visit | no e-mail); each customer's "best
  e-mail" is the one with the larger uplift. Visits are modelled, not spend, because only 578 customers
  bought anything.
- **Evaluation on the other 50%:** observed uplift by predicted decile (does the ranking hold?) and
  policy value by **inverse propensity weighting**: since e-mails were random, customers who happened
  to get exactly what a policy recommends stand in for everyone that policy would treat that way.
  Bootstrap 95% CIs on the profit difference.
- **Cost sweep:** the same policies at $0 to $2 per contact, to show when targeting would matter.

### Pipeline

```
 extract.py           download (once), verify MD5-matched SHA-256 checksum
     │
     ▼
 transform.py         types, "Surburban" typo, bands, buyer type; funnel checks
     │                (spend > 0 ⇔ converted, no purchase without a visit)
     ▼
 stats.py + roi.py    SRM, balance, 9 A/B tests, incremental revenue, ROI, sensitivity
     │
     ▼
 uplift.py            50/50 split, T-learner, deciles, IPW policy values, cost sweep
     │
     ▼
 load.py ──► DuckDB warehouse + views (sql/views.sql); local CSVs for Power BI (not committed)
     │
     ▼
 queries.py           12 business-question SQL files → reports/tables/*.csv
     │
     ▼
 charts.py + report.py → reports/figures/*.png and reports/FINDINGS.md
```

`FINDINGS.md` is generated from the results, so the write-up can never drift from the numbers.
CI re-runs the whole pipeline from the original source and fails if any table or finding changes.

### SQL techniques used
One `UNION ALL` view stacks every way of slicing customers (buyer type, spend band, recency, area,
channel, tenure) so a **single lift view** with a self-join to the control group serves seven queries;
confidence intervals computed in SQL; `FILTER (WHERE ...)` for conditional aggregation; window functions
for shares of total; `quantile_cont` and `median`; CTEs; `GROUP BY ALL`.

## Project structure

```
campaign_roi/           Python package: extract, transform, stats, roi, uplift, load, queries, charts, report, pipeline
sql/views.sql           customer_segments (stacked slices), arm_stats, segment_lift (lift + 95% CI vs control)
sql/analysis/01..12     one file per business question, each with a header comment
reports/                FINDINGS.md, figures/, tables/
notebooks/              analysis_walkthrough.ipynb (executed, with outputs)
powerbi/                Power BI dashboard (.pbix), spec, DAX measures, screenshots
tests/                  43 tests: cleaning, validation, statistics by hand, ROI, uplift on planted data, SQL, results
```

## Run it

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m campaign_roi.pipeline                       # downloads the source once (~0.4 MB)
pytest
```

Business assumptions (margin, cost per e-mail, sensitivity ranges) are at the bottom of
[`campaign_roi/config.py`](campaign_roi/config.py). Change them and re-run.

## Data

Kevin Hillstrom's **MineThatData E-Mail Analytics And Data Mining Challenge** (2008), a real randomised
e-mail test of 64,000 customers, widely used for uplift modelling research. Downloaded from the copy
used by the scikit-uplift library and checksum-verified. The author published it for public analysis
but without a formal licence file, so **this repo does not redistribute the dataset**: the pipeline
downloads it and only aggregated results are committed. Details: [`data/README.md`](data/README.md).

**Caveats:** a two-week window, so long-term effects (unsubscribes, later purchases) are not observed;
cost and margin are assumptions; spend appears capped at $499; segment results involve many
comparisons and are leads for follow-up tests, not proof.

## License
Code: MIT. Data: © Kevin Hillstrom / MineThatData, not redistributed here.
