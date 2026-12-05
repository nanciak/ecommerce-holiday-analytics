import json
import pandas as pd

from src.logger import get_logger

logger = get_logger("transform.utils")


def normalize_text(series):

    result = series.astype("string").str.strip()

    placeholders = [
        "",
        "null",
        "none",
        "nan",
        "n/a"
    ]

    return result.mask(
        result.str.lower().isin(placeholders)
    )


def quarantine_rows(
    df,
    mask,
    source,
    reason,
    quarantine
):

    mask = mask.fillna(False).astype(bool)

    rejected = df.loc[mask].copy()

    for _, row in rejected.iterrows():

        quarantine.append({
            "source": source,
            "reason": reason,
            "record": json.dumps(
                row.to_dict(),
                default=str,
                ensure_ascii=False
            )
        })

    logger.info(
        "%s | %s | Quarantined: %s",
        source,
        reason,
        len(rejected)
    )

    return df.loc[~mask].copy()


def validate_primary_key(
    df,
    keys,
    source,
    quarantine
):

    df = quarantine_rows(
        df,
        df[keys].isna().any(axis=1),
        source,
        "NULL_PRIMARY_KEY",
        quarantine
    )

    df = quarantine_rows(
        df,
        df.duplicated(
            subset=keys,
            keep=False
        ),
        source,
        "DUPLICATE_PRIMARY_KEY",
        quarantine
    )

    return df


def safe_left_join(
    left,
    right,
    on,
    name,
    audit
):

    before = len(left)

    merged = left.merge(
        right,
        on=on,
        how="left",
        validate="many_to_one",
        indicator="_join_status"
    )

    after = len(merged)

    unmatched = int(
        merged["_join_status"]
        .eq("left_only")
        .sum()
    )

    audit.append({
        "join": name,
        "rows_before": before,
        "rows_after": after,
        "unmatched_rows": unmatched,
        "row_difference": after - before,
        "status": (
            "PASS"
            if before == after
            else "FAIL"
        )
    })

    assert before == after, (
        f"Join multiplied rows: {name}"
    )

    logger.info(
        "%s | Before: %s | After: %s | Unmatched: %s",
        name,
        before,
        after,
        unmatched
    )

    return merged.drop(
        columns="_join_status"
    )
