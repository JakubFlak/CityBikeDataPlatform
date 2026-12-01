# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "e2c7f187-48e5-40c7-bbe8-24659adbdd9e",
# META       "default_lakehouse_name": "lh_citybike",
# META       "default_lakehouse_workspace_id": "dff13992-dc91-47d2-a496-9e564a94a078",
# META       "known_lakehouses": [
# META         {
# META           "id": "e2c7f187-48e5-40c7-bbe8-24659adbdd9e"
# META         }
# META       ]
# META     }
# META   }
# META }

# CELL ********************

from pathlib import Path
from bike_data.gbfs import GBFSHTTPClient, GBFSIngestor
from bike_data.storage import RawSnapshotStore

BRONZE_ROOT = Path("/lakehouse/default/Files/bronze/gbfs")

ingestor = GBFSIngestor(
    client=GBFSHTTPClient(timeout=30),
    store=RawSnapshotStore(BRONZE_ROOT),
)

snapshots = ingestor.ingest_all()

print("=== INGESTION RESULT ===")
print(f"Feeds downloaded: {len(snapshots)}")

for path in snapshots:
    print(path.relative_to(BRONZE_ROOT))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

from pathlib import Path
from bike_data.incremental import incremental_raw_to_silver

BRONZE_ROOT = Path("/lakehouse/default/Files/bronze/gbfs")
SILVER_ROOT = Path("/lakehouse/default/Files/silver")
STATE_PATH = SILVER_ROOT / "_incremental_state.json"


def report_snapshot(path):
    print(f"Processing: {path.parent.parent.name} / {path.parent.name}")


silver_files = incremental_raw_to_silver(
    raw_root=BRONZE_ROOT,
    silver_root=SILVER_ROOT,
    state_path=STATE_PATH,
    on_snapshot=report_snapshot,
)

print("\n=== RAW TO SILVER RESULT ===")
for name, path in silver_files.items():
    print(f"{name}: {'OK' if path.exists() else 'MISSING'}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

from pathlib import Path
from bike_data.incremental import incremental_silver_to_gold

SILVER_ROOT = Path("/lakehouse/default/Files/silver")
GOLD_ROOT = Path("/lakehouse/default/Files/gold")

gold_files = incremental_silver_to_gold(
    silver_root=SILVER_ROOT,
    gold_root=GOLD_ROOT,
)

print("=== SILVER TO GOLD RESULT ===")
for name, path in gold_files.items():
    print(f"{name}: {'OK' if path.exists() else 'MISSING'}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
