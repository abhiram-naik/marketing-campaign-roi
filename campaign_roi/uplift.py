"""Uplift modelling: which customers should get which e-mail, if any?

Method (a "T-learner", the simplest uplift model to explain):
1. Split customers 50/50 into train and test, keeping the three groups in equal shares.
2. On the train half, fit one logistic regression per group (men's e-mail, women's e-mail,
   no e-mail) that predicts the chance a customer visits the website.
3. For each test customer, predicted uplift of an e-mail = P(visit | that e-mail) - P(visit | no e-mail).
   Their "best e-mail" is the one with the larger predicted uplift.

Why model visits, not spend? Only 0.9% of customers bought, about 190 buyers per group in the train
half: too few to learn who buys more. Visits (15% of customers) give a much steadier signal.
The money is still measured on spend, on customers the model never saw.

Evaluating a targeting policy without running a new test: because e-mails were assigned at random,
a policy's revenue can be estimated from test customers who happened to receive exactly what the
policy would have sent them, re-weighted by 1 / (share of customers in that group). This is
inverse propensity weighting (IPW), an unbiased off-policy estimate.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config

ARMS = ["mens_email", "womens_email", "control"]


def features(customers: pd.DataFrame) -> pd.DataFrame:
    """Pre-campaign attributes only (never the outcome columns)."""
    X = pd.DataFrame({
        "recency_months": customers["recency_months"].astype(float),
        "log_history_usd": np.log(customers["history_usd"].astype(float)),
        "bought_mens": customers["bought_mens"].astype(float),
        "bought_womens": customers["bought_womens"].astype(float),
        "is_new_customer": customers["is_new_customer"].astype(float),
    })
    for value in ["Urban", "Suburban"]:  # Rural is the baseline
        X[f"zip_{value.lower()}"] = (customers["zip_area"] == value).astype(float)
    for value in ["Web", "Phone"]:  # Multichannel is the baseline
        X[f"channel_{value.lower()}"] = (customers["channel"] == value).astype(float)
    return X


def split(customers: pd.DataFrame, test_size: float = config.TEST_SIZE,
          seed: int = config.RANDOM_STATE) -> tuple[pd.DataFrame, pd.DataFrame]:
    train, test = train_test_split(customers, test_size=test_size, random_state=seed,
                                   stratify=customers["arm"])
    return train.sort_values("customer_id"), test.sort_values("customer_id")


def fit(train: pd.DataFrame) -> dict:
    models = {}
    for arm in ARMS:
        part = train[train["arm"] == arm]
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        model.fit(features(part), part["visited"])
        models[arm] = model
    return models


def score(models: dict, customers: pd.DataFrame) -> pd.DataFrame:
    X = features(customers)
    p = {arm: models[arm].predict_proba(X)[:, 1] for arm in ARMS}
    out = pd.DataFrame({"customer_id": customers["customer_id"].to_numpy()})
    for arm in ARMS:
        out[f"p_visit_{arm}"] = p[arm]
    out["uplift_mens_email"] = p["mens_email"] - p["control"]
    out["uplift_womens_email"] = p["womens_email"] - p["control"]
    out["best_email"] = np.where(out["uplift_mens_email"] >= out["uplift_womens_email"], "mens_email", "womens_email")
    out["predicted_visit_uplift"] = out[["uplift_mens_email", "uplift_womens_email"]].max(axis=1)
    # Decile 1 = largest predicted uplift. Rank first so ties cannot make uneven deciles.
    rank = out["predicted_visit_uplift"].rank(method="first", ascending=False)
    out["uplift_decile"] = pd.qcut(rank, 10, labels=list(range(1, 11))).astype(int)
    return out.round(6)


def model_diagnostics(models: dict, test: pd.DataFrame) -> pd.DataFrame:
    """How well each group's visit model ranks visitors on test customers of that same group."""
    rows = []
    for arm in ARMS:
        part = test[test["arm"] == arm]
        pred = models[arm].predict_proba(features(part))[:, 1]
        rows.append({"arm": arm, "test_customers": len(part), "test_visit_rate": part["visited"].mean(),
                     "visit_model_roc_auc": roc_auc_score(part["visited"], pred)})
    return pd.DataFrame(rows).round(6)


# ---------------------------------------------------------------- policy evaluation (IPW)

