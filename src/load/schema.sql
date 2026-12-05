PRAGMA foreign_keys = ON;

CREATE TABLE DimDate (
    date_key INTEGER PRIMARY KEY,
    date TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
    month_name TEXT NOT NULL,
    year_month TEXT NOT NULL,
    day_of_month INTEGER NOT NULL,
    weekday TEXT NOT NULL,
    is_weekend INTEGER NOT NULL CHECK(is_weekend IN (0,1)),
    is_national_holiday INTEGER NOT NULL
        CHECK(is_national_holiday IN (0,1)),
    national_holiday_name TEXT,
    is_carnival INTEGER NOT NULL CHECK(is_carnival IN (0,1)),
    holiday_group TEXT NOT NULL
);

CREATE TABLE DimProduct (
    product_key INTEGER PRIMARY KEY,
    product_id TEXT NOT NULL UNIQUE,
    product_category TEXT NOT NULL,
    original_category TEXT NOT NULL,
    category_missing INTEGER NOT NULL
        CHECK(category_missing IN (0,1))
);

CREATE TABLE DimRegion (
    region_key INTEGER PRIMARY KEY,
    state_code TEXT NOT NULL UNIQUE,
    state_name TEXT NOT NULL
);

CREATE TABLE FactOrderItem (
    order_id TEXT NOT NULL,
    order_item_id INTEGER NOT NULL CHECK(order_item_id > 0),
    date_key INTEGER NOT NULL,
    product_key INTEGER NOT NULL,
    region_key INTEGER NOT NULL,
    item_revenue_cents INTEGER NOT NULL
        CHECK(item_revenue_cents >= 0),
    freight_cents INTEGER NOT NULL
        CHECK(freight_cents >= 0),
    is_regional_holiday INTEGER NOT NULL
        CHECK(is_regional_holiday IN (0,1)),
    regional_holiday_name TEXT,

    PRIMARY KEY(order_id, order_item_id),

    FOREIGN KEY(date_key)
        REFERENCES DimDate(date_key),

    FOREIGN KEY(product_key)
        REFERENCES DimProduct(product_key),

    FOREIGN KEY(region_key)
        REFERENCES DimRegion(region_key)
);

CREATE TABLE Quarantine (
    quarantine_id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    reason TEXT NOT NULL,
    record TEXT NOT NULL
);

CREATE INDEX idx_fact_date
ON FactOrderItem(date_key);

CREATE INDEX idx_fact_product
ON FactOrderItem(product_key);

CREATE INDEX idx_fact_region
ON FactOrderItem(region_key);
