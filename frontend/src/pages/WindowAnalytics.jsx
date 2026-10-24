import React from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import { BarChart3, Clock, TrendingUp } from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
  AreaChart,
  Area,
} from 'recharts';

export default function WindowAnalytics() {
  const { data: windowData, loading, refetch } = useApi(() => cyberWatchApi.getWindowMetrics(), 10000);
  const rawWindows = Array.isArray(windowData) ? windowData : Array.isArray(windowData?.data) ? windowData.data : [];
  const windows = rawWindows.map((w) => {
    const rawTs = String(w.window_start || '');
    let label = rawTs;
    if (rawTs.includes('GMT')) {
      const parts = rawTs.split(' ');
      label = parts[4] ? parts[4].substring(0, 5) : rawTs;
    } else if (rawTs.includes('T')) {
      label = rawTs.split('T')[1].substring(0, 5);
    }
    return { ...w, window_start: label };
  });

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>5-Minute Sliding Window Analytics</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
            Event-time windowed stateful stream aggregations computed by PySpark Structured Streaming
          </p>
        </div>
        <button className="btn-secondary" onClick={refetch}>Refresh Windows</button>
      </div>

      {/* Information Banner */}
      <div className="card" style={{ marginBottom: '1.5rem', background: 'var(--bg-secondary)', borderLeft: '4px solid var(--accent-blue)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 600, color: 'var(--accent-blue)', marginBottom: '0.25rem' }}>
          <Clock size={16} /> Spark Structured Streaming Window Specification
        </div>
        <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          Window Duration: <strong>5 minutes</strong> · Slide Interval: <strong>1 minute</strong> · Watermark: <strong>10 minutes delay</strong>.
          Aggregates compute real-time throughput, malicious flow percentages, and unique IP cardinality across temporal slices.
        </div>
      </div>

      {/* Charts Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(450px, 1fr))', gap: '1.5rem', marginBottom: '1.5rem' }}>
        {/* Flow Volume Over Windows */}
        <div className="card">
          <div className="card-header">
            <div style={{ fontWeight: 600 }}>Total vs. Malicious Flow Volume</div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Flows / Window</span>
          </div>
          <div style={{ width: '100%', height: 260 }}>
            {windows.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={windows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="window_start" stroke="var(--text-muted)" tick={{ fontSize: 10 }} />
                  <YAxis stroke="var(--text-muted)" tick={{ fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-secondary)',
                      borderColor: 'var(--border-color)',
                      borderRadius: 8,
                      fontSize: '0.8rem',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '0.75rem' }} />
                  <Area type="monotone" dataKey="total_flows" stroke="#0ea5e9" fill="rgba(14, 165, 233, 0.2)" name="Total Flows" />
                  <Area type="monotone" dataKey="malicious_flows" stroke="#ef4444" fill="rgba(239, 68, 68, 0.2)" name="Malicious Flows" />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
                No window data recorded
              </div>
            )}
          </div>
        </div>

        {/* Malicious Rate Over Windows */}
        <div className="card">
          <div className="card-header">
            <div style={{ fontWeight: 600 }}>Threat Rate Trend (%)</div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Malicious / Total</span>
          </div>
          <div style={{ width: '100%', height: 260 }}>
            {windows.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={windows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="window_start" stroke="var(--text-muted)" tick={{ fontSize: 10 }} />
                  <YAxis stroke="var(--text-muted)" tick={{ fontSize: 10 }} unit="%" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-secondary)',
                      borderColor: 'var(--border-color)',
                      borderRadius: 8,
                      fontSize: '0.8rem',
                    }}
                  />
                  <Line type="monotone" dataKey="malicious_rate" stroke="#f59e0b" strokeWidth={2} dot={{ r: 3 }} name="Attack Rate" />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
                No window metrics recorded
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Windows Table */}
      <div className="card">
        <div className="card-header">
          <div style={{ fontWeight: 600 }}>Sliding Window Summary Table</div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Recent 15 intervals</span>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Window Start</th>
                <th>Total Flows</th>
                <th>Benign Flows</th>
                <th>Malicious Flows</th>
                <th>Threat Rate</th>
                <th>Aggregate Bandwidth</th>
              </tr>
            </thead>
            <tbody>
              {windows.length > 0 ? (
                windows.map((w, idx) => (
                  <tr key={idx}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem' }}>{w.window_start}</td>
                    <td style={{ fontWeight: 600 }}>{w.total_flows}</td>
                    <td style={{ color: 'var(--accent-green)' }}>{w.benign_flows}</td>
                    <td style={{ color: 'var(--accent-red)', fontWeight: 600 }}>{w.malicious_flows}</td>
                    <td>
                      <span className="badge badge-yellow">
                        {typeof w.malicious_rate === 'number' ? `${(w.malicious_rate * 100).toFixed(1)}%` : w.malicious_rate}
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-muted)' }}>
                      {w.total_bytes ? `${(w.total_bytes / 1024).toFixed(1)} KB` : '0 KB'}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                    No window aggregations available. Run Batch ETL or Structured Streaming.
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
