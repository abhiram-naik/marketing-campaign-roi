"""Paths, dataset source and business assumptions. Everything is relative to the repo root."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
WAREHOUSE_PATH = DATA_DIR / "warehouse.duckdb"

SQL_DIR = ROOT / "sql"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"

# Source: Kevin Hillstrom, "MineThatData E-Mail Analytics And Data Mining Challenge" (March 2008),
# https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html
# The original minethatdata.com download link no longer resolves, so we use the copy that the
# scikit-uplift library (MIT) downloads in sklift.datasets.fetch_hillstrom. Its MD5 matches the
# hash scikit-uplift publishes ('a68a81291f53a14f4e29002629803ba3'); we pin the SHA-256 as well.
SOURCE_URL = "https://hillstorm1.s3.us-east-2.amazonaws.com/hillstorm_no_indices.csv.gz"
SOURCE_SHA256 = "bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f"
SOURCE_MD5 = "a68a81291f53a14f4e29002629803ba3"
RAW_FILE = RAW_DIR / "hillstrom.csv.gz"

# The experiment: each customer was randomly assigned to one of three groups.
ARMS = {"Mens E-Mail": "mens_email", "Womens E-Mail": "womens_email", "No E-Mail": "control"}
TREATMENTS = ["mens_email", "womens_email"]
ARM_LABELS = {"mens_email": "Men's e-mail", "womens_email": "Women's e-mail", "control": "No e-mail"}

# ---- Business assumptions (NOT in the data; change them here and re-run) -------------------
# The dataset records revenue, not cost or margin. ROI needs both, so we state them openly and
# show a sensitivity table instead of hiding them. Assumed values:
GROSS_MARGIN = 0.40          # share of revenue that is gross profit
COST_PER_EMAIL = 0.10        # fully loaded cost per e-mail sent (creative, platform, list), USD
SENSITIVITY_MARGINS = [0.30, 0.40, 0.50]
SENSITIVITY_COSTS = [0.01, 0.10, 0.25, 0.50, 1.00]
# Cost per contact for the "what if this were an expensive channel" sweep (e.g. printed catalog).
COST_SWEEP = [0.00, 0.10, 0.25, 0.50, 0.75, 1.00, 1.50, 2.00]

# Uplift model settings (fixed so results are reproducible).
RANDOM_STATE = 42
TEST_SIZE = 0.5
BOOTSTRAP_SAMPLES = 500
TARGET_SHARES = [0.1, 0.2, 0.3, 0.5]   # "e-mail only the top X% by predicted uplift" policies
