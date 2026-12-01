import { useState, useEffect, useCallback } from 'react';
import {
  ShoppingCart, Clock, Printer, CheckCircle,
  IndianRupee, Users, TrendingUp, TrendingDown, RefreshCw,
} from 'lucide-react';
import {
  ResponsiveContainer, ComposedChart, Bar, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend,
} from 'recharts';
import { overviewApi } from '../api/overviewApi';
import { ordersApi }   from '../api/ordersApi';
import { useApp }      from '../context/AppContext';
import './Overview.css';

// ── helpers ───────────────────────────────────────────────────────────────

function fmt(n) {
  return Number(n || 0).toLocaleString('en-IN');
}
function fmtRupee(n) {
  return `₹${Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
}
function fmtDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('en-IN', {
    day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
  });
}

const STATUS_COLORS = {
  pending:   '#f59e0b',
  quoted:    '#6366f1',
  confirmed: '#3b82f6',
  approved:  '#8b5cf6',
  printing:  '#06b6d4',
  completed: '#22c55e',
  rejected:  '#ef4444',
  cancelled: '#94a3b8',
};

function StatusBadge({ status }) {
  const color = STATUS_COLORS[status] || '#94a3b8';
  return (
    <span className="ov-status-badge" style={{ '--badge-color': color }}>
      {status}
    </span>
  );
}

const KPI_CONFIG = [
  { key: 'new_orders',      label: 'New Orders',       icon: ShoppingCart, color: '#6366f1' },
  { key: 'pending_orders',  label: 'Pending Approval', icon: Clock,        color: '#f59e0b' },
  { key: 'printing_now',    label: 'Printing Now',     icon: Printer,      color: '#06b6d4' },
  { key: 'completed_today', label: 'Completed Today',  icon: CheckCircle,  color: '#22c55e' },
  { key: 'todays_revenue',  label: "Today's Revenue",  icon: IndianRupee,  color: '#8b5cf6', currency: true },
  { key: 'total_customers', label: 'Total Customers',  icon: Users,        color: '#ec4899' },
];

// ── component ─────────────────────────────────────────────────────────────

export default function Overview() {
  const { addToast } = useApp();

  const [stats,   setStats]   = useState(null);
  const [weekly,  setWeekly]  = useState([]);
  const [orders,  setOrders]  = useState([]);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');
  const [chartPeriod, setChartPeriod] = useState(7);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [s, w, o] = await Promise.all([
        overviewApi.stats(),
        overviewApi.weekly(chartPeriod),
        ordersApi.list({ page: 1, page_size: 8 }),
      ]);
      setStats(s);
      setWeekly(w.days || []);
      setOrders(o.items || []);
    } catch (e) {
      setError(e.detail || e.message || 'Failed to load overview data.');
    } finally {
      setLoading(false);
    }
  }, [chartPeriod]);

  useEffect(() => { load(); }, [load]);

  async function handleStatusChange(orderId, newStatus) {
    try {
      await ordersApi.updateStatus(orderId, newStatus);
      addToast(`Order status updated to ${newStatus}.`, 'success');
      load();
    } catch (e) {
      addToast(e.detail || 'Status update failed.', 'error');
    }
  }

  // ── chart data ───────────────────────────────────────────────────────────
  const chartData = weekly.map(d => ({
    date:    d.date.slice(5),   // "MM-DD"
    orders:  d.orders,
    revenue: Number(d.revenue),
  }));

  if (loading) return <div className="page-loading"><div className="page-spinner" /></div>;

  if (error) return (
    <div className="page-error">
      <p>{error}</p>
      <button className="btn btn-secondary" onClick={load}><RefreshCw size={14} />Retry</button>
    </div>
  );

  return (
    <div className="overview-page">

      {/* ── KPI cards ── */}
      <div className="ov-kpi-grid">
        {KPI_CONFIG.map(({ key, label, icon: Icon, color, currency }) => {
          const raw = stats?.[key] ?? 0;
          const display = currency ? fmtRupee(raw) : fmt(raw);
          return (
            <div className="ov-kpi-card card" key={key}>
              <div className="ov-kpi-top">
                <span className="ov-kpi-label">{label}</span>
                <span className="ov-kpi-icon" style={{ background: `${color}18`, color }}>
                  <Icon size={16} />
                </span>
              </div>
              <div className="ov-kpi-value">{display}</div>
              <div className="ov-kpi-sub">
                <TrendingUp size={12} style={{ color: '#22c55e' }} />
                <span style={{ color: '#22c55e', fontSize: 11 }}>Live data</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* ── Chart + recent orders ── */}
      <div className="ov-main-grid">

        {/* Chart */}
        <div className="card ov-chart-card">
          <div className="card-header">
            <div>
              <p className="card-title">Orders &amp; Revenue</p>
              <p className="card-subtitle">Daily breakdown</p>
            </div>
            <div className="ov-period-tabs">
              {[7, 14, 30].map(d => (
                <button
                  key={d}
                  className={`ov-period-btn ${chartPeriod === d ? 'ov-period-btn--active' : ''}`}
                  onClick={() => setChartPeriod(d)}
                >
                  {d}d
                </button>
              ))}
            </div>
          </div>
          <ResponsiveContainer width="100%" height={240}>
            <ComposedChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
              <YAxis yAxisId="left"  tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
              <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
              <Tooltip
                contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: 8, fontSize: 12 }}
                formatter={(v, name) => name === 'revenue' ? [`₹${v}`, 'Revenue'] : [v, 'Orders']}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar   yAxisId="left"  dataKey="orders"  name="Orders"  fill="#6366f1" radius={[3,3,0,0]} />
              <Line  yAxisId="right" dataKey="revenue" name="Revenue" stroke="#22c55e" strokeWidth={2} dot={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>

        {/* Summary stats */}
        <div className="card ov-summary-card">
          <div className="card-header">
            <p className="card-title">Summary</p>
          </div>
          <div className="ov-summary-list">
            {[
              { label: 'Total Orders',   value: fmt(stats?.total_orders) },
              { label: 'Total Revenue',  value: fmtRupee(stats?.total_revenue) },
              { label: 'Total Customers',value: fmt(stats?.total_customers) },
              { label: 'Pending',        value: fmt(stats?.pending_orders) },
              { label: 'Printing Now',   value: fmt(stats?.printing_now) },
              { label: 'Completed Today',value: fmt(stats?.completed_today) },
            ].map(({ label, value }) => (
              <div className="ov-summary-row" key={label}>
                <span className="ov-summary-label">{label}</span>
                <span className="ov-summary-value">{value}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Recent orders ── */}
      <div className="card ov-orders-card">
        <div className="card-header">
          <div>
            <p className="card-title">Recent Orders</p>
            <p className="card-subtitle">Latest {orders.length} orders across all statuses</p>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={load}>
            <RefreshCw size={12} /> Refresh
          </button>
        </div>
        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                <th>Order ID</th><th>Customer</th><th>Document</th>
                <th>Copies</th><th>Type</th><th>Pages</th>
                <th>Amount</th><th>Status</th><th>Time</th><th>Action</th>
              </tr>
            </thead>
            <tbody>
              {orders.length === 0 && (
                <tr><td colSpan={10} style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '32px 0' }}>
                  No orders yet. Orders placed via WhatsApp will appear here.
                </td></tr>
              )}
              {orders.map(o => (
                <tr key={o.id}>
                  <td><span className="ov-order-num">{o.order_number || `#${o.id}`}</span></td>
                  <td><span className="ov-phone">{o.customer_phone}</span></td>
                  <td><span className="ov-doc">{o.document_name || '—'}</span></td>
                  <td>{o.copies}</td>
                  <td><span className="badge badge-gray">{o.color === 'bw' ? 'B&W' : 'Colour'}</span></td>
                  <td>{o.total_pages ?? '—'}</td>
                  <td className="ov-amount">{fmtRupee(o.total_amount)}</td>
                  <td><StatusBadge status={o.status} /></td>
                  <td className="ov-time">{fmtDate(o.created_at)}</td>
                  <td>
                    {o.status === 'pending' && (
                      <div className="ov-actions">
                        <button className="btn btn-success btn-sm" onClick={() => handleStatusChange(o.id, 'approved')}>Approve</button>
                        <button className="btn btn-danger  btn-sm" onClick={() => handleStatusChange(o.id, 'rejected')}>Reject</button>
                      </div>
                    )}
                    {o.status === 'approved' && (
                      <button className="btn btn-primary btn-sm" onClick={() => handleStatusChange(o.id, 'printing')}>Print</button>
                    )}
                    {o.status === 'printing' && (
                      <button className="btn btn-success btn-sm" onClick={() => handleStatusChange(o.id, 'completed')}>Done</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
}
