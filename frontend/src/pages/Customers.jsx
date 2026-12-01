import { useState, useEffect, useCallback } from 'react';
import { Search, RefreshCw, ChevronLeft, ChevronRight, X, User, Phone } from 'lucide-react';
import { customersApi } from '../api/customersApi';
import { useApp }       from '../context/AppContext';
import './Customers.css';

function fmtRupee(n) { return `₹${Number(n||0).toLocaleString('en-IN',{minimumFractionDigits:0})}`; }
function fmtDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'});
}
function Spinner() { return <div className="page-loading"><div className="page-spinner"/></div>; }

// ── Customer Detail Drawer ────────────────────────────────────────────────

function CustomerDrawer({ customerId, onClose }) {
  const { addToast } = useApp();
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!customerId) return;
    setLoading(true);
    customersApi.get(customerId)
      .then(setData)
      .catch(e => addToast(e.detail || 'Failed to load customer.', 'error'))
      .finally(() => setLoading(false));
  }, [customerId]);

  const c = data?.customer;
  const orders = data?.recent_orders || [];

  return (
    <div className="drawer-overlay" onClick={e => e.target === e.currentTarget && onClose()}>
      <aside className="drawer">
        <div className="drawer-header">
          <h2 className="drawer-title">{c?.phone || 'Customer'}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close"><X size={16}/></button>
        </div>

        {loading && <div style={{padding:40,textAlign:'center'}}><div className="page-spinner" style={{margin:'auto'}}/></div>}

        {!loading && c && (
          <div className="drawer-body">
            <div className="drawer-section">
              <p className="drawer-section-title"><User size={13}/> Profile</p>
              <div className="cust-profile-grid">
                <div><span className="ord-config-key">WhatsApp</span><span className="ord-config-val">{c.phone || '—'}</span></div>
                <div><span className="ord-config-key">Name</span><span className="ord-config-val">{c.name}</span></div>
                <div><span className="ord-config-key">Email</span><span className="ord-config-val">{c.email || '—'}</span></div>
                <div><span className="ord-config-key">Customer since</span><span className="ord-config-val">{fmtDate(c.created_at)}</span></div>
              </div>
            </div>

            <div className="drawer-section">
              <p className="drawer-section-title">Spending Summary</p>
              <div className="cust-stats-row">
                <div className="cust-stat-box"><span className="cust-stat-val">{c.total_orders}</span><span className="cust-stat-label">Orders</span></div>
                <div className="cust-stat-box"><span className="cust-stat-val">{fmtRupee(c.total_spent)}</span><span className="cust-stat-label">Total Spent</span></div>
                <div className="cust-stat-box"><span className="cust-stat-val">{fmtDate(c.last_order_at)}</span><span className="cust-stat-label">Last Order</span></div>
              </div>
            </div>

            <div className="drawer-section">
              <p className="drawer-section-title">Recent Orders</p>
              {orders.length === 0 && <p className="drawer-meta">No orders yet.</p>}
              {orders.map(o => (
                <div className="cust-order-row" key={o.id}>
                  <span className="ord-num">{o.order_number || `#${o.id}`}</span>
                  <span className="cust-order-status" style={{
                    fontSize:11, fontWeight:600, padding:'2px 7px', borderRadius:12,
                    background: o.status==='completed'?'#dcfce7': o.status==='cancelled'?'#fee2e2':'#e0e7ff',
                    color:      o.status==='completed'?'#15803d': o.status==='cancelled'?'#dc2626':'#4338ca',
                  }}>{o.status}</span>
                  <span className="ord-amount">{fmtRupee(o.total_amount)}</span>
                  <span className="ord-date">{fmtDate(o.created_at)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </aside>
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────

export default function Customers() {
  const [customers, setCustomers] = useState([]);
  const [total,     setTotal]     = useState(0);
  const [page,      setPage]      = useState(1);
  const [loading,   setLoading]   = useState(true);
  const [error,     setError]     = useState('');
  const [search,    setSearch]    = useState('');
  const [input,     setInput]     = useState('');
  const [selectedId,setSelectedId]= useState(null);

  const PAGE_SIZE = 20;

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const data = await customersApi.list({ page, page_size: PAGE_SIZE, ...(search && { search }) });
      setCustomers(data.items || []);
      setTotal(data.total || 0);
    } catch(e) { setError(e.detail || 'Failed to load customers.'); }
    finally { setLoading(false); }
  }, [page, search]);

  useEffect(() => { setPage(1); }, [search]);
  useEffect(() => { load(); }, [load]);

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div className="customers-page">
      {/* Filters */}
      <div className="card ord-filters">
        <div className="input-wrapper ord-search">
          <Search size={14} className="input-icon"/>
          <input className="input" placeholder="Search by WhatsApp number…"
            value={input} onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key==='Enter' && setSearch(input.trim())}/>
        </div>
        <button className="btn btn-primary btn-sm" onClick={() => setSearch(input.trim())}><Search size={13}/>Search</button>
        <button className="btn btn-secondary btn-sm" onClick={() => { setSearch(''); setInput(''); }}><X size={13}/>Clear</button>
        <button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13}/>Refresh</button>
      </div>

      {/* Table */}
      <div className="card">
        <div className="ord-table-meta">
          <span className="text-sm text-muted">{total} customer{total!==1?'s':''}</span>
        </div>
        {loading ? <Spinner/> : error ? (
          <div className="page-error"><p>{error}</p><button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13}/>Retry</button></div>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>WhatsApp</th><th>Orders</th><th>Total Spent</th>
                  <th>Last Order</th><th>Customer Since</th><th>Action</th>
                </tr>
              </thead>
              <tbody>
                {customers.length === 0 && (
                  <tr><td colSpan={6} style={{textAlign:'center',color:'var(--text-muted)',padding:'40px 0'}}>
                    No customers yet. Customers appear when orders are placed via WhatsApp.
                  </td></tr>
                )}
                {customers.map(c => (
                  <tr key={c.id}>
                    <td>
                      <div style={{display:'flex',alignItems:'center',gap:8}}>
                        <span className="cust-avatar">{(c.phone||c.name||'?').charAt(0).toUpperCase()}</span>
                        <span className="text-sm">{c.phone || c.name}</span>
                      </div>
                    </td>
                    <td>{c.total_orders}</td>
                    <td className="ord-amount">{fmtRupee(c.total_spent)}</td>
                    <td className="ord-date">{fmtDate(c.last_order_at)}</td>
                    <td className="ord-date">{fmtDate(c.created_at)}</td>
                    <td>
                      <button className="btn btn-secondary btn-sm" onClick={() => setSelectedId(c.id)}>
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {totalPages > 1 && (
          <div className="ord-pagination">
            <button className="icon-btn" onClick={() => setPage(p=>Math.max(1,p-1))} disabled={page===1}><ChevronLeft size={15}/></button>
            <span className="text-sm text-muted">Page {page} of {totalPages}</span>
            <button className="icon-btn" onClick={() => setPage(p=>Math.min(totalPages,p+1))} disabled={page===totalPages}><ChevronRight size={15}/></button>
          </div>
        )}
      </div>

      {selectedId && <CustomerDrawer customerId={selectedId} onClose={() => setSelectedId(null)}/>}
    </div>
  );
}
