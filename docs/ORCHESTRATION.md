# Orchestration and Development

## Primary cloud execution

The current cloud path is a Microsoft Fabric Data Factory pipeline:

```text
Scheduled Fabric pipeline
    -> run Fabric GBFS notebook
    -> ingest six GBFS feeds to Lakehouse Bronze
    -> incrementally process unseen Bronze snapshots to Silver
    -> rebuild Gold from all current Silver tables
    -> on notebook success, request semantic-model refresh
```

The checked-in definition is
`fabric/pl_citybike_hourly.DataPipeline/pipeline-content.json`. It contains a
`TridentNotebook` activity followed by a `PBISemanticModelRefresh` activity
that depends on notebook success. The refresh is configured as transactional.
The notebook and pipeline use the `lh_citybike` Lakehouse and Python package
provided by the `env_citybike` environment.

The checked-in schedule file
`fabric/pl_citybike_hourly.DataPipeline/.schedules` declares an hourly
interval in `Central European Standard Time`, with a start of
30 November 2026 and an end of 31 December 2026. `enabled: true` in a
repository definition does not prove that the schedule is registered or
currently enabled in the Fabric workspace.

The pipeline JSON currently has all-zero values for the notebook
`workspaceId` and semantic-model `groupId`. Verify that Fabric resolves these
references in the target workspace before importing or re-deploying the
definition. The committed definitions cannot show remote run history or
refresh health.

## Fabric notebook

`fabric/nb_bronze_gbfs_ingestion.Notebook/notebook-content.py` has three
processing cells:

1. Discover and retrieve the six required GBFS feeds, storing Parquet
   snapshots in `/lakehouse/default/Files/bronze/gbfs`.
2. Run `incremental_raw_to_silver` with
   `/lakehouse/default/Files/silver/_incremental_state.json`.
3. Run `incremental_silver_to_gold` from Silver into
   `/lakehouse/default/Files/gold`.

The last function rebuilds the complete Gold projection; the name does not
mean that Gold rows are incrementally merged. The notebook does not invoke
the local pipeline's `inspect_raw_directory` check or its final
`mark_snapshots_complete` call. The Silver manifest therefore tracks
Bronze-to-Silver processing, not a complete end-to-end Fabric run checkpoint.

The notebook metadata binds `lh_citybike` to a Lakehouse and workspace ID.
Confirm the live item and environment bindings in Fabric; this file records
the repository definition only.

## Local development and testing

Local execution is retained for development and testing. It is not the
primary cloud orchestration path and writes data under the local `data/`
directory.

```powershell
uv sync --locked --dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Run the complete local pipeline manually when a local GBFS collection is
intended:

```powershell
uv run python scripts/run_pipeline.py
```

This command contacts the public GBFS endpoint and writes local Raw, Silver,
Gold, and state files. The local coordinator includes Raw quality inspection,
which is not invoked by the Fabric notebook.

Additional local tools:

```powershell
uv run python scripts/inspect_raw_quality.py
uv run python scripts/transform_incremental.py
uv run python scripts/transform_to_silver.py
uv run python scripts/transform_to_gold.py
uv run python scripts/validate_gold_schema.py
```

The transformation-only commands operate on local files; they do not
interact with the Fabric Lakehouse.

## GitHub Actions

`.github/workflows/ci.yml` runs on pushes and pull requests. It sets up
Python 3.12, installs dependencies with `uv sync --locked --dev`, and runs
pytest and Ruff checks. CI does not collect live GBFS data and does not
deploy notebooks, environments, pipelines, Lakehouses, or Power BI items.

## Local configuration

The local Python commands read these environment variables, with the shown
defaults:

| Variable | Default |
| --- | --- |
| `BIKE_DATA_ENV` | `development` |
| `BIKE_DATA_LOG_LEVEL` | `INFO` |
| `BIKE_DATA_RAW_DIR` | `data/raw` |
| `BIKE_DATA_SILVER_DIR` | `data/silver` |
| `BIKE_DATA_GOLD_DIR` | `data/gold` |
| `BIKE_DATA_GBFS_DISCOVERY_URL` | Nextbike Polish GBFS discovery URL |
| `BIKE_DATA_HTTP_TIMEOUT` | `30` seconds |

These are local package settings; the Fabric notebook sets its Lakehouse
paths directly in the notebook.

## Local Windows scheduler

The repository also contains `scripts/run_local_pipeline.ps1` and an
exported Task Scheduler definition at
`scripts/CityBikeDataPlatform - Local Pipeline.xml`. They use a
machine-specific `.venv` and paths and are independent of the Fabric Data
Factory pipeline. The wrapper waits 30 seconds, runs the local
`scripts/run_pipeline.py`, and appends output to `logs/local_pipeline.log`.
The exported task is configured for hourly repetition, but its registered
state is not represented by the XML.

## Operational boundaries

No production-grade monitoring, external alerting, durable backup/retention
automation, or tested disaster-recovery process is configured in the
repository. Review Fabric run history and semantic-model refresh status in
the workspace. See [the roadmap](../tasks/ROADMAP.md) for items to evaluate.
