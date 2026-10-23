# CyberWatch Machine Learning Methodology & Evaluation Guide

This document details the supervised machine learning pipeline, feature engineering decisions, evaluation strategy for imbalanced cyber telemetry, and known research limitations regarding distribution shift.

---

## 1. Feature Engineering & Selection

### Data Leakage Prevention
In intrusion detection, data leakage occurs when target or test information inadvertently influences preprocessing steps (e.g. computing standard scaling parameters or string indexer frequencies across the entire dataset prior to splitting).

CyberWatch enforces strict train/test isolation:
1. **Split First:** The dataset is split into 80% train and 20% test partitions using `randomSplit()` with a fixed seed.
2. **Fit on Train Only:** `VectorAssembler`, `StandardScaler`, and `StringIndexer` are fitted solely on the training partition (`train_df`).
3. **Transform Both:** The fitted `PipelineModel` transforms both train and test partitions independently.

### Non-Feature Exclusion
The following features are strictly excluded from the `features` vector:
- Identifiers: `flow_id`
- IP Addresses: `src_ip`, `dst_ip` (prevents model from memorizing specific malicious hosts)
- Port Numbers: `src_port`, `dst_port` (prevents port-specific bias)
- Timestamps: `timestamp`, `event_time`
- Targets: `label`, `raw_label`, `attack_category`, `is_malicious`, `label_encoded`

---

## 2. Model Selection Rationale

CyberWatch trains and compares two distinct Spark MLlib classification paradigms:

1. **Logistic Regression (`LogisticRegression`):**
   - Linear classification baseline with L2 regularization ($\lambda = 0.01$).
   - Fast inference, highly interpretable coefficients.
   - Evaluates whether network flow threats are linearly separable in standardized feature space.

2. **Random Forest (`RandomForestClassifier`):**
   - Nonlinear ensemble of 50 decision trees (`maxDepth = 8`, `seed = 42`).
   - Resilient to multicollinearity and disparate feature distributions.
   - Provides feature importance rankings via Gini impurity reduction.

---

## 3. Evaluation Strategy for Imbalanced Datasets

In intrusion detection telemetry, normal benign traffic represents between 70% and 85% of total volume, while specialized attacks (e.g. Heartbleed, Infiltration) represent fewer than 1%.

### Why Accuracy Alone is Insufficient
Consider a test set where 85% of flows are Benign and 15% are Attacks:
- A naive classifier that predicts `Benign` for every single flow achieves an **accuracy of 85.0%**.
- However, its **recall on malicious attacks is 0.0%**, failing completely in an operational SOC.

### Mandatory Evaluation Metrics
CyberWatch evaluates:
- **Precision:** $\frac{TP}{TP + FP}$ — Ensures alerts are actionable without overwhelming analysts with false alarms.
- **Recall:** $\frac{TP}{TP + FN}$ — Measures the fraction of actual cyber attacks successfully detected.
- **F1-Score:** $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$ — Harmonic mean balancing detection coverage with alert precision.
- **ROC-AUC:** Area under Receiver Operating Characteristic curve measuring discrimination threshold performance.
- **Confusion Matrix:** Multi-class cross-tabulation showing exact misclassification patterns across threat families.

---

## 4. Academic Limitations & Real-World Generalization

1. **CIC-IDS2017 Dataset Constraints:**  
   The benchmark dataset was generated in a controlled laboratory environment with predefined attack tools. Classifiers trained on this data learn the specific traffic signatures of those tools.
2. **Distribution Shift:**  
   In enterprise environments, normal background traffic shifts constantly due to software updates, new protocols, and user behaviors. A model trained on 2017 telemetry will exhibit performance degradation over time without continual retraining.
3. **Zero-Day Attacks:**  
   Supervised models can only detect attack patterns similar to those in their training distribution. Novel zero-day attacks often evade supervised classifiers. This limitation directly motivates CyberWatch's **hybrid architecture**, where supervised ML is complemented by **heuristic anomaly rules** (e.g. port scan fan-out, packet flood thresholds).
