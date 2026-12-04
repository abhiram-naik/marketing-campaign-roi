# Data

## Source
**MineThatData E-Mail Analytics And Data Mining Challenge** dataset, published by Kevin Hillstrom
(MineThatData) in March 2008:
<https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>

- **What it is:** 64,000 customers of a retailer who bought something in the last 12 months. They were
  **randomly** split into three equal groups: one received an e-mail featuring men's merchandise, one an
  e-mail featuring women's merchandise, and one no e-mail. For each customer, the file records what they
  looked like before the campaign and whether they visited the website, bought, and how much they spent in
  the following two weeks.
- **Download used:** `https://hillstorm1.s3.us-east-2.amazonaws.com/hillstorm_no_indices.csv.gz`, the copy
  that the open-source [scikit-uplift](https://github.com/maks-sh/scikit-uplift) library (MIT) downloads in
  `sklift.datasets.fetch_hillstrom`. The original minethatdata.com link no longer resolves.
- **Checksums:** MD5 `a68a81291f53a14f4e29002629803ba3` (matches the hash scikit-uplift publishes for this
  file) and SHA-256 `bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f`. The pipeline
  refuses to run if the download does not match.
- **Licence:** the author released the data publicly for anyone to analyse, and it is widely used in
  research and in libraries (scikit-uplift, TensorFlow Datasets, causeinfer). It does **not** come with a
  formal licence file. For that reason this repository does **not** commit the dataset or any
  customer-level file derived from it: the pipeline downloads it, and only aggregated results
  (`reports/tables/`) are committed.

## Columns (raw → clean)
| Raw column | Clean column | Meaning |
|---|---|---|
| (row number) | `customer_id` | `C00001`... The file has no ID; its row order is fixed by the checksum |
| `segment` | `arm` | `mens_email`, `womens_email` or `control` (no e-mail). Randomly assigned |
| | `emailed` | 1 if the customer got either e-mail |
| `recency` | `recency_months`, `recency_band` | months since last purchase (1-12) |
| `history` | `history_usd` | dollars spent in the past year |
| `history_segment` | `history_segment`, `history_segment_order` | `3) $200 - $350` → `$200 - $350` and 3 |
| `mens`, `womens` | `bought_mens`, `bought_womens`, `buyer_type` | bought men's / women's merchandise in the past year |
| `zip_code` | `zip_area` | Urban / Suburban / Rural |
| `newbie` | `is_new_customer` | 1 if first purchase was in the past 12 months |
| `channel` | `channel` | Web / Phone / Multichannel (where they bought in the past year) |
| `visit` | `visited` | visited the website in the 2 weeks after the e-mail |
| `conversion` | `converted` | bought in those 2 weeks |
| `spend` | `spend_usd` | dollars spent in those 2 weeks |

## Cleaning and checks (`campaign_roi/transform.py`)
| Raw issue | What the code does |
|---|---|
| `zip_code` is spelt `Surburban` | mapped to `Suburban` |
| `history_segment` mixes a sort number and a label | split into a label and an order column (for sorting charts and Power BI) |
| No customer ID | row number, stable because the file is checksum-pinned |
| Everything read as text | explicit types; unknown `segment` values or missing columns stop the pipeline |

Validation (the pipeline stops if any fails): unique IDs, no missing values, 0/1 flags, recency 1-12,
positive past spend, non-negative spend, **spend > 0 exactly when converted = 1**, and **no purchase
without a visit**. All 64,000 rows pass.

Observations: there are no customers who bought neither line (every customer bought men's, women's or
both), and the largest spend is exactly $499.00 (12 orders), which looks like a cap applied by the
data provider.

## Folders
| Folder | Content | In git? |
|---|---|---|
| `raw/` | the downloaded `.csv.gz` | No |
| `processed/` | `customers.csv` (64,000 rows) and `uplift_scores.csv` (32,000 test-half rows), written for Power BI | No (see licence note) |
| `warehouse.duckdb` | DuckDB database rebuilt on every run | No |
