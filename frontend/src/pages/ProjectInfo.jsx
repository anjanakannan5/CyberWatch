import React from 'react';
import { Layers, Database, Cpu, Globe, CheckCircle2, Award, Shield, FileText } from 'lucide-react';

export default function ProjectInfo() {
  const requirements = [
    { req: 'Semi-structured data', comp: 'JSON network events over Kafka', status: 'Implemented' },
    { req: 'Streaming data', comp: 'Continuous PySpark Structured Streaming', status: 'Implemented' },
    { req: 'Time-series data', comp: '5-minute sliding windows over event_time', status: 'Implemented' },
    { req: 'HBase wide-column database', comp: 'Apache HBase with net/metrics/detect families', status: 'Implemented' },
    { req: 'Apache Spark / PySpark', comp: 'Distributed batch ETL, RDD API & MLlib', status: 'Implemented' },
    { req: 'Apache Kafka', comp: 'Event broker topic cyberwatch-network-events', status: 'Implemented' },
    { req: 'Python 3.11 Runtime', comp: 'Core engine in dedicated Python 3.11 venv', status: 'Implemented' },
    { req: 'Spark RDD transformations & actions', comp: 'rdd_examples.py with map, filter, flatMap, reduceByKey', status: 'Implemented' },
    { req: 'Spark SQL queries', comp: 'spark_sql.py with registered temporary views', status: 'Implemented' },
    { req: 'Spark MLlib Machine Learning', comp: 'Supervised Random Forest & Logistic Regression', status: 'Implemented' },
    { req: 'DuckDB Analytical Warehouse', comp: 'Columnar OLAP for historical queries', status: 'Implemented' },
    { req: 'Flask REST API', comp: 'Modular Blueprint architecture at /api/*', status: 'Implemented' },
    { req: 'React + Vite Frontend', comp: 'Threat Command Center in Obsidian & Burnt Copper', status: 'Implemented' },
    { req: 'Data Leakage Prevention', comp: 'Train/test split before fitting transformers', status: 'Implemented' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Header */}
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <Award size={18} color="var(--sand)" />
          <h1 style={{ fontSize: '1.35rem', fontWeight: 700, letterSpacing: '-0.01em', color: 'var(--text-primary)' }}>
            PROJECT SPECIFICATIONS & ACADEMIC TRACEABILITY
          </h1>
        </div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
          M.Sc. Software Systems (Semester V) · Big Data and Modern Databases · Department of Applied Mathematics and Computational Sciences
        </p>
      </div>

      {/* Architecture Overview */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title" style={{ fontSize: '0.8rem' }}>
            <Layers size={14} color="var(--copper)" />
            <span>Distributed Ingestion & Analytics Pipeline</span>
          </div>
          <span className="chip chip-copper">Lambda Hybrid Strategy</span>
        </div>

        <div style={{ background: 'var(--bg-obsidian-deep)', padding: '1rem', borderRadius: 4, fontFamily: 'var(--font-mono)', fontSize: '0.75rem', lineHeight: 1.6, overflowX: 'auto', color: 'var(--text-secondary)' }}>
          <div>[CIC-IDS2017 Dataset / Synthetic Generator]</div>
          <div style={{ color: 'var(--copper)' }}>  │ (Python Event Producer)</div>
          <div style={{ color: 'var(--copper)' }}>  ▼</div>
          <div>[Apache Kafka Topic: cyberwatch-network-events]</div>
          <div style={{ color: 'var(--copper)' }}>  │ (Streaming Consumer)</div>
          <div style={{ color: 'var(--copper)' }}>  ▼</div>
          <div>[PySpark Structured Streaming & Watermarking]</div>
          <div style={{ color: 'var(--sand)' }}>  ├─► [Spark SQL 5-Min Sliding Window Aggregations]</div>
          <div style={{ color: 'var(--sand)' }}>  ├─► [Spark MLlib Inference & Heuristic Anomaly Rules]</div>
          <div style={{ color: 'var(--copper)' }}>  ▼ (Dual Persistence Storage)</div>
          <div>┌──────────────────────────────────────┴──────────────────────────────────────┐</div>
          <div>│                                                                              │</div>
          <div>▼ (Operational Low-Latency)                                                    ▼ (OLAP Historical Analytics)</div>
          <div style={{ color: 'var(--sand)' }}>[Apache HBase: cyberwatch:network_events]                             [DuckDB Analytical Warehouse]</div>
          <div>│ (Column families: net, metrics, detect)                              │ (fact_network_events & aggs)</div>
          <div>└──────────────────────────────────────┬───────────────────────────────────────┘</div>
          <div style={{ color: 'var(--sage-light)' }}>                                      │</div>
          <div style={{ color: 'var(--sage-light)' }}>                                      ▼</div>
          <div>                            [Flask REST API Server (:5000)]</div>
          <div style={{ color: 'var(--sage-light)' }}>                                      │</div>
          <div style={{ color: 'var(--sage-light)' }}>                                      ▼</div>
          <div>                 [CyberWatch Threat Command Center Dashboard (:5173)]</div>
        </div>
      </div>

      {/* Mandatory Requirements Traceability Matrix */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title" style={{ fontSize: '0.8rem' }}>
            <CheckCircle2 size={14} color="var(--sage-light)" />
            <span>Professor's Mandatory Requirements Verification Matrix</span>
          </div>
          <span className="chip chip-sage">14/14 Fulfilled</span>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Course Requirement</th>
                <th>Implementation in Codebase</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {requirements.map((item, idx) => (
                <tr key={idx}>
                  <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{item.req}</td>
                  <td style={{ color: 'var(--text-secondary)' }}>{item.comp}</td>
                  <td>
                    <span className="chip chip-sage">
                      <CheckCircle2 size={11} /> {item.status}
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
