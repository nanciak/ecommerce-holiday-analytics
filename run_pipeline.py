import argparse
import json
import time

import pandas as pd

from config import (
    MANIFEST_DIR,
    STAGING_DIR
)

from src.logger import get_logger

from src.run_tracking import PipelineRun

from src.audit import (
    export_dataframe,
    export_json,
    export_quarantine
)

from src.extract.olist import extract_olist

from src.extract.holidays import extract_holidays

from src.extract.manifest import (
    save_manifest,
    verify_manifest
)

from src.transform.reader import read_raw_tables

from src.transform.profiling import profile_tables

from src.transform.staging import build_staging

from src.transform.calendar import (
    build_calendar,
    build_regional_holidays
)

from src.transform.joins import build_fact_dataset

from src.quality.checks import run_quality_tests

from src.load.dimensions import (
    build_dimensions,
    build_warehouse_fact
)

from src.load.warehouse import load_warehouse

from src.load.fingerprint import fingerprint_warehouse

from src.load.queries import (
    get_kpis,
    get_daily_sales,
    get_holiday_comparison,
    get_category_performance,
    get_state_performance
)

logger = get_logger("pipeline")


def timed_phase(run, name, function):

    started = time.perf_counter()

    logger.info("START | %s", name)

    try:

        result = function()

        duration = time.perf_counter() - started

        run.record_phase(name, duration)

        logger.info(
            "SUCCESS | %s | %.2f seconds",
            name,
            duration
        )

        return result

    except Exception:

        duration = time.perf_counter() - started

        run.record_phase(
            name,
            duration,
            status="FAILED"
        )

        raise


