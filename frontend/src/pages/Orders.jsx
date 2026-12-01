import { useState, useEffect, useCallback } from 'react';
import {
  Search, Filter, RefreshCw, ChevronLeft, ChevronRight,
  X, FileText, User, Package, IndianRupee, CheckCircle,
  XCircle, Printer, AlertTriangle, Clock, Eye,
} from 'lucide-react';
import { ordersApi } from '../api/ordersApi';
import { useApp }    from '../context/AppContext';
import './Orders.css';

// ── constants ─────────────────────────────────────────────────────────────

const STATUSES = ['all','pending','quoted','confirmed','approved','printing','completed','rejected','cancelled'];

const STATUS_COLORS = {
  pending:   '#f59e0b', quoted:    '#6366f1', confirmed: '#3b82f6',
  approved:  '#8b5cf6', printing:  '#06b6d4', completed: '#22c55e',
  rejected:  '#ef4444', cancelled: '#94a3b8',
};

const VALID_NEXT = {
  pending:   ['quoted','confirmed','approved','rejected','cancelled'],
  quoted:    ['confirmed','approved','rejected','cancelled'],
  confirmed: ['approved','rejected','cancelled'],
  approved:  ['printing','cancelled'],
  printing:  ['completed','cancelled'],
  completed: [], rejected: [], cancelled: [],
};

// ── helpers ───────────────────────────────────────────────────────────────

function fmtRupee(n)  { return `₹${Number(n||0).toLocaleString('en-IN',{minimumFractionDigits:0})}`; }
function fmtDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('en-IN',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
}

function StatusBadge({ status }) {
  const c = STATUS_COLORS[status] || '#94a3b8';
  return (
    <span className="ord-badge" style={{'--bc': c}}>{status}</span>
  );
}

function Spinner() {
  return <div className="page-loading"><div className="page-spinner" /></div>;
}

// ── Order Detail Drawer ───────────────────────────────────────────────────

