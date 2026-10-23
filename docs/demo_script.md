# CyberWatch Academic Evaluation & Viva Demo Script

Use this step-by-step walkthrough to demonstrate all project deliverables to the course professor and evaluators.

---

## 1. Environment & Architecture Overview (2 Minutes)

1. Open the project root in VS Code / Terminal:
   ```powershell
   cd c:\Users\KANNAN\OneDrive\Desktop\Anjana\CyberWatch
   ```
2. Explain the dual-persistence architecture:
   - **Kafka** decouples network ingestion.
   - **Apache Spark** operates on streaming micro-batches, watermarks, and sliding windows.
   - **Apache HBase** serves as the operational wide-column database for fast row-key lookups.
   - **DuckDB** serves as the in-process columnar analytical warehouse for historical aggregations and reporting.
   - **Flask** provides the REST API.
   - **React + Vite** provides the SOC monitoring dashboard.

---

## 2. Requirement Traceability Matrix (1 Minute)

1. Open `docs/requirements_traceability.md`.
2. Walk the professor through the table matching all 22 required concepts (Semi-structured, Streaming, Time-series, HBase, Spark RDD transformations/actions, Spark SQL, Spark MLlib, ETL, Anti-leakage, etc.).

---

## 3. Spark RDD Operations Demonstration (3 Minutes)

Run the dedicated RDD script:
```powershell
.\venv311\Scripts\python.exe scripts/run_rdd_demo.py --records 200
```
**Key points to explain to the professor:**
- **Transformations (Lazy):** `map()` computes byte ratios; `filter()` discards benign flows; `flatMap()` unpacks ingress/egress endpoint pairs; `reduceByKey()` counts attacks by label; `sortBy()` orders by volume.
- **Actions (Triggers DAG execution):** `count()` returns total elements; `take(5)` returns samples; `reduce()` sums aggregate throughput.
- Emphasize that these execute through a **real SparkContext** on Apache Spark 3.5.

---

## 4. Spark SQL Analytical Demonstration (2 Minutes)

Run the Spark SQL script:
```powershell
.\venv311\Scripts\python.exe scripts/run_spark_sql_demo.py
```
**Key points to explain:**
- Schema enforcement using `StructType`.
- Registration of temporary views (`network_events`, `malicious_events`).
- Analytical SQL queries demonstrating aggregation, filtering, group by, protocol CASE WHEN logic, and suspicious host ranking.

---

## 5. Machine Learning Pipeline & Anti-Leakage (3 Minutes)

Run the model training script:
```powershell
.\venv311\Scripts\python.exe scripts/train_model.py
```
**Key points to explain:**
- Train/Test split is executed **strictly before** `VectorAssembler` and `StandardScaler` to prevent statistical data leakage.
- Non-feature identifiers (Flow ID, IPs, Ports, Timestamps, Labels) are strictly excluded from feature inputs.
- Compares **Logistic Regression** and **Random Forest**.
- Explains why **Accuracy alone is misleading** in cybersecurity due to class imbalance, demonstrating Precision, Recall, F1-Score, and ROC-AUC.
- Shows saved `models/cyberwatch_model` and `models/metrics.json`.

---

## 6. Batch ETL & DuckDB Analytics (2 Minutes)

Run the batch ETL pipeline:
```powershell
python scripts/run_batch_etl.py --source synthetic --max-records 1000
```
- Ingests 1,000 records into DuckDB fact tables.
- Evaluates heuristic anomaly rules (port scans, packet floods).
- Generates threat alerts.
- Archives raw data to date-partitioned Parquet files (`data/archive/date=YYYY-MM-DD/`).

---

## 7. Interactive SOC Dashboard Walkthrough (3 Minutes)

1. Launch services:
   ```powershell
   .\scripts\start_services.ps1
   ```
2. Open browser to **http://localhost:5173**.
3. Walk through the 9 pages:
   - **Overview:** KPI cards, Attack Class Pie, Threat Category Bar chart.
   - **Live Traffic:** Real-time stream table, protocol distribution, simulation controls.
   - **Threat Detection:** Triage table distinguishing `ML_` predictions from `RULE_` anomaly alerts.
   - **5-Min Analytics:** Sliding-window charts over `event_time`.
   - **Machine Learning:** Model comparison table (LR vs RF), confusion matrix, feature importance ranking.
   - **Historical Reports:** Audit tables with CSV and Parquet export buttons.
   - **Event Explorer:** Paginated inspection with clickable modal forensics.
   - **System Status:** Honest health status for Kafka, Spark, HBase, DuckDB, API.
   - **Project Info:** Visual architecture and requirement coverage matrix.
