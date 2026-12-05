import numpy as np
import pandas as pd

from config import START_DATE, END_DATE

from src.transform.staging import VALID_STATES


def run_quality_tests(
    fact,
    calendar,
    join_audit,
    reconciliation
):

    results = []

    def check(name, condition, description):

        results.append({
            "test": name,
            "description": description,
            "status": (
                "PASS" if bool(condition) else "FAIL"
            )
        })

    check(
        "DQ01",
        not fact.empty,
        "Fact table is not empty"
    )

    check(
        "DQ02",
        not fact.duplicated([
            "order_id",
            "order_item_id"
        ]).any(),
        "Composite fact key is unique"
    )

    check(
        "DQ03",
        fact[[
            "order_id",
            "order_item_id",
            "product_id",
            "customer_id"
        ]].notna().all().all(),
        "Required identifiers are not null"
    )

    check(
        "DQ04",
        fact["item_revenue"].notna().all()
        and np.isfinite(
            fact["item_revenue"]
        ).all()
        and fact["item_revenue"].ge(0).all(),
        "Item revenue is finite and nonnegative"
    )

    check(
        "DQ05",
        fact["customer_state"].isin(
            VALID_STATES
        ).all(),
        "Customer states are valid"
    )

    check(
        "DQ06",
        fact["order_status"].eq(
            "delivered"
        ).all(),
        "Only delivered orders included"
    )

    check(
        "DQ07",
        fact["purchase_date"].between(
            pd.Timestamp(START_DATE),
            pd.Timestamp(END_DATE)
        ).all(),
        "Purchase dates within analysis period"
    )

    check(
        "DQ08",
        fact["date_key"].isin(
            calendar["date_key"]
        ).all(),
        "Fact dates reference valid calendar dates"
    )

    check(
        "DQ09",
        calendar["date_key"].is_unique,
        "Calendar keys are unique"
    )

    check(
        "DQ10",
        calendar["is_national_holiday"]
        .notna().all(),
        "National holiday flag is complete"
    )

    check(
        "DQ11",
        join_audit["row_difference"]
        .eq(0).all(),
        "All joins preserve row counts"
    )

    check(
        "DQ12",
        reconciliation["reconciled"],
        "All input item rows are accounted for"
    )

    check(
        "DQ13",
        np.allclose(
            fact["item_revenue"],
            fact["price"],
            rtol=0,
            atol=0.000001
        ),
        "Revenue equals item price without freight"
    )

    check(
        "DQ14",
        fact["product_category"]
        .notna().all(),
        "Product categories are available"
    )

    check(
        "DQ15",
        not calendar.loc[
            calendar["is_carnival"],
            "is_national_holiday"
        ].any(),
        "Carnival excluded from national public holidays"
    )

    return pd.DataFrame(results)
