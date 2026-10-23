# CyberWatch Architecture & System Design

**Project Title:** CyberWatch – Real-Time Cyber Attack Detection and Anomaly Analytics  
**Academic Program:** M.Sc. Software Systems (Semester V)  
**Subject:** Big Data and Modern Databases  
**Department:** Department of Applied Mathematics and Computational Sciences  

---

## 1. Executive Summary & Objective

CyberWatch is an enterprise-grade big-data cybersecurity platform engineered to ingest high-throughput network flow telemetry, detect adversarial behaviors using distributed stream processing and machine learning, and persist forensic evidence across operational wide-column and analytical OLAP stores.

The project models the classic intrusion detection benchmark dataset **CIC-IDS2017**, while providing real-time streaming ingestion via Apache Kafka, distributed window aggregations and feature assembly via Apache Spark (PySpark), operational wide-column persistence via Apache HBase, historical OLAP reporting via DuckDB, a REST API via Flask, and an interactive Security Operations Center (SOC) dashboard built with React and Vite.

---

## 2. End-to-End Pipeline Architecture

```mermaid
flowchart TD
    subgraph Ingestion ["Data Ingestion Layer"]
        A["CIC-IDS2017 Dataset<br/>(CSV / HuggingFace)"] --> C["Python Event Producer<br/>(scripts/replay_dataset.py)"]
        B["Synthetic Event Generator<br/>(Tagged is_synthetic=True)"] --> C
        C --> D["Apache Kafka Broker<br/>(Topic: cyberwatch-network-events)"]
    end

    subgraph Streaming ["Distributed Stream Analytics (Apache Spark)"]
        D --> E["PySpark Structured Streaming<br/>(JSON Parsing, Schema Enforcement)"]
        E --> F["Event-Time Watermark (10 min)<br/>5-Minute Sliding Windows"]
        F --> G["Spark SQL Window Aggregates<br/>(Flow Rates, Malicious %, Protocol Dist)"]
        E --> H["Spark MLlib Classifier<br/>(VectorAssembler + StandardScaler + RF)"]
        E --> I["Heuristic Anomaly Rules<br/>(Port Scans, Packet Floods, Aggressive Hosts)"]
    end

    subgraph Storage ["Dual Storage Architecture"]
        G --> J["DuckDB Analytical Warehouse<br/>(agg_window_metrics, historical OLAP)"]
        H --> K["Apache HBase Wide-Column Store<br/>(Table: cyberwatch:network_events)<br/>Families: net, metrics, detect"]
        I --> K
        H --> L["DuckDB Threat Alerts<br/>(Table: alert_events)"]
        I --> L
        E -.-> M["Parquet Date-Partitioned Archive<br/>(data/archive/date=YYYY-MM-DD/)"]
        M -.-> N["Batch ETL Pipeline<br/>(scripts/run_batch_etl.py)"]
        N -.-> J
    end

    subgraph Presentation ["Presentation & Serving Layer"]
        K --> O["Flask REST API Server (:5000)<br/>(/api/overview, /api/events, /api/ml/metrics)"]
        J --> O
        L --> O
        O --> P["React + Vite SOC Dashboard (:5173)<br/>(Dark Cybersecurity SOC UI, Recharts)"]
    end
```

---

## 3. Component Responsibilities

| Component | Technology | Primary Responsibility |
|---|---|---|
| **Event Producer** | Python / Kafka Producer | Ingests raw CIC-IDS2017 CSV flow records or generates synthetic events with explicit `is_synthetic` flags; pushes JSON events to Kafka at configurable rates. |
| **Message Broker** | Apache Kafka | Decouples telemetry producers from consumers; retains high-volume events in topic `cyberwatch-network-events`. |
| **Streaming Engine** | PySpark Structured Streaming | Consumes events in micro-batches, validates schemas, enforces watermarks, and computes 5-minute sliding window metrics. |
| **Machine Learning** | PySpark MLlib | Supervised binary and multiclass classification (Logistic Regression and Random Forest) evaluating flow features. |
| **Anomaly Engine** | Python / Spark SQL | Detects port scanning, high packet rates, and volume anomalies; generates `RULE_` prefixed alerts. |
| **Operational Store** | Apache HBase | Wide-column NoSQL database storing raw flow details with column families (`net`, `metrics`, `detect`) and hotspot-preventing row keys. |
| **Analytical Warehouse**| DuckDB | Embedded columnar OLAP database providing sub-second analytical aggregations, daily trends, and historical reports. |
| **Archival Layer** | Apache Parquet | Snappy-compressed, columnar archival files partitioned by date (`date=YYYY-MM-DD`). |
| **Batch ETL** | Python / PySpark | Offline reprocessing pipeline extracting Parquet/CSV archives, cleaning, and materializing analytical aggregates in DuckDB. |
| **REST API** | Flask 3.1 + Flask-CORS | Exposes clean, validated JSON endpoints for frontend visualization; coordinates services without leaking direct database access. |
| **Interactive UI** | React 18 + Vite + Recharts | Dark SOC-themed monitoring dashboard providing 9 views: Overview, Live Traffic, Threats, Windows, ML, Reports, Events, Status, and About. |
