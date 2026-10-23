import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import { AlertTriangle, ShieldAlert, Cpu, Filter } from 'lucide-react';

export default function ThreatDetection() {
  const [severityFilter, setSeverityFilter] = useState('');
  const { data: alertsData, loading, refetch } = useApi(
    () => cyberWatchApi.getAlerts({ severity: severityFilter || undefined, per_page: 20 }),
    5000,
    [severityFilter]
  );

  const alerts = alertsData?.alerts || [];

  const getSeverityBadge = (sev) => {
    const s = String(sev).toUpperCase();
    if (s === 'CRITICAL') return <span className="badge badge-red">CRITICAL</span>;
    if (s === 'HIGH') return <span className="badge badge-red">HIGH</span>;
    if (s === 'MEDIUM') return <span className="badge badge-yellow">MEDIUM</span>;
    return <span className="badge badge-blue">LOW</span>;
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Threat Detection & Triage</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
            Multi-layered threat analysis combining Spark MLlib classification with stateful heuristic anomaly rules
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
            <option value="">All Severities</option>
            <option value="CRITICAL">Critical</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
            <option value="LOW">Low</option>
          </select>
          <button className="btn-secondary" onClick={refetch}>Refresh</button>
        </div>
      </div>

      {/* Detection Mechanism Legend Banner */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
        <div className="card" style={{ borderLeft: '4px solid var(--accent-blue)', display: 'flex', gap: '0.75rem', alignItems: 'flex-start' }}>
          <Cpu size={24} color="var(--accent-blue)" style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>Supervised ML Classifier (ML_)</div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
              Spark MLlib Random Forest & Logistic Regression evaluating flow duration, byte/packet asymmetry, and flag entropy.
            </div>
          </div>
        </div>

        <div className="card" style={{ borderLeft: '4px solid var(--accent-yellow)', display: 'flex', gap: '0.75rem', alignItems: 'flex-start' }}>
          <AlertTriangle size={24} color="var(--accent-yellow)" style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>Heuristic Anomaly Rules (RULE_)</div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
              Sliding-window heuristics capturing port scans (dst port fan-out), connection floods, and abnormal packet rates.
            </div>
          </div>
        </div>
      </div>

      {/* Alerts Table */}
      <div className="card">
        <div className="card-header">
          <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <ShieldAlert size={18} color="var(--accent-red)" /> Triggered Threat Alerts
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            Showing {alerts.length} alerts
          </span>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Severity</th>
                <th>Alert Type</th>
                <th>Detector</th>
                <th>Source IP</th>
                <th>Target IP</th>
                <th>Description</th>
                <th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {alerts.length > 0 ? (
                alerts.map((alt) => (
                  <tr key={alt.alert_id}>
                    <td>{getSeverityBadge(alt.severity)}</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', fontWeight: 600 }}>
                      {alt.alert_type}
                    </td>
                    <td>
                      {alt.is_ml_prediction ? (
                        <span className="badge badge-blue">ML Model</span>
                      ) : (
                        <span className="badge badge-yellow">Rule Engine</span>
                      )}
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem' }}>{alt.src_ip}</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem' }}>{alt.dst_ip}</td>
                    <td style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', maxWidth: 350 }}>
                      {alt.description}
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem' }}>
                      {alt.confidence ? `${(alt.confidence * 100).toFixed(0)}%` : '100%'}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '2.5rem', color: 'var(--text-muted)' }}>
                    No alerts currently recorded for the selected filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
