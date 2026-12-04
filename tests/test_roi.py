import pytest

from campaign_roi import roi, stats


def test_roi_by_email_hand_calculation(customers):
    ab = stats.ab_tests(customers)
    out = roi.roi_by_email(customers, ab, margin=0.5, cost=1.0).set_index("arm")
    m = out.loc["mens_email"]
    # men's: $100 from 4 customers = $25 each; control $0 -> $25 incremental per e-mail
    assert m["incremental_revenue_per_email"] == pytest.approx(25.0)
    assert m["incremental_revenue"] == pytest.approx(100.0)
    assert m["email_cost"] == pytest.approx(4.0)
    assert m["net_incremental_profit"] == pytest.approx(0.5 * 100 - 4)
    assert m["incremental_roi_pct"] == pytest.approx((50 - 4) / 4 * 100)
    assert m["break_even_cost_per_email"] == pytest.approx(12.5)
    assert m["share_of_revenue_that_is_incremental_pct"] == pytest.approx(100.0)


def test_naive_roi_is_never_below_incremental_when_control_spends(customers):
    customers = customers.copy()
    customers.loc[customers["arm"] == "control", "spend_usd"] = 5.0
    ab = stats.ab_tests(customers)
    out = roi.roi_by_email(customers, ab)
    assert (out["naive_roi_pct"] >= out["incremental_roi_pct"]).all()


def test_sensitivity_grid(customers):
    ab = stats.ab_tests(customers)
    grid = roi.roi_sensitivity(ab, margins=[0.5], costs=[1.0, 2.0])
    assert len(grid) == 2 * 1 * 2
    row = grid[(grid["arm"] == "mens_email") & (grid["cost_per_email"] == 2.0)].iloc[0]
    assert row["net_profit_per_1000_emails"] == pytest.approx((0.5 * 25 - 2) * 1000)
