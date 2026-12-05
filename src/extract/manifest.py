import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

from config import ROOT, MANIFEST_DIR


def calculate_sha256(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def create_manifest_entry(
    source,
    source_type,
    url,
    file_path,
    record_count,
    retrieved_at=None
):

    file_path = Path(file_path)

    return {
        "source": source,
        "source_type": source_type,
        "url": url,
        "file": str(file_path.relative_to(ROOT)),
        "extracted_at_utc": retrieved_at or datetime.now(
            timezone.utc
        ).isoformat(),
        "record_count": int(record_count),
        "file_size_bytes": file_path.stat().st_size,
        "sha256": calculate_sha256(file_path)
    }


def save_manifest(entries, filename):

    output_path = MANIFEST_DIR / filename

    temporary_path = output_path.with_suffix(".tmp")

    temporary_path.write_text(
        json.dumps(
            entries,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary_path.replace(output_path)

    return output_path


def verify_manifest(entries):

    results = []

    for entry in entries:

        path = ROOT / entry["file"]

        valid = (
            path.exists()
            and calculate_sha256(path) == entry["sha256"]
        )

        results.append({
            "file": entry["file"],
            "valid": valid
        })

    return results
