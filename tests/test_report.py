import pandas as pd
import pytest

from campaign_roi import config, report


@pytest.mark.parametrize("value,text", [(16402.7, "$16.4K"), (1_234_567, "$1.23M"), (0.7698, "$0.77"),
                                        (-30.9, "-$30.90")])
def test_money(value, text):
    assert report.money(value) == text


def test_pval_formatting():
    assert report.pval(1e-9) == "< 0.0001"
    assert report.pval(0.0102) == "0.0102"


def test_render_from_committed_tables_is_stable():
    """Rendering FINDINGS.md from the saved tables gives exactly the committed file."""
    results = {p.stem: pd.read_csv(p) for p in sorted(config.TABLES_DIR.glob("*.csv"))}
    expected = (config.REPORTS_DIR / "FINDINGS.md").read_text(encoding="utf-8")
    assert report.render(results) == expected
