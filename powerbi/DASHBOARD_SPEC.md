# Power BI dashboard: MarketingCampaignROI.pbix

A 3-page report built on the aggregated tables the Python pipeline writes to
`reports/tables/`. No row-level customer data is loaded, so the dashboard can be
shared with the repository (the raw Hillstrom data has no formal licence and is not committed).

## Data model

Nine import tables, each loaded from one CSV with Power Query (`Csv.Document`,
`PromoteHeaders`, types set with the `en-US` culture so decimals parse on any PC locale).
There are no relationships: every visual reads one table.

| Table | Source CSV | Added columns (Power Query) |
|---|---|---|
| Overview | `01_experiment_overview.csv` | Arm Label, Arm Order (sort) |
| Lift Overall | `03_lift_overall.csv` | Arm Label, Arm Order |
| Lift By Buyer | `04_lift_by_buyer_type.csv` | Arm Label, Arm Order, Segment Order (sort) |
| ROI | `roi_by_email.csv` | Arm Label, Arm Order |
| ROI Sensitivity | `roi_sensitivity.csv` | Arm Label, Arm Order |
| Uplift Deciles | `11_uplift_by_decile.csv` | |
| Policies | `policy_comparison.csv` | Policy Order (sort) |
| Cost Sweep | `cost_sweep.csv` | |
| SRM | `srm_check.csv` | |

`Arm Label` turns `mens_email / womens_email / control` into readable names and is sorted
by `Arm Order`, so every chart shows Men's e-mail, Women's e-mail, No e-mail in the same order
and colours (blue, orange, grey). Measures are in [`measures.dax`](measures.dax).

## Pages

### 1. Experiment results: "Did the e-mail campaign work?"
- KPI cards: customers in the test (64,000), men's e-mail extra visits (+7.7 pts),
  men's e-mail extra revenue per e-mail ($0.77), randomisation check SRM p-value (0.90).
- Three column charts by arm: visit rate, conversion rate, revenue per customer.
- Clustered column: visit lift vs control by what the customer bought last year.
- Notes box with the takeaways.

### 2. ROI and attribution: "Was it worth the money?"
- KPI cards: revenue caused by both e-mails ($25.5K), share of e-mailed revenue that was
  incremental (48%), men's e-mail incremental ROI (208%), break-even cost per e-mail ($0.31).
- Stacked bar: revenue that would have happened anyway vs revenue caused by the e-mail.
- Clustered column: last-touch ROI vs true incremental ROI.
- Matrix: men's e-mail ROI for gross margin (rows) x cost per e-mail (columns).
- Bar: break-even cost per e-mail by arm.

### 3. Uplift targeting: "Should we target, or e-mail everyone?"
- Combo chart: observed visit uplift (columns) and predicted uplift (line) by model decile.
- Bar: net profit per 1,000 customers for each targeting policy.
- Line: net profit vs cost per contact for four policies (where sending nothing starts to win).
- Notes box with the recommendation.

## Refreshing on another PC

The CSV paths in Power Query point to the folder where the report was built. After cloning,
open the .pbix, go to **Transform data > Data source settings > Change source** and point each
file at your own `reports/tables/` folder, then **Refresh**. Run `python -m campaign_roi.pipeline`
first if you changed the analysis, so the CSVs are up to date.

## Design choices

- Same three colours for the three arms on every page; green for model-based policies.
- KPI cards use text measures (`FORMAT`) so they show exact values like `+7.7 pts`
  instead of auto-abbreviated numbers.
- Each page title is a question, and each chart title states what to read from it.
