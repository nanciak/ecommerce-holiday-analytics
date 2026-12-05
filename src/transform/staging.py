import pandas as pd
import numpy as np

from config import STAGING_DIR

from src.logger import get_logger

from src.transform.utils import (
    normalize_text,
    quarantine_rows,
    validate_primary_key
)

logger = get_logger("transform.staging")


VALID_STATES = set("""
AC AL AP AM BA CE DF ES GO MA MT MS MG
PA PB PR PE PI RJ RN RS RO RR SC SP SE TO
""".split())


VALID_ORDER_STATUSES = {
    "delivered",
    "shipped",
    "canceled",
    "unavailable",
    "invoiced",
    "processing",
    "created",
    "approved"
}


def stage_orders(df, quarantine):

    df = df[[
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp"
    ]].copy()

    for column in [
        "order_id",
        "customer_id",
        "order_status"
    ]:
        df[column] = normalize_text(df[column])

    df["order_status"] = (
        df["order_status"].str.lower()
    )

    df["purchase_timestamp"] = pd.to_datetime(
        df["order_purchase_timestamp"],
        errors="coerce"
    )

    df["purchase_date"] = (
        df["purchase_timestamp"]
        .dt.normalize()
    )

    df = validate_primary_key(
        df,
        ["order_id"],
        "orders",
        quarantine
    )

    df = quarantine_rows(
        df,
        df["customer_id"].isna(),
        "orders",
        "MISSING_CUSTOMER_ID",
        quarantine
    )

    df = quarantine_rows(
        df,
        df["purchase_timestamp"].isna(),
        "orders",
        "INVALID_PURCHASE_TIMESTAMP",
        quarantine
    )

    df = quarantine_rows(
        df,
        ~df["order_status"].isin(
            VALID_ORDER_STATUSES
        ),
        "orders",
        "INVALID_ORDER_STATUS",
        quarantine
    )

    return df.drop(
        columns="order_purchase_timestamp"
    )


