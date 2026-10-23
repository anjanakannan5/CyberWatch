import React from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import { ShieldCheck, AlertOctagon, Activity, ShieldAlert, Radio } from 'lucide-react';
import {
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

const CHART_COLORS = ['#10b981', '#ef4444', '#f59e0b', '#8b5cf6', '#0ea5e9', '#ec4899', '#06b6d4'];

function StatCard({ title, value, subtitle, color, icon: Icon }) {
  return (
    <div className="card" style={{ flex: '1 1 220px' }}>
      <div className="card-header">
        <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', fontWeight: 500 }}>{title}</span>
        {Icon && <Icon size={20} color={color} />}
      </div>
      <div style={{ fontSize: '2.1rem', fontWeight: 700, color, fontFamily: 'var(--font-mono)' }}>
        {value}
      </div>
      {subtitle && (
        <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '0.35rem' }}>
          {subtitle}
        </div>
      )}
    </div>
  );
}

export default function Overview() {
  const { data: overview, loading, error, refetch } = useApi(() => cyberWatchApi.getOverview(), 5000);
  const { data: attackDist } = useApi(() => cyberWatchApi.getAttackDistribution(), 10000);

  if (loading && !overview) {
    return <div style={{ color: 'var(--text-muted)', padding: '2rem' }}>Loading SOC overview metrics...</div>;
  }

  const stats = overview || {};
  const isEmpty = stats.empty_state;

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700, letterSpacing: '-0.02em' }}>Security Operations Overview</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem', marginTop: '0.2rem' }}>
            Continuous ingestion, distributed stream analytics, and machine-learning threat detection
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span className="badge badge-green">
            <Radio size={12} className="animate-pulse" /> Live Stream
          </span>
          <button className="btn-secondary" onClick={refetch}>Refresh</button>
        </div>
      </div>

      {isEmpty && (
        <div className="card" style={{ marginBottom: '1.5rem', borderLeft: '4px solid var(--accent-yellow)', background: 'rgba(245, 158, 11, 0.05)' }}>
          <div style={{ fontWeight: 600, color: 'var(--accent-yellow)', marginBottom: '0.25rem' }}>Pipeline Ingestion Ready</div>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{stats.instructions || 'Run dataset replay or synthetic producer to feed Kafka.'}</div>
        </div>
      )}

      {/* KPI Stat Cards */}
      <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
        <StatCard
          title="Total Events Analyzed"
          value={stats.total_events?.toLocaleString() || '0'}
          subtitle="Processed network flows"
          color="var(--accent-blue)"
          icon={Activity}
        />
        <StatCard
          title="Benign Traffic"
          value={stats.benign_count?.toLocaleString() || '0'}
          subtitle={`${stats.benign_pct || 0}% normal corporate traffic`}
          color="var(--accent-green)"
          icon={ShieldCheck}
        />
        <StatCard
          title="Malicious Flows"
          value={stats.malicious_count?.toLocaleString() || '0'}
          subtitle={`${stats.malicious_pct || 0}% identified attack vectors`}
          color="var(--accent-red)"
          icon={AlertOctagon}
        />
        <StatCard
          title="Active Threat Alerts"
          value={stats.active_alerts?.toLocaleString() || '0'}
          subtitle="Triggered rules & ML detections"
          color="var(--accent-violet)"
          icon={ShieldAlert}
        />
      </div>

      {/* Charts Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '1.5rem' }}>
        {/* Attack Category Pie Chart */}
        <div className="card">
          <div className="card-header">
            <div style={{ fontWeight: 600 }}>Attack Class Distribution</div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>CIC-IDS2017 Normalized</span>
          </div>
          <div style={{ width: '100%', height: 280 }}>
            {attackDist && attackDist.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={attackDist}
                    dataKey="count"
                    nameKey="label"
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={95}
                    paddingAngle={3}
                  >
                    {attackDist.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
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
                  <Legend wrapperStyle={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
                No attack distribution data available
              </div>
            )}
          </div>
        </div>

        {/* Attack Volume Bar Chart */}
        <div className="card">
          <div className="card-header">
            <div style={{ fontWeight: 600 }}>Flow Volume by Threat Category</div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Total Records</span>
          </div>
          <div style={{ width: '100%', height: 280 }}>
            {attackDist && attackDist.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={attackDist} layout="vertical" margin={{ left: 20, right: 20 }}>
                  <XAxis type="number" stroke="var(--text-muted)" tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="label" stroke="var(--text-muted)" tick={{ fontSize: 11 }} width={90} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-secondary)',
                      borderColor: 'var(--border-color)',
                      borderRadius: 8,
                      fontSize: '0.8rem',
                    }}
                  />
                  <Bar dataKey="count" fill="var(--accent-blue)" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
                No flow metrics available
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
