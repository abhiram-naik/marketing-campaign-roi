"""Campaign ROI: turn measured lift into money, under clearly stated assumptions.

What comes from the data: revenue per customer in each group (so incremental revenue per e-mail).
What does not: gross margin and cost per e-mail. Those are assumptions in config.py, and the
sensitivity table shows how the answer changes when they change.
"""
from __future__ import annotations

import pandas as pd

from . import config


def roi_by_email(customers: pd.DataFrame, ab: pd.DataFrame, margin: float = config.GROSS_MARGIN,
                 cost: float = config.COST_PER_EMAIL) -> pd.DataFrame:
    rows = []
    for arm in config.TREATMENTS:
        t = customers[customers["arm"] == arm]
        test = ab[(ab["comparison"] == f"{arm} vs control") & (ab["metric"] == "spend_per_customer")].iloc[0]
        emails = len(t)
        revenue = t["spend_usd"].sum()
        incr_per_email = test["difference"]
        incr_revenue = incr_per_email * emails
        email_cost = cost * emails
        incr_profit = margin * incr_revenue - email_cost
        # "Naive" attribution credits the e-mail with ALL revenue from people who got it,
        # which is what a last-touch report would show. It ignores people who would have bought anyway.
        naive_profit = margin * revenue - email_cost
        rows.append({
            "arm": arm,
            "emails_sent": emails,
            "revenue_from_emailed_customers": revenue,
            "incremental_revenue_per_email": incr_per_email,
            "incremental_revenue_per_email_ci95_low": test["ci95_low"],
            "incremental_revenue_per_email_ci95_high": test["ci95_high"],
            "incremental_revenue_per_1000_emails": incr_per_email * 1000,
            "incremental_revenue": incr_revenue,
            "share_of_revenue_that_is_incremental_pct": incr_revenue / revenue * 100,
            "assumed_gross_margin": margin,
            "assumed_cost_per_email": cost,
            "email_cost": email_cost,
            "incremental_gross_profit": margin * incr_revenue,
            "net_incremental_profit": incr_profit,
            "incremental_roi_pct": incr_profit / email_cost * 100,
            "naive_roi_pct": naive_profit / email_cost * 100,
            "break_even_cost_per_email": margin * incr_per_email,
            "break_even_cost_per_email_ci95_low": margin * test["ci95_low"],
        })
    return pd.DataFrame(rows).round(6)


def roi_sensitivity(ab: pd.DataFrame, margins=config.SENSITIVITY_MARGINS,
                    costs=config.SENSITIVITY_COSTS) -> pd.DataFrame:
    """Incremental ROI (%) for every (margin, cost) pair, for each e-mail."""
    rows = []
    for arm in config.TREATMENTS:
        incr = ab[(ab["comparison"] == f"{arm} vs control")
                  & (ab["metric"] == "spend_per_customer")].iloc[0]["difference"]
        for m in margins:
            for c in costs:
                rows.append({"arm": arm, "gross_margin": m, "cost_per_email": c,
                             "net_profit_per_1000_emails": (m * incr - c) * 1000,
                             "incremental_roi_pct": (m * incr - c) / c * 100})
    return pd.DataFrame(rows).round(6)
