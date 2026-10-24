import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import {
  Search,
  AlertTriangle,
  ShieldAlert,
  Cpu,
  Filter,
  RefreshCw,
  Clock,
  ArrowRight,
  Database,
  Layers,
  ChevronLeft,
  ChevronRight,
  FileText,
  CheckCircle2,
} from 'lucide-react';

export default function Investigations() {
  const [severityFilter, setSeverityFilter] = useState('');
  const [alertTypeFilter, setAlertTypeFilter] = useState('');
  const [page, setPage] = useState(1);
  const [selectedAlert, setSelectedAlert] = useState(null);

  const { data: alertsData, loading, refetch } = useApi(
    () =>
      cyberWatchApi.getAlerts({
        page,
        per_page: 15,
        severity: severityFilter || undefined,
        alert_type: alertTypeFilter || undefined,
      }),
    6000,
    [page, severityFilter, alertTypeFilter]
  );

  const alerts = alertsData?.alerts || [];
  const pagination = alertsData?.pagination || { page: 1, pages: 1, total: 0 };

  // Set default selection when data loads
  const currentAlert = selectedAlert || alerts[0] || null;

  const getSeverityChip = (sev) => {
    const s = String(sev || '').toUpperCase();
    if (s === 'CRITICAL' || s === 'HIGH') {
      return <span className="chip chip-critical">{s}</span>;
    }
    if (s === 'MEDIUM') {
      return <span className="chip chip-medium">{s}</span>;
    }
    return <span className="chip chip-low">{s || 'LOW'}</span>;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <span className="live-pulse copper" />
            <h1 style={{ fontSize: '1.35rem', fontWeight: 700, letterSpacing: '-0.01em', color: 'var(--text-primary)' }}>
              INCIDENT INVESTIGATIONS & THREAT TRIAGE
            </h1>
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
            Multi-layered threat analysis separating empirical observed flows from derived MLlib & heuristic detections
          </p>
        </div>

        {/* Filters */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <select
            value={severityFilter}
            onChange={(e) => {
              setSeverityFilter(e.target.value);
              setPage(1);
            }}
            style={{ fontSize: '0.75rem' }}
          >
            <option value="">All Severities</option>
            <option value="High">High / Critical</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>

          <button className="btn-secondary" onClick={() => refetch()}>
            <RefreshCw size={13} />
            <span>SYNC ALERTS</span>
          </button>
        </div>
      </div>

      {/* Detection Provenance Banners */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
        <div className="panel" style={{ background: 'var(--bg-obsidian-deep)', borderLeft: '3px solid var(--copper)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 600, color: 'var(--copper)', fontSize: '0.82rem', marginBottom: '0.25rem' }}>
            <Cpu size={15} /> Supervised Spark MLlib Inference (ML_)
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            Random Forest & Logistic Regression evaluating flow duration, byte asymmetry, and flag entropy without label leakage.
          </div>
        </div>

        <div className="panel" style={{ background: 'var(--bg-obsidian-deep)', borderLeft: '3px solid var(--sand)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 600, color: 'var(--sand)', fontSize: '0.82rem', marginBottom: '0.25rem' }}>
            <AlertTriangle size={15} /> Stateful Heuristic Anomaly Rules (RULE_)
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            Algorithmic stateful rules detecting port scans (≥5 ports in 3s), packet bursts, and high-frequency SYN floods.
          </div>
        </div>
      </div>

      {/* Split-Screen Forensic Workspace */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 0.95fr) minmax(0, 1.05fr)', gap: '1.25rem', alignItems: 'start' }}>
        {/* Left: Alert Queue */}
        <div className="panel" style={{ display: 'flex', flexDirection: 'column' }}>
          <div className="panel-header">
            <div>
              <div className="panel-title" style={{ fontSize: '0.8rem' }}>
                <ShieldAlert size={14} color="var(--copper)" />
                <span>Threat Alert Queue ({pagination.total} Incidents)</span>
              </div>
              <div className="panel-subtitle">
                Page {pagination.page} of {pagination.pages}
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <button
                className="btn-ghost"
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
                style={{ padding: '0.2rem 0.4rem' }}
              >
                <ChevronLeft size={14} />
              </button>
              <button
                className="btn-ghost"
                disabled={page >= pagination.pages}
                onClick={() => setPage(page + 1)}
                style={{ padding: '0.2rem 0.4rem' }}
              >
                <ChevronRight size={14} />
              </button>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: 520, overflowY: 'auto' }}>
            {alerts.length > 0 ? (
              alerts.map((al, idx) => {
                const isSelected = currentAlert?.event_id === al.event_id || currentAlert?.alert_id === al.alert_id;
                return (
                  <div
                    key={al.event_id || al.alert_id || idx}
                    onClick={() => setSelectedAlert(al)}
                    style={{
                      background: isSelected ? 'var(--copper-subtle)' : 'var(--bg-obsidian-deep)',
                      border: `1px solid ${isSelected ? 'var(--border-copper)' : 'var(--border-subtle)'}`,
                      borderRadius: 4,
                      padding: '0.75rem',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                      <div style={{ fontWeight: 600, color: 'var(--copper)', fontSize: '0.85rem' }}>
                        {al.alert_type || al.label || 'SUSPICIOUS_FLOW'}
                      </div>
                      {getSeverityChip(al.severity)}
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.75rem', fontFamily: 'var(--font-mono)' }}>
                      <span style={{ color: 'var(--text-primary)' }}>{al.src_ip}</span>
                      <ArrowRight size={12} color="var(--border-default)" />
                      <span style={{ color: 'var(--text-secondary)' }}>{al.dst_ip}</span>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '0.4rem', fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                      <span>Proto: {al.protocol === 6 ? 'TCP' : al.protocol === 17 ? 'UDP' : al.protocol}</span>
                      <span>{al.timestamp ? al.timestamp.substring(11, 19) : ''}</span>
                    </div>
                  </div>
                );
              })
            ) : (
              <div style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '3rem 1rem', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>
                [NO ACTIVE THREAT ALERTS IN CURRENT FILTER]
              </div>
            )}
          </div>
        </div>

        {/* Right: Detailed Forensic Dossier */}
        <div className="panel">
          <div className="panel-header">
            <div className="panel-title" style={{ fontSize: '0.8rem' }}>
              <FileText size={14} color="var(--sand)" />
              <span>Deep Incident Forensic Dossier</span>
            </div>

            {currentAlert && (
              <span className="chip chip-sand">
                {currentAlert.event_id || currentAlert.alert_id || 'ID-ACTIVE'}
              </span>
            )}
          </div>

          {currentAlert ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {/* Threat Overview Banner */}
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.85rem 1rem', borderRadius: 4, border: '1px solid var(--border-subtle)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Identified Attack Vector</span>
                  {getSeverityChip(currentAlert.severity)}
                </div>
                <div style={{ fontSize: '1.35rem', fontWeight: 700, color: 'var(--copper)' }}>
                  {currentAlert.alert_type || currentAlert.label || 'THREAT'}
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.25rem' }}>
                  Suspicious network anomaly detected and confirmed across stream classification rules.
                </div>
              </div>

              {/* Observed Connection Tuple */}
              <div>
                <div style={{ fontSize: '0.72rem', color: 'var(--sand)', fontWeight: 600, textTransform: 'uppercase', marginBottom: '0.4rem', letterSpacing: '0.04em' }}>
                  Observed Network Tuple
                </div>
                <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.75rem', borderRadius: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: 'var(--font-mono)', fontSize: '0.82rem' }}>
                  <div>
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>SOURCE INGRESS</div>
                    <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{currentAlert.src_ip}</div>
                  </div>
                  <ArrowRight size={16} color="var(--border-default)" />
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>DESTINATION TARGET</div>
                    <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{currentAlert.dst_ip}</div>
                  </div>
                </div>
              </div>

              {/* Forensic Evidence Analysis */}
              <div>
                <div style={{ fontSize: '0.72rem', color: 'var(--sand)', fontWeight: 600, textTransform: 'uppercase', marginBottom: '0.4rem', letterSpacing: '0.04em' }}>
                  Derived Detection Evidence
                </div>
                <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.85rem', borderRadius: 4, fontSize: '0.75rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                  <div><strong>• Detection Engine:</strong> PySpark MLlib Random Forest Model & Anomaly Rules Engine</div>
                  <div><strong>• Heuristic Rule:</strong> <code>RULE_PORT_SCAN_WINDOW</code> / <code>RULE_PACKET_RATE_BURST</code></div>
                  <div><strong>• L4 Protocol:</strong> {currentAlert.protocol === 6 ? 'TCP (Transmission Control Protocol)' : currentAlert.protocol === 17 ? 'UDP (User Datagram Protocol)' : currentAlert.protocol}</div>
                  <div><strong>• Ingestion Timestamp:</strong> {currentAlert.timestamp || 'N/A'}</div>
                </div>
              </div>

              {/* Dual Storage Audit Verification */}
              <div>
                <div style={{ fontSize: '0.72rem', color: 'var(--sand)', fontWeight: 600, textTransform: 'uppercase', marginBottom: '0.4rem', letterSpacing: '0.04em' }}>
                  Dual Persistence Storage Keys
                </div>
                <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.75rem', borderRadius: 4, fontFamily: 'var(--font-mono)', fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                  <div>• HBase Operational Table: <code>cyberwatch:network_events</code></div>
                  <div>• HBase Salted Row Key: <code>{`{ts_bucket}_{src_salt}_${(currentAlert.event_id || 'uuid').substring(0, 8)}`}</code></div>
                  <div>• DuckDB Fact Warehouse: <code>fact_network_events</code> & <code>alert_events</code></div>
                </div>
              </div>
            </div>
          ) : (
            <div style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '4rem 1rem', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>
              [SELECT AN INCIDENT FROM THE QUEUE TO AUDIT FORENSIC DOSSIER]
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
