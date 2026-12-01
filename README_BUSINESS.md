# CityBikeDataPlatform - Business Summary

## Project overview

CityBikeDataPlatform is a Microsoft Fabric data platform for observations of
the Wrocław bike-sharing system published by Nextbike through GBFS. A Fabric
Data Factory pipeline runs a Python notebook that writes Bronze, Silver, and
Gold Parquet data to a Lakehouse in OneLake and requests a Power BI
semantic-model refresh.

The project demonstrates a cloud data-engineering workflow, not a production
decision system. Its data describes observed system states. It does not show
why a station was empty, establish unmet demand, or measure operational or
financial impact.

## Questions the analysis can support

The report can help a city, the Wrocław City Bike operations team, or
Nextbike review:

- which observed station records reported zero available bikes;
- how station availability observations vary across selected areas and
  periods;
- where the feed reported visible bikes without a station association;
- whether the collected snapshots suggest locations for further review.

These are starting points for investigation, not automated recommendations.
GBFS snapshots alone do not justify a new station or explain a service
condition.

## Potential users

### City of Wrocław / Municipal Engineering Department

- Compare observed availability across areas and periods.
- Select locations for a site review or discussion with the operator.
- Use recurring out-of-station observations as one input when reviewing
  station placement and public-space needs.
- Establish an analytical baseline that could be enriched with authoritative
  trip, infrastructure, and planning data.

### Wrocław City Bike operations team

- Review stations with repeated zero-bike observations.
- Compare station states across times and locations.
- Check whether bikes reported without a station association recur in the
  same areas.
- Design a limited replenishment or relocation pilot and compare observations
  before and after the change.

The current data does not contain dispatch records, user reports, or the
reasons behind a bike's state.

### Nextbike

- Use the report as a shared conversation starter with the city and local
  operations team.
- Compare reported states with operational knowledge such as planned
  relocations, maintenance, or station capacity.
- Explore a future evaluation using richer operational or trip data.

The project does not assess contractual performance, service quality,
profitability, or customer demand.

## Exploratory locations

An earlier exploratory review of collected observations identified these
stations for closer analysis of recurring zero-bike states:

1. Kosmonautów / Fieldorfa, szpital wojewódzki
2. Kołłątaja / Podwale
3. 3M
4. Gajowicka
5. Aleja Bielany

The same review noted `free_bike_status` observations with no `station_id`
near:

- ul. Kwiatkowskiego;
- ul. Wyścigowa;
- ul. Balonowej;
- Wrocławski Park Przemysłowy (buildings B1/D1);
- ul. Tęczowej;
- ul. Mieszczańskiej (Kępa Mieszczańska);
- Kromera stop (Czajkowskiego).

These are historical candidates to recheck against current Lakehouse data,
not claims of persistent demand or proof that a location needs a station.
A blank `station_id` means only that the feed did not associate that bike
with a station.

## Architecture and data

```mermaid
flowchart LR
    GBFS[Nextbike GBFS]
    ADF[Fabric Data Factory]
    NB[Fabric notebook]
    Pkg[bike_data Python package]
    Bronze[OneLake Bronze<br/>raw snapshots]
    Silver[OneLake Silver<br/>typed data + manifest]
    Gold[OneLake Gold<br/>analytics-ready Parquet]
    BI[Power BI semantic model and report]
    CI[GitHub Actions CI]
    GBFS --> NB
    ADF -->|runs| NB
    Pkg -->|imported by| NB
    NB --> Bronze
    Bronze -->|unseen snapshots| Silver
    Silver -->|complete projection| Gold
    Gold --> BI
    NB -->|activity outcome: success| ADF
    ADF -->|next activity: refresh| BI
    CI -.->|tests package only| Pkg
```

- **Bronze** preserves the GBFS envelope, source payload, and collection
  metadata as Parquet snapshots.
- **Silver** stores typed records with lineage and snapshot history. A
  manifest at `Files/silver/_incremental_state.json` tracks processed
  Bronze observations.
- **Gold** contains snapshot-grain dimensions and facts for report
  consumption. The notebook rebuilds the complete Gold projection from
  Silver on each run; Gold rows are not incrementally merged.
- **Power BI** reads Gold Parquet from OneLake. The pipeline definition
  requests semantic-model refresh after the notebook succeeds.

The report describes station and bike observations. It does not measure
completed rentals, customer demand, utilization, or causality. Wrocław Open
Data trip ingestion is not implemented.

## Dashboard preview

![System Overview](images/SystemOverview.png)

![Station Analysis](images/StationAnalysis.png)

![Bikes Analysis](images/BikesAnalysis.png)

[Watch the dashboard demo](https://youtu.be/-E8Z37unkLM).

## Report and interpretation

The Power BI report has three pages:

- **System Overview** - latest snapshot cards and trends for station bikes,
  empty stations, station counts, and bikes reported outside stations.
- **Station Analysis** - station availability comparisons and trends with
  date, period, station, and region context.
- **Bikes Analysis** - station e-bike composition, outside-station
  observations, trends, and a filtered bike map.

“Available bike” means a value reported by the feed at observation time.
“Empty station” means a station record with exactly zero reported bikes; a
missing station record is not counted as empty. A bike with a blank
`station_id` is not a station bike. Periodic measures summarize observations,
not continuous availability over elapsed time. The map has Power Query
filters, and KPI definitions have documented null-handling and naming
caveats; see [Power BI KPI semantics](docs/POWER_BI_ANALYTICS.md).

## Technology

- Microsoft Fabric Data Factory, Notebook, Environment, and Lakehouse.
- OneLake with Parquet Bronze, Silver, and Gold data.
- Python package `bike_data` 0.1.1 and PyArrow.
- Power BI semantic model, DAX, and report.
- GitHub Actions for tests and Ruff checks; no Fabric deployment workflow is
  configured.
- Local Python/`uv` workflow for development and tests.

The repository includes a SQL Warehouse project scaffold, but it is not used
by the current notebook-to-report data path.

## Scope and limitations

- Fabric scheduling is hourly in the checked-in definition and is not
  real-time. The current schedule entry is time-bounded; verify its live
  registration and end date in the workspace.
- The pipeline JSON contains zero UUID values for the notebook workspace and
  semantic-model group bindings; verify these in Fabric before relying on or
  re-deploying the checked-in items.
- The Fabric notebook does not run the local coordinator's broader Raw-file
  quality inspection.
- No production-grade monitoring, alerting, durable backup/retention, or
  tested recovery service is configured in the repository.
- GitHub Actions validates code; it does not deploy Fabric items.
- Local execution remains available for development and testing, but it is
  not the cloud orchestration path.

For technical setup and implementation detail, see the
[main README](README.md), [architecture](docs/ARCHITECTURE.md), and
[orchestration guide](docs/ORCHESTRATION.md).
