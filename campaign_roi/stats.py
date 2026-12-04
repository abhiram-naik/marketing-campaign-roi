"""A/B test statistics: is the randomisation sound, and is each lift real or noise?

Only the standard library and numpy are used, so every formula is visible here:
- two-proportion z-test for visit and conversion rates,
- Welch z-test for revenue per customer (a t-test; with ~21,000 customers per group the t and
  normal distributions are the same to 3 decimals),
- chi-square sample-ratio-mismatch (SRM) test on the group sizes,
- standardised mean differences (SMD) for pre-campaign balance.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import config

Z95 = 1.959964


def normal_two_sided_p(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2))


def two_proportion_test(x1: int, n1: int, x0: int, n0: int) -> dict:
    """Difference p1 - p0 with a 95% CI (unpooled SE) and a two-sided p-value (pooled SE)."""
    p1, p0 = x1 / n1, x0 / n0
    diff = p1 - p0
    se = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    pooled = (x1 + x0) / (n1 + n0)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n0))
    z = diff / se_pooled if se_pooled > 0 else 0.0
    return {"treatment_value": p1, "control_value": p0, "difference": diff,
            "ci95_low": diff - Z95 * se, "ci95_high": diff + Z95 * se,
            "relative_lift_pct": (diff / p0 * 100) if p0 > 0 else float("nan"),
            "z": z, "p_value": normal_two_sided_p(z)}


def welch_test(a: np.ndarray, b: np.ndarray) -> dict:
    """Difference in means mean(a) - mean(b) with a 95% CI and a two-sided p-value."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m1, m0 = a.mean(), b.mean()
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    diff = m1 - m0
    z = diff / se if se > 0 else 0.0
    return {"treatment_value": m1, "control_value": m0, "difference": diff,
            "ci95_low": diff - Z95 * se, "ci95_high": diff + Z95 * se,
            "relative_lift_pct": (diff / m0 * 100) if m0 > 0 else float("nan"),
            "z": z, "p_value": normal_two_sided_p(z)}


COMPARISONS = [("mens_email", "control"), ("womens_email", "control"), ("mens_email", "womens_email")]
METRICS = [("visit_rate", "visited"), ("conversion_rate", "converted"), ("spend_per_customer", "spend_usd")]


def ab_tests(customers: pd.DataFrame) -> pd.DataFrame:
    """One row per (comparison, metric). Bonferroni-adjusted p-values cover all 9 tests."""
    rows = []
    for arm, base in COMPARISONS:
        t, c = customers[customers["arm"] == arm], customers[customers["arm"] == base]
        for metric, col in METRICS:
            if col == "spend_usd":
                res = welch_test(t[col].to_numpy(), c[col].to_numpy())
            else:
                res = two_proportion_test(int(t[col].sum()), len(t), int(c[col].sum()), len(c))
            rows.append({"comparison": f"{arm} vs {base}", "metric": metric,
                         "treatment_customers": len(t), "baseline_customers": len(c), **res})
    out = pd.DataFrame(rows)
    out["p_value_bonferroni"] = (out["p_value"] * len(out)).clip(upper=1.0)
    out["significant_5pct"] = out["p_value_bonferroni"] < 0.05
    return out.round(6)


def srm_check(customers: pd.DataFrame) -> pd.DataFrame:
    """Sample ratio mismatch: were the groups the intended equal thirds? Chi-square with 2 d.f.;
    for 2 degrees of freedom the p-value has the closed form exp(-chi2 / 2)."""
    counts = customers["arm"].value_counts().reindex(list(config.ARMS.values()), fill_value=0)
    expected = len(customers) / len(counts)
    chi2 = float(((counts - expected) ** 2 / expected).sum())
    dof = len(counts) - 1
    if dof != 2:
        raise ValueError("closed-form p-value assumes exactly 3 groups")
    return pd.DataFrame({"arm": counts.index, "customers": counts.values,
                         "expected": expected, "chi2": chi2, "p_value": math.exp(-chi2 / 2)}).round(6)


BALANCE_COLUMNS = {
    "recency_months": "Months since last purchase",
    "history_usd": "Past-year spend (USD)",
    "bought_mens": "Bought men's merchandise",
    "bought_womens": "Bought women's merchandise",
    "is_new_customer": "New customer",
}


def balance_check(customers: pd.DataFrame) -> pd.DataFrame:
    """Standardised mean difference of each pre-campaign attribute, e-mail group vs control.
    |SMD| < 0.1 is the usual rule of thumb for 'balanced'."""
    df = customers.copy()
    for value in ["Urban", "Suburban", "Rural"]:
        df[f"zip_{value}"] = (df["zip_area"] == value).astype(int)
    for value in ["Web", "Phone", "Multichannel"]:
        df[f"channel_{value}"] = (df["channel"] == value).astype(int)
    labels = {**BALANCE_COLUMNS,
              **{f"zip_{v}": f"Lives {v.lower()}" for v in ["Urban", "Suburban", "Rural"]},
              **{f"channel_{v}": f"Bought via {v.lower()}" for v in ["Web", "Phone", "Multichannel"]}}
    c = df[df["arm"] == "control"]
    rows = []
    for arm in config.TREATMENTS:
        t = df[df["arm"] == arm]
        for col, label in labels.items():
            sd = math.sqrt((t[col].var(ddof=1) + c[col].var(ddof=1)) / 2)
            smd = (t[col].mean() - c[col].mean()) / sd if sd > 0 else 0.0
            rows.append({"arm": arm, "attribute": label, "treatment_mean": t[col].mean(),
                         "control_mean": c[col].mean(), "smd": smd})
    out = pd.DataFrame(rows)
    out["balanced"] = out["smd"].abs() < 0.1
    return out.round(6)
