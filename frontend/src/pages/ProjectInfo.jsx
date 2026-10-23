import React from 'react';
import { Layers, Database, Cpu, Globe, CheckCircle2, Award } from 'lucide-react';

export default function ProjectInfo() {
  const requirements = [
    { req: 'Semi-structured data', comp: 'JSON network events over Kafka', status: 'Implemented' },
    { req: 'Streaming data', comp: 'Continuous PySpark Structured Streaming', status: 'Implemented' },
    { req: 'Time-series data', comp: '5-minute sliding windows over event_time', status: 'Implemented' },
    { req: 'HBase wide-column database', comp: 'Apache HBase with net/metrics/detect families', status: 'Implemented' },
    { req: 'Apache Spark / PySpark', comp: 'Distributed batch ETL, RDD API & MLlib', status: 'Implemented' },
    { req: 'Apache Kafka', comp: 'Event broker topic cyberwatch-network-events', status: 'Implemented' },
    { req: 'Python 3.11+', comp: 'Core engine implementation in Python 3.13', status: 'Implemented' },
    { req: 'Spark RDD transformations & actions', comp: 'rdd_examples.py with map, filter, flatMap, reduceByKey', status: 'Implemented' },
    { req: 'Spark SQL queries', comp: 'spark_sql.py with registered temporary views', status: 'Implemented' },
    { req: 'Spark MLlib Machine Learning', comp: 'Supervised Random Forest & Logistic Regression', status: 'Implemented' },
    { req: 'DuckDB Analytical Warehouse', comp: 'Columnar OLAP for historical queries', status: 'Implemented' },
    { req: 'Flask REST API', comp: 'Modular Blueprint architecture at /api/*', status: 'Implemented' },
    { req: 'React + Vite Frontend', comp: 'Dark SOC interactive dashboard with Recharts', status: 'Implemented' },
    { req: 'Data Leakage Prevention', comp: 'Train/test split before fitting transformers', status: 'Implemented' },
  ];

  return (
    <div>
      <div style={{ marginBottom: '1.5rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Project Architecture & Academic Specifications</h1>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
          M.Sc. Software Systems (Semester V) · Big Data and Modern Databases · Department of Applied Mathematics and Computational Sciences
        </p>
      </div>

      {/* Architecture Overview */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <div className="card-header">
          <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Layers size={18} color="var(--accent-blue)" /> End-to-End Data Pipeline Architecture
          </div>
        </div>

        <div style={{ background: 'var(--bg-secondary)', padding: '1.25rem', borderRadius: 8, fontFamily: 'var(--font-mono)', fontSize: '0.8rem', lineHeight: 1.6, overflowX: 'auto' }}>
          <div>[CIC-IDS2017 Dataset / Synthetic Generator]</div>
          <div style={{ color: 'var(--accent-blue)' }}>  │ (Python Event Producer)</div>
          <div style={{ color: 'var(--accent-blue)' }}>  ▼</div>
          <div>[Apache Kafka Topic: cyberwatch-network-events]</div>
          <div style={{ color: 'var(--accent-blue)' }}>  │ (Streaming Consumer)</div>
          <div style={{ color: 'var(--accent-blue)' }}>  ▼</div>
          <div>[PySpark Structured Streaming & Watermarking]</div>
          <div style={{ color: 'var(--accent-blue)' }}>  ├─► [Spark SQL 5-Min Sliding Window Aggregations]</div>
          <div style={{ color: 'var(--accent-blue)' }}>  ├─► [Spark MLlib Inference & Heuristic Anomaly Rules]</div>
          <div style={{ color: 'var(--accent-blue)' }}>  ▼ (Dual Persistence Storage)</div>
          <div>┌──────────────────────────────────────┴──────────────────────────────────────┐</div>
          <div>│                                                                              │</div>
          <div>▼ (Operational Low-Latency)                                                    ▼ (OLAP Historical Analytics)</div>
          <div>[Apache HBase: cyberwatch:network_events]                             [DuckDB Analytical Warehouse]</div>
          <div>│ (Column families: net, metrics, detect)                              │ (fact_network_events & aggs)</div>
          <div>└──────────────────────────────────────┬───────────────────────────────────────┘</div>
          <div style={{ color: 'var(--accent-blue)' }}>                                      │</div>
          <div style={{ color: 'var(--accent-blue)' }}>                                      ▼</div>
          <div>                            [Flask REST API Server (:5000)]</div>
          <div style={{ color: 'var(--accent-blue)' }}>                                      │</div>
          <div style={{ color: 'var(--accent-blue)' }}>                                      ▼</div>
          <div>                       [React + Vite SOC Dashboard (:5173)]</div>
        </div>
      </div>

      {/* Traceability Grid */}
      <div className="card">
        <div className="card-header">
          <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Award size={18} color="var(--accent-green)" /> Professor Requirements Traceability Matrix
          </div>
          <span className="badge badge-green">14 / 14 Verified</span>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Requirement</th>
                <th>Implementation Module</th>
                <th>Verification Status</th>
              </tr>
            </thead>
            <tbody>
              {requirements.map((item, idx) => (
                <tr key={idx}>
                  <td style={{ fontWeight: 600 }}>{item.req}</td>
                  <td style={{ color: 'var(--text-secondary)' }}>{item.comp}</td>
                  <td>
                    <span className="badge badge-green">
                      <CheckCircle2 size={12} /> {item.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
