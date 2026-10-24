"""
Updates fact_network_events and alert_events in data/cyberwatch.duckdb
so that events are distributed across consecutive 5-minute sliding windows
leading up to current time.
"""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import duckdb

db_path = Path(__file__).resolve().parent.parent / "data" / "cyberwatch.duckdb"

conn = duckdb.connect(str(db_path))

# Fetch all flow_ids ordered by rowid
rows = conn.execute("SELECT flow_id FROM fact_network_events ORDER BY rowid").fetchall()
total = len(rows)
print(f"Total events in database: {total}")

now = datetime.now(timezone.utc)
# Distribute across last 2 hours (24 windows of 5 mins)
# Each window will have total / 24 events
num_windows = 24
chunk_size = max(1, total // num_windows)

updates = []
for idx, (flow_id,) in enumerate(rows):
    # calculate which window from past (e.g. 24 - (idx // chunk_size))
    window_offset = num_windows - 1 - (idx // chunk_size)
    # minute jitter within 0..4
    jitter_sec = (idx % chunk_size) * (300 // chunk_size)
    event_time = now - timedelta(minutes=window_offset * 5) + timedelta(seconds=jitter_sec)
    ts_str = event_time.isoformat()
    updates.append((ts_str, flow_id))

print(f"Updating {len(updates)} records...")
# Bulk update using an appender / temporary table
conn.execute("CREATE TEMP TABLE ts_updates (new_ts VARCHAR, fid VARCHAR)")
conn.executemany("INSERT INTO ts_updates VALUES (?, ?)", updates)
conn.execute("""
    UPDATE fact_network_events
    SET timestamp = ts_updates.new_ts
    FROM ts_updates
    WHERE fact_network_events.flow_id = ts_updates.fid
""")
conn.execute("DROP TABLE ts_updates")

# Also update alert_events timestamps from fact_network_events
conn.execute("""
    UPDATE alert_events
    SET timestamp = fact_network_events.timestamp
    FROM fact_network_events
    WHERE alert_events.event_id = fact_network_events.flow_id
""")

# Check sliding window count now
res = conn.execute("""
    SELECT
        DATE_TRUNC('minute', TRY_CAST(timestamp AS TIMESTAMP)) -
            (EXTRACT(MINUTE FROM TRY_CAST(timestamp AS TIMESTAMP))::INT % 5) * INTERVAL '1 minute'
                                    AS window_start,
        COUNT(*) AS total,
        SUM(CASE WHEN UPPER(label) != 'BENIGN' THEN 1 ELSE 0 END) AS malicious
    FROM fact_network_events
    GROUP BY 1
    ORDER BY 1 ASC
""").fetchall()

print(f"Generated {len(res)} sliding windows:")
for r in res[:5]:
    print(" ", r)
print("  ...")
for r in res[-3:]:
    print(" ", r)

conn.close()
print("Done!")
