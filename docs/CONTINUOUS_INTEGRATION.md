# Continuous Integration

## Objective

The project uses GitHub Actions to automatically validate
the data engineering pipeline whenever repository code
changes.

## Workflow

The workflow is defined in:

.github/workflows/ci.yml

It executes on:

- Push
- Pull request
- Manual workflow dispatch

## Automated validation

The workflow performs:

1. Python environment setup.
2. Dependency installation.
3. Dependency consistency verification.
4. Python syntax compilation.
5. Unit testing.
6. End-to-end integration testing.
7. Pipeline command verification.
8. Test evidence publication.

## Integration test strategy

Integration tests use deterministic synthetic fixtures
representing the schemas of the Olist and Nager.Date
sources.

They execute the actual staging, transformation,
quality-validation, dimensional-modeling and SQLite
loading modules.

The tests use temporary directories and databases.

## Tested scenarios

- Composite primary keys.
- Duplicate-key rejection.
- Invalid monetary values.
- Missing foreign-key relationships.
- Validated join cardinality.
- Revenue excluding freight.
- Delivered-order eligibility.
- Analytical date boundaries.
- National public holiday classification.
- Sao Paulo regional holiday applicability.
- Carnival classification.
- Missing product categories.
- Complete calendar coverage.
- State and category filtering.
- Warehouse integrity.
- Idempotent loading.

## Run locally

python -m pytest tests/ -v

## Reproducibility

The CI workflow does not depend on Kaggle credentials
or live API requests.

Synthetic test fixtures are deterministic and isolated
from actual analytical data.

Real-source extraction is verified separately through
the full production pipeline.

## Evidence

Local test evidence is stored in docs/evidence/ci/.

GitHub Actions publishes its own test evidence as a
workflow artifact.

A successful local execution does not establish that
the remote GitHub Actions workflow has passed. Remote
execution must be verified in the repository Actions tab.
