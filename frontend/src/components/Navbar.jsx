import React, { useState } from 'react';
import { NavLink, Link } from 'react-router-dom';
import {
  Shield,
  Activity,
  Search,
  BarChart2,
  Server,
  Play,
  Square,
  Info,
  Radio,
  ExternalLink,
  X,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';

export default function Navbar({ onOpenAbout }) {
  const { data: statusData } = useApi(() => cyberWatchApi.getServicesStatus(), 10000);
  const { data: simStatus, refetch: refetchSim } = useApi(() => cyberWatchApi.getSimulationStatus(), 5000);

  const [simLoading, setSimLoading] = useState(false);

  const isSimRunning = simStatus?.running || false;
  const isApiConnected = statusData?.api?.connected !== false;
  const isDuckDbConnected = statusData?.duckdb?.connected !== false;
  const isHbaseFallback = statusData?.hbase?.fallback_mode === true;

  const handleToggleSim = async () => {
    setSimLoading(true);
    try {
      if (isSimRunning) {
        await cyberWatchApi.stopSimulation();
      } else {
        await cyberWatchApi.startSimulation({ mode: 'synthetic', rate: 25, max_events: 1000 });
      }
      refetchSim();
    } catch (e) {
      console.error('Failed to toggle simulation', e);
    } finally {
      setSimLoading(false);
    }
  };

  return (
    <header className="top-navbar">
      {/* Brand & Symbol */}
      <Link to="/" className="brand-section">
        <div className="brand-logo-badge">
          <Shield size={19} strokeWidth={2.2} />
        </div>
        <div>
          <div className="brand-title">
            CYBER<span style={{ color: 'var(--copper)' }}>WATCH</span>
          </div>
          <div className="brand-subtitle">
            THREAT COMMAND // M.SC. AMCS
          </div>
        </div>
      </Link>

      {/* Main Workspaces Nav */}
      <nav className="nav-links">
        <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Activity size={15} />
          <span>Overview</span>
        </NavLink>
        <NavLink to="/live" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Radio size={15} />
          <span>Live Traffic</span>
        </NavLink>
        <NavLink to="/investigations" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Search size={15} />
          <span>Investigations</span>
        </NavLink>
        <NavLink to="/analytics" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <BarChart2 size={15} />
          <span>Analytics</span>
        </NavLink>
        <NavLink to="/infrastructure" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          <Server size={15} />
          <span>Infrastructure</span>
        </NavLink>
      </nav>

      {/* Real-time Status & Telemetry Controls */}
      <div className="navbar-actions">
        {/* Simulation Quick Control */}
        <button
          onClick={handleToggleSim}
          disabled={simLoading}
          className={`btn ${isSimRunning ? 'btn-primary' : 'btn-secondary'}`}
          style={{
            padding: '0.35rem 0.65rem',
            fontSize: '0.75rem',
            fontFamily: 'var(--font-mono)',
          }}
          title={isSimRunning ? 'Stop background event producer' : 'Start synthetic event producer'}
        >
          {isSimRunning ? (
            <>
              <Square size={12} fill="currentColor" />
              <span>PRODUCER: ON</span>
            </>
          ) : (
            <>
              <Play size={12} fill="currentColor" />
              <span>PRODUCER: IDLE</span>
            </>
          )}
        </button>

        {/* Live System Connectivity Pill */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            padding: '0.35rem 0.75rem',
            background: 'var(--surface-sunken)',
            border: '1px solid var(--border-default)',
            borderRadius: 4,
            fontSize: '0.72rem',
            fontFamily: 'var(--font-mono)',
          }}
        >
          <span className={`live-pulse ${isApiConnected ? '' : 'copper'}`} />
          <span style={{ color: isApiConnected ? 'var(--sage-light)' : 'var(--copper)' }}>
            {isApiConnected ? 'SYSTEM ONLINE' : 'API DISCONNECTED'}
          </span>
          {isHbaseFallback && (
            <span
              style={{
                background: 'rgba(214, 197, 168, 0.15)',
                color: 'var(--sand)',
                padding: '0.1rem 0.35rem',
                borderRadius: 2,
                fontSize: '0.65rem',
              }}
              title="HBase running in documented local fallback mode via DuckDB"
            >
              HBASE: FB
            </span>
          )}
        </div>

        {/* Academic Specs / Project Info */}
        <button
          onClick={onOpenAbout}
          className="btn-ghost"
          style={{ padding: '0.35rem 0.5rem' }}
          title="Academic Specifications & Traceability"
        >
          <Info size={16} />
        </button>
      </div>
    </header>
  );
}
