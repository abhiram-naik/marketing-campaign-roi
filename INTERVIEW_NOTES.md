# Interview notes: Marketing Campaign ROI

Use these to explain the project in an interview. Numbers come from `reports/FINDINGS.md`.

## Resume bullet
**Marketing Campaign ROI Analysis** | Python, SQL (DuckDB), scikit-learn, Power BI
- Analysed a 64,000-customer randomised e-mail experiment: validated randomisation (SRM, covariate
  balance), ran Bonferroni-adjusted A/B tests, and showed the best e-mail lifted visits 72% and earned
  $0.77 incremental revenue per e-mail (208% ROI, break-even $0.31/e-mail).
- Showed that last-touch attribution would overstate campaign revenue ~2x (only 48% incremental), and
  built a T-learner uplift model with inverse-propensity policy evaluation, proving blanket sends beat
  targeting at e-mail costs; automated with 43 pytest tests and CI that re-runs the pipeline.

## 30-second pitch
"I analysed a real randomised e-mail test on 64,000 retail customers: a third got a men's e-mail, a
third a women's e-mail, a third nothing. First I checked the experiment itself, group sizes and
balance, so I could trust it. Then I ran A/B tests: the men's e-mail lifted visits from 10.6% to 18.3%
and more than doubled purchases, worth 77 cents of extra revenue per e-mail. The interesting part is
attribution: only about half the revenue from e-mailed customers was caused by the e-mail, so a
last-touch report would double-count. I turned that into ROI and a break-even cost, then built an uplift
model to see if targeting helps. It found a top 10% that responds twice as strongly, but because e-mail
is so cheap, e-mailing everyone was still more profitable. Everything is tested and CI re-runs the pipeline."

## Why this dataset?
- It is a **real randomised experiment**, so I can make causal claims ("the e-mail caused X"), not just
  correlations. That is rare in public data and is exactly what A/B testing interviews ask about.
- It is the standard benchmark for uplift modelling (used by scikit-uplift, TensorFlow Datasets).
- Honest caveats: it is from 2008, the window is two weeks, and there is no cost data. It has no formal
  licence, so I do not redistribute it: the pipeline downloads it and checks the checksum.

## Design decisions (and why)
| Decision | Why |
|---|---|
| Check SRM and balance first | If assignment was broken, every lift is wrong. Big companies run SRM checks automatically on every test |
| Write the statistics by hand (`stats.py`) | I can explain every formula; no black-box `scipy` call |
| Unpooled SE for the CI, pooled SE for the p-value | Standard practice: under the null both groups share one rate, but the CI describes the real difference |
| Welch test for revenue | Revenue is 99% zeros with a long tail, and group variances differ. With 21,000 per group the mean is still close to normal (central limit theorem) |
| Bonferroni over 9 tests | Testing many things inflates false positives. Bonferroni is conservative and easy to explain |
| Break-even cost, not just ROI | ROI needs two numbers the data does not have (cost, margin). Break-even needs only margin, so it is the more robust answer |
| Model visits, not spend | Only 578 buyers in 64,000. A model on spend would mostly learn noise. Visits (15%) give a steadier signal |
| T-learner with logistic regression | Simplest uplift model to explain: "one model per group, subtract". Fine for a first pass |
| 50/50 train/test split, keep thirds equal | Policies must be judged on customers the model never saw |
| Inverse propensity weighting for policies | Lets me estimate "what if we had only e-mailed the top 20%" without running a new test, because assignment was random |
| Bootstrap CIs on policy differences | IPW estimates are noisy; the CI shows which differences are real |
| No row-level data in git | No licence file, so respect the author's rights; aggregated results are enough to show the work |

## Data cleaning I did
1. `zip_code` has a typo, **"Surburban"**. Fixed to "Suburban".
2. `history_segment` is text like `3) $200 - $350`. Split into a label and a sort order so charts and
   Power BI sort correctly.
3. No customer ID. Used the row number, which is stable because the file is checksum-pinned.
4. **Funnel checks:** spend > 0 exactly when converted = 1, and nobody bought without visiting. All
   64,000 rows pass.
5. Noticed the max spend is exactly $499 (12 orders), probably a cap by the data provider. Documented it.

## Likely questions and answers
**Q: What is an SRM and why check it?**
Sample ratio mismatch: the groups are not the size the design intended. Here the design is equal thirds;
chi-square = 0.20, p = 0.90, so no problem. If it failed I would not trust any result, because it
usually means some users were dropped or assigned non-randomly.

**Q: Why is "incremental" revenue different from revenue from e-mailed customers?**
Customers buy even without an e-mail. The control group spent $0.65 per customer with no e-mail, so
that much of the e-mailed group's $1.42 would have happened anyway. Only the difference, $0.77, is
caused by the e-mail. Last-touch attribution gives the e-mail credit for all $1.42.

**Q: Men's e-mail vs women's e-mail on revenue: is the men's better?**
On visits and purchases, clearly yes. On revenue per customer it is $0.35 ahead, but after Bonferroni
the p-value is 0.27, so I would not claim that difference is real. Revenue is noisy when 1% buy.

**Q: What is uplift modelling and how is it different from a propensity model?**
A propensity model predicts who will buy. An uplift model predicts who will buy *because of* the
e-mail. Someone who will buy anyway has high propensity but zero uplift: e-mailing them wastes money.

**Q: Your uplift model didn't beat e-mailing everyone. Is the project a failure?**
No, that is the finding. Targeting saves the cost of the e-mails you do not send, but loses the sales
those people would have made. E-mail costs cents and even the lowest decile showed +5.9 points of
visit lift, so cutting anyone loses money. The cost sweep shows when it would change: for expensive
contacts (≥ $0.50), sending nothing beats every policy here, which says the model is not good enough
at predicting *spend* uplift. I would fix that with more purchase data, not a fancier model.

**Q: How does IPW work here?**
Each group is a third of customers. To estimate revenue under "e-mail the top 20% with their best
e-mail", I take test customers whose random assignment matches what the policy would do, and weight
each by 1 / (share of customers in that group), about 3. The weighted average is an unbiased estimate
of revenue per customer under that policy.

**Q: What would you do next?**
Re-run the test with a longer window and include unsubscribes; try a model that predicts spend directly
(e.g. a two-stage conversion × order-value model, or an X-learner); and test a women's e-mail aimed at
new customers, where the revenue lift looked bigger but is not proven.

## Numbers to remember
- 64,000 customers, three groups of ~21,300.
- Visits: 18.3% (men's), 15.1% (women's), 10.6% (none).
- Purchases: 1.25%, 0.88%, 0.57%.
- Men's e-mail: +$0.77 revenue per e-mail, 208% ROI at 40% margin / $0.10 cost, break-even $0.31.
- Only 48% of e-mailed customers' revenue was incremental.
