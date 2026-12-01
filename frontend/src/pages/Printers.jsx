import { useState, useEffect, useCallback } from 'react';
import { Plus, RefreshCw, Printer, Wifi, WifiOff, Edit2, Trash2, X, Save, AlertTriangle } from 'lucide-react';
import { printersApi } from '../api/printersApi';
import { useApp }      from '../context/AppContext';
import './Printers.css';

function fmtDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}
function Spinner() { return <div className="page-loading"><div className="page-spinner" /></div>; }

// ── Add / Edit modal ──────────────────────────────────────────────────────

function PrinterModal({ printer, onClose, onSave }) {
  const { addToast } = useApp();
  const isEdit = !!printer;
  const [form, setForm] = useState({
    name:        printer?.name        || '',
    printer_key: printer?.printer_key || '',
    status:      printer?.status      || 'offline',
  });
  const [busy, setBusy] = useState(false);

  function set(k) { return e => setForm(p => ({ ...p, [k]: e.target.value })); }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!form.name.trim()) return;
    setBusy(true);
    try {
      const saved = isEdit
        ? await printersApi.update(printer.id, form)
        : await printersApi.create(form);
      onSave(saved, isEdit);
      addToast(`Printer ${isEdit ? 'updated' : 'added'}.`, 'success');
      onClose();
    } catch (err) {
      addToast(err.detail || 'Save failed.', 'error');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="drawer-overlay" onClick={e => e.target === e.currentTarget && onClose()}>
      <aside className="drawer" style={{ maxWidth: 400 }}>
        <div className="drawer-header">
          <h2 className="drawer-title">{isEdit ? 'Edit Printer' : 'Add Printer'}</h2>
          <button className="icon-btn" onClick={onClose}><X size={16} /></button>
        </div>
        <div className="drawer-body">
          <div className="prt-notice">
            <AlertTriangle size={13} />
            <span>Printer connections are simulated. No physical printer is contacted.</span>
          </div>
          <form onSubmit={handleSubmit} className="login-form">
            <div className="form-group">
              <label className="form-label">Printer Name *</label>
              <input className="input" value={form.name} onChange={set('name')} placeholder="e.g. HP LaserJet Pro" required />
            </div>
            <div className="form-group">
              <label className="form-label">Printer Key <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>(optional — for future PrintNode)</span></label>
              <input className="input" value={form.printer_key} onChange={set('printer_key')} placeholder="PrintNode printer ID" />
            </div>
            <div className="form-group">
              <label className="form-label">Status</label>
              <select className="select" value={form.status} onChange={set('status')} style={{ width: '100%' }}>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
                <option value="busy">Busy</option>
              </select>
            </div>
            <button type="submit" className="btn btn-primary" disabled={busy} style={{ justifyContent: 'center' }}>
              <Save size={14} />{busy ? 'Saving…' : 'Save Printer'}
            </button>
          </form>
        </div>
      </aside>
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────

export default function Printers() {
  const { addToast } = useApp();
  const [printers, setPrinters] = useState([]);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState('');
  const [modal,    setModal]    = useState(null); // null | 'add' | printer-object

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try { setPrinters(await printersApi.list()); }
    catch (e) { setError(e.detail || 'Failed to load printers.'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  function handleSaved(saved, isEdit) {
    if (isEdit) {
      setPrinters(prev => prev.map(p => p.id === saved.id ? saved : p));
    } else {
      setPrinters(prev => [...prev, saved]);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm('Remove this printer? Existing print jobs referencing it will remain.')) return;
    try {
      await printersApi.delete(id);
      setPrinters(prev => prev.filter(p => p.id !== id));
      addToast('Printer removed.', 'success');
    } catch (e) {
      addToast(e.detail || 'Delete failed.', 'error');
    }
  }

  async function toggleStatus(printer) {
    const next = printer.status === 'online' ? 'offline' : 'online';
    try {
      const updated = await printersApi.update(printer.id, { status: next });
      setPrinters(prev => prev.map(p => p.id === updated.id ? updated : p));
      addToast(`${printer.name} set to ${next}.`, 'success');
    } catch (e) {
      addToast(e.detail || 'Update failed.', 'error');
    }
  }

  return (
    <div className="printers-page">
      <div className="pricing-toolbar">
        <div>
          <h2 className="section-title">Printers</h2>
          <p className="section-subtitle">Registered printers for this shop. All statuses are simulated — no physical connection is made.</p>
        </div>
        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
          <button className="btn btn-primary" onClick={() => setModal('add')}><Plus size={14} />Add Printer</button>
          <button className="btn btn-secondary" onClick={load}><RefreshCw size={14} /></button>
        </div>
      </div>

      {loading ? <Spinner /> : error ? (
        <div className="page-error"><p>{error}</p><button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13} />Retry</button></div>
      ) : printers.length === 0 ? (
        <div className="card prt-empty">
          <Printer size={32} style={{ color: 'var(--text-muted)' }} />
          <p className="text-muted">No printers registered yet.</p>
          <button className="btn btn-primary" onClick={() => setModal('add')}><Plus size={14} />Add your first printer</button>
        </div>
      ) : (
        <div className="prt-grid">
          {printers.map(p => (
            <div className="card prt-card" key={p.id}>
              <div className="prt-card-header">
                <div className="prt-icon-wrap">
                  <Printer size={20} style={{ color: 'var(--color-primary-600)' }} />
                </div>
                <div className="prt-status-row">
                  {p.status === 'online'
                    ? <span className="prt-online"><Wifi size={12} />Online</span>
                    : p.status === 'busy'
                    ? <span className="prt-busy"><Wifi size={12} />Busy</span>
                    : <span className="prt-offline"><WifiOff size={12} />Offline</span>
                  }
                </div>
              </div>

              <h3 className="prt-name">{p.name}</h3>
              {p.printer_key && (
                <p className="prt-key">Key: <code>{p.printer_key}</code></p>
              )}

              <div className="prt-meta">
                <div className="prt-meta-row"><span>Jobs in queue</span><span>{p.current_jobs}</span></div>
                <div className="prt-meta-row"><span>Last updated</span><span>{fmtDate(p.updated_at)}</span></div>
              </div>

              <div className="prt-actions">
                <button
                  className={`btn btn-sm ${p.status === 'online' ? 'btn-secondary' : 'btn-success'}`}
                  onClick={() => toggleStatus(p)}
                >
                  {p.status === 'online' ? 'Set Offline' : 'Set Online'}
                </button>
                <button className="icon-btn icon-btn-sm" onClick={() => setModal(p)} title="Edit"><Edit2 size={13} /></button>
                <button className="icon-btn icon-btn-sm" style={{ color: 'var(--color-danger-500)' }} onClick={() => handleDelete(p.id)} title="Remove"><Trash2 size={13} /></button>
              </div>
            </div>
          ))}
        </div>
      )}

      {modal && (
        <PrinterModal
          printer={modal === 'add' ? null : modal}
          onClose={() => setModal(null)}
          onSave={handleSaved}
        />
      )}
    </div>
  );
}
