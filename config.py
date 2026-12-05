from pathlib import Path

# Project directories
ROOT = Path(__file__).resolve().parent

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
STAGING_DIR = DATA_DIR / "staging"
WAREHOUSE_DIR = DATA_DIR / "warehouse"
QUARANTINE_DIR = DATA_DIR / "quarantine"
MANIFEST_DIR = DATA_DIR / "manifests"

OLIST_RAW_DIR = RAW_DIR / "olist"
HOLIDAY_RAW_DIR = RAW_DIR / "holidays"

LOG_DIR = ROOT / "logs"
EVIDENCE_DIR = ROOT / "docs" / "evidence"
FIGURES_DIR = ROOT / "docs" / "figures"

DATABASE_PATH = WAREHOUSE_DIR / "ecommerce.db"

# Olist source
OLIST_DATASET = "olistbr/brazilian-ecommerce"

OLIST_URL = (
    "https://www.kaggle.com/datasets/"
    "olistbr/brazilian-ecommerce"
)

OLIST_FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "categories": "product_category_name_translation.csv"
}

# Nager.Date source
HOLIDAY_API = "https://date.nager.at/api/v3/PublicHolidays"
COUNTRY_CODE = "BR"
HOLIDAY_YEARS = [2016, 2017, 2018, 2019]

# Proposed analytical period
# To be confirmed after source profiling
START_DATE = "2017-01-01"
END_DATE = "2018-08-31"

# HTTP extraction settings
REQUEST_TIMEOUT = 60
MAX_RETRIES = 4
REQUEST_DELAY = 1

USER_AGENT = "DSC620-Ecommerce-Academic-Pipeline/1.0"

# Create directories on a fresh repository clone
for directory in [
    RAW_DIR,
    STAGING_DIR,
    WAREHOUSE_DIR,
    QUARANTINE_DIR,
    MANIFEST_DIR,
    OLIST_RAW_DIR,
    HOLIDAY_RAW_DIR,
    LOG_DIR,
    EVIDENCE_DIR,
    FIGURES_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)
