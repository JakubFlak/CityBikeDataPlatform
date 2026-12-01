# Architecture Decisions

This file records implemented choices and distinguishes them from future
proposals. Local v1 choices are retained as history; the current primary
execution path is Microsoft Fabric.

## ADR-001 - Preserve source snapshots in Parquet

**Status: Accepted and implemented.**

The pipeline preserves GBFS observations as Parquet snapshots in the
Lakehouse Bronze layer. The same Python package can also write local Raw
snapshots during development. Preserving source payloads supports lineage and
reprocessing; Parquet does not imply use of DuckDB.

## ADR-002 - Start with local infrastructure

**Status: Implemented historically for local v1.**

The initial implementation used local Python and Parquet. Local execution
remains available for development and tests, but it is no longer the primary
cloud execution architecture. The current Fabric path is documented in
[the architecture guide](ARCHITECTURE.md).

## ADR-003 - Use Python for GBFS ingestion and transformations

**Status: Accepted and implemented.**

The `bike_data` package handles feed discovery, HTTP retrieval, response
validation, snapshot storage, and Raw/Bronze-to-Silver-to-Gold
transformations. The same package is installed in the Fabric environment as
wheel version 0.1.1 and is used by local development commands. `uv`, pytest,
and Ruff support local development and CI.

## ADR-004 - Schedule collection hourly

**Status: Configured in the repository; live workspace state must be verified.**

The Fabric Data Factory schedule definition specifies an hourly interval in
Central European time and currently ends on 31 December 2026. A separate
Windows Task Scheduler export remains as a local development artifact. Neither
checked-in definition proves the live schedule is registered or has run
successfully. GBFS polling does not reconstruct trips.

## ADR-005 - DuckDB as analytical database

**Status: Not implemented.**

The current transformations read and write Parquet using Python/PyArrow.
DuckDB is not a runtime dependency.

## ADR-006 - dbt for analytical transformations

**Status: Not implemented.**

Typed Silver and deterministic Gold transformations are implemented in
Python. The repository's Warehouse SQL project is not used in the active
notebook-to-report path.

## ADR-007 - Do not treat GBFS snapshots as authoritative trips

**Status: Accepted and implemented as a scope rule.**

Snapshots cannot establish exact trip starts, ends, routes, or completed
rentals. Authoritative trip reporting requires a trustworthy trip source.
Any future inferred trip dataset must remain explicitly separate from
authoritative source facts.

## ADR-008 - Keep source and analytical data separate

**Status: Accepted and implemented.**

Bronze preserves source snapshots, Silver contains typed source records, and
Gold contains analytical tables. This separation supports auditability and
reprocessing without overwriting original provider payloads.

## ADR-009 - Use Microsoft Fabric for the cloud execution path

**Status: Implemented in the repository's Fabric item definitions.**

The checked-in implementation contains a Lakehouse, a Fabric environment
with the `bike_data` wheel, a notebook, a Data Factory pipeline, a schedule
definition, a semantic model, and a report. The pipeline definition runs the
notebook and then requests a semantic-model refresh. These files do not prove
remote workspace bindings, schedule registration, successful run history,
or refresh health. The pipeline JSON also contains zero UUID values for the
notebook workspace and semantic-model group; verify the live bindings.

Bronze-to-Silver is incremental using a manifest in the Lakehouse. The
notebook rebuilds the complete Gold projection from Silver on each run.

## ADR-010 - Keep GitHub Actions focused on CI

**Status: Accepted and implemented.**

The current GitHub Actions workflow runs tests and Ruff checks on pushes and
pull requests. It does not deploy Fabric items or schedule data collection.

## Future decisions

Potential follow-up decisions include operational monitoring and alerting,
durable backup and retention, recovery objectives, workspace access and
identity, schedule maintenance, Gold rebuild strategy, and whether to add a
Fabric deployment workflow. Evaluate these against explicit requirements
before adding services or claiming operational capabilities. See
[the roadmap](../tasks/ROADMAP.md).
