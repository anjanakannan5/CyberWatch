# Apache HBase Wide-Column Schema Design & Storage Architecture

**Database:** Apache HBase  
**Table:** `cyberwatch:network_events`  
**Interface:** HBase Thrift (Port 9090) via HappyBase / REST API  

---

## 1. Column Family Architecture

In Apache HBase, columns within the same column family are stored in dedicated HFiles (LSM-trees) on the underlying distributed file system. CyberWatch organizes network events into three logically segregated column families:

```
Table: cyberwatch:network_events
├── Family: net (Network Connection Layer)
│   ├── net:src_ip
│   ├── net:dst_ip
│   ├── net:src_port
│   ├── net:dst_port
│   ├── net:protocol
│   └── net:flow_timestamp
│
├── Family: metrics (Flow Performance & Volume)
│   ├── metrics:flow_duration
│   ├── metrics:total_fwd_packets
│   ├── metrics:total_bwd_packets
│   ├── metrics:total_fwd_bytes
│   ├── metrics:total_bwd_bytes
│   ├── metrics:flow_bytes_per_sec
│   └── metrics:flow_packets_per_sec
│
└── Family: detect (Intrusion Detection & Triage)
    ├── detect:label
    ├── detect:is_malicious
    ├── detect:predicted_class
    ├── detect:confidence
    ├── detect:anomaly_flags
    └── detect:alert_severity
```

---

## 2. Row Key Architecture & Hotspotting Prevention

### The Hotspotting Anti-Pattern
In standard high-throughput event logging, developers often choose a monotonic timestamp as the primary key:
$$\text{RowKey}_{\text{bad}} = \text{timestamp} + \text{flow\_id}$$
Because HBase lexicographically sorts row keys into contiguous regions assigned to RegionServers, all concurrent incoming writes hit the single RegionServer managing the tail region. This causes:
1. Massive write degradation (CPU & I/O saturation on one node).
2. Idle worker nodes across the remainder of the cluster.
3. Region server timeouts and split stalls.

### The CyberWatch Solution
CyberWatch engineers the row key using a three-tier composite structure:
$$\text{RowKey} = \{\text{reversed\_timestamp\_bucket}\}\_\{\text{src\_ip\_salt}\}\_\{\text{flow\_uuid}\}$$

1. **Reversed Timestamp Bucket:**  
   $$\text{reversed\_bucket} = \text{MAX\_TIMESTAMP} - \text{event\_epoch\_seconds}$$  
   Lexicographically, subtracting from a fixed upper bound ($4,102,444,800 \approx \text{Year } 2100$) inverts sorting order so recent events naturally sort to the beginning of the table. This allows efficient bounded range scans of the latest events without scanning the full table.
2. **Source IP Salt:**  
   A 4-character hex hash prefix derived from MD5(src_ip). This uniformly spreads concurrent events across region server split boundaries even when events share identical timestamps.
3. **Flow UUID:**  
   Guarantees collision-free row uniqueness.

---

## 3. Comparison: HBase vs. DuckDB

| Metric / Dimension | Apache HBase | DuckDB |
|---|---|---|
| **Data Model** | Wide-Column NoSQL | Columnar Relational OLAP |
| **Primary Use Case** | Operational low-latency row lookups & recent slice scans | Multi-dimensional aggregation, group-by queries & reports |
| **Lookup Latency** | Sub-millisecond point lookups by row key | Query-based vectorized execution |
| **Write Model** | Distributed log-structured merge-tree (LSM) | Append-only / Parquet batch ingestion |
| **Query Language** | Get / Scan / Filter API | ANSI SQL with window functions |
| **Role in CyberWatch** | Real-time event inspection & forensic store | Historical analytics, trend dashboards & KPI reporting |

---

## 4. Development Fallback Architecture

If an Apache HBase cluster is unavailable on the local development workstation, CyberWatch provides an active, honest fallback adapter:
- **Class:** `FallbackHBaseClient` in `src/cyberwatch/storage/hbase_client.py`
- **Behavior:** Stores records in an in-memory dictionary preserving the identical table and family structure.
- **Academic Transparency:** Explicitly logs `[HBASE FALLBACK]` warnings and returns `is_fallback_mode() = True`. Both the REST API `/api/services/status` and the React frontend dashboard prominently display a warning tag indicating that the operational store is operating in fallback mode.