def run_pipeline(refresh=True):

    run = PipelineRun()

    logger.info(
        "Pipeline started | Run ID: %s",
        run.run_id
    )

    try:

        # Phase 1: Extract

        def extraction():

            if refresh:

                entries = (
                    extract_olist()
                    + extract_holidays()
                )

                save_manifest(
                    entries,
                    "extraction_manifest.json"
                )

            else:

                path = (
                    MANIFEST_DIR
                    / "extraction_manifest.json"
                )

                entries = json.loads(
                    path.read_text(
                        encoding="utf-8"
                    )
                )

            integrity = verify_manifest(entries)

            if not all(
                entry["valid"]
                for entry in integrity
            ):
                raise RuntimeError(
                    "Raw integrity verification failed"
                )

            return entries

        manifest = timed_phase(
            run,
            "Extraction and raw verification",
            extraction
        )

        run.metrics["raw_files"] = len(manifest)

        run.metrics["raw_records"] = sum(
            entry["record_count"]
            for entry in manifest
        )

        # Phase 2: Read and profile

        raw = timed_phase(
            run,
            "Read raw sources",
            read_raw_tables
        )

        timed_phase(
            run,
            "Source profiling",
            lambda: profile_tables(raw)
        )

        # Phase 3: Stage

        staged, staging_quarantine, staging_audit = (
            timed_phase(
                run,
                "Staging",
                lambda: build_staging(raw)
            )
        )

        export_dataframe(
            staging_audit,
            "staging_reconciliation.csv"
        )

        run.metrics["staged_rows"] = int(
            staging_audit["staged_rows"].sum()
        )

        # Phase 4: Calendar

        calendar = timed_phase(
            run,
            "National holiday calendar",
            lambda: build_calendar(
                staged["holidays"]
            )
        )

        regional = timed_phase(
            run,
            "Regional holiday calendar",
            lambda: build_regional_holidays(
                staged["holidays"]
            )
        )

        calendar.to_parquet(
            STAGING_DIR / "stg_calendar.parquet",
            index=False
        )

        regional.to_parquet(
            STAGING_DIR / "stg_regional_holidays.parquet",
            index=False
        )

        # Phase 5: Transform and join

        (
            fact,
            join_audit,
            exclusions,
            fact_quarantine,
            reconciliation
        ) = timed_phase(
            run,
            "Fact transformation and validated joins",
            lambda: build_fact_dataset(
                staged,
                calendar,
                regional
            )
        )

        export_dataframe(
            join_audit,
            "join_cardinality_audit.csv"
        )

        export_dataframe(
            exclusions,
            "business_exclusions.csv"
        )

        export_dataframe(
            pd.DataFrame([reconciliation]),
            "fact_reconciliation.csv"
        )

        quarantine = export_quarantine(
            staging_quarantine
            + fact_quarantine
        )

        run.metrics["fact_rows"] = len(fact)

        run.metrics["quarantined_rows"] = len(
            quarantine
        )

        run.metrics["business_exclusions"] = int(
            exclusions["rows"].sum()
        )

        # Phase 6: Data quality

        quality = timed_phase(
            run,
            "Data quality gate",
            lambda: run_quality_tests(
                fact,
                calendar,
                join_audit,
                reconciliation
            )
        )

        export_dataframe(
            quality,
            "data_quality_results.csv"
        )

        run.metrics["quality_tests"] = len(quality)

        run.metrics["quality_passed"] = int(
            quality["status"].eq("PASS").sum()
        )

        if not quality["status"].eq("PASS").all():

            raise RuntimeError(
                "Data quality gate failed"
            )

        # Phase 7: Dimensional modeling

        date_dim, product_dim, region_dim = (
            timed_phase(
                run,
                "Build dimensions",
                lambda: build_dimensions(
                    fact,
                    calendar
                )
            )
        )

        warehouse_fact, warehouse_audit = (
            timed_phase(
                run,
                "Assign warehouse keys",
                lambda: build_warehouse_fact(
                    fact,
                    product_dim,
                    region_dim
                )
            )
        )

        export_dataframe(
            warehouse_audit,
            "warehouse_join_audit.csv"
        )

        # Verify raw data remains untouched

        if not all(
            result["valid"]
            for result in verify_manifest(manifest)
        ):

            raise RuntimeError(
                "Raw source modified during transformation"
            )

        # Phase 8: Load warehouse

        database_path = timed_phase(
            run,
            "Load SQLite warehouse",
            lambda: load_warehouse(
                date_dim,
                product_dim,
                region_dim,
                warehouse_fact,
                quarantine
            )
        )

        # Phase 9: Analytics

        def analytics():

            outputs = {
                "warehouse_kpis": get_kpis(),
                "warehouse_daily_sales": get_daily_sales(),
                "warehouse_holiday_comparison":
                    get_holiday_comparison(),
                "warehouse_category_performance":
                    get_category_performance(),
                "warehouse_state_performance":
                    get_state_performance(),
                "warehouse_carnival_sensitivity":
                    get_holiday_comparison(
                        exclude_carnival=True
                    )
            }

            for name, df in outputs.items():

                export_dataframe(
                    df,
                    name + ".csv"
                )

            return outputs

        outputs = timed_phase(
            run,
            "Warehouse analytics",
            analytics
        )

        # Phase 10: Final fingerprints

        fingerprints = timed_phase(
            run,
            "Warehouse fingerprints",
            fingerprint_warehouse
        )

        export_json(
            fingerprints,
            "warehouse_fingerprints.json"
        )

        run.metrics["distinct_orders"] = int(
            outputs["warehouse_kpis"]
            .loc[0, "total_orders"]
        )

        run.metrics["total_revenue_brl"] = float(
            outputs["warehouse_kpis"]
            .loc[0, "total_revenue"]
        )

        run.metrics["database_size_bytes"] = (
            database_path.stat().st_size
        )

        record = run.finish("SUCCESS")

        logger.info(
            "PIPELINE COMPLETED SUCCESSFULLY"
        )

        print(json.dumps(
            record,
            indent=2,
            default=str
        ))

        return record

    except Exception as error:

        logger.exception("PIPELINE FAILED")

        run.finish(
            "FAILED",
            error=str(error)
        )

        raise


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description=(
            "DSC620 E-Commerce Sales "
            "and Holiday Analytics Pipeline"
        )
    )

    parser.add_argument(
        "--reuse-raw",
        action="store_true",
        help=(
            "Reuse previously extracted "
            "and verified raw data"
        )
    )

    args = parser.parse_args()

    run_pipeline(
        refresh=not args.reuse_raw
    )
