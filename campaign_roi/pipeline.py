"""End-to-end pipeline: download -> clean -> validate -> A/B tests -> ROI -> uplift model ->
DuckDB + SQL -> charts -> findings.

Usage:
    python -m campaign_roi.pipeline
"""
from __future__ import annotations

import argparse
import sys

from . import charts, config, extract, load, queries, report, roi, stats, transform, uplift


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args(argv)

    print("1/7 Downloading (checksum-verified) and cleaning the source file")
    extract.download()
    customers = transform.clean(extract.read_raw())

    print("2/7 Validating")
    problems = transform.validate(customers)
    if problems:
        for p in problems:
            print(f"  FAIL: {p}")
        return 1
    print(f"  all checks passed ({len(customers):,} customers)")

    print("3/7 A/B tests, randomisation checks and ROI")
    ab = stats.ab_tests(customers)
    tables = {
        "ab_test_results": ab,
        "srm_check": stats.srm_check(customers),
        "balance_check": stats.balance_check(customers),
        "roi_by_email": roi.roi_by_email(customers, ab),
        "roi_sensitivity": roi.roi_sensitivity(ab),
    }

    print("4/7 Uplift model (train half) and targeting policies (test half)")
    train, test = uplift.split(customers)
    models = uplift.fit(train)
    scores = uplift.score(models, test)
    tables["uplift_model_diagnostics"] = uplift.model_diagnostics(models, test)
    tables["policy_comparison"] = uplift.evaluate_policies(test, scores)
    tables["cost_sweep"] = uplift.cost_sweep(test, scores)

    print("5/7 Writing local CSVs (not committed) and the DuckDB warehouse")
    data = {"customers": customers, "uplift_scores": scores}
    load.write_csvs(data)
    con = load.build_warehouse(data)

    print("6/7 Running SQL analysis")
    results = queries.run_all(con)
    for name, df in tables.items():
        df.to_csv(config.TABLES_DIR / f"{name}.csv", index=False)
        results[name] = df
    print(f"  {len(results)} tables -> {config.TABLES_DIR.relative_to(config.ROOT)}/")

    print("7/7 Charts and findings")
    paths = charts.make_all(results)
    report.write(results)
    print(f"  {len(paths)} charts -> {config.FIGURES_DIR.relative_to(config.ROOT)}/, reports/FINDINGS.md")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
