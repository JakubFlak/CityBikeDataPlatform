# Microsoft Fabric items

This directory contains the versioned Fabric implementation for the
CityBikeDataPlatform project:

- `lh_citybike.Lakehouse` - Lakehouse item and OneLake storage configuration.
- `env_citybike.Environment` - Spark environment and the `bike_data` 0.1.1
  custom library wheel.
- `nb_bronze_gbfs_ingestion.Notebook` - GBFS ingestion, incremental
  Bronze-to-Silver processing, and Gold projection.
- `pl_citybike_hourly.DataPipeline` - notebook orchestration followed by
  semantic-model refresh, with a checked-in hourly schedule definition.
- `Dashboard.SemanticModel` and `Dashboard.Report` - Power BI model and
  report definitions.
- `wh_citybike.Warehouse` - SQL project scaffold; it is not referenced by
  the current notebook-to-report data path.

The notebook writes Parquet under the Lakehouse `Files/bronze`, `Files/silver`,
and `Files/gold` directories. See the [repository README](../README.md) and
[architecture guide](../docs/ARCHITECTURE.md) for the documented data flow.

The item definitions in Git do not confirm live workspace bindings, schedule
registration, run history, or refresh health. Review those in the Fabric
workspace before importing or re-deploying the items.