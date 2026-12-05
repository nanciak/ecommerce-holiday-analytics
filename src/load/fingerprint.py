import hashlib
import json
import sqlite3
from contextlib import closing

from config import DATABASE_PATH


TABLE_KEYS = {
    "DimDate": "date_key",
    "DimProduct": "product_key",
    "DimRegion": "region_key",
    "FactOrderItem": "order_id, order_item_id",
    "Quarantine": "quarantine_id"
}


def fingerprint_warehouse():

    fingerprints = {}

    with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        for table, keys in TABLE_KEYS.items():

            cursor = conn.execute(
                f"SELECT * FROM {table} ORDER BY {keys}"
            )

            digest = hashlib.sha256()

            columns = [
                column[0]
                for column in cursor.description
            ]

            digest.update(
                json.dumps(columns).encode("utf-8")
            )

            rows = 0

            for row in cursor:

                serialized = json.dumps(
                    row,
                    ensure_ascii=False,
                    default=str
                )

                digest.update(
                    serialized.encode("utf-8") + b"\\n"
                )

                rows += 1

            fingerprints[table] = {
                "rows": rows,
                "sha256": digest.hexdigest()
            }

    return fingerprints