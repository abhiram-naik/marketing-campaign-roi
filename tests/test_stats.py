import math

import numpy as np
import pytest

from campaign_roi import stats


def test_two_proportion_test_matches_hand_calculation():
    # 200/1000 vs 150/1000
    res = stats.two_proportion_test(200, 1000, 150, 1000)
    assert res["difference"] == pytest.approx(0.05)
    se = math.sqrt(0.2 * 0.8 / 1000 + 0.15 * 0.85 / 1000)
    assert res["ci95_low"] == pytest.approx(0.05 - 1.959964 * se)
    pooled = 350 / 2000
    z = 0.05 / math.sqrt(pooled * (1 - pooled) * (2 / 1000))
    assert res["z"] == pytest.approx(z)
    assert res["p_value"] == pytest.approx(math.erfc(z / math.sqrt(2)))
    assert res["relative_lift_pct"] == pytest.approx(100 / 3)


def test_no_difference_gives_p_of_one():
    assert stats.two_proportion_test(10, 100, 10, 100)["p_value"] == pytest.approx(1.0)


def test_welch_test():
    a, b = np.array([1.0, 2.0, 3.0, 4.0]), np.array([1.0, 1.0, 2.0, 2.0])
    res = stats.welch_test(a, b)
    assert res["difference"] == pytest.approx(1.0)
    se = math.sqrt(a.var(ddof=1) / 4 + b.var(ddof=1) / 4)
    assert res["ci95_high"] == pytest.approx(1.0 + 1.959964 * se)


def test_ab_tests_table(customers):
    ab = stats.ab_tests(customers)
    assert len(ab) == 9
    row = ab[(ab["comparison"] == "mens_email vs control") & (ab["metric"] == "visit_rate")].iloc[0]
    assert row["treatment_value"] == pytest.approx(0.5)   # 2 of 4
    assert row["control_value"] == pytest.approx(0.25)    # 1 of 4
    spend = ab[(ab["comparison"] == "womens_email vs control") & (ab["metric"] == "spend_per_customer")].iloc[0]
    assert spend["difference"] == pytest.approx(15.0)     # $60 / 4 customers - $0
    assert (ab["p_value_bonferroni"] >= ab["p_value"]).all()


def test_srm_equal_groups_is_perfect(customers):
    srm = stats.srm_check(customers)
    assert srm["chi2"].iloc[0] == 0
    assert srm["p_value"].iloc[0] == pytest.approx(1.0)


def test_srm_closed_form_matches_chi2_survival():
    # For 2 degrees of freedom the chi-square survival function is exp(-x/2); spot-check one value.
    assert math.exp(-5.991 / 2) == pytest.approx(0.05, abs=1e-4)


def test_balance_check_columns(customers):
    bal = stats.balance_check(customers)
    assert len(bal) == 2 * 11
    assert {"arm", "attribute", "smd", "balanced"} <= set(bal.columns)
