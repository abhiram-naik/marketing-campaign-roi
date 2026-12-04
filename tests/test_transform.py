import pandas as pd
import pytest

from campaign_roi import transform


def test_clean_shapes_and_types(customers):
    assert len(customers) == 12
    assert list(customers.columns) == transform.COLUMNS
    assert customers["customer_id"].tolist()[:3] == ["C00001", "C00002", "C00003"]
    assert customers["spend_usd"].dtype == float
    assert customers["visited"].dtype.kind == "i"


def test_arms_and_emailed_flag(customers):
    assert customers["arm"].value_counts().to_dict() == {"mens_email": 4, "womens_email": 4, "control": 4}
    assert (customers["emailed"] == (customers["arm"] != "control").astype(int)).all()


def test_zip_typo_is_fixed(customers):
    assert set(customers["zip_area"]) == {"Urban", "Suburban", "Rural"}


def test_history_segment_is_split_into_label_and_order(customers):
    first = customers.iloc[0]
    assert first["history_segment"] == "$100 - $200"
    assert first["history_segment_order"] == 2
    assert customers.iloc[5]["history_segment"] == "$1,000 +"


def test_bands_and_buyer_type(customers):
    assert customers.iloc[1]["recency_band"] == "10-12 months"
    assert customers.iloc[10]["recency_band"] == "01-03 months"
    assert customers.iloc[0]["buyer_type"] == "Men's only"
    assert customers.iloc[2]["buyer_type"] == "Women's only"
    assert customers.iloc[3]["buyer_type"] == "Both"
    assert transform.buyer_type(0, 0) == "Neither"


def test_recency_band_rejects_out_of_range():
    with pytest.raises(ValueError):
        transform.recency_band(13)


def test_validate_passes_on_clean_data(customers):
    assert transform.validate(customers) == []


def test_validate_catches_funnel_errors(customers):
    bad = customers.copy()
    bad.loc[1, "spend_usd"] = 50.0          # spend without a conversion
    bad.loc[2, "converted"] = 1             # conversion without a visit (and without spend)
    problems = transform.validate(bad)
    assert "spend > 0 does not match converted = 1" in problems
    assert "converted without a visit" in problems


def test_unknown_segment_is_rejected(raw):
    raw.loc[0, "segment"] = "SMS"
    with pytest.raises(ValueError, match="unknown segment"):
        transform.clean(raw)


def test_missing_column_is_rejected(raw):
    with pytest.raises(ValueError, match="missing columns"):
        transform.clean(raw.drop(columns=["spend"]))
