# E-Commerce Sales and Holiday Analytics Pipeline

[![Pipeline CI](https://github.com/nanciak/ecommerce-holiday-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/nanciak/ecommerce-holiday-analytics/actions/workflows/ci.yml)


**DSC620 - Data Engineering**

Lebanese American University

Author: Nancy Akoum


Project Type: Individual Project

## 1. Research Question

How do daily e-commerce order volumes and sales revenue
vary by product category and Brazilian state, and how do
holiday and non-holiday purchasing patterns compare?

This project provides descriptive analytics and does
not claim that holidays cause changes in sales.

## 2. Project Overview

| Metric | Result |
|---|---:|
| Raw source files | 9 |
| Extracted records | 344,610 |
| Raw storage (MB) | 42.46 |
| Analytical fact rows | 109,880 |
| Distinct delivered orders | 96,211 |
| Distinct products | 32,081 |
| Product categories | 74 |
| Brazilian states | 27 |
| Calendar days | 608 |
| National holiday days | 17 |
| Other calendar days | 591 |
| Total item revenue (BRL) | 13,181,027.13 |
| Business exclusions | 2,770 |
| Quarantined records | 0 |
| Validated transformation joins | 6 |
| Data quality tests passed | 15 |
| Unit tests | 13 |
| Integration tests | 15 |
| Automated tests passed | 28 |

## 3. Data Sources

### Olist Brazilian E-Commerce Dataset

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Historical Brazilian e-commerce records containing:

- Orders.
- Order items.
- Customers.
- Products.
- Product category translations.

Source type: CSV files.

Extraction method: Python KaggleHub.

License reported in the proposal: CC BY-NC-SA 4.0.

Applicable source attribution and licensing requirements
must be respected.

### Nager.Date Holiday API

https://date.nager.at/Api

Brazilian holiday dates, classifications and regional
applicability.

Source type: REST API returning JSON.

Extraction method: Python Requests.

The annual holiday endpoint is queried for 2016-2019.

## 4. System Architecture

![Pipeline Architecture](docs/figures/pipeline_architecture.png)

The pipeline implements:

1. Automated source extraction.
2. Original raw file preservation.
3. SHA-256 integrity verification.
4. Data profiling.
5. Data cleaning and staging.
6. Validated relational joins.
7. Business rule execution.
8. Data quality testing and quarantine.
9. Dimensional modeling.
10. SQLite warehouse loading.
11. Interactive dashboard analytics.

## 5. Data Lineage

![Data Lineage](docs/figures/data_lineage.png)

Payments are intentionally excluded from the
transformation pipeline to prevent many-to-many
row multiplication and revenue inflation.

## 6. Warehouse Data Model

![Star Schema](docs/figures/star_schema.png)

The analytical warehouse follows a star schema.

Fact grain: one delivered order item.

### Fact Table

- FactOrderItem

### Dimension Tables

- DimDate
- DimProduct
- DimRegion

### Supporting Table

- Quarantine

Monetary values are stored as integer centavos.

The warehouse enforces primary keys, foreign keys,
accepted values and nonnegative monetary amounts.

## 7. Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| File extraction | KaggleHub |
| API extraction | Requests |
| Transformation | Pandas and NumPy |
| Staging | Apache Parquet |
| Warehouse | SQLite |
| Dashboard | Plotly Dash |
| Unit testing | Pytest |
| Continuous integration | GitHub Actions |
| Integrity verification | SHA-256 |
| Visualization | Plotly and Matplotlib |
| Logging | Python Logging |

## 8. Installation

The project was developed using Python 3.13.

### Create a virtual environment

    python -m venv .venv

### Activate on Linux or macOS

    source .venv/bin/activate

### Activate on Windows PowerShell

    .venv/Scripts/Activate.ps1

### Install dependencies

    python -m pip install -r requirements.txt

### Verify dependencies

    python -m pip check

## 9. Execute the Pipeline

From the repository root, run:

    python run_pipeline.py

This command executes the complete pipeline from
source extraction to analytical warehouse loading.

To reuse previously extracted and verified raw data:

    python run_pipeline.py --reuse-raw

The reuse mode avoids unnecessary external requests
and supports reproducibility testing.

If Kaggle authentication is required, configure
credentials using the authentication mechanism
supported by KaggleHub.

Never commit credentials or the .env file.

## 10. Launch the Interactive Dashboard

After completing the pipeline, run:

    python -m dashboard.app

Open the local address printed by Dash.

The dashboard reads directly from the SQLite warehouse.

Dashboard features include:

- Total item revenue.
- Distinct delivered orders.
- Daily sales trends.
- National holiday revenue comparison.
- National holiday order comparison.
- Brazilian state filtering.
- Product category filtering.
- Date range selection.
- Carnival sensitivity analysis.
- Holiday calendar-day counts.



## Dashboard Preview

The screenshot below was captured directly from the
running Dash application connected to the analytical
SQLite warehouse.

![Interactive Dashboard](docs/figures/dashboard_preview.png)

[View complete dashboard](docs/figures/dashboard_screenshot.png)


## 11. Execute Automated Tests

Run the complete automated test suite:

    python -m pytest tests/ -v

Run integration tests only:

    python -m pytest tests/integration/ -v

The test suite contains:

- 13 unit tests.
- 15 integration tests.
- 28 locally passed tests.

The integration tests use deterministic synthetic
fixtures and isolated temporary SQLite databases.

Synthetic records are never included in the
production analytical results.

## 12. Continuous Integration

GitHub Actions workflow:

    .github/workflows/ci.yml

The workflow is configured to execute on:

- Repository pushes.
- Pull requests.
- Manual workflow dispatch.

The workflow installs dependencies, checks Python
syntax, executes automated tests and publishes
test evidence.

Local automated testing has passed.

Remote workflow execution must be verified in
the GitHub repository Actions tab.

Additional documentation:

[Continuous Integration](docs/CONTINUOUS_INTEGRATION.md)

## 13. Analytical Business Rules

| Rule | Definition |
|---|---|
| BR01 | Revenue equals item price excluding freight and payments. |
| BR02 | Each fact row represents one delivered order item. |
| BR03 | Retain purchases from 2017-01-01 to 2018-08-31. |
| BR04 | Include delivered orders only. |
| BR05 | Count distinct order IDs. |
| BR06 | Use national public holidays for primary comparisons. |
| BR07 | Match regional holidays by date and customer state. |
| BR08 | Flag Carnival separately. |
| BR09 | Compare average revenue and orders per calendar day. |
| BR10 | Include eligible zero-sales days. |
| BR11 | Preserve valid items with missing category information. |
| BR12 | Enforce join cardinality and row reconciliation. |
| BR13 | Quarantine invalid records with explicit reasons. |
| BR14 | Store monetary amounts as integer centavos. |
| BR15 | Produce identical warehouse contents for identical inputs. |
| BR16 | Interpret results descriptively, without causal claims. |

## 14. Main Research Findings

The analytical period contains
608 calendar days,
including 17
national public holiday days and
591 other days.

### Holiday Revenue Comparison

Average daily revenue on national public holidays
differed by -28.41 percent
relative to other calendar days.

### Holiday Order Comparison

Average daily delivered-order volume on national
public holidays differed by
-27.70 percent relative
to other calendar days.

These findings describe observed differences
and do not establish that holidays caused them.

## 15. Data Quality and Reliability

The pipeline implements:

- Composite primary key validation.
- Required-field validation.
- Accepted-value validation.
- Foreign-key relationship validation.
- Nonnegative monetary value validation.
- Analytical date-range validation.
- Join cardinality validation.
- Source row reconciliation.
- Quarantine with explicit reasons.
- SQLite database integrity verification.
- Raw file checksum verification.

The production pipeline passed
15 of
15 data quality tests.

## 16. Idempotency

The warehouse uses a deterministic full-refresh
loading strategy.

A temporary SQLite database is constructed and
validated before replacing the existing warehouse.

Logical table fingerprints use SHA-256 to compare
warehouse contents across repeated executions.

Identical input data should produce identical
logical warehouse contents.

Execution timestamps and operational logs are
expected to change between runs.

## 17. Repository Structure

    project/
    |-- .github/
    |   |-- workflows/
    |       |-- ci.yml
    |-- config/
    |-- config.py
    |-- dashboard/
    |   |-- app.py
    |-- docs/
    |   |-- figures/
    |   |-- evidence/
    |   |-- technical/
    |-- src/
    |   |-- extract/
    |   |-- transform/
    |   |-- quality/
    |   |-- load/
    |-- tests/
    |   |-- fixtures/
    |   |-- integration/
    |-- requirements.txt
    |-- .env.example
    |-- .gitignore
    |-- README.md
    |-- run_pipeline.py

## 18. Technical Documentation

- [Data Dictionary](docs/technical/data_dictionary.csv)
- [Business Rules](docs/technical/business_rules.csv)
- [Instructor Feedback](docs/technical/instructor_feedback_traceability.csv)
- [Rubric Compliance](docs/technical/rubric_compliance.csv)
- [Continuous Integration](docs/CONTINUOUS_INTEGRATION.md)

## 19. Limitations

- Olist is a historical dataset and does not represent
  current Brazilian e-commerce performance.
- National public holidays represent a small number
  of observations.
- Regional holiday coverage is incomplete.
- Final delivered status determines analytical eligibility.
- Revenue represents item prices rather than profit
  or confirmed payment amounts.
- Freight charges are excluded from revenue.
- The retained period has a partial final-day boundary.
- Weekday patterns, seasonality and long-term trends
  may influence holiday comparisons.
- Descriptive associations cannot establish causality.

## 20. AI Assistance Disclosure

ChatGPT assisted with code drafting, debugging,
test development, documentation and visualization.

The author is responsible for reviewing the code,
verifying execution results, documenting modifications
and explaining the implementation.

## 21. Academic Use

Individual course project developed for:

DSC620 - Data Engineering

Lebanese American University

Fall 2026
