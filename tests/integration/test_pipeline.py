import sqlite3

import pandas as pd
import pytest

from tests.fixtures.synthetic_data import (
    make_fixture_tables
)

from src.transform import staging
from src.transform import joins

from src.transform.calendar import (
    build_calendar,
    build_regional_holidays
)

from src.quality.checks import (
    run_quality_tests
)

from src.load.dimensions import (
    build_dimensions,
    build_warehouse_fact
)

from src.load import warehouse
from src.load import fingerprint
from src.load import queries


@pytest.fixture
def integration_pipeline(tmp_path, monkeypatch):

    staging_path = tmp_path / "staging"
    staging_path.mkdir()

    database_path = tmp_path / "integration.db"

    monkeypatch.setattr(
        staging,
        "STAGING_DIR",
        staging_path
    )

    monkeypatch.setattr(
        joins,
        "STAGING_DIR",
        staging_path
    )

    monkeypatch.setattr(
        warehouse,
        "DATABASE_PATH",
        database_path
    )

    monkeypatch.setattr(
        fingerprint,
        "DATABASE_PATH",
        database_path
    )

    monkeypatch.setattr(
        queries,
        "DATABASE_PATH",
        database_path
    )

    raw = make_fixture_tables()

    staged, staging_quarantine, staging_audit = (
        staging.build_staging(raw)
    )

    calendar = build_calendar(
        staged["holidays"]
    )

    regional = build_regional_holidays(
        staged["holidays"]
    )

    (
        fact,
        join_audit,
        exclusions,
        fact_quarantine,
        reconciliation
    ) = joins.build_fact_dataset(
        staged,
        calendar,
        regional
    )

    quality = run_quality_tests(
        fact,
        calendar,
        join_audit,
        reconciliation
    )

    assert quality["status"].eq("PASS").all()

    dim_date, dim_product, dim_region = (
        build_dimensions(
            fact,
            calendar
        )
    )

    warehouse_fact, warehouse_audit = (
        build_warehouse_fact(
            fact,
            dim_product,
            dim_region
        )
    )

    quarantine = pd.DataFrame(
        staging_quarantine + fact_quarantine,
        columns=["source", "reason", "record"]
    )

    load_arguments = (
        dim_date,
        dim_product,
        dim_region,
        warehouse_fact,
        quarantine
    )

    warehouse.load_warehouse(
        *load_arguments
    )

    return {
        "raw": raw,
        "staged": staged,
        "fact": fact,
        "calendar": calendar,
        "regional": regional,
        "quarantine": quarantine,
        "staging_audit": staging_audit,
        "join_audit": join_audit,
        "warehouse_audit": warehouse_audit,
        "exclusions": exclusions,
        "reconciliation": reconciliation,
        "quality": quality,
        "database_path": database_path,
        "load_arguments": load_arguments
    }


def test_end_to_end_fact_counts(integration_pipeline):

    fact = integration_pipeline["fact"]

    assert len(fact) == 6

    assert fact["order_id"].nunique() == 5

    assert not fact.duplicated([
        "order_id",
        "order_item_id"
    ]).any()


def test_end_to_end_revenue(integration_pipeline):

    fact = integration_pipeline["fact"]

    assert fact["item_revenue"].sum() == pytest.approx(
        1130.00
    )

    kpis = queries.get_kpis()

    assert kpis.loc[0, "total_revenue"] == pytest.approx(
        1130.00
    )

    assert kpis.loc[0, "total_orders"] == 5

    assert kpis.loc[0, "total_items"] == 6


def test_end_to_end_join_cardinality(integration_pipeline):

    audit = integration_pipeline["join_audit"]

    warehouse_audit = integration_pipeline[
        "warehouse_audit"
    ]

    assert audit["row_difference"].eq(0).all()

    assert warehouse_audit[
        "row_difference"
    ].eq(0).all()


def test_end_to_end_quarantine(integration_pipeline):

    quarantine = integration_pipeline["quarantine"]

    assert len(quarantine) == 2

    assert set(quarantine["reason"]) == {
        "INVALID_ITEM_PRICE",
        "ORDER_RELATIONSHIP_FAILURE"
    }


