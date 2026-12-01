# CityBikeDataPlatform

A cloud-based data engineering project for Wrocław bike-sharing observations
published by Nextbike through GBFS. Microsoft Fabric orchestrates a Python
notebook that writes Bronze, Silver, and Gold Parquet data to OneLake and
refreshes a Power BI semantic model and report. Local execution remains
available for development and testing.

GBFS snapshots describe observed system states. They are not authoritative
trips, demand, utilization, revenue, or customer data.

## What the project demonstrates

- Discovering and retrieving six GBFS feeds through the Nextbike discovery
  document.
- Preserving source payloads as Bronze Parquet snapshots.
- Processing unseen Bronze snapshots into typed Silver tables with an
  incremental state manifest.
- Building a deterministic Gold model for Power BI from Silver.
- Orchestrating the notebook and semantic-model refresh with a Fabric Data
  Factory pipeline.
- Keeping the Python package, Fabric item definitions, Power BI assets, tests,
  and CI checks in Git.

## Architecture

```mermaid
flowchart LR
    GBFS[Nextbike GBFS discovery and feeds]
    ADF[Fabric Data Factory pipeline]
    NB[Fabric notebook]
    Pkg[bike_data Python package]
    Bronze[OneLake Bronze<br/>GBFS Parquet snapshots]
    Silver[OneLake Silver<br/>typed Parquet + state manifest]
    Gold[OneLake Gold<br/>analytics-ready Parquet]
    Model[Power BI semantic model]
    Report[Power BI report]
    CI[GitHub Actions CI<br/>tests + Ruff]

    GBFS --> NB
    ADF -->|runs| NB
    Pkg -->|imported by| NB
    NB --> Bronze
    Bronze -->|unseen snapshots| Silver
    Silver -->|full deterministic rebuild| Gold
    Gold --> Model
    NB -->|activity outcome: success| ADF
    ADF -->|next activity: refresh| Model
    Model --> Report
    CI -.->|tests package only| Pkg
```

GitHub Actions validates code; it does not deploy Fabric items or run the
scheduled data pipeline.

## Technology stack

| Area | Technology |
| --- | --- |
| Source | Nextbike Wrocław GBFS discovery endpoint and six feeds |
| Ingestion and transformation | Python package `bike_data` 0.1.1, PyArrow |
| Cloud runtime and orchestration | Microsoft Fabric Notebook and Data Factory pipeline |
| Cloud storage | Fabric Lakehouse `lh_citybike`, OneLake, Parquet |
| Analytics | Power BI semantic model, DAX, and report |
| Local development | Python 3.11+, `uv`, pytest, Ruff |
| Continuous integration | GitHub Actions: pytest and Ruff checks |

The project does not use a SQL Warehouse in its active notebook-to-report
data path. A Warehouse project is present in the repository but is not
referenced by the pipeline or semantic model.

## Fabric workflow

The checked-in Fabric items are under [`fabric/`](fabric/):

1. The Data Factory pipeline runs the `nb_bronze_gbfs_ingestion` notebook.
2. The notebook uses the `bike_data` wheel in the `env_citybike` Fabric
   environment to discover and retrieve six GBFS feeds.
3. Raw feed observations are written as Parquet under
   `Files/bronze/gbfs/<feed_name>/...` in the `lh_citybike` Lakehouse.
4. The notebook processes unseen Bronze snapshots into typed Silver Parquet.
   The manifest is stored at `Files/silver/_incremental_state.json`.
5. Silver-to-Gold currently rebuilds and validates the complete Gold
   projection on each run; it is not an incremental Gold merge.
6. After the notebook succeeds, the pipeline definition runs a transactional
   Power BI semantic-model refresh.

The notebook metadata identifies `lh_citybike` in the `CityBike-Dev`
workspace. The semantic model reads Gold Parquet from OneLake paths rooted
under `CityBike-Dev/lh_citybike.Lakehouse/Files/gold/`.

The checked-in schedule definition specifies an hourly interval in Central
European time, from 30 November through 31 December 2026. A repository
definition does not prove that the schedule is currently registered, enabled,
or completing successfully in the Fabric workspace. The schedule is
time-bounded and must be reviewed before its end date.

The pipeline JSON contains zero UUID values for its notebook workspace and
semantic-model group references. Confirm the live item bindings in Fabric
before importing or re-deploying these definitions. The notebook and report
definitions in Git do not by themselves prove the status of the remote
workspace.

## Medallion layers and incremental behavior

