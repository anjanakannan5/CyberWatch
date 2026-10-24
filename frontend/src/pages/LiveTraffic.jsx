import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import EventDrawer from '../components/EventDrawer';
import {
  Radio,
  Play,
  Square,
  Activity,
  Filter,
  Search,
  RefreshCw,
  Cpu,
  Layers,
  ArrowRight,
  Shield,
  Clock,
} from 'lucide-react';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';

const PROTO_PALETTE = ['#B95F42', '#65776C', '#D6C5A8', '#7E9385'];

export default function LiveTraffic() {
  const [simMode, setSimMode] = useState('synthetic');
  const [simRate, setSimRate] = useState(25);
  const [simMsg, setSimMsg] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [protoFilter, setProtoFilter] = useState('');
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [isPaused, setIsPaused] = useState(false);

  // Poll live events every 3s unless paused
  const { data: eventsData, refetch: refetchEvents } = useApi(
    () => cyberWatchApi.getEvents({ per_page: 30 }),
    isPaused ? null : 3000
  );
  const { data: protoData } = useApi(() => cyberWatchApi.getProtocolDistribution(), 6000);
  const { data: simStatus, refetch: refetchSim } = useApi(() => cyberWatchApi.getSimulationStatus(), 4000);

  const rawEvents = eventsData?.events || [];
  const protocols = protoData || [];
  const isSimRunning = simStatus?.running || false;

  const handleStartSim = async () => {
    try {
      const res = await cyberWatchApi.startSimulation({ mode: simMode, rate: Number(simRate), max_events: 1000 });
      setSimMsg(res.message || 'Simulation started');
      refetchSim();
    } catch (err) {
      setSimMsg(`Error: ${err.message}`);
    }
  };

  const handleStopSim = async () => {
    try {
      const res = await cyberWatchApi.stopSimulation();
      setSimMsg(res.message || 'Simulation stopped');
      refetchSim();
    } catch (err) {
      setSimMsg(`Error: ${err.message}`);
    }
  };

  // Filter events
  const filteredEvents = rawEvents.filter((ev) => {
    if (protoFilter && String(ev.protocol) !== protoFilter) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const src = (ev.src_ip || '').toLowerCase();
      const dst = (ev.dst_ip || '').toLowerCase();
      const lbl = (ev.label || '').toLowerCase();
      return src.includes(q) || dst.includes(q) || lbl.includes(q);
    }
    return true;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <span className={`live-pulse ${isSimRunning ? 'copper' : ''}`} />
            <h1 style={{ fontSize: '1.35rem', fontWeight: 700, letterSpacing: '-0.01em', color: 'var(--text-primary)' }}>
              REAL-TIME EVENT INGESTION STREAM
            </h1>
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', marginTop: '0.2rem' }}>
            Live message streaming from Apache Kafka topic: <code>cyberwatch-network-events</code>
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <button
            className={`btn ${isPaused ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setIsPaused(!isPaused)}
          >
            {isPaused ? <Play size={13} /> : <Square size={13} />}
            <span>{isPaused ? 'RESUME STREAM' : 'PAUSE STREAM'}</span>
          </button>
          <button className="btn-secondary" onClick={() => refetchEvents()}>
            <RefreshCw size={13} />
            <span>SYNC</span>
          </button>
        </div>
      </div>

      {/* Simulator Control Deck */}
      <div className="panel" style={{ background: 'var(--bg-obsidian-deep)' }}>
        <div className="panel-header" style={{ marginBottom: '0.75rem' }}>
          <div className="panel-title" style={{ fontSize: '0.8rem' }}>
            <Cpu size={14} color="var(--sand)" />
            <span>Kafka Event Ingestion Producer Controller</span>
          </div>

          <span className={`chip ${isSimRunning ? 'chip-copper' : 'chip-sage'}`}>
            {isSimRunning ? `ACTIVE (PID: ${simStatus?.pid || 'OS'})` : 'PRODUCER IDLE'}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
            {/* Mode */}
            <div>
              <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)', display: 'block', marginBottom: 3 }}>
                REPLAY PRODUCER MODE
              </label>
              <select
                value={simMode}
                onChange={(e) => setSimMode(e.target.value)}
                disabled={isSimRunning}
                style={{ fontSize: '0.78rem' }}
              >
                <option value="synthetic">Synthetic Stream Generator (is_synthetic=True)</option>
                <option value="replay">Historical Dataset Replay (CIC-IDS2017 CSVs)</option>
              </select>
            </div>

            {/* Rate */}
            <div>
              <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)', display: 'block', marginBottom: 3 }}>
                INGESTION RATE
              </label>
              <select
                value={simRate}
                onChange={(e) => setSimRate(e.target.value)}
                disabled={isSimRunning}
                style={{ fontSize: '0.78rem' }}
              >
                <option value="10">10 events / sec</option>
                <option value="25">25 events / sec (Recommended)</option>
                <option value="50">50 events / sec</option>
                <option value="100">100 events / sec</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            {isSimRunning ? (
              <button className="btn-primary" onClick={handleStopSim}>
                <Square size={13} fill="currentColor" />
                <span>TERMINATE PRODUCER</span>
              </button>
            ) : (
              <button className="btn-primary" onClick={handleStartSim}>
                <Play size={13} fill="currentColor" />
                <span>START KAFKA PRODUCER</span>
              </button>
            )}
          </div>
        </div>

        {simMsg && (
          <div style={{ marginTop: '0.65rem', fontSize: '0.75rem', color: 'var(--sand)', fontFamily: 'var(--font-mono)' }}>
            › {simMsg}
          </div>
        )}
      </div>

      {/* Protocol Telemetry & Stream Metrics */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 0.4fr) minmax(0, 0.6fr)', gap: '1.25rem' }}>
        {/* Protocol Donut Chart */}
        <div className="panel">
          <div className="panel-header">
            <div className="panel-title" style={{ fontSize: '0.8rem' }}>
              <Layers size={14} color="var(--sage-light)" />
              <span>Transport Protocol Breakdown</span>
            </div>
            <span className="chip chip-sage">L4 Protocol</span>
          </div>

          <div style={{ width: '100%', height: 190, display: 'flex', alignItems: 'center' }}>
            {protocols.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={protocols}
                    dataKey="count"
                    nameKey="protocol"
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={75}
                    paddingAngle={3}
                  >
                    {protocols.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={PROTO_PALETTE[index % PROTO_PALETTE.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1E2125',
                      border: '1px solid #363A3D',
                      borderRadius: 4,
                      fontSize: '0.75rem',
                      fontFamily: 'var(--font-mono)',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ width: '100%', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.75rem', fontFamily: 'var(--font-mono)' }}>
                [NO PROTOCOL DATA]
              </div>
            )}
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-around', borderTop: '1px solid var(--border-subtle)', paddingTop: '0.65rem', fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
            {protocols.map((p, idx) => (
              <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                <span style={{ width: 8, height: 8, borderRadius: 2, background: PROTO_PALETTE[idx % PROTO_PALETTE.length] }} />
                <span>{p.protocol === 6 ? 'TCP' : p.protocol === 17 ? 'UDP' : `Proto ${p.protocol}`}: {p.percentage}%</span>
              </div>
            ))}
          </div>
        </div>

        {/* Ingestion Stream Summary */}
        <div className="panel" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div className="panel-header">
              <div className="panel-title" style={{ fontSize: '0.8rem' }}>
                <Activity size={14} color="var(--copper)" />
                <span>Ingestion Pipeline Operational Parameters</span>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.65rem', borderRadius: 4 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>TOPIC NAME</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>cyberwatch-network-events</div>
              </div>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.65rem', borderRadius: 4 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>DESERIALIZATION</div>
                <div style={{ color: 'var(--sand)', fontWeight: 600 }}>JSON Schema Enforcement</div>
              </div>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.65rem', borderRadius: 4 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>SLIDING WINDOW</div>
                <div style={{ color: 'var(--text-primary)', fontWeight: 600 }}>5 Min Duration / 1 Min Slide</div>
              </div>
              <div style={{ background: 'var(--bg-obsidian-deep)', padding: '0.65rem', borderRadius: 4 }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.68rem' }}>WATERMARKING</div>
                <div style={{ color: 'var(--sage-light)', fontWeight: 600 }}>10 Minutes Delay Allowed</div>
              </div>
            </div>
          </div>

          <div style={{ marginTop: '0.75rem', fontSize: '0.72rem', color: 'var(--text-muted)', borderTop: '1px solid var(--border-subtle)', paddingTop: '0.5rem' }}>
            Streaming data parsed and transformed into typed Spark StructType schema prior to micro-batch inference.
          </div>
        </div>
      </div>

      {/* Real-time Streaming Event Table */}
      <div className="panel">
        <div className="panel-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
            <div className="panel-title" style={{ fontSize: '0.8rem' }}>
              <span>Live Flow Table ({filteredEvents.length} Captured)</span>
            </div>

            {/* Inline Search */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <Search size={13} color="var(--text-muted)" />
              <input
                type="text"
                placeholder="Filter by IP or attack class..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{ width: 220, fontSize: '0.75rem', padding: '0.3rem 0.5rem' }}
              />
            </div>

            {/* Protocol select */}
            <select
              value={protoFilter}
              onChange={(e) => setProtoFilter(e.target.value)}
              style={{ fontSize: '0.75rem', padding: '0.3rem 0.5rem' }}
            >
              <option value="">All Protocols</option>
              <option value="6">TCP (6)</option>
              <option value="17">UDP (17)</option>
              <option value="1">ICMP (1)</option>
            </select>
          </div>

          <span className="chip chip-sand">
            {isPaused ? 'BUFFER FROZEN' : 'POLLING ACTIVE'}
          </span>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Source Address</th>
                <th>Port</th>
                <th>Target Address</th>
                <th>Port</th>
                <th>Protocol</th>
                <th>Duration (μs)</th>
                <th>Classification</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredEvents.length > 0 ? (
                filteredEvents.map((ev, idx) => {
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
                      <td style={{ color: 'var(--text-primary)' }}>{ev.src_ip}</td>
                      <td style={{ color: 'var(--sand)' }}>{ev.src_port || '—'}</td>
                      <td style={{ color: 'var(--text-secondary)' }}>{ev.dst_ip}</td>
                      <td style={{ color: 'var(--sand)' }}>{ev.dst_port || '—'}</td>
                      <td>{ev.protocol === 6 ? 'TCP' : ev.protocol === 17 ? 'UDP' : ev.protocol}</td>
                      <td>{ev.flow_duration != null ? ev.flow_duration.toLocaleString() : '—'}</td>
                      <td>
                        <span style={{ color: isMal ? 'var(--copper)' : 'var(--sage-light)', fontWeight: 600 }}>
                          {label}
                        </span>
                      </td>
                      <td>
                        <button
                          className="btn-ghost"
                          style={{ padding: '0.15rem 0.4rem', fontSize: '0.7rem' }}
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedEvent(ev);
                          }}
                        >
                          Dossier ›
                        </button>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan="9" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '2rem' }}>
                    No matching flows currently in ingress buffer.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Contextual Drawer */}
      <EventDrawer event={selectedEvent} onClose={() => setSelectedEvent(null)} />
    </div>
  );
}