def policies(scores: pd.DataFrame, shares=config.TARGET_SHARES) -> dict[str, np.ndarray]:
    """Each policy says, for every test customer, which arm to send them."""
    n = len(scores)
    best = scores["best_email"].to_numpy()
    rank = scores["predicted_visit_uplift"].rank(method="first", ascending=False).to_numpy()
    out = {
        "No e-mail": np.full(n, "control", dtype=object),
        "Everyone: women's e-mail": np.full(n, "womens_email", dtype=object),
        "Everyone: men's e-mail": np.full(n, "mens_email", dtype=object),
        "Everyone: model's best e-mail": best.astype(object),
    }
    for s in shares:
        out[f"Top {int(s * 100)}%: model's best e-mail"] = np.where(rank <= s * n, best, "control").astype(object)
    return out


def ipw_revenue_terms(arm: np.ndarray, spend: np.ndarray, recommended: np.ndarray) -> np.ndarray:
    """Per-customer IPW terms; their mean estimates revenue per customer under the policy."""
    shares = {a: (arm == a).mean() for a in ARMS}
    prop = np.array([shares[r] for r in recommended])
    return (arm == recommended) * spend / prop


def evaluate_policies(test: pd.DataFrame, scores: pd.DataFrame, margin: float = config.GROSS_MARGIN,
                      cost: float = config.COST_PER_EMAIL, n_boot: int = config.BOOTSTRAP_SAMPLES,
                      seed: int = config.RANDOM_STATE) -> pd.DataFrame:
    """Revenue and net profit per 1,000 customers for each policy, with bootstrap 95% CIs of the
    profit difference versus the simplest policy, "everyone gets the men's e-mail"."""
    df = test.merge(scores[["customer_id"]], on="customer_id")  # same order as scores
    assert (df["customer_id"].to_numpy() == scores["customer_id"].to_numpy()).all()
    arm, spend = df["arm"].to_numpy(), df["spend_usd"].to_numpy()
    pols = policies(scores)
    terms = {name: ipw_revenue_terms(arm, spend, rec) for name, rec in pols.items()}
    email_share = {name: float((rec != "control").mean()) for name, rec in pols.items()}

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(df), size=(n_boot, len(df)))
    base = "Everyone: men's e-mail"
    rows = []
    for name, t in terms.items():
        revenue = t.mean()
        profit = margin * revenue - cost * email_share[name]
        diff_boot = margin * (t[idx].mean(axis=1) - terms[base][idx].mean(axis=1)) \
            - cost * (email_share[name] - email_share[base])
        rows.append({
            "policy": name,
            "share_emailed_pct": email_share[name] * 100,
            "revenue_per_1000_customers": revenue * 1000,
            "net_profit_per_1000_customers": profit * 1000,
            "profit_vs_mens_to_all_per_1000": (profit - (margin * terms[base].mean() - cost * email_share[base])) * 1000,
            "profit_vs_mens_to_all_ci95_low": np.quantile(diff_boot, 0.025) * 1000,
            "profit_vs_mens_to_all_ci95_high": np.quantile(diff_boot, 0.975) * 1000,
        })
    return pd.DataFrame(rows).round(4)


def cost_sweep(test: pd.DataFrame, scores: pd.DataFrame, costs=config.COST_SWEEP,
               margin: float = config.GROSS_MARGIN) -> pd.DataFrame:
    """Net profit per 1,000 customers for each policy as the cost per contact rises.
    Answers: at what contact cost does targeting beat sending to everyone?"""
    df = test.merge(scores[["customer_id"]], on="customer_id")
    arm, spend = df["arm"].to_numpy(), df["spend_usd"].to_numpy()
    rows = []
    for name, rec in policies(scores).items():
        revenue = ipw_revenue_terms(arm, spend, rec).mean()
        share = float((rec != "control").mean())
        for c in costs:
            rows.append({"policy": name, "cost_per_contact": c,
                         "net_profit_per_1000_customers": (margin * revenue - c * share) * 1000})
    out = pd.DataFrame(rows)
    best = out.loc[out.groupby("cost_per_contact")["net_profit_per_1000_customers"].idxmax(),
                   ["cost_per_contact", "policy"]].rename(columns={"policy": "best_policy"})
    return out.merge(best, on="cost_per_contact").round(4)
