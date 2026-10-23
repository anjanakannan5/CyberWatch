# CyberWatch — Real-Time Cyber Attack Detection and Anomaly Analytics

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.13-blue.svg)](https://www.python.org/)
[![Apache Spark](https://img.shields.io/badge/Apache%20Spark-3.5.3-orange.svg)](https://spark.apache.org/)
[![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-Distributed%20Streaming-black.svg)](https://kafka.apache.org/)
[![Apache HBase](https://img.shields.io/badge/Apache%20HBase-Wide--Column%20NoSQL-red.svg)](https://hbase.apache.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-In--Process%20OLAP-yellow.svg)](https://duckdb.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1.3-lightgrey.svg)](https://flask.palletsprojects.com/)
[![React](https://img.shields.io/badge/React-18%20%2B%20Vite-61dafb.svg)](https://react.dev/)
[![Tests](https://img.shields.io/badge/Tests-21%2F21%20Passed-brightgreen.svg)]()

> **Academic Project Deliverable**  
> **Course:** M.Sc. Software Systems — Semester V  
> **Subject:** Big Data and Modern Databases  
> **Department:** Department of Applied Mathematics and Computational Sciences  
> **Team Members:** Member 1 & Member 2  

---

## 1. Project Abstract

**CyberWatch** is an end-to-end distributed big-data platform designed for real-time cyber intrusion detection and forensic anomaly analytics. Built on the benchmark **CIC-IDS2017** dataset, CyberWatch demonstrates a modern big-data architecture: ingesting high-velocity network flow records, streaming telemetry through **Apache Kafka**, processing events using **Apache Spark (PySpark)** with sliding-window aggregations and **Spark MLlib** supervised classifiers, persisting operational records into **Apache HBase** wide-column tables with hotspot-preventing row keys, maintaining historical aggregations in a **DuckDB** analytical warehouse, and visualizing threat dynamics across 9 interactive views in a **React + Vite** SOC dashboard.

---

## 2. End-to-End System Architecture

```mermaid
flowchart TD
    subgraph Ingestion ["Data Ingestion Layer"]
        A["CIC-IDS2017 Benchmark Dataset<br/>(CSV / Alternative HuggingFace)"] --> C["Python Event Producer<br/>(scripts/replay_dataset.py)"]
        B["Synthetic Event Generator<br/>(Tagged is_synthetic=True)"] --> C
        C --> D["Apache Kafka Broker<br/>(Topic: cyberwatch-network-events)"]
    end

    subgraph Streaming ["Distributed Stream Analytics (Apache Spark)"]
        D --> E["PySpark Structured Streaming Consumer<br/>(JSON Parsing, Schema Enforcement)"]
        E --> F["Event-Time Watermark (10 min)<br/>5-Minute Sliding Windows"]
        F --> G["Spark SQL Window Aggregations<br/>(Flow Rates, Malicious %, Protocol Dist)"]
        E --> H["Spark MLlib Classifier<br/>(VectorAssembler + StandardScaler + RF)"]
        E --> I["Heuristic Anomaly Rules<br/>(Port Scans, Packet Floods, Aggressive Hosts)"]
    end

    subgraph Storage ["Dual Persistence Storage Layer"]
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

## 3. Technology Stack & Component Mapping

| Layer | Component | Version / Library | Architectural Role |
|---|---|---|---|
| **Language** | Python | 3.11 / 3.13 | Core processing, data engineering, APIs, ML pipelines |
| **Streaming** | Apache Kafka | 7.6.0 (cp-kafka) / kafka-python 2.0.2 | Event ingestion and decoupled message streaming |
| **Compute** | Apache Spark | PySpark 3.5.3 | Distributed RDD processing, SQL, and Structured Streaming |
| **ML Engine** | PySpark MLlib | `pyspark.ml` | VectorAssembler, StandardScaler, LogisticRegression, RandomForest |
| **Operational DB**| Apache HBase | 2.x / HappyBase 1.3.0 | Wide-column store with column families (`net`, `metrics`, `detect`) |
| **OLAP Warehouse**| DuckDB | 0.10.3 / 2.0.0 | Columnar historical analytics, aggregations, and reporting |
| **Archive** | Apache Parquet | PyArrow 17.0.0 / Snappy | Date-partitioned raw event retention (`date=YYYY-MM-DD`) |
| **Backend API** | Flask | Flask 3.1.3 + Flask-CORS 5.0.1 | REST API serving JSON endpoints |
| **Frontend** | React + Vite | React 18.3 + Vite 6 + Recharts | Dark cybersecurity SOC monitoring dashboard |
| **Testing** | Pytest | pytest 8.3 / pytest-cov | Automated test suite (21/21 passing tests) |
| **Infra** | Docker Compose | Compose v2 / Linux & Windows | Infrastructure orchestration for Kafka, Zookeeper, HBase |

---

## 4. Dataset Source & Attribution

- **Primary Benchmark Dataset:** [CIC-IDS2017 Dataset (Canadian Institute for Cybersecurity, UNB)](https://www.unb.ca/cic/datasets/ids-2017.html)  
  *Citation:* Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani, "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization", ICISSP 2018.
- **Alternative Mirror:** [HuggingFace CIC-IDS2017 Mirror](https://huggingface.co/datasets/muzom/CIC-IDS2017)
- **Local Dataset Directory:** `./data/CIC-IDS2017/` (Configurable via `DATASET_DIR`). Do not commit large CSVs to Git. Complete download instructions are available in `scripts/download_instructions.md`.

---

## 5. Prerequisites & Environment Setup

### Prerequisites
- Python 3.11+ (or Python 3.13)
- OpenJDK 8 or 17 (Java 8 is automatically configured by `cyberwatch.config`)
- Node.js v18+ and npm v9+

### Windows Setup
```powershell
# 1. Clone repository and navigate to root
cd c:\Users\KANNAN\OneDrive\Desktop\Anjana\CyberWatch

# 2. Install backend dependencies
pip install -r requirements.txt -r requirements-dev.txt

# Or use the pre-configured Python 3.11 virtual environment:
.\venv311\Scripts\activate

# 3. Install frontend dependencies
cd frontend
npm install
cd ..
```

---

## 6. Execution Commands

### 6.1 Seed Historical Analytical Store (Batch ETL)
Extracts records, standardizes schemas, evaluates anomaly rules, loads DuckDB, and writes Parquet archives:
```powershell
python scripts/run_batch_etl.py --source synthetic --max-records 1000
```

### 6.2 Train Spark MLlib Intrusion Detection Model
Trains Logistic Regression and Random Forest classifiers on Spark MLlib with anti-leakage train/test isolation:
```powershell
.\venv311\Scripts\python.exe scripts/train_model.py
```

### 6.3 Run Spark RDD Demonstration
Executes real RDD transformations (`parallelize`, `map`, `filter`, `flatMap`, `distinct`, `reduceByKey`, `sortBy`) and actions (`count`, `take`, `reduce`):
```powershell
.\venv311\Scripts\python.exe scripts/run_rdd_demo.py --records 200
```

### 6.4 Run Spark SQL Demonstration
Executes structured DataFrame operations and registers temporary SQL views:
```powershell
.\venv311\Scripts\python.exe scripts/run_spark_sql_demo.py
```

### 6.5 Run Event Replay / Synthetic Producer
Publishes network events to Kafka topic `cyberwatch-network-events`:
```powershell
# Synthetic event generator:
python scripts/generate_synthetic_events.py --count 500 --rate 25

# Or historical CSV replay:
python scripts/replay_dataset.py --dataset-dir ./data/CIC-IDS2017 --rate 50
```

---

## 7. Starting the Full Application

### One-Click Startup (Windows)
```powershell
.\scripts\start_services.ps1
```

### Manual Startup
**Terminal 1 — Flask REST API:**
```powershell
$env:PYTHONPATH = "src"
python -m cyberwatch.api.app --port 5000
```

**Terminal 2 — React Dashboard:**
```powershell
cd frontend
npm run dev
```

Open your browser to: **http://localhost:5173**

---

## 8. REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check endpoint |
| `GET` | `/api/overview` | Total flows, benign/malicious ratios, active alerts |
| `GET` | `/api/events` | Paginated flow records with filtering and sorting |
| `GET` | `/api/events/<event_id>` | Single event detailed forensics |
| `GET` | `/api/alerts` | Detected threats and anomaly triage list |
| `GET` | `/api/analytics/attacks` | Attack category breakdown and percentages |
| `GET` | `/api/analytics/protocols` | L4 protocol distribution and attack rates |
| `GET` | `/api/analytics/windows` | 5-minute sliding window time-series metrics |
| `GET` | `/api/ml/metrics` | Model comparison (LR vs RF), F1, ROC-AUC, confusion matrix |
| `GET` | `/api/services/status` | Honest live connectivity for Kafka, Spark, HBase, DuckDB |
| `POST`| `/api/simulation/start` | Start event replay / synthetic generator |
| `POST`| `/api/simulation/stop` | Stop running producer |
| `GET` | `/api/simulation/status` | Check producer process status |

---

## 9. Automated Testing & Verification

Run the test suite:
```powershell
python -m pytest tests/unit -v --tb=short
```

Run the end-to-end smoke test:
```powershell
python scripts/run_smoke_test.py
```

---

## 10. Requirement Traceability Matrix

See [`docs/requirements_traceability.md`](docs/requirements_traceability.md) for the complete 22-item professor requirement verification mapping.

---

## 11. Academic Limitations

1. **Dataset Static Distribution:** CIC-IDS2017 labels represent fixed attack tools from 2017. Real enterprise networks experience continual distribution shift.
2. **Supervised ML Blind Spots:** Classifiers detect variants of trained categories but are blind to novel zero-day techniques, motivating our complementary rule-based engine.
3. **Environment Adaptability:** If Apache HBase or Kafka is not started locally, CyberWatch provides transparent, prominently labeled fallback adapters ensuring the entire system remains testable and demonstrable.
