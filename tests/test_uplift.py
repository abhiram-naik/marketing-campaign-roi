import numpy as np
import pandas as pd
import pytest

from campaign_roi import transform, uplift


@pytest.fixture(scope="module")
def synthetic():
    """600 random customers where the men's e-mail only lifts men's buyers (a known answer)."""
    rng = np.random.default_rng(0)
    n = 600
    arm = np.repeat(["Mens E-Mail", "Womens E-Mail", "No E-Mail"], n // 3)
    mens = rng.integers(0, 2, n)
    womens = np.where(mens == 0, 1, rng.integers(0, 2, n))
    p = 0.1 + 0.4 * ((arm == "Mens E-Mail") & (mens == 1))
    visit = (rng.random(n) < p).astype(int)
    conv = visit * (rng.random(n) < 0.3)
    raw = pd.DataFrame({
        "recency": rng.integers(1, 13, n).astype(str), "history_segment": "2) $100 - $200",
        "history": rng.uniform(30, 500, n).round(2).astype(str), "mens": mens.astype(str),
        "womens": womens.astype(str), "zip_code": rng.choice(["Urban", "Surburban", "Rural"], n),
        "newbie": rng.integers(0, 2, n).astype(str), "channel": rng.choice(["Web", "Phone", "Multichannel"], n),
        "segment": arm, "visit": visit.astype(str), "conversion": conv.astype(str),
        "spend": np.where(conv == 1, 100.0, 0.0).astype(str),
    })
    return transform.clean(raw)


def test_features_never_use_outcomes(customers):
    X = uplift.features(customers)
    assert not {"visited", "converted", "spend_usd", "arm", "emailed"} & set(X.columns)
    assert len(X) == len(customers)


def test_split_keeps_groups_balanced(synthetic):
    train, test = uplift.split(synthetic)
    assert len(train) + len(test) == len(synthetic)
    assert set(train["customer_id"]).isdisjoint(test["customer_id"])
    assert test["arm"].value_counts().nunique() == 1   # equal thirds


def test_model_learns_the_planted_effect(synthetic):
    train, test = uplift.split(synthetic)
    scores = uplift.score(uplift.fit(train), test)
    merged = scores.merge(test, on="customer_id")
    # men's buyers should get a larger predicted men's-e-mail uplift than non-buyers
    by = merged.groupby("bought_mens")["uplift_mens_email"].mean()
    assert by[1] > by[0] + 0.1
    assert set(scores["uplift_decile"]) == set(range(1, 11))
    assert scores["uplift_decile"].value_counts().nunique() == 1


def test_ipw_terms_are_unbiased_on_a_simple_case():
    arm = np.array(["mens_email", "womens_email", "control"] * 2)
    spend = np.array([30.0, 0.0, 0.0, 0.0, 0.0, 6.0])
    rec = np.array(["mens_email"] * 6)
    # the two men's-e-mail customers spent 30 and 0 -> mean 15; each third has weight 3
    assert uplift.ipw_revenue_terms(arm, spend, rec).mean() == pytest.approx(15.0)
    rec = np.array(["control"] * 6)
    assert uplift.ipw_revenue_terms(arm, spend, rec).mean() == pytest.approx(3.0)


def test_policies_and_evaluation(synthetic):
    train, test = uplift.split(synthetic)
    scores = uplift.score(uplift.fit(train), test)
    pols = uplift.policies(scores, shares=[0.1, 0.5])
    assert (pols["No e-mail"] == "control").all()
    assert (pols["Top 50%: model's best e-mail"] != "control").mean() == pytest.approx(0.5)
    table = uplift.evaluate_policies(test, scores, n_boot=50).set_index("policy")
    assert table.loc["Everyone: men's e-mail", "profit_vs_mens_to_all_per_1000"] == 0
    assert table.loc["No e-mail", "share_emailed_pct"] == 0
    sweep = uplift.cost_sweep(test, scores, costs=[0.0, 100.0])
    assert sweep[sweep["cost_per_contact"] == 100.0]["best_policy"].iloc[0] == "No e-mail"
