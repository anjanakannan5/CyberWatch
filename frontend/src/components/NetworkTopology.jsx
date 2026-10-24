import React, { useState, useMemo } from 'react';
import { Shield, Server, Laptop, AlertOctagon, Filter, RefreshCw, ZoomIn, Info } from 'lucide-react';

export default function NetworkTopology({ events = [], onSelectEvent, onSelectNode }) {
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [filterMode, setFilterMode] = useState('all'); // 'all', 'malicious', 'benign'

  // Extract real nodes and links from events
  const { nodes, links, stats } = useMemo(() => {
    const srcMap = new Map();
    const dstMap = new Map();
    const linkMap = new Map();

    const filteredEvents = events.filter((ev) => {
      if (filterMode === 'malicious') return ev.is_malicious;
      if (filterMode === 'benign') return !ev.is_malicious;
      return true;
    });

    filteredEvents.slice(0, 30).forEach((ev) => {
      const src = ev.src_ip || '192.168.10.14';
      const dst = ev.dst_ip || '192.168.10.50';
      const isMalicious = Boolean(ev.is_malicious);
      const label = ev.label || (isMalicious ? 'Threat' : 'BENIGN');

      // Aggregate source nodes
      if (!srcMap.has(src)) {
        srcMap.set(src, {
          id: src,
          type: 'source',
          ip: src,
          flowCount: 0,
          maliciousCount: 0,
          attacks: new Set(),
        });
      }
      const sNode = srcMap.get(src);
      sNode.flowCount += 1;
      if (isMalicious) {
        sNode.maliciousCount += 1;
        sNode.attacks.add(label);
      }

      // Aggregate destination nodes
      if (!dstMap.has(dst)) {
        dstMap.set(dst, {
          id: dst,
          type: 'destination',
          ip: dst,
          flowCount: 0,
          maliciousCount: 0,
          ports: new Set(),
        });
      }
      const dNode = dstMap.get(dst);
      dNode.flowCount += 1;
      if (isMalicious) dNode.maliciousCount += 1;
      if (ev.dst_port) dNode.ports.add(ev.dst_port);

      // Aggregate links
      const linkKey = `${src}->${dst}`;
      if (!linkMap.has(linkKey)) {
        linkMap.set(linkKey, {
          id: linkKey,
          source: src,
          target: dst,
          flowCount: 0,
          isMalicious: false,
          attack: label,
          protocol: ev.protocol,
          event: ev,
        });
      }
      const l = linkMap.get(linkKey);
      l.flowCount += 1;
      if (isMalicious) {
        l.isMalicious = true;
        l.attack = label;
      }
    });

    // Layout coordinates
    // SVG viewBox: 0 0 800 360
    const srcList = Array.from(srcMap.values()).slice(0, 6);
    const dstList = Array.from(dstMap.values()).slice(0, 4);

    const srcSpacing = 320 / Math.max(1, srcList.length);
    srcList.forEach((n, idx) => {
      n.x = 90;
      n.y = 35 + idx * srcSpacing + srcSpacing / 2;
    });

    const dstSpacing = 320 / Math.max(1, dstList.length);
    dstList.forEach((n, idx) => {
      n.x = 710;
      n.y = 35 + idx * dstSpacing + dstSpacing / 2;
    });

    // Core gateway node in the center (representing Kafka / Spark Stream Ingress)
    const gatewayNode = {
      id: 'gateway-soc',
      type: 'gateway',
      ip: '10.0.0.1 (STREAM ENGINE)',
      label: 'Spark Streaming Core',
      x: 400,
      y: 180,
      flowCount: filteredEvents.length,
      maliciousCount: filteredEvents.filter((e) => e.is_malicious).length,
    };

    const allNodes = [...srcList, gatewayNode, ...dstList];
    const nodeCoords = new Map(allNodes.map((n) => [n.id, n]));

    const computedLinks = [];
    Array.from(linkMap.values()).forEach((l) => {
      const s = nodeCoords.get(l.source);
      const d = nodeCoords.get(l.target);
      if (s && d) {
        computedLinks.push({
          ...l,
          x1: s.x,
          y1: s.y,
          x2: gatewayNode.x,
          y2: gatewayNode.y,
          x3: d.x,
          y3: d.y,
        });
      }
    });

    return {
      nodes: allNodes,
      links: computedLinks,
      stats: {
        totalSources: srcMap.size,
        totalTargets: dstMap.size,
        maliciousLinks: computedLinks.filter((l) => l.isMalicious).length,
      },
    };
  }, [events, filterMode]);

  const activeNode = nodes.find((n) => n.id === selectedNodeId);

  return (
    <div className="panel" style={{ padding: '1rem 1.25rem' }}>
      {/* Topology Header Controls */}
      <div className="panel-header" style={{ marginBottom: '0.75rem' }}>
        <div>
          <div className="panel-title">
            <Shield size={16} color="var(--copper)" />
            <span>Active Network Threat Topology & Flow Matrix</span>
          </div>
          <div className="panel-subtitle">
            Ingress Sources → Kafka / PySpark Filter Gateway → Protected Infrastructure Targets
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          {/* Filter toggle */}
          <div style={{ display: 'flex', background: 'var(--bg-obsidian-deep)', borderRadius: 4, padding: 2, border: '1px solid var(--border-default)' }}>
            <button
              className="btn-ghost"
              style={{
                padding: '0.25rem 0.5rem',
                fontSize: '0.72rem',
                color: filterMode === 'all' ? 'var(--sand-light)' : 'var(--text-muted)',
                background: filterMode === 'all' ? 'var(--surface-elevated)' : 'transparent',
              }}
              onClick={() => setFilterMode('all')}
            >
              All Flows
            </button>
            <button
              className="btn-ghost"
              style={{
                padding: '0.25rem 0.5rem',
                fontSize: '0.72rem',
                color: filterMode === 'malicious' ? 'var(--copper)' : 'var(--text-muted)',
                background: filterMode === 'malicious' ? 'var(--copper-dim)' : 'transparent',
              }}
              onClick={() => setFilterMode('malicious')}
            >
              Malicious Only
            </button>
            <button
              className="btn-ghost"
              style={{
                padding: '0.25rem 0.5rem',
                fontSize: '0.72rem',
                color: filterMode === 'benign' ? 'var(--sage-light)' : 'var(--text-muted)',
                background: filterMode === 'benign' ? 'var(--sage-dim)' : 'transparent',
              }}
              onClick={() => setFilterMode('benign')}
            >
              Benign Only
            </button>
          </div>
        </div>
      </div>

      {/* SVG Canvas */}
      <div style={{ position: 'relative', width: '100%', height: 350, background: 'var(--bg-obsidian-deep)', borderRadius: 4, border: '1px solid var(--border-subtle)', overflow: 'hidden' }}>
        <svg viewBox="0 0 800 360" style={{ width: '100%', height: '100%' }}>
          <defs>
            {/* Gradients for threat and benign flows */}
            <linearGradient id="flowCopper" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#B95F42" stopOpacity="0.8" />
              <stop offset="50%" stopColor="#D94848" stopOpacity="0.9" />
              <stop offset="100%" stopColor="#B95F42" stopOpacity="0.8" />
            </linearGradient>
            <linearGradient id="flowSage" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#65776C" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#7E9385" stopOpacity="0.6" />
            </linearGradient>

            {/* Pulsing glow filter */}
            <filter id="copperGlow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Background Grid Pattern */}
          <g opacity="0.12">
            {Array.from({ length: 9 }).map((_, i) => (
              <line key={`v-${i}`} x1={i * 100} y1="0" x2={i * 100} y2="360" stroke="#AAA9A2" strokeDasharray="3 6" />
            ))}
            {Array.from({ length: 5 }).map((_, i) => (
              <line key={`h-${i}`} x1="0" y1={i * 90} x2="800" y2={i * 90} stroke="#AAA9A2" strokeDasharray="3 6" />
            ))}
          </g>

          {/* Column Headers in SVG */}
          <text x="90" y="22" fill="var(--text-muted)" fontSize="10" fontFamily="var(--font-mono)" textAnchor="middle" letterSpacing="0.08em">
            [INGRESS SOURCE HOSTS]
          </text>
          <text x="400" y="22" fill="var(--sand)" fontSize="10" fontFamily="var(--font-mono)" textAnchor="middle" letterSpacing="0.08em">
            [SPARK STREAMING GATEWAY]
          </text>
          <text x="710" y="22" fill="var(--text-muted)" fontSize="10" fontFamily="var(--font-mono)" textAnchor="middle" letterSpacing="0.08em">
            [TARGET INFRASTRUCTURE]
          </text>

          {/* Flow Links */}
          {links.map((link) => {
            const isSelected = selectedNodeId && (link.source === selectedNodeId || link.target === selectedNodeId);
            const strokeColor = link.isMalicious ? '#B95F42' : '#65776C';
            const strokeWidth = link.isMalicious ? 2 : 1;
            const opacity = isSelected ? 1 : selectedNodeId ? 0.2 : link.isMalicious ? 0.75 : 0.35;

            // Two-segment curve through gateway
            const dPath = `M ${link.x1} ${link.y1} Q ${(link.x1 + link.x2) / 2} ${link.y1}, ${link.x2} ${link.y2} T ${link.x3} ${link.y3}`;

            return (
              <g key={link.id} style={{ cursor: 'pointer' }} onClick={() => onSelectEvent && onSelectEvent(link.event)}>
                <path
                  d={dPath}
                  fill="none"
                  stroke={strokeColor}
                  strokeWidth={strokeWidth}
                  opacity={opacity}
                  filter={link.isMalicious ? 'url(#copperGlow)' : undefined}
                />
                {/* Animated Directional Flow Dot */}
                {link.isMalicious && (
                  <circle r="2.5" fill="#F4EEE5">
                    <animateMotion path={dPath} dur="3s" repeatCount="indefinite" />
                  </circle>
                )}
              </g>
            );
          })}

          {/* Nodes */}
          {nodes.map((node) => {
            const isSelected = node.id === selectedNodeId;
            const isGateway = node.type === 'gateway';
            const isTarget = node.type === 'destination';
            const hasAttack = (node.maliciousCount || 0) > 0;

            const boxWidth = isGateway ? 130 : 120;
            const boxHeight = isGateway ? 42 : 36;
            const x = node.x - boxWidth / 2;
            const y = node.y - boxHeight / 2;

            let borderColor = 'var(--border-default)';
            let bgColor = 'var(--surface-elevated)';
            let titleColor = 'var(--text-primary)';

            if (isSelected) {
              borderColor = 'var(--sand)';
            } else if (hasAttack) {
              borderColor = 'var(--border-copper)';
            } else if (isGateway) {
              borderColor = 'var(--border-sage)';
            }

            return (
              <g
                key={node.id}
                transform={`translate(${x}, ${y})`}
                style={{ cursor: 'pointer' }}
                onClick={() => {
                  const next = isSelected ? null : node.id;
                  setSelectedNodeId(next);
                  if (onSelectNode) onSelectNode(next ? node : null);
                }}
              >
                {/* Node Box */}
                <rect
                  width={boxWidth}
                  height={boxHeight}
                  rx="3"
                  fill={bgColor}
                  stroke={borderColor}
                  strokeWidth={isSelected ? 2 : 1}
                />

                {/* Left accent bar */}
                <rect
                  width="3"
                  height={boxHeight}
                  rx="1"
                  fill={hasAttack ? 'var(--copper)' : isGateway ? 'var(--sand)' : 'var(--sage)'}
                />

                {/* Node Content */}
                <text x="12" y="15" fill={titleColor} fontSize="10.5" fontFamily="var(--font-mono)" fontWeight="600">
                  {node.ip}
                </text>
                <text x="12" y="28" fill="var(--text-muted)" fontSize="8.5" fontFamily="var(--font-mono)">
                  {isGateway
                    ? 'STREAM INGEST'
                    : hasAttack
                    ? `THREAT (${node.maliciousCount})`
                    : `NORMAL (${node.flowCount})`}
                </text>
              </g>
            );
          })}
        </svg>

        {/* Selected Node Overlay Dossier */}
        {activeNode && (
          <div
            style={{
              position: 'absolute',
              bottom: 12,
              right: 12,
              background: 'var(--surface-elevated)',
              border: '1px solid var(--border-copper)',
              borderRadius: 4,
              padding: '0.65rem 0.85rem',
              width: 260,
              boxShadow: '0 4px 14px rgba(0,0,0,0.4)',
              fontSize: '0.75rem',
              fontFamily: 'var(--font-mono)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
              <span style={{ color: 'var(--sand)', fontWeight: 600 }}>HOST DOSSIER</span>
              <button
                className="btn-ghost"
                style={{ padding: '0 4px', fontSize: '0.7rem' }}
                onClick={() => setSelectedNodeId(null)}
              >
                ✕
              </button>
            </div>
            <div>IP: <span style={{ color: 'var(--text-primary)' }}>{activeNode.ip}</span></div>
            <div>Flows: <span style={{ color: 'var(--text-primary)' }}>{activeNode.flowCount}</span></div>
            <div>Threat Flows: <span style={{ color: 'var(--copper)' }}>{activeNode.maliciousCount}</span></div>
            {activeNode.attacks && activeNode.attacks.size > 0 && (
              <div style={{ marginTop: 4, color: 'var(--copper)' }}>
                Vector: {Array.from(activeNode.attacks).join(', ')}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Legend & Summary Row */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '0.75rem', flexWrap: 'wrap', gap: '0.5rem', fontSize: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
            <span style={{ width: 12, height: 2, background: 'var(--copper)', display: 'inline-block' }} />
            <span style={{ color: 'var(--text-secondary)' }}>Malicious Ingress Flow</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
            <span style={{ width: 12, height: 2, background: 'var(--sage)', display: 'inline-block' }} />
            <span style={{ color: 'var(--text-secondary)' }}>Benign Ingress Flow</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
            <span style={{ width: 8, height: 8, borderRadius: 2, background: 'var(--sand)', display: 'inline-block' }} />
            <span style={{ color: 'var(--text-secondary)' }}>Spark Streaming Engine</span>
          </div>
        </div>

        <div style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', fontSize: '0.72rem' }}>
          TRACKING {stats.totalSources} SOURCES · {stats.totalTargets} TARGETS · {stats.maliciousLinks} THREAT PATHWAYS
        </div>
      </div>
    </div>
  );
}
