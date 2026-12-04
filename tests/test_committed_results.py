"""Checks on the committed result tables, so a bad change to the data or logic is caught in CI."""
import pandas as pd
import pytest

from campaign_roi import config


def table(name):
    return pd.read_csv(config.TABLES_DIR / f"{name}.csv")


def test_known_dataset_totals():
    # Published facts about the Hillstrom data: 64,000 customers in three near-equal groups
    ov = table("01_experiment_overview").set_index("arm")
    assert ov["customers"].sum() == 64000
    assert ov.loc["control", "customers"] == 21306
    assert ov.loc["mens_email", "customers"] == 21307
    assert ov.loc["womens_email", "customers"] == 21387


def test_randomisation_checks_pass():
    assert table("srm_check")["p_value"].iloc[0] > 0.05
    assert table("balance_check")["balanced"].all()


def test_sql_and_python_agree_on_lift():
    sql = table("03_lift_overall").set_index("arm")
    ab = table("ab_test_results")
    for arm in ["mens_email", "womens_email"]:
        py = ab[(ab["comparison"] == f"{arm} vs control") & (ab["metric"] == "spend_per_customer")].iloc[0]
        assert sql.loc[arm, "incremental_spend_per_customer"] == pytest.approx(py["difference"], abs=1e-4)
        assert sql.loc[arm, "incremental_spend_ci95"] == pytest.approx(py["ci95_high"] - py["difference"], abs=1e-3)


def test_policy_table_has_a_baseline_of_zero():
    pol = table("policy_comparison").set_index("policy")
    assert pol.loc["Everyone: men's e-mail", "profit_vs_mens_to_all_per_1000"] == 0
