"""A small hand-made copy of the source file, so unit tests need no download."""
import pandas as pd
import pytest

from campaign_roi import transform

COLUMNS = transform.RAW_COLUMNS


def row(segment, *, recency="3", hist_seg="2) $100 - $200", history="150.00", mens="1", womens="0",
        zip_code="Urban", newbie="0", channel="Web", visit="0", conversion="0", spend="0.0"):
    return [recency, hist_seg, history, mens, womens, zip_code, newbie, channel, segment, visit, conversion, spend]


@pytest.fixture
def raw() -> pd.DataFrame:
    M, W, N = "Mens E-Mail", "Womens E-Mail", "No E-Mail"
    rows = [
        # men's e-mail: 4 customers, 2 visits, 1 buyer ($100)
        row(M, visit="1", conversion="1", spend="100.0"),
        row(M, visit="1", zip_code="Surburban", recency="11"),   # raw file's misspelling
        row(M, mens="0", womens="1", hist_seg="1) $0 - $100", history="29.99"),
        row(M, womens="1", newbie="1", channel="Phone"),
        # women's e-mail: 4 customers, 1 visit, 1 buyer ($60)
        row(W, visit="1", conversion="1", spend="60.0", mens="0", womens="1"),
        row(W, zip_code="Rural", channel="Multichannel", hist_seg="7) $1,000 +", history="1500.00"),
        row(W, recency="12", newbie="1"),
        row(W, mens="0", womens="1"),
        # control: 4 customers, 1 visit, 0 buyers
        row(N, visit="1"),
        row(N, mens="0", womens="1", zip_code="Surburban"),
        row(N, womens="1", recency="1", newbie="1"),
        row(N, channel="Phone"),
    ]
    return pd.DataFrame(rows, columns=COLUMNS).astype(str)


@pytest.fixture
def customers(raw) -> pd.DataFrame:
    return transform.clean(raw)