def stage_items(df, quarantine):

    df = df[[
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "price",
        "freight_value"
    ]].copy()

    for column in [
        "order_id",
        "product_id",
        "seller_id"
    ]:
        df[column] = normalize_text(df[column])

    for column in [
        "order_item_id",
        "price",
        "freight_value"
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = quarantine_rows(
        df,
        (
            df["order_item_id"].isna()
            | ~np.isfinite(df["order_item_id"])
            | (df["order_item_id"] <= 0)
            | (df["order_item_id"] % 1 != 0)
        ),
        "items",
        "INVALID_ITEM_ID",
        quarantine
    )

    df["order_item_id"] = (
        df["order_item_id"].astype("int64")
    )

    df = validate_primary_key(
        df,
        ["order_id", "order_item_id"],
        "items",
        quarantine
    )

    df = quarantine_rows(
        df,
        df["product_id"].isna(),
        "items",
        "MISSING_PRODUCT_ID",
        quarantine
    )

    df = quarantine_rows(
        df,
        (
            df["price"].isna()
            | ~np.isfinite(df["price"])
            | (df["price"] < 0)
        ),
        "items",
        "INVALID_ITEM_PRICE",
        quarantine
    )

    df = quarantine_rows(
        df,
        (
            df["freight_value"].isna()
            | ~np.isfinite(df["freight_value"])
            | (df["freight_value"] < 0)
        ),
        "items",
        "INVALID_FREIGHT_VALUE",
        quarantine
    )

    df["item_revenue"] = df["price"]

    return df


def stage_customers(df, quarantine):

    df = df[[
        "customer_id",
        "customer_state",
        "customer_city"
    ]].copy()

    for column in df.columns:
        df[column] = normalize_text(df[column])

    df["customer_state"] = (
        df["customer_state"].str.upper()
    )

    df["customer_city"] = (
        df["customer_city"].str.lower()
    )

    df = validate_primary_key(
        df,
        ["customer_id"],
        "customers",
        quarantine
    )

    df = quarantine_rows(
        df,
        ~df["customer_state"].isin(VALID_STATES),
        "customers",
        "INVALID_STATE_CODE",
        quarantine
    )

    return df


def stage_products(df, quarantine):

    df = df[[
        "product_id",
        "product_category_name"
    ]].copy()

    df["product_id"] = normalize_text(
        df["product_id"]
    )

    df["product_category_name"] = normalize_text(
        df["product_category_name"]
    ).str.lower()

    df = validate_primary_key(
        df,
        ["product_id"],
        "products",
        quarantine
    )

    df["category_missing"] = (
        df["product_category_name"].isna()
    )

    df["product_category_name"] = (
        df["product_category_name"]
        .fillna("unknown")
    )

    return df


def stage_categories(df, quarantine):

    df = df.copy()

    for column in df.columns:

        df[column] = normalize_text(
            df[column]
        ).str.lower()

    df = validate_primary_key(
        df,
        ["product_category_name"],
        "categories",
        quarantine
    )

    return df


def stage_holidays(df, quarantine):

    df = df[[
        "date",
        "localName",
        "name",
        "countryCode",
        "global",
        "counties",
        "types"
    ]].copy()

    df = df.rename(columns={
        "localName": "local_name",
        "name": "holiday_name",
        "countryCode": "country_code",
        "global": "is_global"
    })

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    ).dt.normalize()

    df["holiday_name"] = normalize_text(
        df["holiday_name"]
    )

    df["local_name"] = normalize_text(
        df["local_name"]
    )

    df["country_code"] = normalize_text(
        df["country_code"]
    ).str.upper()

    df = quarantine_rows(
        df,
        df["date"].isna(),
        "holidays",
        "INVALID_HOLIDAY_DATE",
        quarantine
    )

    df = quarantine_rows(
        df,
        df["holiday_name"].isna(),
        "holidays",
        "MISSING_HOLIDAY_NAME",
        quarantine
    )

    df = quarantine_rows(
        df,
        ~df["country_code"].eq("BR").fillna(False),
        "holidays",
        "INVALID_COUNTRY_CODE",
        quarantine
    )

    df = quarantine_rows(
        df,
        ~df["is_global"].isin([True, False]),
        "holidays",
        "INVALID_GLOBAL_FLAG",
        quarantine
    )

    df = quarantine_rows(
        df,
        ~df["types"].apply(
            lambda x: isinstance(x, list)
            and len(x) > 0
        ),
        "holidays",
        "INVALID_HOLIDAY_TYPES",
        quarantine
    )

    df["counties"] = df["counties"].apply(
        lambda x: x if isinstance(x, list) else []
    )

    df["is_public"] = df["types"].apply(
        lambda x: "Public" in x
    )

    df["is_carnival"] = (
        df["holiday_name"].str.contains(
            "carnival|carnaval",
            case=False,
            na=False
        )
        |
        df["local_name"].str.contains(
            "carnival|carnaval",
            case=False,
            na=False
        )
    )

    df["national_public"] = (
        df["is_global"].eq(True)
        & df["is_public"]
        & ~df["is_carnival"]
    )

    df["regional_public"] = (
        df["is_global"].eq(False)
        & df["is_public"]
        & ~df["is_carnival"]
    )

    df = quarantine_rows(
        df,
        (
            ~df["is_global"]
            & df["counties"].apply(len).eq(0)
        ),
        "holidays",
        "MISSING_REGIONAL_APPLICABILITY",
        quarantine
    )

    return df


def build_staging(raw_tables):

    quarantine = []

    functions = {
        "orders": stage_orders,
        "items": stage_items,
        "customers": stage_customers,
        "products": stage_products,
        "categories": stage_categories,
        "holidays": stage_holidays
    }

    staged = {}
    audit = []

    for name, function in functions.items():

        before = len(raw_tables[name])

        previous_quarantine = len(quarantine)

        result = function(
            raw_tables[name],
            quarantine
        )

        rejected = (
            len(quarantine)
            - previous_quarantine
        )

        after = len(result)

        assert before == after + rejected, (
            f"Staging reconciliation failed: {name}"
        )

        staged[name] = result

        result.to_parquet(
            STAGING_DIR / f"stg_{name}.parquet",
            index=False
        )

        audit.append({
            "table": name,
            "raw_rows": before,
            "staged_rows": after,
            "quarantined_rows": rejected,
            "reconciled": before == after + rejected
        })

        logger.info(
            "%s | Raw: %s | Staged: %s | Quarantine: %s",
            name,
            before,
            after,
            rejected
        )

    return staged, quarantine, pd.DataFrame(audit)