def test_end_to_end_business_exclusions(integration_pipeline):

    exclusions = integration_pipeline["exclusions"]

    counts = dict(
        zip(
            exclusions["reason"],
            exclusions["rows"]
        )
    )

    assert counts["OUTSIDE_ANALYSIS_PERIOD"] == 1

    assert counts["NON_DELIVERED_ORDER"] == 1

    assert (
        integration_pipeline["reconciliation"]
        ["reconciled"]
    )


def test_end_to_end_national_holidays(integration_pipeline):

    fact = integration_pipeline["fact"]

    calendar = integration_pipeline["calendar"]

    assert len(calendar) == 608

    assert calendar["is_national_holiday"].sum() == 1

    holiday_rows = fact.loc[
        fact["is_national_holiday"]
    ]

    assert len(holiday_rows) == 2

    assert holiday_rows["item_revenue"].sum() == 150


def test_end_to_end_regional_holidays(integration_pipeline):

    fact = integration_pipeline["fact"]

    regional = fact.loc[
        fact["is_regional_holiday"]
    ]

    assert len(regional) == 1

    assert regional.iloc[0]["customer_state"] == "SP"

    assert regional.iloc[0]["order_id"] == "O003"

    rio = fact.loc[fact["order_id"] == "O004"]

    assert not rio["is_regional_holiday"].any()


def test_end_to_end_carnival(integration_pipeline):

    fact = integration_pipeline["fact"]

    carnival = fact.loc[fact["is_carnival"]]

    assert len(carnival) == 1

    assert not carnival["is_national_holiday"].any()


def test_end_to_end_database_integrity(integration_pipeline):

    path = integration_pipeline["database_path"]

    with sqlite3.connect(path) as conn:

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        count = conn.execute(
            "SELECT COUNT(*) FROM FactOrderItem"
        ).fetchone()[0]

    assert integrity == "ok"

    assert not violations

    assert count == 6


def test_end_to_end_idempotency(integration_pipeline):

    first = fingerprint.fingerprint_warehouse()

    warehouse.load_warehouse(
        *integration_pipeline["load_arguments"]
    )

    second = fingerprint.fingerprint_warehouse()

    assert first == second


def test_end_to_end_zero_sales_days(integration_pipeline):

    daily = queries.get_daily_sales()

    assert len(daily) == 608

    assert daily["daily_revenue"].sum() == pytest.approx(
        1130.00
    )

    assert daily["daily_orders"].sum() == 5

    assert daily["daily_orders"].eq(0).any()


def test_end_to_end_state_filter(integration_pipeline):

    daily_sp = queries.get_daily_sales(
        state="SP"
    )

    assert len(daily_sp) == 608

    assert daily_sp["daily_revenue"].sum() == pytest.approx(
        530.00
    )

    assert daily_sp["daily_orders"].sum() == 3


def test_end_to_end_category_filter(integration_pipeline):

    daily_electronics = queries.get_daily_sales(
        category="Electronics"
    )

    assert len(daily_electronics) == 608

    assert (
        daily_electronics["daily_revenue"].sum()
        == pytest.approx(600.00)
    )


def test_end_to_end_holiday_averages(integration_pipeline):

    comparison = queries.get_holiday_comparison()

    holiday = comparison.loc[
        comparison["holiday_group"]
        == "National Public Holiday"
    ].iloc[0]

    other = comparison.loc[
        comparison["holiday_group"]
        == "Non-Holiday"
    ].iloc[0]

    assert holiday["calendar_days"] == 1

    assert other["calendar_days"] == 607

    assert holiday["avg_daily_revenue"] == pytest.approx(
        150.00
    )

    assert other["avg_daily_revenue"] == pytest.approx(
        980.00 / 607
    )


def test_end_to_end_unknown_category(integration_pipeline):

    fact = integration_pipeline["fact"]

    unknown = fact.loc[
        fact["product_category"] == "Unknown"
    ]

    assert len(unknown) == 1

    assert unknown["item_revenue"].sum() == 80
