# CyberWatch Data Dictionary & Schema Specification

This document provides the canonical schema definitions, field metadata, data types, and feature selection boundaries for the CIC-IDS2017 intrusion detection benchmark dataset.

---

## 1. Non-Feature Identifier Columns (Excluded from Machine Learning)

These fields represent connection metadata, addressing, or target ground truth. They are **strictly forbidden** from being assembled into machine learning feature vectors to prevent data leakage and trivial memorization.

| Canonical Name | Raw CIC-IDS2017 Name | Data Type | Description | Exclusion Reason |
|---|---|---|---|---|
| `flow_id` | ` Flow ID` | String | Unique flow identifier (5-tuple string) | Arbitrary string identifier |
| `src_ip` | ` Source IP` | String | Source IPv4 address | Memorization of attacker IP / overfitting |
| `src_port` | ` Source Port` | Integer | Source port number (1-65535) | Ephemeral client port noise |
| `dst_ip` | ` Destination IP` | String | Destination IPv4 address | Target infrastructure artifact |
| `dst_port` | ` Destination Port` | Integer | Destination service port | Target service bias (e.g. port 21/22/80) |
| `protocol` | ` Protocol` | Integer | IANA protocol number (6=TCP, 17=UDP, 1=ICMP) | Transport selector (used for grouping) |
| `timestamp` | ` Timestamp` | String / Timestamp | Event timestamp in ISO 8601 or CIC format | Temporal ordering indicator |
| `label` | ` Label` | String | Ground-truth attack or benign classification | **Target label (forbidden in features)** |
| `raw_label` | N/A | String | Preserved original raw label string | Ground-truth target |
| `attack_category` | N/A | String | Normalized attack family (DoS, DDoS, etc.) | Ground-truth target |
| `is_malicious` | N/A | Boolean | Binary indicator (`True` if attack, `False` if benign) | Ground-truth target |

---

## 2. Numeric Flow Features (Eligible for ML VectorAssembler)

The following statistical and behavioral flow traits are assembled into dense feature vectors for model training and inference.

| Field Name | Description | Range / Unit | Normalization Applied |
|---|---|---|---|
| `flow_duration` | Total duration of the bi-directional flow | Microseconds (μs) | StandardScaler (withStd=True) |
| `total_fwd_packets` | Count of packets sent in forward direction | Non-negative integer | StandardScaler |
| `total_bwd_packets` | Count of packets received in backward direction | Non-negative integer | StandardScaler |
| `total_fwd_bytes` | Total byte volume transmitted forward | Non-negative bytes | StandardScaler |
| `total_bwd_bytes` | Total byte volume transmitted backward | Non-negative bytes | StandardScaler |
| `flow_bytes_per_sec` | Throughput in bytes per second | Float (Bytes/s) | Handled inf/nan, clipped to 1e12 |
| `flow_packets_per_sec`| Packet rate per second | Float (Packets/s) | Handled inf/nan, clipped to 1e12 |
| `syn_flag_count` | Number of packets with SYN flag set | Non-negative integer | VectorAssembler |
| `fin_flag_count` | Number of packets with FIN flag set | Non-negative integer | VectorAssembler |
| `rst_flag_count` | Number of packets with RST flag set | Non-negative integer | VectorAssembler |
| `psh_flag_count` | Number of packets with PSH flag set | Non-negative integer | VectorAssembler |
| `ack_flag_count` | Number of packets with ACK flag set | Non-negative integer | VectorAssembler |

---

## 3. Label Normalization Taxonomy

Raw CIC-IDS2017 labels are mapped to canonical categories to reduce noisy fine-grained classes while preserving distinct attack dynamics:

| Raw CIC-IDS2017 Label | Canonical Category | `is_malicious` | SOC Severity Level |
|---|---|---|---|
| `BENIGN` | Benign | `False` | INFO |
| `DoS Hulk` | DoS | `True` | HIGH |
| `DoS GoldenEye` | DoS | `True` | HIGH |
| `DoS slowloris` | DoS | `True` | HIGH |
| `DoS Slowhttptest` | DoS | `True` | HIGH |
| `DDoS` | DDoS | `True` | CRITICAL |
| `PortScan` | PortScan | `True` | MEDIUM |
| `FTP-Patator` | Brute Force | `True` | HIGH |
| `SSH-Patator` | Brute Force | `True` | HIGH |
| `Bot` | Bot | `True` | HIGH |
| `Web Attack – Brute Force` | Web Attack | `True` | HIGH |
| `Web Attack – XSS` | Web Attack | `True` | MEDIUM |
| `Web Attack – Sql Injection` | Web Attack | `True` | CRITICAL |
| `Infiltration` | Infiltration | `True` | CRITICAL |
| `Heartbleed` | Heartbleed | `True` | CRITICAL |
