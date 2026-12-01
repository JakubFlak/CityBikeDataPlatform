# Roadmap

## Current implementation

The repository contains a Microsoft Fabric implementation for the Nextbike
Wrocław GBFS pipeline. Fabric Data Factory runs the notebook in
`fabric/nb_bronze_gbfs_ingestion.Notebook`, which writes Bronze, Silver, and
Gold Parquet data to the `lh_citybike` Lakehouse. The checked-in pipeline
definition then requests a Power BI semantic-model refresh.

Bronze-to-Silver processing uses a snapshot manifest in the Lakehouse. Gold
is currently rebuilt as a complete projection from Silver; it is not an
incremental merge. The checked-in schedule defines hourly execution through
31 December 2026. Its live registration, item bindings, and successful run
history must be verified in the Fabric workspace.

GitHub Actions runs code-quality checks and tests only. It does not deploy
Fabric items. The local Python pipeline remains available for development
and testing.

## Follow-up work to evaluate

These are proposed operational improvements, not implemented capabilities or
committed architecture decisions.

1. **Verify and maintain Fabric bindings**
   - Confirm notebook and semantic-model references in the target workspace;
     the checked-in pipeline JSON contains zero UUID values for these
     references.
   - Verify the deployed schedule and extend its current end date if hourly
     collection is still required.
2. **Review pipeline quality and state**
   - Decide whether Fabric execution should run the local coordinator's
     broader Raw quality checks; the current notebook does not call
     `inspect_raw_directory`.
   - Document and test recovery of Bronze data, Silver tables, and
     `_incremental_state.json` together.
3. **Define operational requirements**
   - Set retention, recovery objectives, expected volume, refresh latency,
     access model, and budget before adding services or operational controls.
4. **Evaluate observability and resilience**
   - Assess actionable run status, failure notification, feed freshness,
     monitoring, backup, retention, retries, and recovery against those
     requirements. None should be assumed to exist based on the checked-in
     definitions.
5. **Review Power BI semantics and access**
   - Validate the OneLake source bindings, refresh behavior, permissions, KPI
     definitions, and licensing in the target workspace.
6. **Consider deployment automation**
   - GitHub Actions currently runs tests and Ruff checks. Evaluate a separate,
     environment-protected Fabric deployment workflow only if deployment
     automation is required and its identity, approval, and rollback approach
     are defined.
7. **Measure before optimizing**
   - Measure notebook and refresh behavior with representative workloads
     before changing storage layout, compute sizing, or Gold rebuild behavior.

## Scope boundaries

The project does not ingest authoritative Wrocław Open Data trips or infer
rides from GBFS state changes. It does not currently use the checked-in SQL
Warehouse scaffold in the notebook-to-report path. DuckDB, dbt, Docker, and
Airflow are not runtime dependencies.
