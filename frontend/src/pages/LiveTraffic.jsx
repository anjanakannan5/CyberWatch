import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import { Play, Square, Activity, Radio, ArrowUpRight } from 'lucide-react';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from 'recharts';

const PROTO_COLORS = ['#0ea5e9', '#8b5cf6', '#10b981', '#f59e0b'];

export default function LiveTraffic() {
  const [simMode, setSimMode] = useState('synthetic');
  const [simRate, setSimRate] = useState(25);
  const [simMsg, setSimMsg] = useState(null);

  // Poll events every 3 seconds for live streaming feel
  const { data: eventsData, loading, refetch } = useApi(() => cyberWatchApi.getEvents({ per_page: 15 }), 3000);
  const { data: protoData } = useApi(() => cyberWatchApi.getProtocolDistribution(), 5000);
  const { data: simStatus, refetch: refetchSim } = useApi(() => cyberWatchApi.getSimulationStatus(), 5000);

  const events = eventsData?.events || [];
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

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Real-Time Traffic Ingestion</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
            Continuous stream consumption from Apache Kafka topic: <code>cyberwatch-network-events</code>
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <span className={`badge ${isSimRunning ? 'badge-green' : 'badge-yellow'}`}>
            <Radio size={12} /> {isSimRunning ? 'Producer Active' : 'Producer Idle'}
          </span>
        </div>
      </div>

      {/* Simulator Control Panel */}
      <div className="card" style={{ marginBottom: '1.5rem', background: 'var(--bg-secondary)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
            <div>
              <label style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                Simulation Mode
              </label>
              <select value={simMode} onChange={(e) => setSimMode(e.target.value)} disabled={isSimRunning}>
                <option value="synthetic">Synthetic Generator (Tagged is_synthetic=true)</option>
                <option value="replay">Dataset Replay (CIC-IDS2017 CSVs)</option>
              </select>
            </div>
            <div>
              <label style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                Replay Speed (events/sec)
              </label>
              <input
                type="number"
                min="5"
                max="500"
                value={simRate}
                onChange={(e) => setSimRate(e.target.value)}
                disabled={isSimRunning}
                style={{ width: 100 }}
              />
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            {!isSimRunning ? (
              <button className="btn-primary" onClick={handleStartSim}>
                <Play size={16} /> Start Ingestion
              </button>
            ) : (
              <button className="btn-danger" onClick={handleStopSim}>
                <Square size={16} /> Stop Ingestion
              </button>
            )}
          </div>
        </div>
        {simMsg && <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: 'var(--accent-blue)' }}>{simMsg}</div>}
      </div>

      {/* Grid: Live Flow Stream + Protocol Pie */}
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1.5rem', marginBottom: '1.5rem' }}>
        {/* Stream Table */}
        <div className="card">
          <div className="card-header">
            <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Activity size={18} color="var(--accent-blue)" /> Recent Ingested Flows
            </div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Auto-refreshing (3s)</span>
          </div>

          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Source IP</th>
                  <th>Destination IP</th>
                  <th>Port</th>
                  <th>Duration</th>
                  <th>Classification</th>
                </tr>
              </thead>
              <tbody>
                {events.length > 0 ? (
                  events.map((ev, i) => (
                    <tr key={ev.flow_id || i}>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                        {ev.timestamp ? ev.timestamp.substring(11, 19) : '00:00:00'}
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem' }}>{ev.src_ip}</td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem' }}>{ev.dst_ip}</td>
                      <td>{ev.dst_port}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{ev.flow_duration} μs</td>
                      <td>
                        <span className={`badge ${ev.is_malicious ? 'badge-red' : 'badge-green'}`}>
                          {ev.label || (ev.is_malicious ? 'Malicious' : 'Benign')}
                        </span>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="6" style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                      No live events received yet. Start the producer or run ETL.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Transport Protocol Breakdown */}
        <div className="card">
          <div className="card-header">
            <div style={{ fontWeight: 600 }}>Protocol Breakdown</div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>L4 Traffic</span>
          </div>
          <div style={{ width: '100%', height: 260 }}>
            {protocols.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={protocols} dataKey="count" nameKey="protocol_name" cx="50%" cy="50%" outerRadius={80}>
                    {protocols.map((_, idx) => (
                      <Cell key={`proto-${idx}`} fill={PROTO_COLORS[idx % PROTO_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-secondary)',
                      borderColor: 'var(--border-color)',
                      borderRadius: 8,
                      fontSize: '0.8rem',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '0.75rem' }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
                No protocol stats available
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
