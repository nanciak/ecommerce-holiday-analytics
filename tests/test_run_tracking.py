"""Tests for the SQLite audit trail used by the scheduled workflow."""
import sqlite3
from contextlib import closing

from src import run_tracking


def test_pipeline_run_log_persists_success_and_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(run_tracking, "LOG_DIR", tmp_path)
    success = run_tracking.PipelineRun()
    success.metrics["fact_rows"] = 42
    success.finish("SUCCESS")
    failure = run_tracking.PipelineRun()
    failure.finish("FAILED", error="source unavailable")

    with closing(sqlite3.connect(tmp_path / "pipeline_runs.sqlite3")) as db:
        rows = db.execute("""
            SELECT started_at_utc, ended_at_utc, fact_rows, status
              FROM pipeline_run_log ORDER BY started_at_utc
        """).fetchall()

    assert len(rows) == 2
    assert all(start <= end for start, end, *_ in rows)
    assert rows[0][2:] == (42, "SUCCESS")
    assert rows[1][2:] == (None, "FAILED")
