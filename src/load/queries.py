import sqlite3
from contextlib import closing
import pandas as pd

from config import DATABASE_PATH


def warehouse_query(query, params=()):

      with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        return pd.read_sql_query(
            query,
            conn,
            params=params
        )


def get_kpis():

    query = """
    SELECT
        COUNT(*) AS total_items,
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT product_key) AS total_products,
        COUNT(DISTINCT region_key) AS total_states,
        SUM(item_revenue_cents) / 100.0 AS total_revenue,
        SUM(item_revenue_cents) / 100.0 /
            NULLIF(COUNT(DISTINCT order_id), 0)
            AS average_order_value
    FROM FactOrderItem
    """

    return warehouse_query(query)


def get_daily_sales(
    state=None,
    category=None,
    start_date=None,
    end_date=None
):

    conditions = []
    parameters = []

    if state and state != "ALL":
        conditions.append("r.state_code = ?")
        parameters.append(state)

    if category and category != "ALL":
        conditions.append("p.product_category = ?")
        parameters.append(category)

    sales_where = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    calendar_conditions = []

    if start_date:
        calendar_conditions.append("d.date >= ?")
        parameters.append(start_date)

    if end_date:
        calendar_conditions.append("d.date <= ?")
        parameters.append(end_date)

    calendar_where = (
        "WHERE " + " AND ".join(calendar_conditions)
        if calendar_conditions else ""
    )

    query = f"""
    WITH DailySales AS (
        SELECT
            f.date_key,
            COUNT(DISTINCT f.order_id) AS daily_orders,
            COUNT(*) AS daily_items,
            SUM(f.item_revenue_cents) / 100.0
                AS daily_revenue
        FROM FactOrderItem f
        JOIN DimProduct p
            ON f.product_key = p.product_key
        JOIN DimRegion r
            ON f.region_key = r.region_key

        {sales_where}

        GROUP BY f.date_key
    )
    SELECT
        d.date,
        d.year_month,
        d.weekday,
        d.is_weekend,
        d.is_national_holiday,
        d.national_holiday_name,
        d.is_carnival,
        d.holiday_group,

        COALESCE(s.daily_orders, 0) AS daily_orders,
        COALESCE(s.daily_items, 0) AS daily_items,
        COALESCE(s.daily_revenue, 0) AS daily_revenue

    FROM DimDate d

    LEFT JOIN DailySales s
        ON d.date_key = s.date_key

    {calendar_where}

    ORDER BY d.date
    """

    result = warehouse_query(
        query,
        parameters
    )

    result["date"] = pd.to_datetime(result["date"])

    return result


def get_holiday_comparison(
    state=None,
    category=None,
    start_date=None,
    end_date=None,
    exclude_carnival=False
):

    daily = get_daily_sales(
        state=state,
        category=category,
        start_date=start_date,
        end_date=end_date
    )

    if exclude_carnival:
        daily = daily.loc[daily["is_carnival"] == 0]

    return (
        daily.groupby("holiday_group")
        .agg(
            calendar_days=("date", "size"),
            total_orders=("daily_orders", "sum"),
            total_revenue=("daily_revenue", "sum"),
            avg_daily_orders=("daily_orders", "mean"),
            avg_daily_revenue=("daily_revenue", "mean"),
            median_daily_revenue=("daily_revenue", "median")
        )
        .reset_index()
    )


def get_category_performance():

    query = """
    SELECT
        p.product_category,
        COUNT(DISTINCT f.order_id) AS total_orders,
        COUNT(*) AS total_items,
        SUM(f.item_revenue_cents) / 100.0
            AS total_revenue
    FROM FactOrderItem f

    JOIN DimProduct p
        ON f.product_key = p.product_key

    GROUP BY p.product_category

    ORDER BY total_revenue DESC
    """

    return warehouse_query(query)


def get_state_performance():

    query = """
    SELECT
        r.state_code,
        r.state_name,
        COUNT(DISTINCT f.order_id) AS total_orders,
        COUNT(*) AS total_items,
        SUM(f.item_revenue_cents) / 100.0
            AS total_revenue

    FROM FactOrderItem f

    JOIN DimRegion r
        ON f.region_key = r.region_key

    GROUP BY r.state_code, r.state_name

    ORDER BY total_revenue DESC
    """

    return warehouse_query(query)
