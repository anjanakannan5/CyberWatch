import React, { useEffect } from 'react';
import { X, ShieldAlert, Cpu, Database, Activity, Clock, ArrowRight, CheckCircle2, AlertTriangle } from 'lucide-react';

export default function EventDrawer({ event, onClose }) {
  // Handle ESC key to close drawer
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!event) return null;

  const isMalicious = Boolean(event.is_malicious || (event.label && event.label.toUpperCase() !== 'BENIGN'));
  const protoName = event.protocol === 6 ? 'TCP (6)' : event.protocol === 17 ? 'UDP (17)' : event.protocol === 1 ? 'ICMP (1)' : `Protocol ${event.protocol}`;

  // Severity derivation
  const label = event.label || event.alert_type || 'BENIGN';
  const getSeverityChip = () => {
    if (!isMalicious) return <span className="chip chip-benign">BENIGN TRAFFIC</span>;
    if (['DOS', 'DDOS', 'DOS HULK'].includes(label.toUpperCase())) {
      return <span className="chip chip-critical">CRITICAL THREAT</span>;
    }
    if (['PORTSCAN', 'INFILTRATION'].includes(label.toUpperCase())) {
      return <span className="chip chip-high">HIGH SEVERITY</span>;
    }
    return <span className="chip chip-medium">MEDIUM ALERT</span>;
  };

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        {/* Drawer Header */}
        <div className="drawer-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <ShieldAlert size={18} color={isMalicious ? 'var(--copper)' : 'var(--sage-light)'} />
            <div>
              <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>
                INCIDENT DOSSIER
              </div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                {event.flow_id || event.event_id || 'ID-UNKNOWN'}
              </div>
            </div>
          </div>
          <button className="btn-ghost" onClick={onClose} style={{ padding: '0.25rem' }}>
            <X size={18} />
          </button>
        </div>

        {/* Drawer Body */}
        <div className="drawer-body">
          {/* Classification & Status Card */}
          <div className="panel" style={{ background: 'var(--bg-obsidian-deep)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Classification</span>
              {getSeverityChip()}
            </div>
            <div style={{ fontSize: '1.25rem', fontWeight: 700, color: isMalicious ? 'var(--copper)' : 'var(--sage-light)' }}>
              {label}
            </div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.25rem' }}>
              {isMalicious ? 'Suspicious telemetry flagged by intrusion detection pipeline' : 'Standard verified communication pattern'}
            </div>
          </div>

          {/* Network Tuple */}
          <div className="panel">
            <div className="panel-title" style={{ fontSize: '0.75rem', marginBottom: '0.5rem' }}>
              <Activity size={14} color="var(--sand)" /> Transport Layer Connection
            </div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'var(--bg-obsidian-deep)', padding: '0.75rem', borderRadius: 4, fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
              <div>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>SOURCE HOST</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{event.src_ip || 'N/A'}</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--sand)' }}>Port: {event.src_port || '—'}</div>
              </div>
              <ArrowRight size={18} color="var(--border-default)" />
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>DESTINATION HOST</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{event.dst_ip || 'N/A'}</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--sand)' }}>Port: {event.dst_port || '—'}</div>
              </div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '0.5rem', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <span>Protocol: <strong style={{ color: 'var(--text-primary)' }}>{protoName}</strong></span>
              <span>Timestamp: <strong style={{ color: 'var(--text-primary)' }}>{event.timestamp || 'N/A'}</strong></span>
            </div>
          </div>

          {/* Detection Provenance & Evidence */}
          <div className="panel">
            <div className="panel-title" style={{ fontSize: '0.75rem', marginBottom: '0.5rem' }}>
              <Cpu size={14} color="var(--copper)" /> Detection Engine Provenance
            </div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
              {isMalicious ? (
                <>
                  <div style={{ marginBottom: '0.35rem' }}>
                    <strong style={{ color: 'var(--copper)' }}>• Spark MLlib Inference:</strong> Evaluated against trained supervised Random Forest / Logistic Regression pipeline.
                  </div>
                  <div style={{ marginBottom: '0.35rem' }}>
                    <strong style={{ color: 'var(--sand)' }}>• Heuristic Anomaly Rule:</strong> Triggered on anomalous flag entropy or packet burst signature.
                  </div>
                  <div>
                    <strong style={{ color: 'var(--text-muted)' }}>• Synthetic Marker:</strong> {event.is_synthetic ? 'Generated test record (is_synthetic=True)' : 'Actual CIC-IDS2017 capture'}
                  </div>
                </>
              ) : (
                <div>Normal traffic flow. No heuristic anomaly threshold or supervised classification triggers violated.</div>
              )}
            </div>
          </div>

          {/* Flow Telemetry Metrics */}
          <div className="panel">
            <div className="panel-title" style={{ fontSize: '0.75rem', marginBottom: '0.5rem' }}>
              <Clock size={14} color="var(--sage-light)" /> Flow Characteristics
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.65rem', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.5rem', borderRadius: 3 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>DURATION</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{event.flow_duration != null ? `${event.flow_duration} μs` : '—'}</div>
              </div>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.5rem', borderRadius: 3 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>FWD PACKETS</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{event.total_fwd_packets ?? '—'}</div>
              </div>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.5rem', borderRadius: 3 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>BWD PACKETS</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{event.total_bwd_packets ?? '—'}</div>
              </div>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.5rem', borderRadius: 3 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>FLOW BYTES/SEC</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{event.flow_bytes_per_sec != null ? Math.round(event.flow_bytes_per_sec).toLocaleString() : '—'}</div>
              </div>
            </div>
          </div>

          {/* Storage & Forensic Reference */}
          <div className="panel" style={{ background: 'var(--bg-obsidian-deep)' }}>
            <div className="panel-title" style={{ fontSize: '0.75rem', marginBottom: '0.5rem' }}>
              <Database size={14} color="var(--sand)" /> Storage Architecture
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
              <div><strong>HBase Row Key:</strong> [salt]_[reversed_ts]_[uuid]</div>
              <div><strong>DuckDB Fact:</strong> fact_network_events</div>
              <div><strong>Parquet Partition:</strong> date=2026-10-23/</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
