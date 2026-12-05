import json
import pandas as pd

from config import (
    OLIST_FILES,
    OLIST_RAW_DIR,
    HOLIDAY_RAW_DIR,
    HOLIDAY_YEARS
)


def read_raw_tables():

    tables = {}

    for table_name, filename in OLIST_FILES.items():

        tables[table_name] = pd.read_csv(
            OLIST_RAW_DIR / filename,
            encoding="utf-8"
        )

    holiday_records = []

    for year in HOLIDAY_YEARS:

        path = (
            HOLIDAY_RAW_DIR
            / f"holidays_BR_{year}.json"
        )

        records = json.loads(
            path.read_bytes()
        )

        holiday_records.extend(records)

    tables["holidays"] = pd.DataFrame(
        holiday_records
    )

    return tables
