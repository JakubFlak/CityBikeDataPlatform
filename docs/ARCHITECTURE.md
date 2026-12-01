# Architecture

## Current cloud implementation

The primary execution path is Microsoft Fabric. A Data Factory pipeline runs
a Fabric notebook that uses the `bike_data` Python package to collect
Nextbike Wrocław GBFS observations and transform them in the `lh_citybike`
Lakehouse. Power BI reads the Gold Parquet files from OneLake.

```mermaid
flowchart LR
    GBFS[Nextbike GBFS discovery and feeds]
    ADF[Fabric Data Factory pipeline]
    NB[Fabric notebook]
    Pkg[bike_data Python package 0.1.1]
    Bronze[Lakehouse Bronze<br/>raw GBFS Parquet]
    Silver[Lakehouse Silver<br/>typed Parquet + snapshot manifest]
    Gold[Lakehouse Gold<br/>analytics-ready Parquet]
    Model[Power BI semantic model]
    Report[Power BI report]
    CI[GitHub Actions CI<br/>tests + Ruff]

    GBFS --> NB
    ADF -->|runs| NB
    Pkg -->|imported by| NB
    NB --> Bronze
    Bronze -->|unseen snapshots| Silver
    Silver -->|complete projection| Gold
    Gold --> Model --> Report
    NB -->|success| ADF
    ADF -->|then refreshes| Model
    CI -.->|tests package only| Pkg
```

GitHub Actions validates code and does not deploy Fabric items or orchestrate
data collection.

## Fabric components and storage

The repository versions these Fabric items under `../fabric/`:

| Component | Responsibility |
| --- | --- |
| `lh_citybike.Lakehouse` | Lakehouse item, with files stored in OneLake. |
| `env_citybike.Environment` | Spark environment with the `bike_data` 0.1.1 wheel. |
| `nb_bronze_gbfs_ingestion.Notebook` | Ingests GBFS and runs Bronze-to-Silver and Silver-to-Gold transformations. |
| `pl_citybike_hourly.DataPipeline` | Runs the notebook, then requests a semantic-model refresh. |
| `Dashboard.SemanticModel` | Imports Gold Parquet from OneLake. |
| `Dashboard.Report` | Three-page Power BI report. |

The notebook writes to:

```text
/lakehouse/default/Files/bronze/gbfs/
/lakehouse/default/Files/silver/
/lakehouse/default/Files/gold/
```

The semantic model definitions reference OneLake paths under
`CityBike-Dev/lh_citybike.Lakehouse/Files/gold/`. The repository also contains
a SQL Warehouse project scaffold, but it is not referenced by the notebook,
pipeline, or semantic model data path.

## Medallion layers

### Bronze

Bronze preserves the provider feed envelope and payload as Parquet snapshots.
The grain is one row per feed observation. The application-generated
`observed_at` is the canonical UTC observation time; provider `last_updated`
is source metadata. In Fabric, the notebook writes under
`Files/bronze/gbfs/<feed_name>/`.

### Silver

Silver parses canonical `data_json` into typed, lineage-bearing Parquet
tables. Entity and observation time remain in the natural keys. Nested
station vehicle availability and pricing tiers are separate child tables.
The notebook stores the incremental snapshot manifest at
`Files/silver/_incremental_state.json`.

### Gold

Gold contains snapshot dimensions, station and vehicle availability facts,
visible-bike snapshots, and a system-level availability aggregate. Its
grain and KPI semantics are described in [the data model](DATA_MODEL.md)
and [the Gold model](GOLD_MODEL.md). The current implementation rebuilds
Gold as a complete deterministic projection from Silver on every notebook
run; it does not incrementally merge Gold rows.

## Processing and time semantics

The Fabric notebook runs three steps: ingest GBFS to Bronze, process unseen
Bronze snapshots into Silver, and rebuild Gold from Silver. Snapshot identity
for incremental Bronze-to-Silver processing is `feed_name + observed_at`;
the manifest also stores a SHA-256 payload hash.

Feeds are fetched sequentially, so their observation timestamps may differ.
Gold joins related feed observations to the nearest timestamp within a
five-minute tolerance. Missing, ambiguous, or out-of-tolerance matches fail.
This is not event reconstruction and does not infer trips.

The Fabric notebook does not call the local coordinator's
`inspect_raw_directory` quality stage. Ingestion validates feed responses and
the transformations validate data needed for their outputs; the broader
Raw-file inspection is available in the local pipeline.

## Orchestration and schedule

The checked-in Fabric pipeline definition runs the notebook and, after
successful completion, a transactional semantic-model refresh. Its checked-in
schedule declares an hourly interval in `Central European Standard Time`
from 30 November through 31 December 2026.

The repository definition is not proof of current workspace registration,
schedule state, or successful run history. The pipeline JSON contains a
zero UUID for the notebook workspace and a zero UUID for the semantic-model
group. Verify the actual bindings in Fabric before importing or re-deploying
the items. Review the schedule before its configured end date.

## Local development and CI

The repository-root Python coordinator remains available for development and
testing. It uses local `data/raw`, `data/silver`, and `data/gold` directories,
performs Raw quality inspection, and runs the same package transformations:

```powershell
uv run python scripts/run_pipeline.py
```

See [local development and orchestration](ORCHESTRATION.md) for setup and
additional commands. The local scheduler export is a separate, machine-bound
development artifact; it is not the primary cloud schedule.

`.github/workflows/ci.yml` runs pytest and Ruff on pushes and pull requests
using Python 3.12. It does not call the live GBFS endpoint and does not deploy
to Fabric.

## Scope and limitations

- GBFS represents observed availability states, not authoritative trips,
  demand, utilization, revenue, or customer data.
- Processing is scheduled, not real-time.
- Bronze-to-Silver is incremental; Silver-to-Gold is a full projection.
- The Fabric notebook does not run the local Raw quality inspection stage.
- The repository does not configure production monitoring, alerting, durable
  backup/retention, or automated GitHub-to-Fabric deployment.
- Workspace binding, schedule registration, and live refresh health require
  verification in the Fabric service.

See the [roadmap](../tasks/ROADMAP.md) for proposed follow-up work.