| Layer | Fabric path | Grain and behavior |
| --- | --- | --- |
| **Bronze** | `Files/bronze/gbfs/` | Append-oriented GBFS observations. Each Parquet snapshot represents one feed observation and retains source payload and collection metadata. |
| **Silver** | `Files/silver/` | Typed, lineage-bearing tables. Natural keys retain entity history at `observed_at` grain; nested station vehicle counts and pricing tiers are separate tables. |
| **Gold** | `Files/gold/` | Analytics-ready dimensions, snapshot facts, and a system aggregate consumed by Power BI. Tables are rebuilt as a deterministic projection from Silver. |

The state manifest identifies a snapshot by feed and `observed_at`, and stores
a payload hash and processing status. Bronze-to-Silver processes snapshots
not already recorded and rejects changed content under an existing identity.
The manifest is persisted in the Lakehouse Silver directory so a subsequent
notebook run can resume from processed state.

The notebook does not call the local coordinator's separate Raw quality
inspection stage. It relies on ingestion validation and transform checks;
the more extensive `inspect_raw_directory` checks are part of the local
pipeline. Do not assume that the full local validation stage runs in Fabric.

## Power BI

The report and semantic model are versioned as Fabric items in
[`fabric/Dashboard.Report/`](fabric/Dashboard.Report/) and
[`fabric/Dashboard.SemanticModel/`](fabric/Dashboard.SemanticModel/). The
model imports Gold Parquet through OneLake and contains the System Overview,
Station Analysis, and Bikes Analysis pages.

The pipeline definition places semantic-model refresh after successful
notebook completion. Its committed refresh activity contains an all-zero
workspace/group identifier, so verify the binding in the target Fabric
workspace. KPI definitions, filter limitations, and known measure caveats
are documented in [Power BI analytics](docs/POWER_BI_ANALYTICS.md) and the
[semantic model guide](docs/POWER_BI_MODEL.md).

## CI, quality, and operational limits

The only GitHub Actions workflow is
[`ci.yml`](.github/workflows/ci.yml). It runs on pushes and pull requests,
uses Python 3.12, installs the locked development dependencies, and runs
pytest, Ruff lint, and Ruff format checks. It does **not** deploy to Fabric.

The checked-in Fabric environment contains package wheel version 0.1.1,
matching [`pyproject.toml`](pyproject.toml). The current repository does not
provide evidence of production monitoring, alerting, backup/retention
automation, infrastructure deployment, or a recovery service. The Fabric
schedule, identifiers, and remote refresh state should be verified in the
workspace rather than inferred from Git alone.

## Local development and testing

Local execution is a development/testing option, not the primary cloud
orchestration path. It writes to local `data/raw`, `data/silver`, and
`data/gold` directories and contacts the public GBFS endpoint when ingestion
is run.

```powershell
uv sync --locked --dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

To run the complete local pipeline manually:

```powershell
uv run python scripts/run_pipeline.py
```

This local coordinator ingests GBFS, runs Raw quality checks, updates the
incremental Silver state, rebuilds Gold, and writes local outputs. It is not
the Fabric pipeline. Other local inspection and transformation commands are
listed in [local orchestration](docs/ORCHESTRATION.md).

## Repository structure

```text
fabric/       Fabric Lakehouse, notebook, environment, pipeline, and BI items
src/          bike_data Python package
scripts/      Local development and validation entrypoints
tests/        Unit tests
docs/         Architecture, data models, operations, and KPI documentation
tasks/        Current documentation task and future roadmap
images/       Report screenshots used in project documentation
.github/      GitHub Actions CI (no Fabric deployment workflow)
data/, logs/  Local runtime data, state, and logs (Git-ignored)
```

## Scope and known limitations

- The pipeline collects observed GBFS state; it does not ingest authoritative
  trip data or infer trips from changes between snapshots.
- Processing is scheduled, not real-time.
- Bronze-to-Silver is incremental. Gold is currently rebuilt from Silver on
  each notebook run.
- The checked-in schedule has an end date, and pipeline/refresh definitions
  include zero UUID bindings that require workspace verification.
- Repository configuration alone cannot confirm remote schedule registration,
  successful run history, or current Power BI refresh health.
- No production-grade monitoring, alerting, backup/retention service, or
  automated GitHub-to-Fabric deployment is documented or configured here.

For stakeholder context, see the [business summary](README_BUSINESS.md). For
implementation details, start with the [architecture](docs/ARCHITECTURE.md),
[orchestration](docs/ORCHESTRATION.md), and
[incremental processing](docs/INCREMENTAL_PROCESSING.md) guides.
