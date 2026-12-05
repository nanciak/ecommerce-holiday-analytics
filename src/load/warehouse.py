import sqlite3
from pathlib import Path

import pandas as pd

from config import ROOT, DATABASE_PATH

from src.logger import get_logger

logger = get_logger("load.sqlite")


def load_warehouse(
    dim_date,
    dim_product,
    dim_region,
    warehouse_fact,
    quarantine
):

    database_path = Path(DATABASE_PATH)

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_db = database_path.with_suffix(".tmp")

    temporary_db.unlink(missing_ok=True)

    schema = (
        ROOT / "src/load/schema.sql"
    ).read_text(encoding="utf-8")

    tables = [
        ("DimDate", dim_date),
        ("DimProduct", dim_product),
        ("DimRegion", dim_region),
        ("FactOrderItem", warehouse_fact),
        ("Quarantine", quarantine)
    ]

    try:

        connection = sqlite3.connect(temporary_db)

        try:

            connection.execute(
                "PRAGMA foreign_keys = ON"
            )

            connection.executescript(schema)

            for table_name, dataframe in tables:

                dataframe.to_sql(
                    table_name,
                    connection,
                    if_exists="append",
                    index=False,
                    chunksize=1000
                )

                loaded_rows = connection.execute(
                    f"SELECT COUNT(*) FROM {table_name}"
                ).fetchone()[0]

                assert loaded_rows == len(dataframe)

                logger.info(
                    "%s | Loaded rows: %s",
                    table_name,
                    loaded_rows
                )

            violations = connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            assert not violations, violations

            integrity = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            assert integrity == "ok"

            connection.commit()

        finally:

            connection.close()

        temporary_db.replace(database_path)

        logger.info(
            "Warehouse successfully loaded: %s",
            database_path
        )

        return database_path

    except Exception:

        temporary_db.unlink(missing_ok=True)

        logger.exception("Warehouse loading failed")

        raise
