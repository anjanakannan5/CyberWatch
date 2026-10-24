import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import NetworkTopology from '../components/NetworkTopology';
import EventDrawer from '../components/EventDrawer';
import {
  ShieldAlert,
  Activity,
  AlertOctagon,
  ShieldCheck,
  Radio,
  Clock,
  Filter,
  RefreshCw,
  Search,
  ArrowRight,
  Server,
  Database,
  Cpu,
  Globe,
  SlidersHorizontal,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
  Cell,
} from 'recharts';

export default function Overview() {
  const [timeRange, setTimeRange] = useState('1h');
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [timelineCategory, setTimelineCategory] = useState('all');

  // Fetch real data from backend
  const { data: overview, loading: loadingOverview, refetch: refetchOverview } = useApi(
    () => cyberWatchApi.getOverview(),
    5000
  );
  const { data: eventsData, refetch: refetchEvents } = useApi(
    () => cyberWatchApi.getEvents({ per_page: 20 }),
    4000
  );
  const { data: attackDist } = useApi(() => cyberWatchApi.getAttackDistribution(), 10000);
  const { data: windowData } = useApi(() => cyberWatchApi.getWindowMetrics(timeRange === '24h' ? 24 : 6), 8000, [timeRange]);
  const { data: servicesStatus } = useApi(() => cyberWatchApi.getServicesStatus(), 10000);

  const stats = overview || {};
  const events = eventsData?.events || [];
  const totalEvents = stats.total_events || 0;
  const benignCount = stats.benign_count || 0;
  const maliciousCount = stats.malicious_count || 0;
  const activeAlerts = stats.active_alerts || 0;

  const maliciousPct = totalEvents > 0 ? ((maliciousCount / totalEvents) * 100).toFixed(1) : '0.0';
  const benignPct = totalEvents > 0 ? ((benignCount / totalEvents) * 100).toFixed(1) : '0.0';

  // Format window timeline data
  const timelineData = (windowData || []).slice().reverse().map((w) => {
    const rawTs = w.window_start || '';
    const timeOnly = rawTs.includes('T') ? rawTs.split('T')[1].substring(0, 5) : rawTs.substring(11, 16) || rawTs;
    return {
      time: timeOnly,
      total: Number(w.total_events || 0),
      malicious: Number(w.malicious || 0),
      benign: Number(w.benign || 0),
    };
  });

  const handleRefreshAll = () => {
    refetchOverview();
    refetchEvents();
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* A. Operations Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <span className="live-pulse copper" />
            <h1 style={{ fontSize: '1.35rem', fontWeight: 700, letterSpacing: '-0.01em', color: 'var(--text-primary)' }}>
              THREAT COMMAND CENTER // REAL-TIME OPS
            </h1>
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
            Continuous Kafka event ingestion · PySpark Structured Streaming · Spark MLlib inference & heuristic anomaly triage
          </p>
        </div>

        {/* Header Controls & Telemetry */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          {/* Time range selector */}
          <div style={{ display: 'flex', background: 'var(--surface-elevated)', border: '1px solid var(--border-default)', borderRadius: 4, padding: 2 }}>
            {['15m', '1h', '6h', '24h', 'All'].map((t) => (
              <button
                key={t}
                className="btn-ghost"
                style={{
                  padding: '0.25rem 0.6rem',
                  fontSize: '0.72rem',
                  fontFamily: 'var(--font-mono)',
                  color: timeRange === t ? 'var(--sand-light)' : 'var(--text-muted)',
                  background: timeRange === t ? 'var(--surface-sunken)' : 'transparent',
                }}
                onClick={() => setTimeRange(t)}
              >
                {t}
              </button>
            ))}
          </div>

          {/* Last updated badge */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--text-muted)', fontSize: '0.75rem', fontFamily: 'var(--font-mono)' }}>
            <Clock size={13} />
            <span>{stats.last_updated ? `LAST EVENT: ${stats.last_updated.substring(11, 19)}` : 'AWAITING INGESTION'}</span>
          </div>

          <button className="btn-secondary" onClick={handleRefreshAll} title="Refresh all command center telemetry">
            <RefreshCw size={13} />
            <span>SYNC</span>
          </button>
        </div>
      </div>

      {/* KPI Telemetry Strip */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem' }}>
        <div className="metric-tile" style={{ borderLeft: '3px solid var(--sand)' }}>
          <div className="metric-tile-header">
            <span>Analyzed Network Flows</span>
            <Activity size={16} color="var(--sand)" />
          </div>
          <div className="metric-tile-value">{totalEvents.toLocaleString()}</div>
          <div className="metric-tile-footer">
            <span style={{ color: 'var(--sand)' }}>OLAP Fact Table:</span> Ingested & validated
          </div>
        </div>

        <div className="metric-tile" style={{ borderLeft: '3px solid var(--copper)' }}>
          <div className="metric-tile-header">
            <span>Identified Threat Vectors</span>
            <AlertOctagon size={16} color="var(--copper)" />
          </div>
          <div className="metric-tile-value" style={{ color: 'var(--copper)' }}>
            {maliciousCount.toLocaleString()} <span style={{ fontSize: '1rem', fontWeight: 500 }}>({maliciousPct}%)</span>
          </div>
          <div className="metric-tile-footer">
            <span style={{ color: 'var(--copper)' }}>Flagged:</span> DoS, Scans, Brute Force & Bots
          </div>
        </div>

        <div className="metric-tile" style={{ borderLeft: '3px solid var(--sage-light)' }}>
          <div className="metric-tile-header">
            <span>Verified Normal Traffic</span>
            <ShieldCheck size={16} color="var(--sage-light)" />
          </div>
          <div className="metric-tile-value" style={{ color: 'var(--sage-light)' }}>
            {benignCount.toLocaleString()} <span style={{ fontSize: '1rem', fontWeight: 500 }}>({benignPct}%)</span>
          </div>
          <div className="metric-tile-footer">
            <span style={{ color: 'var(--sage-light)' }}>Legitimate:</span> Verified corporate traffic
          </div>
        </div>

        <div className="metric-tile" style={{ borderLeft: '3px solid #D94848' }}>
          <div className="metric-tile-header">
            <span>Active Triage Alerts</span>
            <ShieldAlert size={16} color="#D94848" />
          </div>
          <div className="metric-tile-value" style={{ color: '#D94848' }}>
            {activeAlerts.toLocaleString()}
          </div>
          <div className="metric-tile-footer">
            <span>Stateful heuristics & Spark MLlib alerts</span>
          </div>
        </div>
      </div>

      {/* B. Main Threat Visualization: Interactive Network Threat Topology */}
      <NetworkTopology
        events={events}
        onSelectEvent={(ev) => setSelectedEvent(ev)}
      />

      {/* Two-Column Mid-Section: Incident Timeline & Live Event Stream */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.1fr) minmax(0, 0.9fr)', gap: '1.25rem' }}>
        {/* D. Incident Timeline */}
        <div className="panel" style={{ display: 'flex', flexDirection: 'column' }}>
          <div className="panel-header">
            <div>
              <div className="panel-title">
                <Clock size={15} color="var(--sand)" />
                <span>Threat Activity Temporal Timeline</span>
              </div>
              <div className="panel-subtitle">
                5-Minute Structured Streaming aggregation windows over event_time
              </div>
            </div>

            <span className="chip chip-sand">
              {timelineData.length} Temporal Slices
            </span>
          </div>

          <div style={{ width: '100%', height: 260, marginTop: '0.5rem' }}>
            {timelineData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={timelineData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="areaMalicious" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#B95F42" stopOpacity={0.6} />
                      <stop offset="95%" stopColor="#B95F42" stopOpacity={0.0} />
                    </linearGradient>
                    <linearGradient id="areaBenign" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#65776C" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#65776C" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2A2E32" vertical={false} />
                  <XAxis dataKey="time" stroke="#6E7377" tick={{ fontSize: 10, fill: '#6E7377' }} />
                  <YAxis stroke="#6E7377" tick={{ fontSize: 10, fill: '#6E7377' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1E2125',
                      border: '1px solid #363A3D',
                      borderRadius: 4,
                      fontSize: '0.75rem',
                      fontFamily: 'var(--font-mono)',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="malicious"
                    name="Threat Flows"
                    stroke="#B95F42"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#areaMalicious)"
                  />
                  <Area
                    type="monotone"
                    dataKey="benign"
                    name="Benign Flows"
                    stroke="#65776C"
                    strokeWidth={1.5}
                    fillOpacity={1}
                    fill="url(#areaBenign)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>
                [NO SLIDING WINDOW METRICS CURRENTLY BUFFERED]
              </div>
            )}
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 'auto', paddingTop: '0.75rem', borderTop: '1px solid var(--border-subtle)', fontSize: '0.72rem', color: 'var(--text-muted)' }}>
            <span>Watermark: 10 min late data tolerance</span>
            <span style={{ color: 'var(--copper)' }}>■ Threats Flagged</span>
            <span style={{ color: 'var(--sage-light)' }}>■ Benign Activity</span>
          </div>
        </div>

        {/* C. Live Event Stream */}
        <div className="panel" style={{ display: 'flex', flexDirection: 'column' }}>
          <div className="panel-header">
            <div>
              <div className="panel-title">
                <Radio size={15} color="var(--copper)" />
                <span>Live Ingress Stream</span>
              </div>
              <div className="panel-subtitle">
                Click any flow event to inspect raw forensic dossier
              </div>
            </div>

            <span className="chip chip-copper">
              <span className="live-pulse copper" style={{ width: 5, height: 5 }} />
              STREAMING
            </span>
          </div>

          <div className="table-container" style={{ flex: 1, maxHeight: 290 }}>
            <table>
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Source → Target</th>
                  <th>Classification</th>
                  <th>Severity</th>
                </tr>
              </thead>
              <tbody>
                {events.length > 0 ? (
                  events.slice(0, 8).map((ev, idx) => {
                    const isMal = Boolean(ev.is_malicious || (ev.label && ev.label.toUpperCase() !== 'BENIGN'));
                    const label = ev.label || 'BENIGN';
                    return (
                      <tr
                        key={ev.flow_id || idx}
                        style={{ cursor: 'pointer' }}
                        className={selectedEvent?.flow_id === ev.flow_id ? 'selected' : ''}
                        onClick={() => setSelectedEvent(ev)}
                      >
                        <td style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                          {ev.timestamp ? ev.timestamp.substring(11, 19) : '00:00:00'}
                        </td>
                        <td style={{ fontSize: '0.75rem' }}>
                          <span style={{ color: 'var(--text-primary)' }}>{ev.src_ip}</span>
                          <span style={{ color: 'var(--text-muted)' }}>:{ev.src_port || '—'}</span>
                          <span style={{ color: 'var(--border-default)', margin: '0 4px' }}>→</span>
                          <span style={{ color: 'var(--text-secondary)' }}>{ev.dst_ip}</span>
                        </td>
                        <td>
                          <span style={{ color: isMal ? 'var(--copper)' : 'var(--sage-light)', fontWeight: 600 }}>
                            {label}
                          </span>
                        </td>
                        <td>
                          {isMal ? (
                            <span className="chip chip-critical" style={{ padding: '0.1rem 0.35rem', fontSize: '0.65rem' }}>
                              CRITICAL
                            </span>
                          ) : (
                            <span className="chip chip-benign" style={{ padding: '0.1rem 0.35rem', fontSize: '0.65rem' }}>
                              NORMAL
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan="4" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '2rem' }}>
                      Awaiting live traffic stream...
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* E. System Infrastructure Diagnostics Strip */}
      <div className="panel" style={{ padding: '0.85rem 1.25rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
            <Server size={14} color="var(--sand)" />
            <span>INFRASTRUCTURE TELEMETRY:</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem', flexWrap: 'wrap', fontSize: '0.72rem', fontFamily: 'var(--font-mono)' }}>
            {/* Kafka */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <span className={`live-pulse ${servicesStatus?.kafka?.connected ? '' : 'copper'}`} style={{ width: 6, height: 6 }} />
              <span style={{ color: 'var(--text-muted)' }}>KAFKA:</span>
              <span style={{ color: servicesStatus?.kafka?.connected ? 'var(--sage-light)' : 'var(--copper)' }}>
                {servicesStatus?.kafka?.connected ? 'ONLINE' : 'STANDBY'}
              </span>
            </div>

            {/* Spark */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <span className={`live-pulse ${servicesStatus?.spark?.connected ? '' : 'copper'}`} style={{ width: 6, height: 6 }} />
              <span style={{ color: 'var(--text-muted)' }}>SPARK:</span>
              <span style={{ color: servicesStatus?.spark?.connected ? 'var(--sage-light)' : 'var(--copper)' }}>
                {servicesStatus?.spark?.connected ? 'ONLINE' : 'READY'}
              </span>
            </div>

            {/* HBase */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <span className="live-pulse" style={{ width: 6, height: 6, background: 'var(--sand)' }} />
              <span style={{ color: 'var(--text-muted)' }}>HBASE:</span>
              <span style={{ color: 'var(--sand)' }}>
                {servicesStatus?.hbase?.fallback_mode ? 'FALLBACK (DUCKDB)' : 'ONLINE'}
              </span>
            </div>

            {/* DuckDB */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <span className="live-pulse" style={{ width: 6, height: 6 }} />
              <span style={{ color: 'var(--text-muted)' }}>DUCKDB:</span>
              <span style={{ color: 'var(--sage-light)' }}>
                {servicesStatus?.duckdb?.connected ? 'CONNECTED (0.35s)' : 'READY'}
              </span>
            </div>

            {/* Flask API */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <span className="live-pulse" style={{ width: 6, height: 6 }} />
              <span style={{ color: 'var(--text-muted)' }}>API:</span>
              <span style={{ color: 'var(--sage-light)' }}>PORT 5000</span>
            </div>
          </div>
        </div>
      </div>

      {/* Selected Event Contextual Dossier Drawer */}
      <EventDrawer event={selectedEvent} onClose={() => setSelectedEvent(null)} />
    </div>
  );
}
