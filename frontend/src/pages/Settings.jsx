import { useState, useEffect } from 'react';
import { Save, RefreshCw, Bell, Shield, Wifi, Store, AlertTriangle, CheckCircle } from 'lucide-react';
import { settingsApi } from '../api/settingsApi';
import { useAuth }     from '../context/AuthContext';
import { useApp }      from '../context/AppContext';
import './Settings.css';

function Spinner() { return <div className="page-loading"><div className="page-spinner" /></div>; }

// ── Notification prefs stored in localStorage only (no backend yet) ───────
const NOTIF_KEY = 'ep_notif_prefs';
const NOTIF_DEFAULTS = {
  new_order:     true,
  order_approval:true,
  job_failure:   true,
  payment:       false,
};

export default function Settings() {
  const { addToast }         = useApp();
  const { shop, updateShopProfile } = useAuth();

  // ── Profile form ─────────────────────────────────────────────────────────
  const [profile,  setProfile]  = useState(null);
  const [form,     setForm]     = useState({ name:'', phone:'', email:'', address:'' });
  const [loading,  setLoading]  = useState(true);
  const [saving,   setSaving]   = useState(false);
  const [error,    setError]    = useState('');

  // ── Notification prefs ────────────────────────────────────────────────────
  const [notifs, setNotifs] = useState(() => {
    try { return { ...NOTIF_DEFAULTS, ...JSON.parse(localStorage.getItem(NOTIF_KEY) || '{}') }; }
    catch { return NOTIF_DEFAULTS; }
  });

  function saveNotifs(next) {
    setNotifs(next);
    localStorage.setItem(NOTIF_KEY, JSON.stringify(next));
    addToast('Notification preferences saved.', 'success');
  }

  // ── Load profile ──────────────────────────────────────────────────────────
  useEffect(() => {
    setLoading(true);
    settingsApi.getProfile()
      .then(p => {
        setProfile(p);
        setForm({ name: p.name||'', phone: p.phone||'', email: p.email||'', address: p.address||'' });
      })
      .catch(e => setError(e.detail || 'Failed to load settings.'))
      .finally(() => setLoading(false));
  }, []);

  function set(k) { return e => setForm(p => ({ ...p, [k]: e.target.value })); }

  async function handleSave(e) {
    e.preventDefault();
    if (!form.name.trim()) { addToast('Shop name is required.', 'error'); return; }
    setSaving(true);
    try {
      const updated = await settingsApi.updateProfile(form);
      setProfile(updated);
      updateShopProfile(updated);       // sync to AuthContext → Topbar/Sidebar
      addToast('Profile saved.', 'success');
    } catch (err) {
      addToast(err.detail || 'Save failed.', 'error');
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <Spinner />;
  if (error) return (
    <div className="page-error">
      <p>{error}</p>
      <button className="btn btn-secondary" onClick={() => window.location.reload()}><RefreshCw size={13} />Reload</button>
    </div>
  );

  return (
    <div className="settings-page">

      {/* ── Shop Profile ── */}
      <div className="card settings-section">
        <div className="settings-section-header">
          <Store size={16} style={{ color: 'var(--color-primary-600)' }} />
          <div>
            <p className="section-title">Shop Profile</p>
            <p className="section-subtitle">Saved to database — appears in the sidebar and topbar.</p>
          </div>
        </div>
        <form onSubmit={handleSave} className="settings-form">
          <div className="settings-form-grid">
            <div className="form-group">
              <label className="form-label">Shop Name *</label>
              <input className="input" value={form.name} onChange={set('name')} placeholder="Campus PrintHub" required />
            </div>
            <div className="form-group">
              <label className="form-label">Contact Phone</label>
              <input className="input" value={form.phone} onChange={set('phone')} placeholder="+91 98765 43210" />
            </div>
            <div className="form-group">
              <label className="form-label">Business Email</label>
              <input className="input" type="email" value={form.email} onChange={set('email')} placeholder="shop@easyprint.in" />
            </div>
            <div className="form-group">
              <label className="form-label">Address</label>
              <input className="input" value={form.address} onChange={set('address')} placeholder="Shop 4, Gate 2, North Campus" />
            </div>
          </div>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Save size={14} />{saving ? 'Saving…' : 'Save Profile'}
          </button>
        </form>
      </div>

      {/* ── WhatsApp integration status ── */}
      <div className="card settings-section">
        <div className="settings-section-header">
          <Wifi size={16} style={{ color: '#25d366' }} />
          <div>
            <p className="section-title">WhatsApp Integration</p>
            <p className="section-subtitle">Backend webhook + Meta Cloud API — configure via backend .env</p>
          </div>
        </div>
        <div className="settings-integration-grid">
          {[
            { label: 'Webhook endpoint',    value: '/webhook/whatsapp', ok: true  },
            { label: 'Phone Number ID',     value: profile?.whatsapp_phone_number_id || 'Not configured', ok: !!profile?.whatsapp_phone_number_id },
            { label: 'Backend connection',  value: 'Connected', ok: true },
            { label: 'WhatsApp Flow',       value: 'Configured via WHATSAPP_FLOW_ID env var', ok: true },
          ].map(({ label, value, ok }) => (
            <div className="settings-int-row" key={label}>
              <span className="settings-int-label">{label}</span>
              <span className="settings-int-val">
                {ok
                  ? <CheckCircle size={12} style={{ color: 'var(--color-success-600)', marginRight: 4 }} />
                  : <AlertTriangle size={12} style={{ color: 'var(--color-warning-600)', marginRight: 4 }} />
                }
                {value}
              </span>
            </div>
          ))}
        </div>
        <p className="settings-note">
          Real WhatsApp API credentials are set in <code>backend/.env</code> — never stored in the frontend or database.
        </p>
      </div>

      {/* ── Notifications ── */}
      <div className="card settings-section">
        <div className="settings-section-header">
          <Bell size={16} style={{ color: 'var(--color-primary-600)' }} />
          <div>
            <p className="section-title">Notifications</p>
            <p className="section-subtitle">Stored in browser localStorage — no backend required.</p>
          </div>
        </div>
        <div className="settings-toggle-list">
          {[
            { key: 'new_order',      label: 'New order received' },
            { key: 'order_approval', label: 'Order approved / rejected' },
            { key: 'job_failure',    label: 'Print job failure' },
            { key: 'payment',        label: 'Payment confirmed' },
          ].map(({ key, label }) => (
            <label className="settings-toggle-row" key={key}>
              <span>{label}</span>
              <input
                type="checkbox"
                className="settings-checkbox"
                checked={notifs[key]}
                onChange={e => saveNotifs({ ...notifs, [key]: e.target.checked })}
              />
            </label>
          ))}
        </div>
      </div>

      {/* ── Account / Security ── */}
      <div className="card settings-section">
        <div className="settings-section-header">
          <Shield size={16} style={{ color: 'var(--color-primary-600)' }} />
          <div>
            <p className="section-title">Account &amp; Security</p>
            <p className="section-subtitle">Password changes require direct database access in this version.</p>
          </div>
        </div>
        <div className="settings-account-info">
          <div className="settings-int-row">
            <span className="settings-int-label">Logged in as</span>
            <span className="settings-int-val">{shop?.email || profile?.email || '—'}</span>
          </div>
          <div className="settings-int-row">
            <span className="settings-int-label">Auth method</span>
            <span className="settings-int-val">JWT (Bearer token, 24-hour expiry)</span>
          </div>
          <div className="settings-int-row">
            <span className="settings-int-label">Token storage</span>
            <span className="settings-int-val">Browser localStorage (key: ep_access_token)</span>
          </div>
        </div>
        <p className="settings-note" style={{ marginTop: 'var(--space-3)' }}>
          To change your password, use a database admin tool (pgAdmin / Supabase Studio) and run:<br />
          <code>UPDATE shops SET hashed_password = '&lt;bcrypt hash&gt;' WHERE id = {shop?.id};</code>
        </p>
      </div>

    </div>
  );
}
