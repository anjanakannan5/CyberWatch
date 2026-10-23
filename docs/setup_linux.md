# CyberWatch Linux/macOS Setup Guide

---

## 1. Prerequisites

- Python 3.11+
- OpenJDK 8 or OpenJDK 17
- Node.js v18+ and npm v9+
- Docker & Docker Compose (optional for full Kafka/HBase containers)

---

## 2. Environment Setup

```bash
# Clone and enter directory
cd CyberWatch

# Create Python virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt -r requirements-dev.txt

# Frontend dependencies
cd frontend && npm install && cd ..
```

---

## 3. Seed Analytical Store (Batch ETL)

```bash
python scripts/run_batch_etl.py --source synthetic --max-records 1000
```

---

## 4. Run Machine Learning Training

```bash
python scripts/train_model.py
```

---

## 5. Run Spark Demos

```bash
# Spark RDD transformations and actions:
python scripts/run_rdd_demo.py --records 500

# Spark SQL views and analytical queries:
python scripts/run_spark_sql_demo.py
```

---

## 6. Starting Services

```bash
chmod +x scripts/start_services.sh scripts/stop_services.sh
./scripts/start_services.sh
```

Frontend UI will be live at: **http://localhost:5173**  
REST API will be live at: **http://localhost:5000**
