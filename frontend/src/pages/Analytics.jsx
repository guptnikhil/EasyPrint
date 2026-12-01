import { useState, useEffect, useCallback } from 'react';
import { RefreshCw, TrendingUp, ShoppingCart, IndianRupee, Users, CheckCircle, XCircle } from 'lucide-react';
import {
  ResponsiveContainer, AreaChart, Area, BarChart, Bar,
  PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
} from 'recharts';
import { analyticsApi } from '../api/analyticsApi';
import './Analytics.css';

function fmtRupee(n) { return `₹${Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 0 })}`; }
function Spinner()   { return <div className="page-loading"><div className="page-spinner" /></div>; }

const PERIODS = [
  { label: '7 days',  days: 7  },
  { label: '30 days', days: 30 },
  { label: '90 days', days: 90 },
];

const PIE_COLORS = ['#6366f1','#22c55e','#f59e0b','#06b6d4','#ec4899','#ef4444','#94a3b8','#8b5cf6'];

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="card an-stat-card">
      <div className="an-stat-top">
        <span className="an-stat-label">{label}</span>
        <span className="an-stat-icon" style={{ background: `${color}18`, color }}><Icon size={16} /></span>
      </div>
      <div className="an-stat-value">{value}</div>
    </div>
  );
}

export default function Analytics() {
  const [data,    setData]    = useState(null);
  const [days,    setDays]    = useState(30);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try { setData(await analyticsApi.get(days)); }
    catch (e) { setError(e.detail || 'Failed to load analytics.'); }
    finally { setLoading(false); }
  }, [days]);

  useEffect(() => { load(); }, [load]);

  const daily = data?.daily?.map(d => ({
    date:    d.date.slice(5),
    orders:  d.orders,
    revenue: Number(d.revenue),
  })) || [];

  const printTypeDist  = data?.print_type_distribution  || [];
  const paperDist      = data?.paper_size_distribution  || [];
  const statusDist     = data?.status_distribution?.filter(d => d.value > 0) || [];
  const s              = data?.stats;

  return (
    <div className="analytics-page">

      {/* Period selector */}
      <div className="an-toolbar">
        <div>
          <h2 className="section-title">Analytics</h2>
          <p className="section-subtitle">Real data from your database.</p>
        </div>
        <div className="an-period-tabs">
          {PERIODS.map(p => (
            <button key={p.days}
              className={`ord-tab ${days === p.days ? 'ord-tab--active' : ''}`}
              onClick={() => setDays(p.days)}>
              {p.label}
            </button>
          ))}
          <button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13} /></button>
        </div>
      </div>

      {loading ? <Spinner /> : error ? (
        <div className="page-error"><p>{error}</p><button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13} />Retry</button></div>
      ) : (
        <>
          {/* KPI strip */}
          <div className="an-kpi-grid">
            <StatCard icon={ShoppingCart} label="Total Orders"      value={s?.total_orders ?? 0}            color="#6366f1" />
            <StatCard icon={IndianRupee}  label="Total Revenue"     value={fmtRupee(s?.total_revenue)}      color="#22c55e" />
            <StatCard icon={TrendingUp}   label="Avg Order Value"   value={fmtRupee(s?.avg_order_value)}    color="#f59e0b" />
            <StatCard icon={CheckCircle}  label="Completed"         value={s?.completed_orders ?? 0}        color="#06b6d4" />
            <StatCard icon={XCircle}      label="Cancelled"         value={s?.cancelled_orders ?? 0}        color="#ef4444" />
            <StatCard icon={Users}        label="Total Customers"   value={s?.total_customers ?? 0}         color="#8b5cf6" />
          </div>

          {/* Daily orders area chart */}
          <div className="card an-chart-card">
            <div className="card-header">
              <div>
                <p className="card-title">Daily Orders</p>
                <p className="card-subtitle">Order count per day over selected period</p>
              </div>
            </div>
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={daily} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="ordersGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#6366f1" stopOpacity={0.15} />
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: 8, fontSize: 12 }} />
                <Area type="monotone" dataKey="orders" stroke="#6366f1" strokeWidth={2} fill="url(#ordersGrad)" dot={false} name="Orders" />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Daily revenue bar chart */}
          <div className="card an-chart-card">
            <div className="card-header">
              <p className="card-title">Daily Revenue</p>
              <p className="card-subtitle">Revenue from completed orders per day</p>
            </div>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={daily} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} tickFormatter={v => `₹${v}`} />
                <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: 8, fontSize: 12 }}
                  formatter={v => [`₹${v}`, 'Revenue']} />
                <Bar dataKey="revenue" fill="#22c55e" radius={[3, 3, 0, 0]} name="Revenue" />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Three pie charts */}
          <div className="an-pie-grid">
            {/* Print type */}
            <div className="card">
              <p className="card-title" style={{ marginBottom: 16 }}>Print Type</p>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={printTypeDist} dataKey="value" nameKey="label" cx="50%" cy="50%" outerRadius={70} label={({ label, percent }) => `${label} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                    {printTypeDist.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: 8, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>

            {/* Paper size */}
            <div className="card">
              <p className="card-title" style={{ marginBottom: 16 }}>Paper Size</p>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={paperDist} dataKey="value" nameKey="label" cx="50%" cy="50%" outerRadius={70} label={({ label, percent }) => `${label} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                    {paperDist.map((_, i) => <Cell key={i} fill={PIE_COLORS[(i + 2) % PIE_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: 8, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>

            {/* Status distribution */}
            <div className="card">
              <p className="card-title" style={{ marginBottom: 16 }}>Order Status</p>
              {statusDist.length === 0 ? (
                <p className="text-muted text-sm" style={{ textAlign: 'center', paddingTop: 60 }}>No data yet.</p>
              ) : (
                <ResponsiveContainer width="100%" height={200}>
                  <PieChart>
                    <Pie data={statusDist} dataKey="value" nameKey="label" cx="50%" cy="50%" outerRadius={70}>
                      {statusDist.map((_, i) => <Cell key={i} fill={PIE_COLORS[(i + 4) % PIE_COLORS.length]} />)}
                    </Pie>
                    <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: 8, fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
