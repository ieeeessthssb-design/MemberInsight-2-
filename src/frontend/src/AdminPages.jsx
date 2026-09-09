import { useState } from 'react';
import PropTypes from 'prop-types';
import { Check, X, Trash2, Plus } from 'lucide-react';

const inputCls = 'w-full bg-slate-100 px-3 py-2 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/30';

function Field({ label, children }) {
  return (
    <div>
      <label className="text-xs font-semibold text-slate-600 block mb-1">{label}</label>
      {children}
    </div>
  );
}
Field.propTypes = { label: PropTypes.string.isRequired, children: PropTypes.node };

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="flex items-center justify-between gap-4 mb-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">{title}</h2>
        {subtitle && <p className="text-xs text-slate-400">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-3">{actions}</div>}
    </div>
  );
}
PageHeader.propTypes = { title: PropTypes.string.isRequired, subtitle: PropTypes.string, actions: PropTypes.node };

// ── Registrations review (super admin) ──────────────────────────────────────
export function RegistrationsPage({ requests, onDecision, busyId }) {
  const [filter, setFilter] = useState('pending');
  const visible = requests.filter((r) => (filter === 'all' ? true : r.status === filter));

  return (
    <div className="p-8 space-y-6" data-testid="registrations-page">
      <PageHeader
        title="Registration Requests"
        subtitle="Review officer access applications"
        actions={
          <div className="flex gap-1 bg-white border border-slate-200 rounded-xl p-1">
            {['pending', 'accepted', 'rejected', 'all'].map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-3 py-1 rounded-lg text-xs font-semibold capitalize ${filter === f ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
              >
                {f}
              </button>
            ))}
          </div>
        }
      />

      {visible.length === 0 ? (
        <p className="text-sm text-slate-400">No {filter === 'all' ? '' : filter} requests.</p>
      ) : (
        <div className="space-y-3">
          {visible.map((r) => (
            <div key={r.id} className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between gap-4">
              <div>
                <p className="font-semibold text-slate-900 text-sm">
                  {r.prenom} {r.nom} <span className="text-slate-400 font-normal">· {r.email}</span>
                </p>
                <p className="text-xs text-slate-400">
                  Applied {new Date(r.created_at).toLocaleDateString()}
                  {r.decided_at ? ` · decided ${new Date(r.decided_at).toLocaleDateString()}` : ''}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                  r.status === 'pending' ? 'bg-amber-50 text-amber-600'
                  : r.status === 'accepted' ? 'bg-emerald-50 text-emerald-600'
                  : 'bg-red-50 text-red-600'
                }`}>
                  {r.status}
                </span>
                {r.status === 'pending' && (
                  <>
                    <button
                      onClick={() => onDecision(r.id, 'accept')}
                      disabled={busyId === r.id}
                      className="flex items-center gap-1 text-xs bg-emerald-600 text-white px-3 py-1.5 rounded-xl font-semibold hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <Check size={13} /> Accept
                    </button>
                    <button
                      onClick={() => onDecision(r.id, 'reject')}
                      disabled={busyId === r.id}
                      className="flex items-center gap-1 text-xs bg-red-600 text-white px-3 py-1.5 rounded-xl font-semibold hover:bg-red-700 disabled:opacity-50"
                    >
                      <X size={13} /> Reject
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
RegistrationsPage.propTypes = {
  requests: PropTypes.array.isRequired,
  onDecision: PropTypes.func.isRequired,
  busyId: PropTypes.string,
};

// ── Audit trail (super admin) ───────────────────────────────────────────────
export function AuditPage({ logs, filters, onFilterChange, onRefresh, loading }) {
  return (
    <div className="p-8 space-y-6" data-testid="audit-page">
      <PageHeader
        title="Activity Log"
        subtitle="Every login, logout and officer action"
        actions={
          <button
            onClick={onRefresh}
            className="text-xs bg-white text-slate-700 border border-slate-200 px-3 py-1.5 rounded-xl font-semibold hover:bg-slate-50"
          >
            Refresh
          </button>
        }
      />

      <div className="bg-white p-4 rounded-2xl border border-slate-200 grid grid-cols-1 md:grid-cols-4 gap-3">
        <Field label="Action">
          <input
            type="text"
            value={filters.action}
            onChange={(e) => onFilterChange({ ...filters, action: e.target.value })}
            placeholder="login, logout, member.created…"
            className={inputCls}
          />
        </Field>
        <Field label="From">
          <input
            type="date"
            value={filters.since}
            onChange={(e) => onFilterChange({ ...filters, since: e.target.value })}
            className={inputCls}
          />
        </Field>
        <Field label="To">
          <input
            type="date"
            value={filters.until}
            onChange={(e) => onFilterChange({ ...filters, until: e.target.value })}
            className={inputCls}
          />
        </Field>
        <div className="flex items-end">
          <button
            onClick={onRefresh}
            className="w-full bg-blue-600 text-white text-xs font-semibold px-3 py-2 rounded-xl hover:bg-blue-700"
          >
            Apply filters
          </button>
        </div>
      </div>

      {loading ? (
        <p className="text-sm text-slate-400">Loading…</p>
      ) : logs.length === 0 ? (
        <p className="text-sm text-slate-400">No activity matches these filters.</p>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 divide-y divide-slate-100">
          {logs.map((l) => (
            <div key={l.id} className="px-4 py-3 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3 min-w-0">
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-600 uppercase shrink-0">{l.action}</span>
                <span className="text-sm font-semibold text-slate-700 shrink-0">{l.officer_email}</span>
                <span className="text-xs text-slate-400 truncate">{l.target || ''} {l.detail || ''}</span>
              </div>
              <span className="text-[10px] text-slate-400 shrink-0">{new Date(l.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
AuditPage.propTypes = {
  logs: PropTypes.array.isRequired,
  filters: PropTypes.object.isRequired,
  onFilterChange: PropTypes.func.isRequired,
  onRefresh: PropTypes.func.isRequired,
  loading: PropTypes.bool,
};

// ── Predefined data (super admin): specialties + skills ─────────────────────
export function PredefinedDataPage({ specialties, onAddSpecialty, onDeleteSpecialty, skills, onAddSkill, onDeleteSkill, busy }) {
  return (
    <div className="p-8 space-y-6" data-testid="predefined-page">
      <PageHeader title="Predefined Data" subtitle="Skills and specialties available in forms" />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
          <h3 className="font-bold text-slate-900 text-sm mb-4">Specialties</h3>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.target);
              if (f.get('nom') && String(f.get('nom')).trim()) onAddSpecialty(String(f.get('nom')).trim());
              e.target.reset();
            }}
            className="flex gap-2 mb-4"
          >
            <input name="nom" placeholder="e.g. DevOps" className={inputCls} required />
            <button type="submit" disabled={busy} className="flex items-center gap-1 text-xs bg-blue-600 text-white px-3 py-2 rounded-xl font-semibold hover:bg-blue-700 disabled:opacity-50 shrink-0">
              <Plus size={13} /> Add
            </button>
          </form>
          <div className="flex flex-wrap gap-2">
            {specialties.map((s) => (
              <span key={s.id} className="flex items-center gap-1.5 text-xs bg-slate-100 text-slate-700 px-3 py-1.5 rounded-xl font-medium">
                {s.nom}
                <button
                  aria-label={`Delete ${s.nom}`}
                  onClick={() => onDeleteSpecialty(s)}
                  disabled={busy}
                  className="text-slate-400 hover:text-red-500 disabled:opacity-40"
                >
                  <Trash2 size={12} />
                </button>
              </span>
            ))}
            {specialties.length === 0 && <p className="text-xs text-slate-400">No specialties yet.</p>}
          </div>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
          <h3 className="font-bold text-slate-900 text-sm mb-4">Skills</h3>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.target);
              if (f.get('nom') && String(f.get('nom')).trim()) onAddSkill(String(f.get('nom')).trim());
              e.target.reset();
            }}
            className="flex gap-2 mb-4"
          >
            <input name="nom" placeholder="e.g. Kubernetes" className={inputCls} required />
            <button type="submit" disabled={busy} className="flex items-center gap-1 text-xs bg-blue-600 text-white px-3 py-2 rounded-xl font-semibold hover:bg-blue-700 disabled:opacity-50 shrink-0">
              <Plus size={13} /> Add
            </button>
          </form>
          <div className="flex flex-wrap gap-2">
            {skills.map((s) => (
              <span key={s.id} className="flex items-center gap-1.5 text-xs bg-slate-100 text-slate-700 px-3 py-1.5 rounded-xl font-medium">
                {s.nom}
                <button
                  aria-label={`Delete ${s.nom}`}
                  onClick={() => onDeleteSkill(s)}
                  disabled={busy}
                  className="text-slate-400 hover:text-red-500 disabled:opacity-40"
                >
                  <Trash2 size={12} />
                </button>
              </span>
            ))}
            {skills.length === 0 && <p className="text-xs text-slate-400">No skills yet.</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
PredefinedDataPage.propTypes = {
  specialties: PropTypes.array.isRequired,
  onAddSpecialty: PropTypes.func.isRequired,
  onDeleteSpecialty: PropTypes.func.isRequired,
  skills: PropTypes.array.isRequired,
  onAddSkill: PropTypes.func.isRequired,
  onDeleteSkill: PropTypes.func.isRequired,
  busy: PropTypes.bool,
};

// ── Public: access application form + waiting page ──────────────────────────
export function ApplyPage({ onSubmitted, submittedEmail }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  if (submittedEmail) {
    return (
      <div className="w-full max-w-sm bg-white rounded-2xl border border-slate-200 shadow-sm p-8 text-center" data-testid="waiting-page">
        <div className="w-12 h-12 bg-amber-50 rounded-2xl flex items-center justify-center mx-auto mb-4 text-2xl">⏳</div>
        <h1 className="font-bold text-slate-900 mb-1">Application sent</h1>
        <p className="text-xs text-slate-500 mb-6">
          Waiting for the super admin to review your request (<b>{submittedEmail}</b>).
        </p>
        <p className="text-xs text-slate-400 mb-6" data-testid="apply-status">Status: <b>pending</b></p>
        <button
          onClick={() => window.location.reload()}
          className="text-xs font-semibold text-blue-600 hover:underline"
        >
          I was accepted — refresh to log in
        </button>
        <p className="text-[11px] text-slate-400 mt-6">
          You will see <b>accepted</b> here once the super admin approves you.
        </p>
      </div>
    );
  }

  return (
    <div className="w-full max-w-sm bg-white rounded-2xl border border-slate-200 shadow-sm p-8" data-testid="apply-page">
      <h1 className="font-bold text-slate-900 mb-1">Request access</h1>
      <p className="text-xs text-slate-400 mb-6">Send your info to the super admin for approval.</p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const f = new FormData(e.target);
          setBusy(true);
          setError(null);
          try {
            await onSubmitted({
              email: f.get('email'),
              nom: f.get('nom'),
              prenom: f.get('prenom'),
              password: f.get('password'),
            });
          } catch (err) {
            setError(err.message);
          } finally {
            setBusy(false);
          }
        }}
        className="space-y-4"
      >
        <Field label="First name">
          <input name="prenom" required className={inputCls} placeholder="Sara" />
        </Field>
        <Field label="Last name">
          <input name="nom" required className={inputCls} placeholder="Mansouri" />
        </Field>
        <Field label="Email">
          <input name="email" type="email" required className={inputCls} placeholder="you@ieee.org" />
        </Field>
        <Field label="Password (min 8 chars)">
          <input name="password" type="password" required minLength={8} className={inputCls} placeholder="••••••••" />
        </Field>
        {error && <p className="text-xs font-medium text-red-600 bg-red-50 rounded-lg px-3 py-2">{error}</p>}
        <button
          type="submit"
          disabled={busy}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-semibold py-2.5 rounded-xl text-sm transition-colors"
        >
          {busy ? 'Sending…' : 'Send application'}
        </button>
      </form>
    </div>
  );
}
ApplyPage.propTypes = {
  onSubmitted: PropTypes.func.isRequired,
  submittedEmail: PropTypes.string,
};
