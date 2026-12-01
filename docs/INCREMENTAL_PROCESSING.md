# Incremental Processing

## Snapshot identity and manifest

The Fabric notebook uses the Python package's incremental Raw-to-Silver
processor with:

```text
Bronze: /lakehouse/default/Files/bronze/gbfs/
Silver: /lakehouse/default/Files/silver/
State:  /lakehouse/default/Files/silver/_incremental_state.json
```

A Bronze observation is identified by `feed_name + "|" + observed_at`.
`observed_at` is the application-generated UTC collection time and appears
in the snapshot directory. The processor hashes canonical `data_json` with
SHA-256 and records the source URL and status in the manifest. The source URL
is lineage, not part of the identity.

The manifest is a processed-snapshot registry, not a time-only watermark.
Feeds are collected sequentially and can have different observation times;
the processor does not rely on strictly ordered timestamps. A new identity is
pending. If a previously seen identity has a different payload hash, the
processor raises an error instead of silently replacing the snapshot.

## Bronze to Silver

The processor discovers Bronze Parquet snapshots, identifies unseen
identities, and parses only pending payloads. It merges affected Silver tables
using table-specific natural keys:

- entity + `observed_at` for canonical feed tables;
- station + vehicle type + `observed_at` for station vehicle counts;
- plan + tier index + `observed_at` for pricing tiers.

It stages and validates changed Silver tables before replacing them. The
manifest is persisted after the Silver table commit. If processing fails
before the manifest update, the snapshots remain eligible for retry. Silver
tables are single Parquet files and are rewritten on an affected-table
commit.

The manifest status records Bronze-to-Silver processing. The Fabric notebook
does not call the local coordinator's `mark_snapshots_complete` function
after Gold succeeds; it is therefore not an end-to-end success checkpoint
for the Fabric pipeline.

## Silver to Gold

Despite the function name `incremental_silver_to_gold`, the current
implementation creates a complete deterministic projection from all current
Silver tables on each notebook run. It does not incrementally merge Gold
rows. Candidate Gold files are built and validated before replacement.

Temporal matching uses the nearest feed observation within five minutes.
Missing, ambiguous, or out-of-tolerance matches fail explicitly.
`observed_at_local` is for presentation and calendar attributes; UTC
`observed_at` remains the identity and matching basis.

## Local equivalent

For local development, run the complete coordinator:

```powershell
uv run python scripts/run_pipeline.py
```

It performs ingestion, Raw quality checks, incremental Raw-to-Silver,
Silver-to-Gold rebuild, and local completion-state update. To process
existing local Raw data without ingestion or the coordinator's Raw quality
stage:

```powershell
uv run python scripts/transform_incremental.py
```

These commands use local directories configured in `bike_data.config`; they
do not access OneLake.

## Guarantees and limitations

- Replaying an identical Bronze identity and payload is idempotent.
- Conflicting payload content under an existing identity fails explicitly.
- Silver writes are staged, and the snapshot manifest is written after the
  affected Silver tables are committed.
- Gold is rebuilt as a complete projection from Silver on each run.
- The Fabric notebook does not run the local `inspect_raw_directory` stage.
- Bronze, Silver, Gold, and the manifest are stored in the Lakehouse, but the
  repository does not configure backup, retention, or recovery automation.

See [the architecture](ARCHITECTURE.md) and
[orchestration details](ORCHESTRATION.md).
