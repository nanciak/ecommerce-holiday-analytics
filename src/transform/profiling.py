import pandas as pd

from config import EVIDENCE_DIR
from src.logger import get_logger

logger = get_logger("transform.profiling")


def profile_tables(tables):

    column_records = []
    table_records = []

    for name, df in tables.items():

        logger.info(
            "Profiling %s: %s rows",
            name,
            len(df)
        )

        safe = df.copy()

        for column in safe.columns:

            if safe[column].dtype == "object":

                safe[column] = safe[column].map(
                    lambda value: str(value)
                    if isinstance(value, (list, dict))
                    else value
                )

        table_records.append({
            "table": name,
            "rows": len(df),
            "columns": len(df.columns),
            "duplicate_rows": int(
                safe.duplicated().sum()
            ),
            "missing_cells": int(
                df.isna().sum().sum()
            )
        })

        for column in df.columns:

            series = df[column]

            column_records.append({
                "table": name,
                "column": column,
                "data_type": str(series.dtype),
                "total_rows": len(df),
                "missing_rows": int(
                    series.isna().sum()
                ),
                "missing_percentage": round(
                    series.isna().mean() * 100,
                    4
                ),
                "unique_values": int(
                    safe[column].nunique()
                )
            })

    table_profile = pd.DataFrame(
        table_records
    )

    column_profile = pd.DataFrame(
        column_records
    )

    table_profile.to_csv(
        EVIDENCE_DIR / "pipeline_table_profile.csv",
        index=False
    )

    column_profile.to_csv(
        EVIDENCE_DIR / "pipeline_column_profile.csv",
        index=False
    )

    logger.info("Source profiling completed")

    return table_profile, column_profile
