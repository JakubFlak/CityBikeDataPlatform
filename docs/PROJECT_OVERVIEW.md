# CityBikeDataPlatform - Project Overview

## From GBFS observations to an analytics model

CityBikeDataPlatform is a Microsoft Fabric data platform for Nextbike
Wrocław GBFS observations. A Fabric Data Factory pipeline runs a notebook
using the `bike_data` Python package. The notebook stores Bronze, Silver,
and Gold Parquet data in a Lakehouse in OneLake; the pipeline definition
then requests a Power BI semantic-model refresh.

The project demonstrates a practical cloud data-engineering workflow, not a
production decision system. GBFS observations describe system state. They
are not authoritative trips and do not establish demand, utilization,
revenue, or causality.

## Architecture

```mermaid
flowchart LR
    GBFS[Nextbike GBFS]
    ADF[Fabric Data Factory]
    NB[Fabric notebook]
    Pkg[bike_data Python package]
    Bronze[OneLake Bronze]
    Silver[OneLake Silver<br/>typed data + state]
    Gold[OneLake Gold<br/>Parquet model]
    BI[Power BI semantic model and report]
    CI[GitHub Actions CI]
    GBFS --> NB
    ADF -->|runs| NB
    Pkg -->|imported by| NB
    NB --> Bronze
    Bronze -->|unseen snapshots| Silver
    Silver -->|complete rebuild| Gold
    Gold --> BI
    NB -->|activity outcome: success| ADF
    ADF -->|next activity: refresh| BI
    CI -.->|tests package only| Pkg
```

### Medallion layers

- **Bronze** preserves the original GBFS envelope, payload, source URL, and
  application observation time in Parquet snapshots.
- **Silver** parses canonical `data_json` into typed, lineage-bearing tables.
  A manifest at `Files/silver/_incremental_state.json` tracks processed
  Bronze snapshots.
- **Gold** contains snapshot dimensions and facts for Power BI. It is
  rebuilt as a complete projection from Silver on every notebook run.

Bronze-to-Silver processing is incremental. Gold is not incrementally
merged. The local coordinator includes broader Raw-file quality inspection;
the Fabric notebook does not invoke that stage.

## Fabric implementation

The repository contains Fabric item definitions under `fabric/`:

| Item | Purpose |
| --- | --- |
| `lh_citybike.Lakehouse` | Lakehouse used for Bronze, Silver, and Gold files in OneLake. |
| `env_citybike.Environment` | Spark environment with the `bike_data` 0.1.1 wheel. |
| `nb_bronze_gbfs_ingestion.Notebook` | Ingestion and Bronze/Silver/Gold processing. |
| `pl_citybike_hourly.DataPipeline` | Notebook orchestration followed by semantic-model refresh. |
| `Dashboard.SemanticModel` | Power BI model sourced from OneLake Gold Parquet. |
| `Dashboard.Report` | System Overview, Station Analysis, and Bikes Analysis. |

Notebook metadata identifies Lakehouse `lh_citybike` in workspace
`CityBike-Dev`. The checked-in schedule defines an hourly interval in Central
European time from 30 November through 31 December 2026. The schedule and
pipeline JSON require live workspace verification: the file's enabled flag
does not prove a running schedule, and the pipeline definition has zero UUID
values for the notebook workspace and semantic-model group.

## Data source and analytical scope

The collector discovers six required GBFS feeds:
`vehicle_types`, `station_information`, `station_status`,
`free_bike_status`, `system_regions`, and `system_pricing_plans`. Feeds are
retrieved sequentially. `observed_at` is application-generated UTC time;
provider `last_updated` is retained as source metadata.

The Power BI report has three pages:

- **System Overview** - latest snapshot cards and trends for station bikes,
  empty stations, station counts, and bikes reported outside stations.
- **Station Analysis** - station availability comparisons and trends with
  date, period, station, and region context.
- **Bikes Analysis** - station e-bike composition, outside-station
  observations, trends, and a filtered bike map.

An empty station is an observed station record with exactly zero reported
bikes. A missing record is not an empty station. A bike with a blank
`station_id` is not counted as docked at a station. Periodic measures describe
observations, not continuous availability. KPI definitions and known
semantic caveats are documented in
[Power BI analytics](POWER_BI_ANALYTICS.md).

Wrocław Open Data trip ingestion is not implemented. GBFS snapshots cannot
establish trip starts, destinations, or completed rentals.

## Technology and engineering practices

- Microsoft Fabric Data Factory, Notebook, Environment, and Lakehouse.
- OneLake storage with Parquet Bronze, Silver, and Gold data.
- Python package `bike_data` 0.1.1 and PyArrow.
- Power BI semantic model, DAX, and report.
- pytest and Ruff for development checks.
- GitHub Actions for tests and Ruff checks; no Fabric deployment workflow.
- Local Python and `uv` workflow for development/testing.

## CI and local development

GitHub Actions runs on pushes and pull requests using Python 3.12. It runs
pytest, Ruff lint, and Ruff format checks. It does not run live ingestion or
deploy Fabric resources.

To create a local development environment and run checks:

```powershell
uv sync --locked --dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The local full pipeline is available with
`uv run python scripts/run_pipeline.py`. It contacts the public GBFS API and
writes to local `data/` directories; it is not the Fabric execution path.
See [local orchestration](ORCHESTRATION.md).

## Boundaries and operational caveats

- The pipeline is scheduled, not real-time.
- The checked-in schedule is time-bounded and must be reviewed before its
  configured end date.
- The checked-in pipeline has zero UUID values for two workspace bindings;
  verify the deployed references in Fabric.
- No production-grade monitoring, alerting, durable backup/retention, or
  tested recovery service is configured in the repository.
- A SQL Warehouse project is present but is not used in the current data
  path.

For the implementation entry point, see the [repository README](../README.md)
and [architecture guide](ARCHITECTURE.md).
