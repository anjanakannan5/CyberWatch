import React from 'react';
import { Routes, Route, NavLink } from 'react-router-dom';
import {
  ShieldAlert,
  Activity,
  AlertTriangle,
  BarChart3,
  BrainCircuit,
  CalendarDays,
  Database,
  Server,
  Info,
  Zap,
} from 'lucide-react';

import Overview from './pages/Overview';
import LiveTraffic from './pages/LiveTraffic';
import ThreatDetection from './pages/ThreatDetection';
import WindowAnalytics from './pages/WindowAnalytics';
import MachineLearning from './pages/MachineLearning';
import HistoricalReports from './pages/HistoricalReports';
import EventExplorer from './pages/EventExplorer';
import SystemStatus from './pages/SystemStatus';
import ProjectInfo from './pages/ProjectInfo';

const navItems = [
  { path: '/', label: 'Overview', icon: ShieldAlert },
  { path: '/live', label: 'Live Traffic', icon: Activity },
  { path: '/threats', label: 'Threat Detection', icon: AlertTriangle },
  { path: '/analytics', label: '5-Min Analytics', icon: BarChart3 },
  { path: '/ml', label: 'Machine Learning', icon: BrainCircuit },
  { path: '/reports', label: 'Historical Reports', icon: CalendarDays },
  { path: '/events', label: 'Event Explorer', icon: Database },
  { path: '/status', label: 'System Status', icon: Server },
  { path: '/about', label: 'Project Info', icon: Info },
];

export default function App() {
  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: 'var(--bg-primary)' }}>
      {/* Sidebar Navigation */}
      <aside
        style={{
          width: 240,
          background: 'var(--bg-secondary)',
          borderRight: '1px solid var(--border-color)',
          display: 'flex',
          flexDirection: 'column',
          position: 'fixed',
          top: 0,
          left: 0,
          bottom: 0,
          zIndex: 100,
        }}
      >
        {/* Brand header */}
        <div style={{ padding: '1.25rem 1rem', borderBottom: '1px solid var(--border-color)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <div
              style={{
                width: 32,
                height: 32,
                borderRadius: 8,
                background: 'linear-gradient(135deg, #0ea5e9, #8b5cf6)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                boxShadow: '0 0 12px rgba(14, 165, 233, 0.4)',
              }}
            >
              <Zap size={18} color="#fff" />
            </div>
            <div>
              <div style={{ fontWeight: 700, fontSize: '1.1rem', letterSpacing: '-0.02em', color: '#fff' }}>
                Cyber<span style={{ color: 'var(--accent-blue)' }}>Watch</span>
              </div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>SOC Real-Time Platform</div>
            </div>
          </div>
        </div>

        {/* Navigation list */}
        <nav style={{ flex: 1, padding: '0.75rem 0.5rem', overflowY: 'auto' }}>
          {navItems.map(({ path, label, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              end={path === '/'}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                padding: '0.65rem 0.85rem',
                borderRadius: 8,
                marginBottom: '4px',
                textDecoration: 'none',
                color: isActive ? '#fff' : 'var(--text-secondary)',
                backgroundColor: isActive ? 'rgba(14, 165, 233, 0.15)' : 'transparent',
                borderLeft: isActive ? '3px solid var(--accent-blue)' : '3px solid transparent',
                fontWeight: isActive ? 600 : 400,
                fontSize: '0.875rem',
                transition: 'all 0.15s ease',
              })}
            >
              <Icon size={18} color="currentColor" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Academic metadata footer */}
        <div
          style={{
            padding: '0.85rem 1rem',
            borderTop: '1px solid var(--border-color)',
            fontSize: '0.72rem',
            color: 'var(--text-muted)',
            lineHeight: 1.4,
          }}
        >
          <div style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>M.Sc. Software Systems</div>
          <div>Semester V · Big Data & Modern DB</div>
          <div>Applied Mathematics & CS</div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main style={{ marginLeft: 240, flex: 1, padding: '1.75rem 2rem', minHeight: '100vh', maxWidth: 'calc(100vw - 240px)' }}>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/live" element={<LiveTraffic />} />
          <Route path="/threats" element={<ThreatDetection />} />
          <Route path="/analytics" element={<WindowAnalytics />} />
          <Route path="/ml" element={<MachineLearning />} />
          <Route path="/reports" element={<HistoricalReports />} />
          <Route path="/events" element={<EventExplorer />} />
          <Route path="/status" element={<SystemStatus />} />
          <Route path="/about" element={<ProjectInfo />} />
        </Routes>
      </main>
    </div>
  );
}
