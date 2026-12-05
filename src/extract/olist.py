import shutil
from pathlib import Path
from datetime import datetime, timezone

import kagglehub
import pandas as pd

from dotenv import load_dotenv

from config import (
    ROOT,
    OLIST_DATASET,
    OLIST_URL,
    OLIST_FILES,
    OLIST_RAW_DIR
)

from src.logger import get_logger

from src.extract.manifest import (
    create_manifest_entry,
    save_manifest
)

logger = get_logger("extract.olist")


def extract_olist():

    load_dotenv(ROOT / ".env")

    logger.info("Starting Olist extraction")

    try:

        dataset_path = Path(
            kagglehub.dataset_download(OLIST_DATASET)
        )

    except Exception:

        logger.exception("Olist download failed")
        raise

    logger.info(
        "Dataset downloaded or resolved from Kaggle cache: %s",
        dataset_path
    )

    retrieved_at = datetime.now(
        timezone.utc
    ).isoformat()

    manifest_entries = []

    for table_name, filename in OLIST_FILES.items():

        source_path = dataset_path / filename

        if not source_path.exists():

            matches = list(dataset_path.rglob(filename))

            if len(matches) != 1:
                raise FileNotFoundError(
                    f"Expected exactly one file: {filename}"
                )

            source_path = matches[0]

        destination = OLIST_RAW_DIR / filename

        # Preserve the original file bytes
        temporary_path = destination.with_suffix(".tmp")

        shutil.copyfile(source_path, temporary_path)

        temporary_path.replace(destination)

        # Count records without changing the raw file
        record_count = sum(
            len(chunk)
            for chunk in pd.read_csv(
                destination,
                encoding="utf-8",
                chunksize=10000
            )
        )

        entry = create_manifest_entry(
            source=f"Olist {table_name}",
            source_type="CSV",
            url=OLIST_URL,
            file_path=destination,
            record_count=record_count,
            retrieved_at=retrieved_at
        )

        manifest_entries.append(entry)

        logger.info(
            "%s | Records: %s | Bytes: %s",
            table_name,
            record_count,
            entry["file_size_bytes"]
        )

    save_manifest(
        manifest_entries,
        "olist_manifest.json"
    )

    logger.info("Olist extraction completed")

    return manifest_entries


if __name__ == "__main__":
    extract_olist()
