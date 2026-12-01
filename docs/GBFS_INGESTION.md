# GBFS Ingestion

## Discovery and required feeds

The `bike_data` package requests the Nextbike Polish GBFS discovery document:

`https://gbfs.nextbike.net/maps/gbfs/v2/nextbike_pl/gbfs.json`

It discovers feed URLs in `data.pl.feeds`; it does not construct URLs from
feed names. The required feeds are `vehicle_types`,
`station_information`, `station_status`, `free_bike_status`, `system_regions`,
and `system_pricing_plans`. Discovery fails if a required feed is missing.

## HTTP behavior and validation

The HTTP client uses a 30-second default timeout and makes at most three
attempts for configured transient transport errors and HTTP 429/5xx
responses, with retry waits of 10 and 30 seconds. Non-retryable HTTP errors,
invalid JSON, invalid feed envelopes, and exhausted retries are raised
explicitly.

Each feed response must contain `last_updated` (integer), `ttl` (integer),
`version` (string), and `data` (object). Additional envelope fields are
retained. Provider `last_updated` is distinct from application-generated,
timezone-aware UTC `observed_at`.

## Fabric Bronze output

The Fabric notebook invokes `GBFSIngestor` and `RawSnapshotStore` with the
Bronze root:

```text
/lakehouse/default/Files/bronze/gbfs
```

Each feed observation is persisted as one Parquet file with one row per feed
observation under a feed-specific timestamp path. It stores feed identity,
source URL, observation timestamp, envelope metadata, canonical `data_json`,
and the complete `source_payload_json`.

The Fabric notebook then processes Bronze snapshots into Silver and rebuilds
Gold. It does not invoke the local `inspect_raw_directory` quality stage.
Ingestion validates GBFS responses, and transformation checks apply to
records required by each output; do not assume the broader local Raw-file
inspection runs in Fabric.

## Local development option

The complete local coordinator invokes the same package and writes to
`data/raw/`:

```powershell
uv run python scripts/run_pipeline.py
```

To collect Raw snapshots without running downstream transformations:

```powershell
uv run python scripts/gbfs_live_smoke.py
```

Inspect local Raw files with:

```powershell
uv run python scripts/inspect_raw_quality.py
```

The local inspection checks physical schema and one-row grain, required
metadata, timestamp compatibility, JSON validity, expected collections and
feed-specific identifiers, payload equivalence, and metadata consistency.
The local coordinator stops on reported fatal Raw quality errors. These
local commands operate on local files, not OneLake.

## Scope

The ingestion layer does not filter to Wrocław subsets, infer trips, or build
analytical tables. GBFS snapshots are periodic system states, not completed
rides or an event stream. See [data sources](DATA_SOURCES.md) and
[incremental processing](INCREMENTAL_PROCESSING.md).
