import { useState, useEffect, useCallback } from 'react';
import { RefreshCw, Search, X, ChevronLeft, ChevronRight, Play, CheckCircle, XCircle, RotateCcw } from 'lucide-react';
import { printJobsApi } from '../api/printJobsApi';
import { useApp }       from '../context/AppContext';
import './PrintJobs.css';

const JOB_STATUSES = ['all','queued','processing','printing','completed','failed','cancelled'];

const STATUS_COLORS = {
  queued:     '#6366f1', processing: '#f59e0b', printing: '#06b6d4',
  completed:  '#22c55e', failed:     '#ef4444', cancelled:'#94a3b8',
};

function StatusBadge({ status }) {
  const c = STATUS_COLORS[status] || '#94a3b8';
  return <span className="ord-badge" style={{ '--bc': c }}>{status}</span>;
}

function fmtDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

function Spinner() { return <div className="page-loading"><div className="page-spinner" /></div>; }

export default function PrintJobs() {
  const { addToast } = useApp();
  const [jobs,     setJobs]     = useState([]);
  const [total,    setTotal]    = useState(0);
  const [page,     setPage]     = useState(1);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState('');
  const [tab,      setTab]      = useState('all');
  const [busy,     setBusy]     = useState(null); // job id being updated

  const PAGE_SIZE = 15;

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const params = { page, page_size: PAGE_SIZE, ...(tab !== 'all' && { status: tab }) };
      const data = await printJobsApi.list(params);
      setJobs(data.items || []);
      setTotal(data.total || 0);
    } catch (e) { setError(e.detail || 'Failed to load print jobs.'); }
    finally { setLoading(false); }
  }, [page, tab]);

  useEffect(() => { setPage(1); }, [tab]);
  useEffect(() => { load(); }, [load]);

  async function transition(jobId, newStatus, label) {
    setBusy(jobId);
    try {
      const updated = await printJobsApi.updateStatus(jobId, newStatus);
      setJobs(prev => prev.map(j => j.id === updated.id ? updated : j));
      addToast(`Job ${label}.`, 'success');
    } catch (e) {
      addToast(e.detail || 'Status update failed.', 'error');
    } finally {
      setBusy(null);
    }
  }

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div className="printjobs-page">
      {/* Notice */}
      <div className="prt-notice" style={{ marginBottom: 0 }}>
        <span style={{ fontSize: 12 }}>
          Print job actions are simulated — no physical printer is contacted. Status changes are stored in the database only.
        </span>
      </div>

      {/* Tabs */}
      <div className="ord-tabs">
        {JOB_STATUSES.map(s => (
          <button key={s} className={`ord-tab ${tab === s ? 'ord-tab--active' : ''}`}
            onClick={() => { setTab(s); setPage(1); }}>
            {s.charAt(0).toUpperCase() + s.slice(1)}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="card">
        <div className="ord-table-meta" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span className="text-sm text-muted">{total} job{total !== 1 ? 's' : ''}</span>
          <button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13} />Refresh</button>
        </div>

        {loading ? <Spinner /> : error ? (
          <div className="page-error"><p>{error}</p><button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13} />Retry</button></div>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Job ID</th><th>Order</th><th>Document</th>
                  <th>Printer</th><th>Copies</th><th>Status</th>
                  <th>Created</th><th>Updated</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {jobs.length === 0 && (
                  <tr><td colSpan={9} style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '40px 0' }}>
                    No print jobs found.
                  </td></tr>
                )}
                {jobs.map(j => (
                  <tr key={j.id}>
                    <td><span className="ord-num">#{j.id}</span></td>
                    <td><span className="ord-num">{j.order_number || `#${j.order_id}`}</span></td>
                    <td><span className="ord-doc">{j.document_name || '—'}</span></td>
                    <td>{j.printer_name || '—'}</td>
                    <td>{j.copies}</td>
                    <td><StatusBadge status={j.status} /></td>
                    <td className="ord-date">{fmtDate(j.created_at)}</td>
                    <td className="ord-date">{fmtDate(j.updated_at)}</td>
                    <td>
                      <div style={{ display: 'flex', gap: 4 }}>
                        {j.status === 'queued' && (
                          <button className="btn btn-primary btn-sm" disabled={busy === j.id}
                            onClick={() => transition(j.id, 'processing', 'started')}>
                            <Play size={12} />Start
                          </button>
                        )}
                        {j.status === 'processing' && (
                          <button className="btn btn-primary btn-sm" disabled={busy === j.id}
                            onClick={() => transition(j.id, 'printing', 'printing')}>
                            <Play size={12} />Print
                          </button>
                        )}
                        {j.status === 'printing' && (
                          <button className="btn btn-success btn-sm" disabled={busy === j.id}
                            onClick={() => transition(j.id, 'completed', 'completed')}>
                            <CheckCircle size={12} />Done
                          </button>
                        )}
                        {j.status === 'failed' && (
                          <button className="btn btn-secondary btn-sm" disabled={busy === j.id}
                            onClick={() => transition(j.id, 'queued', 're-queued')}>
                            <RotateCcw size={12} />Retry
                          </button>
                        )}
                        {['queued','processing'].includes(j.status) && (
                          <button className="btn btn-danger btn-sm" disabled={busy === j.id}
                            onClick={() => transition(j.id, 'cancelled', 'cancelled')}>
                            <XCircle size={12} />Cancel
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {totalPages > 1 && (
          <div className="ord-pagination">
            <button className="icon-btn" onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}><ChevronLeft size={15} /></button>
            <span className="text-sm text-muted">Page {page} of {totalPages}</span>
            <button className="icon-btn" onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}><ChevronRight size={15} /></button>
          </div>
        )}
      </div>
    </div>
  );
}
