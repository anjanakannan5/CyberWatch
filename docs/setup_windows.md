# CyberWatch Windows Setup & Deployment Guide

This guide describes how to configure, run, and demonstrate CyberWatch on a Windows workstation.

---

## 1. Prerequisites

- **Python:** Python 3.11+ (Python 3.11 or Python 3.13)
- **Java:** OpenJDK 8 or OpenJDK 17 (`JAVA_HOME` configuration handled automatically by `cyberwatch.config`)
- **Node.js:** Node v18+ and npm v9+ (Tested on Node v24.12.0)
- **Git:** Git for Windows (Tested on Git v2.53)

---

## 2. Installation & Python Environment

Open PowerShell in the project directory:

```powershell
cd c:\Users\KANNAN\OneDrive\Desktop\Anjana\CyberWatch

# Option A: Using the system Python installation
pip install -r requirements.txt -r requirements-dev.txt

# Option B: Using the dedicated Python 3.11 virtual environment
.\venv311\Scripts\activate
```

---

## 3. Seed Analytical Store (Batch ETL)

Populate DuckDB with initial baseline network events and evaluate anomaly rules:

```powershell
python scripts/run_batch_etl.py --source synthetic --max-records 1000
```

---

## 4. Run PySpark Machine Learning Training

Train both Logistic Regression and Random Forest models on Spark MLlib:

```powershell
# In PowerShell:
python scripts/train_model.py
```

This evaluates both classifiers, creates `models/metrics.json`, and saves the winning Random Forest PipelineModel into `models/cyberwatch_model/`.

---

## 5. Starting Services

### 5.1 One-Click Startup
```powershell
.\scripts\start_services.ps1
```
This launches the Flask REST API on port `5000` and the React frontend on port `5173`.

### 5.2 Manual Terminal Startup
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

## 6. Stopping Services

```powershell
.\scripts\stop_services.ps1
```
