import json
import time
from datetime import datetime, timezone

from config import (
    HOLIDAY_API,
    COUNTRY_CODE,
    HOLIDAY_YEARS,
    HOLIDAY_RAW_DIR,
    REQUEST_TIMEOUT,
    REQUEST_DELAY
)

from src.logger import get_logger

from src.extract.http_client import (
    create_http_session
)

from src.extract.manifest import (
    create_manifest_entry,
    save_manifest
)

logger = get_logger("extract.holidays")


def extract_holidays():

    logger.info("Starting Nager.Date extraction")

    manifest_entries = []

    with create_http_session() as session:

        for year in HOLIDAY_YEARS:

            url = (
                f"{HOLIDAY_API}/"
                f"{year}/{COUNTRY_CODE}"
            )

            logger.info(
                "Requesting holidays for %s",
                year
            )

            try:

                response = session.get(
                    url,
                    timeout=REQUEST_TIMEOUT
                )

                response.raise_for_status()

                response_bytes = response.content

                records = json.loads(response_bytes)

                if not isinstance(records, list):

                    raise ValueError(
                        "Expected a JSON array"
                    )

                if not records:

                    raise ValueError(
                        f"No holidays returned for {year}"
                    )

                output_path = (
                    HOLIDAY_RAW_DIR /
                    f"holidays_BR_{year}.json"
                )

                temporary_path = output_path.with_suffix(
                    ".tmp"
                )

                # Preserve the original JSON response bytes
                temporary_path.write_bytes(response_bytes)

                temporary_path.replace(output_path)

                manifest_entry = create_manifest_entry(
                    source=f"Nager.Date Brazil {year}",
                    source_type="REST API / JSON",
                    url=url,
                    file_path=output_path,
                    record_count=len(records),
                    retrieved_at=datetime.now(
                        timezone.utc
                    ).isoformat()
                )

                manifest_entries.append(
                    manifest_entry
                )

                logger.info(
                    "Year %s | Records: %s",
                    year,
                    len(records)
                )

                time.sleep(REQUEST_DELAY)

            except Exception:

                logger.exception(
                    "Holiday extraction failed for %s",
                    year
                )

                raise

    save_manifest(
        manifest_entries,
        "holidays_manifest.json"
    )

    logger.info("Nager.Date extraction completed")

    return manifest_entries


if __name__ == "__main__":
    extract_holidays()
