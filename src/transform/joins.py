import pandas as pd

from config import START_DATE, END_DATE, STAGING_DIR

from src.logger import get_logger

from src.transform.utils import (
    safe_left_join,
    quarantine_rows
)

logger = get_logger("transform.joins")


def build_fact_dataset(
    staged,
    calendar,
    regional_holidays
):

    audit = []
    quarantine = []
    exclusions = []

    items = staged["items"].copy()

    initial_rows = len(items)

    initial_revenue = items["item_revenue"].sum()

    # Join 1: Items to Orders

    fact = safe_left_join(
        items,
        staged["orders"],
        on="order_id",
        name="items_to_orders",
        audit=audit
    )

    fact = quarantine_rows(
        fact,
        fact["purchase_date"].isna(),
        "fact",
        "ORDER_RELATIONSHIP_FAILURE",
        quarantine
    )

    # Join 2: Orders to Customers

    fact = safe_left_join(
        fact,
        staged["customers"],
        on="customer_id",
        name="orders_to_customers",
        audit=audit
    )

    fact = quarantine_rows(
        fact,
        fact["customer_state"].isna(),
        "fact",
        "CUSTOMER_RELATIONSHIP_FAILURE",
        quarantine
    )

    # Join 3: Items to Products

    fact = safe_left_join(
        fact,
        staged["products"],
        on="product_id",
        name="items_to_products",
        audit=audit
    )

    fact = quarantine_rows(
        fact,
        fact["product_category_name"].isna(),
        "fact",
        "PRODUCT_RELATIONSHIP_FAILURE",
        quarantine
    )

    # Join 4: Products to Category Translations

    fact = safe_left_join(
        fact,
        staged["categories"],
        on="product_category_name",
        name="products_to_categories",
        audit=audit
    )

    fact["product_category"] = (
        fact["product_category_name_english"]
        .fillna(fact["product_category_name"])
        .fillna("unknown")
        .str.replace("_", " ", regex=False)
        .str.title()
    )

    # Business Rule 1: Analysis period

    period_mask = fact["purchase_date"].between(
        pd.Timestamp(START_DATE),
        pd.Timestamp(END_DATE),
        inclusive="both"
    )

    outside_period = fact.loc[~period_mask]

    exclusions.append({
        "reason": "OUTSIDE_ANALYSIS_PERIOD",
        "rows": len(outside_period),
        "revenue": outside_period["item_revenue"].sum()
    })

    fact = fact.loc[period_mask].copy()

    # Business Rule 2: Delivered orders

    delivered_mask = fact["order_status"].eq(
        "delivered"
    )

    excluded_status = fact.loc[
        ~delivered_mask
    ]

    exclusions.append({
        "reason": "NON_DELIVERED_ORDER",
        "rows": len(excluded_status),
        "revenue": excluded_status["item_revenue"].sum()
    })

    fact = fact.loc[delivered_mask].copy()

    # Join 5: National holiday calendar

    calendar_join = calendar.rename(
        columns={"date": "purchase_date"}
    )

    fact = safe_left_join(
        fact,
        calendar_join,
        on="purchase_date",
        name="fact_to_calendar",
        audit=audit
    )

    fact = quarantine_rows(
        fact,
        fact["date_key"].isna(),
        "fact",
        "DATE_RELATIONSHIP_FAILURE",
        quarantine
    )

    # Join 6: State-specific holidays

    regional_join = regional_holidays.rename(
        columns={"date": "purchase_date"}
    )

    fact = safe_left_join(
        fact,
        regional_join,
        on=["purchase_date", "customer_state"],
        name="fact_to_regional_holidays",
        audit=audit
    )

    fact["is_regional_holiday"] = (
        fact["is_regional_holiday"].eq(True)
    )

    fact["is_applicable_holiday"] = (
        fact["is_national_holiday"]
        | fact["is_regional_holiday"]
    )

    fact["date_key"] = (
        fact["date_key"].astype(int)
    )

    # Verify original fact grain

    assert not fact.duplicated([
        "order_id",
        "order_item_id"
    ]).any(), "Duplicate fact keys detected."

    exclusion_df = pd.DataFrame(exclusions)

    reconciliation = {
        "initial_item_rows": initial_rows,
        "business_exclusions": int(
            exclusion_df["rows"].sum()
        ),
        "quarantined_rows": len(quarantine),
        "final_fact_rows": len(fact),
        "initial_item_revenue": float(initial_revenue),
        "excluded_revenue": float(
            exclusion_df["revenue"].sum()
        ),
        "final_fact_revenue": float(
            fact["item_revenue"].sum()
        )
    }

    reconciliation["reconciled"] = (
        initial_rows
        ==
        len(fact)
        + len(quarantine)
        + exclusion_df["rows"].sum()
    )

    assert reconciliation["reconciled"], (
        "Fact reconciliation failed."
    )

    fact = fact.sort_values([
        "order_id",
        "order_item_id"
    ]).reset_index(drop=True)

    fact.to_parquet(
        STAGING_DIR / "fact_dataset.parquet",
        index=False
    )

    logger.info(
        "Fact transformation completed: %s rows",
        len(fact)
    )

    return (
        fact,
        pd.DataFrame(audit),
        exclusion_df,
        quarantine,
        reconciliation
    )
