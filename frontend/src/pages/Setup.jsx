import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Zap, AlertCircle } from 'lucide-react';
import { authApi } from '../api/authApi';
import { setToken } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function Setup() {
  const { login } = useAuth();
  const navigate  = useNavigate();

  const [form, setForm]     = useState({ shop_name: '', email: '', password: '', phone: '', address: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError]   = useState('');

  function set(field) {
    return e => setForm(prev => ({ ...prev, [field]: e.target.value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!form.shop_name || !form.email || !form.password) {
      setError('Shop name, email and password are required.');
      return;
    }
    setError('');
    setLoading(true);
    try {
      const data = await authApi.setup(form);
      setToken(data.access_token);
      await login(form.email, form.password);
      navigate('/', { replace: true });
    } catch (err) {
      setError(err.detail || err.message || 'Setup failed.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-brand">
          <div className="login-logo"><Zap size={20} strokeWidth={2.5} /></div>
          <span className="login-brand-name">EasyPrint</span>
        </div>
        <h1 className="login-title">Create your shop account</h1>
        <p className="login-subtitle">This sets up the first and only admin account.</p>

        {error && (
          <div className="login-error" role="alert">
            <AlertCircle size={15} /><span>{error}</span>
          </div>
        )}

        <form className="login-form" onSubmit={handleSubmit} noValidate>
          {[
            { id: 'shop_name', label: 'Shop name', type: 'text', placeholder: 'Campus PrintHub', required: true },
            { id: 'email',     label: 'Email',     type: 'email', placeholder: 'you@shop.com',   required: true },
            { id: 'password',  label: 'Password',  type: 'password', placeholder: '••••••••',    required: true },
            { id: 'phone',     label: 'Phone (optional)', type: 'tel',  placeholder: '+91 98765 43210' },
            { id: 'address',   label: 'Address (optional)', type: 'text', placeholder: 'Shop 4, Gate 2, North Campus' },
          ].map(({ id, label, type, placeholder, required }) => (
            <div className="form-group" key={id}>
              <label className="form-label" htmlFor={id}>{label}</label>
              <input
                id={id}
                type={type}
                className="input"
                placeholder={placeholder}
                value={form[id]}
                onChange={set(id)}
                required={required}
              />
            </div>
          ))}

          <button type="submit" className="btn btn-primary login-submit" disabled={loading}>
            {loading ? 'Creating account…' : 'Create account'}
          </button>
        </form>

        <p className="login-setup-hint">
          Already have an account? <Link to="/login" className="login-link">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
