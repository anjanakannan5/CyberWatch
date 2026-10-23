import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { cyberWatchApi } from '../services/api';
import { Search, ChevronLeft, ChevronRight, X, Info } from 'lucide-react';

export default function EventExplorer() {
  const [page, setPage] = useState(1);
  const [perPage] = useState(15);
  const [selectedEvent, setSelectedEvent] = useState(null);

  const { data: eventsData, loading, refetch } = useApi(
    () => cyberWatchApi.getEvents({ page, per_page: perPage }),
    0,
    [page, perPage]
  );

  const events = eventsData?.events || [];
  const total = eventsData?.total || 0;
  const totalPages = Math.ceil(total / perPage) || 1;

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Event Explorer & Forensics</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
            Detailed record inspection across Apache HBase operational store and DuckDB fact tables
          </p>
        </div>
        <button className="btn-secondary" onClick={refetch}>Refresh Events</button>
      </div>

      {/* Events Table Card */}
      <div className="card">
        <div className="card-header">
          <div style={{ fontWeight: 600 }}>Network Flow Records ({total.toLocaleString()} total)</div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Page {page} of {totalPages}
          </div>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Flow ID</th>
                <th>Source IP</th>
                <th>Port</th>
                <th>Destination IP</th>
                <th>Port</th>
                <th>Protocol</th>
                <th>Duration</th>
                <th>Classification</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {events.length > 0 ? (
                events.map((ev) => (
                  <tr key={ev.flow_id} style={{ cursor: 'pointer' }} onClick={() => setSelectedEvent(ev)}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                      {ev.flow_id ? String(ev.flow_id).substring(0, 12) : 'N/A'}...
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem', fontWeight: 500 }}>
                      {ev.src_ip}
                    </td>
                    <td>{ev.src_port}</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem', fontWeight: 500 }}>
                      {ev.dst_ip}
                    </td>
                    <td>{ev.dst_port}</td>
                    <td>{ev.protocol === 6 ? 'TCP' : ev.protocol === 17 ? 'UDP' : 'ICMP'}</td>
                    <td style={{ color: 'var(--text-secondary)' }}>{ev.flow_duration} μs</td>
                    <td>
                      <span className={`badge ${ev.is_malicious ? 'badge-red' : 'badge-green'}`}>
                        {ev.label || (ev.is_malicious ? 'Malicious' : 'Benign')}
                      </span>
                    </td>
                    <td>
                      <button
                        className="btn-secondary"
                        style={{ padding: '0.2rem 0.6rem', fontSize: '0.75rem' }}
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedEvent(ev);
                        }}
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="9" style={{ textAlign: 'center', padding: '2.5rem', color: 'var(--text-muted)' }}>
                    No events found. Start event generation or run the ETL script.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination controls */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1rem', paddingTop: '0.75rem', borderTop: '1px solid var(--border-color)' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Showing {events.length > 0 ? (page - 1) * perPage + 1 : 0} to {Math.min(page * perPage, total)} of {total}
          </div>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              className="btn-secondary"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              <ChevronLeft size={16} /> Prev
            </button>
            <button
              className="btn-secondary"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              Next <ChevronRight size={16} />
            </button>
          </div>
        </div>
      </div>

      {/* Forensics Modal */}
      {selectedEvent && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '2rem',
          }}
          onClick={() => setSelectedEvent(null)}
        >
          <div
            className="card"
            style={{ width: '100%', maxWidth: 700, maxHeight: '85vh', overflowY: 'auto' }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="card-header">
              <div style={{ fontWeight: 700, fontSize: '1.1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Info size={18} color="var(--accent-blue)" /> Flow Forensic Record
              </div>
              <button
                style={{ background: 'transparent', color: 'var(--text-muted)', padding: '0.25rem' }}
                onClick={() => setSelectedEvent(null)}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '1rem', fontSize: '0.85rem' }}>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Flow ID:</span>
                <div style={{ fontFamily: 'var(--font-mono)', wordBreak: 'break-all' }}>{selectedEvent.flow_id}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Timestamp:</span>
                <div style={{ fontFamily: 'var(--font-mono)' }}>{selectedEvent.timestamp}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Source:</span>
                <div style={{ fontFamily: 'var(--font-mono)' }}>{selectedEvent.src_ip}:{selectedEvent.src_port}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Destination:</span>
                <div style={{ fontFamily: 'var(--font-mono)' }}>{selectedEvent.dst_ip}:{selectedEvent.dst_port}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Protocol:</span>
                <div>{selectedEvent.protocol === 6 ? 'TCP (6)' : selectedEvent.protocol === 17 ? 'UDP (17)' : selectedEvent.protocol}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Flow Duration:</span>
                <div>{selectedEvent.flow_duration} μs</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Forward Packets / Bytes:</span>
                <div>{selectedEvent.total_fwd_packets} pkts / {selectedEvent.total_fwd_bytes} bytes</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Backward Packets / Bytes:</span>
                <div>{selectedEvent.total_bwd_packets} pkts / {selectedEvent.total_bwd_bytes} bytes</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Attack Label:</span>
                <div>
                  <span className={`badge ${selectedEvent.is_malicious ? 'badge-red' : 'badge-green'}`}>
                    {selectedEvent.label}
                  </span>
                </div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Data Provenance:</span>
                <div>
                  {selectedEvent.is_synthetic ? (
                    <span className="badge badge-yellow">Synthetic Fixture</span>
                  ) : (
                    <span className="badge badge-blue">Captured CIC-IDS2017</span>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