function OrderDrawer({ orderId, onClose, onRefresh }) {
  const { addToast } = useApp();
  const [order,   setOrder]   = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy,    setBusy]    = useState(false);
  const [confirm, setConfirm] = useState(null); // { status, label }

  useEffect(() => {
    if (!orderId) return;
    setLoading(true);
    ordersApi.get(orderId)
      .then(setOrder)
      .catch(e => addToast(e.detail || 'Failed to load order.', 'error'))
      .finally(() => setLoading(false));
  }, [orderId]);

  async function doTransition(newStatus) {
    setBusy(true);
    setConfirm(null);
    try {
      const updated = await ordersApi.updateStatus(orderId, newStatus);
      setOrder(updated);
      addToast(`Order moved to "${newStatus}".`, 'success');
      onRefresh();
    } catch (e) {
      addToast(e.detail || 'Status update failed.', 'error');
    } finally {
      setBusy(false);
    }
  }

  const nextStatuses = order ? (VALID_NEXT[order.status] || []) : [];

  const ACTION_STYLE = {
    approved:  'btn-success', rejected: 'btn-danger', cancelled: 'btn-danger',
    confirmed: 'btn-secondary', printing: 'btn-primary', completed: 'btn-success',
    quoted:    'btn-secondary',
  };

  return (
    <div className="drawer-overlay" onClick={e => e.target === e.currentTarget && onClose()}>
      <aside className="drawer">
        <div className="drawer-header">
          <h2 className="drawer-title">
            {order ? (order.order_number || `Order #${order.id}`) : 'Loading…'}
          </h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close"><X size={16} /></button>
        </div>

        {loading && <div style={{padding:40,textAlign:'center'}}><div className="page-spinner" style={{margin:'auto'}} /></div>}

        {!loading && order && (
          <div className="drawer-body">

            {/* Status */}
            <div className="drawer-section">
              <p className="drawer-section-title">Status</p>
              <div className="ord-status-row">
                <StatusBadge status={order.status} />
                <span className="ord-payment-badge"
                  style={{background: order.payment_status==='paid'?'#dcfce7':'#fef3c7',
                          color:      order.payment_status==='paid'?'#15803d':'#b45309'}}>
                  {order.payment_status}
                </span>
              </div>
            </div>

            {/* Customer */}
            <div className="drawer-section">
              <p className="drawer-section-title"><User size={13}/> Customer</p>
              <p className="drawer-meta">{order.customer_phone || '—'}</p>
            </div>

            {/* Document */}
            {order.files?.length > 0 && (
              <div className="drawer-section">
                <p className="drawer-section-title"><FileText size={13}/> Document</p>
                {order.files.map(f => (
                  <div className="ord-file-row" key={f.id}>
                    <span className="ord-file-name">{f.filename}</span>
                    <span className="ord-file-meta">
                      {f.total_pages ? `${f.total_pages} pages` : ''}
                      {f.file_size   ? ` · ${(f.file_size/1024).toFixed(1)} KB` : ''}
                      {` · ${f.document_status}`}
                    </span>
                  </div>
                ))}
              </div>
            )}

            {/* Print config */}
            <div className="drawer-section">
              <p className="drawer-section-title"><Printer size={13}/> Print Configuration</p>
              <div className="ord-config-grid">
                {[
                  ['Copies',       order.copies],
                  ['Colour',       order.color === 'bw' ? 'Black & White' : 'Colour'],
                  ['Sides',        order.sides],
                  ['Paper',        order.paper_size],
                  ['Orientation',  order.orientation],
                  ['Pages',        order.page_selection === 'custom' ? order.page_range : 'All pages'],
                  ['Binding',      order.binding],
                  ['Finishing',    order.finishing],
                  ['Urgency',      order.urgency],
                ].map(([k,v]) => (
                  <div className="ord-config-item" key={k}>
                    <span className="ord-config-key">{k}</span>
                    <span className="ord-config-val">{v}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Amount */}
            <div className="drawer-section">
              <p className="drawer-section-title"><IndianRupee size={13}/> Amount</p>
              <p className="ord-amount-big">{fmtRupee(order.total_amount)}</p>
            </div>

            {/* Notes */}
            {order.notes && (
              <div className="drawer-section">
                <p className="drawer-section-title">Notes</p>
                <p className="drawer-meta">{order.notes}</p>
              </div>
            )}

            {/* Actions */}
            {nextStatuses.length > 0 && (
              <div className="drawer-section">
                <p className="drawer-section-title">Actions</p>
                <div className="ord-action-btns">
                  {nextStatuses.map(s => (
                    <button
                      key={s}
                      className={`btn ${ACTION_STYLE[s] || 'btn-secondary'} btn-sm`}
                      disabled={busy}
                      onClick={() =>
                        ['rejected','cancelled'].includes(s)
                          ? setConfirm({ status: s, label: s })
                          : doTransition(s)
                      }
                    >
                      {s.charAt(0).toUpperCase() + s.slice(1)}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Confirm dialog */}
            {confirm && (
              <div className="ord-confirm-box">
                <AlertTriangle size={16} style={{color:'#f59e0b'}} />
                <p>Mark order as <strong>{confirm.label}</strong>? This cannot be undone.</p>
                <div className="ord-confirm-btns">
                  <button className="btn btn-danger btn-sm" onClick={() => doTransition(confirm.status)}>Confirm</button>
                  <button className="btn btn-secondary btn-sm" onClick={() => setConfirm(null)}>Cancel</button>
                </div>
              </div>
            )}

          </div>
        )}
      </aside>
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────

export default function Orders() {
  const { addToast } = useApp();

  const [orders,  setOrders]  = useState([]);
  const [total,   setTotal]   = useState(0);
  const [page,    setPage]    = useState(1);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  const [activeTab,    setActiveTab]    = useState('all');
  const [search,       setSearch]       = useState('');
  const [searchInput,  setSearchInput]  = useState('');
  const [paymentFilter,setPaymentFilter]= useState('');
  const [urgencyFilter,setUrgencyFilter]= useState('');
  const [selectedId,   setSelectedId]   = useState(null);

  const PAGE_SIZE = 15;

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = {
        page,
        page_size: PAGE_SIZE,
        ...(activeTab !== 'all' && { status: activeTab }),
        ...(search       && { search }),
        ...(paymentFilter && { payment_status: paymentFilter }),
        ...(urgencyFilter && { urgency: urgencyFilter }),
      };
      const data = await ordersApi.list(params);
      setOrders(data.items || []);
      setTotal(data.total || 0);
    } catch (e) {
      setError(e.detail || 'Failed to load orders.');
    } finally {
      setLoading(false);
    }
  }, [page, activeTab, search, paymentFilter, urgencyFilter]);

  useEffect(() => { setPage(1); }, [activeTab, search, paymentFilter, urgencyFilter]);
  useEffect(() => { load(); }, [load]);

  function applySearch() { setSearch(searchInput.trim()); setPage(1); }

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div className="orders-page">

      {/* Tabs */}
      <div className="ord-tabs">
        {STATUSES.map(s => (
          <button
            key={s}
            className={`ord-tab ${activeTab === s ? 'ord-tab--active' : ''}`}
            onClick={() => { setActiveTab(s); setPage(1); }}
          >
            {s.charAt(0).toUpperCase() + s.slice(1)}
          </button>
        ))}
      </div>

      {/* Filters */}
      <div className="card ord-filters">
        <div className="input-wrapper ord-search">
          <Search size={14} className="input-icon" />
          <input
            className="input"
            placeholder="Search order ID or WhatsApp number…"
            value={searchInput}
            onChange={e => setSearchInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && applySearch()}
          />
        </div>
        <select className="select" value={paymentFilter} onChange={e => setPaymentFilter(e.target.value)}>
          <option value="">All payments</option>
          <option value="unpaid">Unpaid</option>
          <option value="paid">Paid</option>
          <option value="refunded">Refunded</option>
        </select>
        <select className="select" value={urgencyFilter} onChange={e => setUrgencyFilter(e.target.value)}>
          <option value="">All urgency</option>
          <option value="normal">Normal</option>
          <option value="urgent">Urgent</option>
        </select>
        <button className="btn btn-primary btn-sm" onClick={applySearch}><Search size={13}/>Search</button>
        <button className="btn btn-secondary btn-sm" onClick={() => { setSearch(''); setSearchInput(''); setPaymentFilter(''); setUrgencyFilter(''); setActiveTab('all'); }}>
          <X size={13}/>Clear
        </button>
        <button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13}/>Refresh</button>
      </div>

      {/* Table */}
      <div className="card">
        <div className="ord-table-meta">
          <span className="text-sm text-muted">{total} order{total !== 1 ? 's' : ''}</span>
        </div>
        {loading ? <Spinner /> : error ? (
          <div className="page-error"><p>{error}</p><button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13}/>Retry</button></div>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Order ID</th><th>Customer</th><th>Document</th>
                  <th>Copies</th><th>Pages</th><th>Type</th>
                  <th>Amount</th><th>Payment</th><th>Status</th>
                  <th>Date</th><th>Action</th>
                </tr>
              </thead>
              <tbody>
                {orders.length === 0 && (
                  <tr><td colSpan={11} style={{textAlign:'center',color:'var(--text-muted)',padding:'40px 0'}}>
                    No orders found.
                  </td></tr>
                )}
                {orders.map(o => (
                  <tr key={o.id}>
                    <td><span className="ord-num">{o.order_number || `#${o.id}`}</span></td>
                    <td>{o.customer_phone || '—'}</td>
                    <td><span className="ord-doc">{o.document_name || '—'}</span></td>
                    <td>{o.copies}</td>
                    <td>{o.total_pages ?? '—'}</td>
                    <td><span className="badge badge-gray">{o.color==='bw'?'B&W':'Colour'}</span></td>
                    <td className="ord-amount">{fmtRupee(o.total_amount)}</td>
                    <td>
                      <span style={{
                        fontSize:'11px',fontWeight:600,padding:'2px 7px',borderRadius:12,
                        background:o.payment_status==='paid'?'#dcfce7':'#fef3c7',
                        color:o.payment_status==='paid'?'#15803d':'#b45309',
                      }}>{o.payment_status}</span>
                    </td>
                    <td><StatusBadge status={o.status} /></td>
                    <td className="ord-date">{fmtDate(o.created_at)}</td>
                    <td>
                      <button className="btn btn-secondary btn-sm" onClick={() => setSelectedId(o.id)}>
                        <Eye size={12}/>View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="ord-pagination">
            <button className="icon-btn" onClick={() => setPage(p => Math.max(1, p-1))} disabled={page===1}>
              <ChevronLeft size={15}/>
            </button>
            <span className="text-sm text-muted">Page {page} of {totalPages}</span>
            <button className="icon-btn" onClick={() => setPage(p => Math.min(totalPages, p+1))} disabled={page===totalPages}>
              <ChevronRight size={15}/>
            </button>
          </div>
        )}
      </div>

      {/* Detail drawer */}
      {selectedId && (
        <OrderDrawer
          orderId={selectedId}
          onClose={() => setSelectedId(null)}
          onRefresh={load}
        />
      )}
    </div>
  );
}
