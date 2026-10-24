import React from 'react';
import { X, Award, CheckCircle2, Layers, Database, Cpu, Globe, BookOpen } from 'lucide-react';

export default function AboutModal({ isOpen, onClose }) {
  if (!isOpen) return null;

  const requirements = [
    { req: 'Semi-structured data', comp: 'JSON network events over Kafka', status: 'Verified' },
    { req: 'Streaming data ingestion', comp: 'Continuous PySpark Structured Streaming', status: 'Verified' },
    { req: 'Time-series analytics', comp: '5-minute sliding windows over event_time', status: 'Verified' },
    { req: 'HBase wide-column storage', comp: 'HappyBase client with net/metrics/detect families', status: 'Verified' },
    { req: 'Apache Spark / PySpark', comp: 'Distributed batch ETL, RDD API & MLlib', status: 'Verified' },
    { req: 'Apache Kafka', comp: 'Event broker topic cyberwatch-network-events', status: 'Verified' },
    { req: 'Python 3.11 Runtime', comp: 'Execution engine in dedicated venv311', status: 'Verified' },
    { req: 'Spark RDD transformations & actions', comp: 'rdd_examples.py with map, filter, flatMap, reduceByKey', status: 'Verified' },
    { req: 'Spark SQL queries', comp: 'spark_sql.py with registered temporary views', status: 'Verified' },
    { req: 'Spark MLlib Machine Learning', comp: 'Supervised Random Forest & Logistic Regression', status: 'Verified' },
    { req: 'DuckDB Analytical Warehouse', comp: 'Columnar OLAP for historical queries', status: 'Verified' },
    { req: 'Flask REST API', comp: 'Modular Blueprint architecture at /api/*', status: 'Verified' },
    { req: 'React + Vite Frontend', comp: 'Threat Command Center in Obsidian & Burnt Copper', status: 'Verified' },
    { req: 'Anti-Leakage Preprocessing', comp: 'Train/test split before fitting transformers', status: 'Verified' },
  ];

  return (
    <div className="drawer-backdrop" onClick={onClose} style={{ alignItems: 'center', justifyContent: 'center' }}>
      <div
        className="panel"
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 720,
          maxWidth: '92vw',
          maxHeight: '88vh',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: '0 12px 40px rgba(0,0,0,0.6)',
          border: '1px solid var(--border-default)',
        }}
      >
        {/* Modal Header */}
        <div className="panel-header" style={{ marginBottom: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <Award size={18} color="var(--sand)" />
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.95rem', color: 'var(--text-primary)' }}>
                Academic Project Specification & Traceability
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                M.Sc. Software Systems (Semester V) · Big Data & Modern Databases
              </div>
            </div>
          </div>
          <button className="btn-ghost" onClick={onClose} style={{ padding: '0.25rem' }}>
            <X size={18} />
          </button>
        </div>

        {/* Modal Content */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '1.25rem 0' }}>
          {/* Department Metadata */}
          <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.85rem 1rem', borderRadius: 4, marginBottom: '1.25rem', border: '1px solid var(--border-subtle)', fontSize: '0.78rem', lineHeight: 1.6 }}>
            <div><strong>Department:</strong> Applied Mathematics and Computational Sciences</div>
            <div><strong>Project:</strong> CyberWatch – Real-Time Cyber Attack Detection and Anomaly Analytics</div>
            <div><strong>Principal Dataset:</strong> CIC-IDS2017 (Canadian Institute for Cybersecurity)</div>
            <div><strong>Core Stack:</strong> Apache Kafka · Apache Spark · Apache HBase · DuckDB · Flask · React</div>
          </div>

          {/* Requirements Checklist */}
          <div style={{ fontWeight: 600, fontSize: '0.82rem', color: 'var(--sand)', marginBottom: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
            Mandatory Requirement Traceability Matrix
          </div>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Course Requirement</th>
                  <th>Implementation Component</th>
                  <th>State</th>
                </tr>
              </thead>
              <tbody>
                {requirements.map((r, idx) => (
                  <tr key={idx}>
                    <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{r.req}</td>
                    <td style={{ color: 'var(--text-secondary)' }}>{r.comp}</td>
                    <td>
                      <span className="chip chip-sage">
                        <CheckCircle2 size={11} /> {r.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Modal Footer */}
        <div style={{ display: 'flex', justifyContent: 'flex-end', paddingTop: '0.85rem', borderTop: '1px solid var(--border-subtle)' }}>
          <button className="btn-primary" onClick={onClose}>
            Close Specifications
          </button>
        </div>
      </div>
    </div>
  );
}
