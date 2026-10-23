import React from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import { BrainCircuit, CheckCircle2, AlertCircle, BarChart2 } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';

export default function MachineLearning() {
  const { data: mlData, loading, refetch } = useApi(() => cyberWatchApi.getMlMetrics());

  if (loading && !mlData) {
    return <div style={{ color: 'var(--text-muted)', padding: '2rem' }}>Loading model performance metrics...</div>;
  }

  const metrics = mlData || {};
  const isEmpty = metrics.empty_state || !metrics.model_comparison;

  const lr = metrics.logistic_regression || {};
  const rf = metrics.random_forest || {};
  const featureImportances = metrics.feature_importance || [];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Spark MLlib Model Evaluation</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
            Comparative evaluation of supervised classifiers trained on CIC-IDS2017 flow features
          </p>
        </div>
        <button className="btn-secondary" onClick={refetch}>Reload Metrics</button>
      </div>

      {isEmpty ? (
        <div className="card" style={{ borderLeft: '4px solid var(--accent-yellow)', background: 'rgba(245, 158, 11, 0.05)' }}>
          <div style={{ fontWeight: 600, color: 'var(--accent-yellow)', marginBottom: '0.5rem' }}>Model Artifacts Pending Training</div>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            To train both Logistic Regression and Random Forest models on PySpark MLlib and persist real evaluation metrics, execute:
          </p>
          <pre style={{ background: 'var(--bg-secondary)', padding: '0.75rem', borderRadius: 6, margin: '0.75rem 0', fontFamily: 'var(--font-mono)', fontSize: '0.8rem' }}>
            python scripts/train_model.py
          </pre>
        </div>
      ) : (
        <>
          {/* Class Imbalance Academic Rationale Banner */}
          <div className="card" style={{ marginBottom: '1.5rem', background: 'var(--bg-secondary)', borderLeft: '4px solid var(--accent-violet)' }}>
            <div style={{ fontWeight: 600, color: 'var(--accent-violet)', marginBottom: '0.25rem' }}>
              Academic Methodology: Class Imbalance & Evaluation Rigor
            </div>
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              {metrics.logistic_regression?.imbalance_rationale ||
                "In intrusion detection datasets like CIC-IDS2017, benign flows comprise 70-85% of traffic. A naive model predicting 'BENIGN' for all flows achieves 80% accuracy but detects 0% of attacks. Therefore, Precision, Recall, F1-Score, and per-class recall on minority attack classes are mandatory."}
            </div>
          </div>

          {/* Model Comparison Table */}
          <div className="card" style={{ marginBottom: '1.5rem' }}>
            <div className="card-header">
              <div style={{ fontWeight: 600 }}>Supervised Model Head-to-Head Comparison</div>
              <span className="badge badge-green">Recommended: Random Forest</span>
            </div>

            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Model Name</th>
                    <th>Algorithm Type</th>
                    <th>Accuracy</th>
                    <th>F1-Score</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>ROC-AUC</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td style={{ fontWeight: 600 }}>Logistic Regression</td>
                    <td style={{ color: 'var(--text-muted)' }}>Linear Decision Boundary (L2 Reg)</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{((lr.accuracy || 0) * 100).toFixed(2)}%</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--accent-blue)' }}>
                      {(lr.f1_score || 0).toFixed(4)}
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{(lr.precision || 0).toFixed(4)}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{(lr.recall || 0).toFixed(4)}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{(lr.roc_auc || 0).toFixed(4)}</td>
                  </tr>
                  <tr style={{ backgroundColor: 'rgba(14, 165, 233, 0.05)' }}>
                    <td style={{ fontWeight: 600, color: 'var(--accent-blue)' }}>Random Forest Classifier</td>
                    <td style={{ color: 'var(--text-muted)' }}>Nonlinear Decision Tree Ensemble (50 Trees)</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{((rf.accuracy || 0) * 100).toFixed(2)}%</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--accent-green)' }}>
                      {(rf.f1_score || 0).toFixed(4)}
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{(rf.precision || 0).toFixed(4)}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{(rf.recall || 0).toFixed(4)}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{(rf.roc_auc || 0).toFixed(4)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* Grid: Feature Importance + Pipeline Specs */}
          <div style={{ display: 'grid', gridTemplateColumns: '1.5fr 1fr', gap: '1.5rem' }}>
            {/* Feature Importance Bar Chart */}
            <div className="card">
              <div className="card-header">
                <div style={{ fontWeight: 600 }}>Feature Importance Ranking (Random Forest)</div>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Gini Impurity Reduction</span>
              </div>
              <div style={{ width: '100%', height: 260 }}>
                {featureImportances.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={featureImportances} layout="vertical" margin={{ left: 30, right: 20 }}>
                      <XAxis type="number" stroke="var(--text-muted)" tick={{ fontSize: 10 }} />
                      <YAxis type="category" dataKey="feature" stroke="var(--text-muted)" tick={{ fontSize: 10 }} width={120} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: 'var(--bg-secondary)',
                          borderColor: 'var(--border-color)',
                          borderRadius: 8,
                          fontSize: '0.8rem',
                        }}
                      />
                      <Bar dataKey="importance" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
                    No feature importance extracted
                  </div>
                )}
              </div>
            </div>

            {/* Pipeline Configuration Notes */}
            <div className="card">
              <div className="card-header">
                <div style={{ fontWeight: 600 }}>Pipeline Hygiene & Verification</div>
              </div>
              <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.75rem', fontSize: '0.82rem' }}>
                <li style={{ display: 'flex', gap: '0.5rem', alignItems: 'flex-start' }}>
                  <CheckCircle2 size={16} color="var(--accent-green)" style={{ flexShrink: 0, marginTop: 2 }} />
                  <div>
                    <strong>Data Leakage Prevention:</strong> Train/Test split executed strictly <em>before</em> VectorAssembler and StandardScaler fitting.
                  </div>
                </li>
                <li style={{ display: 'flex', gap: '0.5rem', alignItems: 'flex-start' }}>
                  <CheckCircle2 size={16} color="var(--accent-green)" style={{ flexShrink: 0, marginTop: 2 }} />
                  <div>
                    <strong>Target Exclusion:</strong> Non-feature identifiers (Flow ID, IPs, ports, timestamps, label) excluded from model input vector.
                  </div>
                </li>
                <li style={{ display: 'flex', gap: '0.5rem', alignItems: 'flex-start' }}>
                  <CheckCircle2 size={16} color="var(--accent-green)" style={{ flexShrink: 0, marginTop: 2 }} />
                  <div>
                    <strong>Real Model Artifacts:</strong> Serialized PipelineModel saved to <code>models/cyberwatch_model</code>.
                  </div>
                </li>
              </ul>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
