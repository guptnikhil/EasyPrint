import { useState, useEffect, useCallback } from 'react';
import { Plus, Trash2, Save, RefreshCw, Calculator, X, Edit2, Check } from 'lucide-react';
import { pricingApi } from '../api/pricingApi';
import { useApp }     from '../context/AppContext';
import './Pricing.css';

function fmtRupee(n) { return `₹${Number(n||0).toFixed(2)}`; }
function Spinner() { return <div className="page-loading"><div className="page-spinner"/></div>; }

// ── Inline editable row ───────────────────────────────────────────────────

function RuleRow({ rule, onSave, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [price,   setPrice]   = useState(rule.price);
  const [busy,    setBusy]    = useState(false);
  const { addToast } = useApp();

  async function save() {
    if (Number(price) < 0) return;
    setBusy(true);
    try {
      await onSave(rule.id, Number(price));
      setEditing(false);
      addToast('Price updated.', 'success');
    } catch(e) { addToast(e.detail || 'Save failed.', 'error'); }
    finally { setBusy(false); }
  }

  return (
    <tr>
      <td className="price-rule-name">{rule.name}</td>
      <td>{rule.paper_size || '—'}</td>
      <td>{rule.color || '—'}</td>
      <td>{rule.print_type || '—'}</td>
      <td>
        {editing ? (
          <div style={{display:'flex',gap:6,alignItems:'center'}}>
            <span style={{color:'var(--text-muted)'}}>₹</span>
            <input
              className="input price-input"
              type="number" min="0" step="0.5"
              value={price}
              onChange={e => setPrice(e.target.value)}
              autoFocus
            />
          </div>
        ) : (
          <span className="price-value">{fmtRupee(rule.price)}</span>
        )}
      </td>
      <td>
        <div style={{display:'flex',gap:4}}>
          {editing ? (
            <>
              <button className="icon-btn icon-btn-sm" onClick={save} disabled={busy} title="Save"><Check size={13}/></button>
              <button className="icon-btn icon-btn-sm" onClick={() => { setEditing(false); setPrice(rule.price); }} title="Cancel"><X size={13}/></button>
            </>
          ) : (
            <>
              <button className="icon-btn icon-btn-sm" onClick={() => setEditing(true)} title="Edit"><Edit2 size={13}/></button>
              <button className="icon-btn icon-btn-sm" style={{color:'var(--color-danger-500)'}} onClick={() => onDelete(rule.id)} title="Delete"><Trash2 size={13}/></button>
            </>
          )}
        </div>
      </td>
    </tr>
  );
}

// ── Price calculator panel ────────────────────────────────────────────────

function Calculator2({ onClose }) {
  const { addToast } = useApp();
  const [form, setForm] = useState({
    pages:1, copies:1, color:'bw', sides:'single',
    paper_size:'A4', binding:'none', finishing:'none', urgency:'normal',
  });
  const [result, setResult] = useState(null);
  const [busy,   setBusy]   = useState(false);

  function set(k) { return e => setForm(p => ({...p,[k]:e.target.value})); }

  async function calc(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const r = await pricingApi.calculateQuote({...form, pages:Number(form.pages), copies:Number(form.copies)});
      setResult(r);
    } catch(e) { addToast(e.detail||'Calculation failed.','error'); }
    finally { setBusy(false); }
  }

  return (
    <div className="drawer-overlay" onClick={e => e.target===e.currentTarget && onClose()}>
      <aside className="drawer">
        <div className="drawer-header">
          <h2 className="drawer-title">Price Calculator</h2>
          <button className="icon-btn" onClick={onClose}><X size={16}/></button>
        </div>
        <div className="drawer-body">
          <form onSubmit={calc} className="calc-form">
            {[
              {id:'pages',    label:'Pages',   type:'number', min:1},
              {id:'copies',   label:'Copies',  type:'number', min:1},
            ].map(({id,label,type,min}) => (
              <div className="form-group" key={id}>
                <label className="form-label">{label}</label>
                <input className="input" type={type} min={min} value={form[id]} onChange={set(id)} required/>
              </div>
            ))}
            {[
              {id:'color',      label:'Colour',      options:[['bw','Black & White'],['color','Colour']]},
              {id:'sides',      label:'Sides',       options:[['single','Single-sided'],['double','Double-sided']]},
              {id:'paper_size', label:'Paper Size',  options:[['A4','A4'],['A3','A3'],['A5','A5']]},
              {id:'binding',    label:'Binding',     options:[['none','None'],['spiral','Spiral'],['soft','Soft']]},
              {id:'finishing',  label:'Finishing',   options:[['none','None'],['stapling','Stapling'],['lamination','Lamination']]},
              {id:'urgency',    label:'Urgency',     options:[['normal','Normal'],['urgent','Urgent']]},
            ].map(({id,label,options}) => (
              <div className="form-group" key={id}>
                <label className="form-label">{label}</label>
                <select className="select" value={form[id]} onChange={set(id)} style={{width:'100%'}}>
                  {options.map(([v,l]) => <option key={v} value={v}>{l}</option>)}
                </select>
              </div>
            ))}
            <button type="submit" className="btn btn-primary w-full" disabled={busy} style={{justifyContent:'center'}}>
              {busy ? 'Calculating…' : 'Calculate'}
            </button>
          </form>

          {result && (
            <div className="calc-result">
              <p className="drawer-section-title">Breakdown</p>
              {[
                ['Printing', result.printing_charge],
                ['Binding',  result.binding_charge],
                ['Finishing',result.finishing_charge],
                ['Urgency',  result.urgency_charge],
              ].map(([k,v]) => (
                <div className="calc-row" key={k}>
                  <span>{k}</span><span>{fmtRupee(v)}</span>
                </div>
              ))}
              <div className="calc-total">
                <span>Total</span><span>{fmtRupee(result.total)}</span>
              </div>
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────

export default function Pricing() {
  const { addToast } = useApp();
  const [rules,    setRules]    = useState([]);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState('');
  const [showCalc, setShowCalc] = useState(false);
  const [showAdd,  setShowAdd]  = useState(false);
  const [newRule,  setNewRule]  = useState({name:'',paper_size:'',color:'',print_type:'',price:''});

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try { const data = await pricingApi.listRules(); setRules(data); }
    catch(e) { setError(e.detail||'Failed to load pricing.'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function handleSave(id, price) {
    const updated = await pricingApi.updateRule(id, { price });
    setRules(prev => prev.map(r => r.id === id ? { ...r, price: updated.price } : r));
  }

  async function handleDelete(id) {
    try {
      await pricingApi.deleteRule(id);
      setRules(prev => prev.filter(r => r.id !== id));
      addToast('Rule deleted.', 'success');
    } catch(e) { addToast(e.detail||'Delete failed.', 'error'); }
  }

  async function handleAdd(e) {
    e.preventDefault();
    if (!newRule.name || !newRule.price) return;
    try {
      const created = await pricingApi.createRule({ ...newRule, price: Number(newRule.price) });
      setRules(prev => [...prev, created]);
      setNewRule({name:'',paper_size:'',color:'',print_type:'',price:''});
      setShowAdd(false);
      addToast('Price rule added.', 'success');
    } catch(e) { addToast(e.detail||'Create failed.', 'error'); }
  }

  return (
    <div className="pricing-page">
      <div className="pricing-toolbar">
        <div>
          <h2 className="section-title">Pricing Rules</h2>
          <p className="section-subtitle">Edit prices — changes are saved to the database immediately.</p>
        </div>
        <div style={{display:'flex',gap:'8px'}}>
          <button className="btn btn-secondary" onClick={() => setShowCalc(true)}><Calculator size={14}/>Price Calculator</button>
          <button className="btn btn-primary"   onClick={() => setShowAdd(v => !v)}><Plus size={14}/>Add Rule</button>
          <button className="btn btn-secondary" onClick={load}><RefreshCw size={14}/></button>
        </div>
      </div>

      {/* Add rule form */}
      {showAdd && (
        <div className="card">
          <form className="pricing-add-form" onSubmit={handleAdd}>
            <input className="input" placeholder="Rule name (e.g. A4_bw_single)" value={newRule.name} onChange={e => setNewRule(p=>({...p,name:e.target.value}))} required/>
            <input className="input" placeholder="Paper size (A4/A3/A5)" value={newRule.paper_size} onChange={e => setNewRule(p=>({...p,paper_size:e.target.value}))}/>
            <input className="input" placeholder="Color (bw/color)" value={newRule.color} onChange={e => setNewRule(p=>({...p,color:e.target.value}))}/>
            <input className="input" placeholder="Print type (single/double)" value={newRule.print_type} onChange={e => setNewRule(p=>({...p,print_type:e.target.value}))}/>
            <input className="input" placeholder="Price (₹)" type="number" min="0" step="0.5" value={newRule.price} onChange={e => setNewRule(p=>({...p,price:e.target.value}))} required/>
            <button type="submit" className="btn btn-primary"><Save size={13}/>Save</button>
            <button type="button" className="btn btn-secondary" onClick={() => setShowAdd(false)}><X size={13}/>Cancel</button>
          </form>
        </div>
      )}

      {/* Rules table */}
      <div className="card">
        {loading ? <Spinner/> : error ? (
          <div className="page-error"><p>{error}</p><button className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13}/>Retry</button></div>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr><th>Rule Name</th><th>Paper Size</th><th>Colour</th><th>Print Type</th><th>Price (₹)</th><th>Actions</th></tr>
              </thead>
              <tbody>
                {rules.length === 0 && (
                  <tr><td colSpan={6} style={{textAlign:'center',color:'var(--text-muted)',padding:'32px 0'}}>No pricing rules found.</td></tr>
                )}
                {rules.map(r => (
                  <RuleRow key={r.id} rule={r} onSave={handleSave} onDelete={handleDelete}/>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showCalc && <Calculator2 onClose={() => setShowCalc(false)}/>}
    </div>
  );
}
