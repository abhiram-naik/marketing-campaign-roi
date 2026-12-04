"""Turn the raw text columns into one clean, typed table: one row per customer."""
from __future__ import annotations

import pandas as pd

from . import config

RAW_COLUMNS = ["recency", "history_segment", "history", "mens", "womens", "zip_code", "newbie",
               "channel", "segment", "visit", "conversion", "spend"]

# The raw file spells it "Surburban".
ZIP_FIX = {"Surburban": "Suburban", "Urban": "Urban", "Rural": "Rural"}

RECENCY_BANDS = [(1, 3, "01-03 months"), (4, 6, "04-06 months"), (7, 9, "07-09 months"), (10, 12, "10-12 months")]

COLUMNS = ["customer_id", "arm", "emailed", "recency_months", "recency_band", "history_usd",
           "history_segment", "history_segment_order", "bought_mens", "bought_womens", "buyer_type",
           "zip_area", "is_new_customer", "channel", "visited", "converted", "spend_usd"]


def recency_band(months: int) -> str:
    for lo, hi, label in RECENCY_BANDS:
        if lo <= months <= hi:
            return label
    raise ValueError(f"recency out of range: {months}")


def buyer_type(mens: int, womens: int) -> str:
    if mens and womens:
        return "Both"
    if mens:
        return "Men's only"
    if womens:
        return "Women's only"
    return "Neither"


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    missing = set(RAW_COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"source file is missing columns: {sorted(missing)}")
    df = raw[RAW_COLUMNS].apply(lambda s: s.str.strip())
    out = pd.DataFrame()
    # The file has no ID column; its row order is fixed by the checksum, so the row number is a stable ID.
    out["customer_id"] = [f"C{i:05d}" for i in range(1, len(df) + 1)]
    out["arm"] = df["segment"].map(config.ARMS)
    if out["arm"].isna().any():
        raise ValueError(f"unknown segment values: {sorted(set(df['segment']) - set(config.ARMS))}")
    out["emailed"] = (out["arm"] != "control").astype(int)
    out["recency_months"] = df["recency"].astype(int)
    out["recency_band"] = out["recency_months"].map(recency_band)
    out["history_usd"] = df["history"].astype(float)
    # "3) $200 - $350" -> order 3, label "$200 - $350"
    parts = df["history_segment"].str.split(")", n=1, expand=True)
    out["history_segment"] = parts[1].str.strip()
    out["history_segment_order"] = parts[0].astype(int)
    out["bought_mens"] = df["mens"].astype(int)
    out["bought_womens"] = df["womens"].astype(int)
    out["buyer_type"] = [buyer_type(m, w) for m, w in zip(out["bought_mens"], out["bought_womens"])]
    out["zip_area"] = df["zip_code"].map(ZIP_FIX)
    out["is_new_customer"] = df["newbie"].astype(int)
    out["channel"] = df["channel"]
    out["visited"] = df["visit"].astype(int)
    out["converted"] = df["conversion"].astype(int)
    out["spend_usd"] = df["spend"].astype(float)
    return out[COLUMNS]


def validate(df: pd.DataFrame) -> list[str]:
    """Return a list of problems (empty list = all good)."""
    problems = []
    if df["customer_id"].duplicated().any():
        problems.append("duplicate customer_id")
    if df.isna().any().any():
        problems.append(f"missing values in {list(df.columns[df.isna().any()])}")
    if not set(df["arm"]).issubset(config.ARMS.values()):
        problems.append("unexpected arm")
    for col in ["emailed", "bought_mens", "bought_womens", "is_new_customer", "visited", "converted"]:
        if not set(df[col].unique()).issubset({0, 1}):
            problems.append(f"{col} is not 0/1")
    if not df["recency_months"].between(1, 12).all():
        problems.append("recency outside 1-12 months")
    if (df["history_usd"] <= 0).any():
        problems.append("non-positive past-year spend")
    if (df["spend_usd"] < 0).any():
        problems.append("negative spend")
    # Funnel logic: spend > 0 exactly when the customer converted, and every buyer visited.
    if ((df["spend_usd"] > 0) != (df["converted"] == 1)).any():
        problems.append("spend > 0 does not match converted = 1")
    if ((df["converted"] == 1) & (df["visited"] == 0)).any():
        problems.append("converted without a visit")
    if not set(df["zip_area"]).issubset({"Urban", "Suburban", "Rural"}):
        problems.append("unexpected zip_area")
    return problems
