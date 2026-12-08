# Scheduled pipeline extension

The Daily data pipeline workflow runs once a day at **04:23 UTC** on the default branch. It can also be launched manually from Actions, and it runs when the workflow file changes on main. It runs the same production entry point as a local run: `python run_pipeline.py`. That refreshes both sources, validates the data, and rebuilds the SQLite warehouse.

Each completed or failed pipeline invocation writes one row to the SQLite `pipeline_run_log` table in `logs/pipeline_runs.sqlite3`: run ID, UTC start, UTC end, fact row count, and status. A failure before fact construction leaves the row count NULL rather than recording a misleading zero. Detailed errors remain in the existing local JSONL run log. Failures before the Python entry point starts are visible in Actions, not in the pipeline run table.

Hosted runners are temporary. Each workflow restores the latest unexpired `pipeline-run-log` artifact and uploads the updated SQLite database even when the pipeline fails. Runs are serialized, and the artifact is retained for 30 days. If no unexpired artifact exists, a new run log starts. Download the artifact from the workflow run to inspect it:

```sql
SELECT started_at_utc, ended_at_utc, fact_rows, status
FROM pipeline_run_log
ORDER BY started_at_utc DESC;
```

If Kaggle requires credentials for the source, configure repository Actions secrets named `KAGGLE_USERNAME` and `KAGGLE_KEY`. Do not commit credentials. GitHub may delay scheduled runs and can disable schedules in inactive public repositories.

This extension does not move or alter the original `v1.0` tag.
