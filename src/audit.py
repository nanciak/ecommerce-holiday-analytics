import json
import pandas as pd

from config import EVIDENCE_DIR, QUARANTINE_DIR

from src.logger import get_logger

logger = get_logger("pipeline.audit")


def export_dataframe(df, filename):

    path = EVIDENCE_DIR / filename

    df.to_csv(
        path,
        index=False
    )

    logger.info(
        "Audit exported: %s",
        filename
    )

    return path


def export_json(data, filename):

    path = EVIDENCE_DIR / filename

    path.write_text(
        json.dumps(
            data,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    return path


def export_quarantine(records):

    df = pd.DataFrame(
        records,
        columns=[
            "source",
            "reason",
            "record"
        ]
    )

    df.to_parquet(
        QUARANTINE_DIR / "quarantine.parquet",
        index=False
    )

    summary = (
        df.groupby(["source", "reason"])
        .size()
        .reset_index(name="rows")
    )

    export_dataframe(
        summary,
        "quarantine_summary.csv"
    )

    return df
