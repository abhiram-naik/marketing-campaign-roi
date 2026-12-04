import pandas as pd
import pytest

from campaign_roi import load, queries


@pytest.fixture
def results(customers):
    scores = pd.DataFrame({
        "customer_id": customers["customer_id"],
        "predicted_visit_uplift": [0.1] * len(customers),
        "best_email": ["mens_email"] * len(customers),
        "uplift_decile": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 1, 2],
    })
    con = load.build_warehouse({"customers": customers, "uplift_scores": scores}, ":memory:")
    out = queries.run_all(con, out_dir=None)
    con.close()
    return out


def test_every_query_runs_and_returns_rows(results):
    assert len(results) == len(queries.query_files()) == 12
    for name, df in results.items():
        assert len(df) > 0, name


def test_experiment_overview(results):
    ov = results["01_experiment_overview"].set_index("arm")
    assert ov["customers"].sum() == 12
    assert ov.loc["mens_email", "visit_rate_pct"] == 50.0
    assert ov.loc["mens_email", "revenue"] == pytest.approx(100.0)
    assert ov.loc["womens_email", "avg_order_value"] == pytest.approx(60.0)
    assert pd.isna(ov.loc["control", "avg_order_value"])     # no buyers -> NULL, not a divide-by-zero


def test_overall_lift(results):
    lift = results["03_lift_overall"].set_index("arm")
    assert lift.loc["mens_email", "visit_lift_pp"] == pytest.approx(25.0)    # 50% - 25%
    assert lift.loc["mens_email", "incremental_spend_per_customer"] == pytest.approx(25.0)
    assert lift.loc["womens_email", "incremental_revenue"] == pytest.approx(60.0)
    assert "control" not in lift.index


def test_segment_lift_compares_within_segment(results):
    zip_ = results["07_lift_by_zip_area"]
    # every treated row has a control baseline from the same segment
    assert zip_["control_customers"].notna().all()
    urban = zip_[(zip_["segment"] == "Urban") & (zip_["arm"] == "mens_email")].iloc[0]
    assert urban["customers"] == 3


def test_order_value(results):
    aov = results["10_order_value_by_arm"].set_index("arm")
    assert aov.loc["mens_email", "buyers"] == 1
    assert "control" not in aov.index


def test_uplift_decile_query(results):
    dec = results["11_uplift_by_decile"].set_index("uplift_decile")
    assert dec["customers"].sum() == 12
    assert dec.loc[1, "customers"] == 2
