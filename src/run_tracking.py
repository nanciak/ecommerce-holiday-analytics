import json
import sqlite3
import time
import uuid

from contextlib import closing
from datetime import datetime, timezone

from config import LOG_DIR


class PipelineRun:

    def __init__(self):

        self.run_id = str(uuid.uuid4())

        self.started_at = datetime.now(
            timezone.utc
        )

        self.start_timer = time.perf_counter()

        self.metrics = {}

        self.phases = []

    def record_phase(
        self,
        name,
        duration,
        status="SUCCESS"
    ):

        self.phases.append({
            "phase": name,
            "duration_seconds": round(duration, 3),
            "status": status
        })

    def finish(
        self,
        status,
        error=None
    ):

        ended_at = datetime.now(timezone.utc)

        record = {
            "run_id": self.run_id,
            "started_at_utc": self.started_at.isoformat(),
            "ended_at_utc": ended_at.isoformat(),
            "duration_seconds": round(
                time.perf_counter() - self.start_timer,
                3
            ),
            "status": status,
            "metrics": self.metrics,
            "phases": self.phases,
            "error": error
        }

        path = LOG_DIR / "pipeline_runs.jsonl"

        with path.open(
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                json.dumps(
                    record,
                    default=str
                ) + "\n"
            )

        with closing(sqlite3.connect(LOG_DIR / "pipeline_runs.sqlite3")) as db:
            with db:
                db.execute("""
                    CREATE TABLE IF NOT EXISTS pipeline_run_log (
                        run_id TEXT PRIMARY KEY,
                        started_at_utc TEXT NOT NULL,
                        ended_at_utc TEXT NOT NULL,
                        fact_rows INTEGER CHECK (fact_rows >= 0),
                        status TEXT NOT NULL CHECK (status IN ('SUCCESS', 'FAILED'))
                    )
                """)
                db.execute("""
                    INSERT INTO pipeline_run_log
                        (run_id, started_at_utc, ended_at_utc, fact_rows, status)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(run_id) DO UPDATE SET
                        ended_at_utc = excluded.ended_at_utc,
                        fact_rows = excluded.fact_rows,
                        status = excluded.status
                """, (
                    self.run_id, record["started_at_utc"], record["ended_at_utc"],
                    self.metrics.get("fact_rows"), status
                ))

        return record
