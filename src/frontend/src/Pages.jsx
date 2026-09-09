import { useState, useRef } from 'react';
import PropTypes from 'prop-types';
import { X, Plus, Trash2, Camera, Save, Sparkles, RefreshCw, Check, Image as ImageIcon } from 'lucide-react';
import { LoadingDots } from './Loading.jsx';

const ANNEES = ['1A', '2A', '3A', '5A']; // 1st, 2nd, 3rd, Graduate
const SPECIALITES = ['AI', 'Cloud', 'CyberSecurity', 'DataScience', 'Networks', 'SoftwareEngineering'];
const EVENT_TYPES = ['Workshop', 'Hackathon', 'Conference', 'Training', 'Competition'];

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
    <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
      <div className="min-w-0">
        <h2 className="text-xl font-bold text-slate-900 break-words">{title}</h2>
        {subtitle && <p className="text-xs text-slate-400">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-3 flex-wrap">{actions}</div>}
    </div>
  );
}
PageHeader.propTypes = { title: PropTypes.string.isRequired, subtitle: PropTypes.string, actions: PropTypes.node };

// ── Add Member page ─────────────────────────────────────────────────────────
export function AddMemberPage({ onSave, onCancel, specialties = [], skills = [] }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [photo, setPhoto] = useState(null);
  const [pickedSkills, setPickedSkills] = useState([]);
  const fileRef = useRef(null);
  // Live specialties (super-admin editable) with the built-in list as fallback.
  const specialtyOptions = specialties.length > 0
    ? specialties.map((s) => s.nom)
    : SPECIALITES;

  async function handleSubmit(e) {
    e.preventDefault();
    const f = new FormData(e.target);
    setBusy(true);
    setError(null);
    try {
      await onSave({
        prenom: f.get('prenom').trim(),
        nom: f.get('nom').trim(),
        email: f.get('email').trim(),
        annee: f.get('annee'),
        specialite: f.get('specialite'),
        date_adhesion: f.get('date_adhesion'),
        is_active: f.get('is_active') === 'on',
        photo,
        skills: pickedSkills.map((s) => s.nom),
      });
    } catch (err) {
      setError(err.message || 'Could not save the member.');
      setBusy(false);
    }
  }

  function onPickPhoto(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setPhoto(reader.result);
    reader.readAsDataURL(file);
  }

  return (
    <div className="max-w-2xl">
      <PageHeader
        title="Add Member"
        subtitle="Register a new IEEE ESSTHS member"
        actions={<button onClick={onCancel} className="text-xs font-semibold text-slate-600 px-3 py-2 rounded-xl hover:bg-slate-100">Cancel</button>}
      />
      <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
        {error && <p role="alert" className="text-xs text-red-600 bg-red-50 rounded-xl px-3 py-2">{error}</p>}

        {/* Photo picker */}
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center overflow-hidden">
            {photo ? (
              <img src={photo} alt="Preview" className="w-full h-full object-cover" />
            ) : (
              <Camera size={22} className="text-slate-400" />
            )}
          </div>
          <div>
            <input ref={fileRef} type="file" accept="image/*" onChange={onPickPhoto} className="hidden" data-testid="photo-input" />
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="text-xs font-semibold text-blue-600 bg-blue-50 px-3 py-1.5 rounded-xl hover:bg-blue-100"
            >
              Attach photo
            </button>
            {photo && (
              <button type="button" onClick={() => setPhoto(null)} className="text-xs text-slate-400 ml-2 hover:text-red-500">
                Remove
              </button>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="First name">
            <input name="prenom" required className={inputCls} placeholder="Sara" />
          </Field>
          <Field label="Last name">
            <input name="nom" required className={inputCls} placeholder="Mansouri" />
          </Field>
        </div>
        <Field label="Email">
          <input name="email" type="email" required className={inputCls} placeholder="sara@ieee.org" />
        </Field>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="Year">
            <select name="annee" className={inputCls} defaultValue="1A">
              {ANNEES.map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
          </Field>
          <Field label="Specialty">
            <select name="specialite" className={inputCls} defaultValue={specialtyOptions[0] || ''}>
              {specialtyOptions.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </Field>
        </div>
        <Field label="Joining date">
          <input name="date_adhesion" type="date" required className={inputCls} />
        </Field>
        <Field label="Skills (optional)">
          {skills.length === 0 ? (
            <p className="text-xs text-slate-400">No skills defined yet — the super admin can add them.</p>
          ) : (
            <div className="flex flex-wrap gap-2 max-h-40 overflow-y-auto">
              {skills.map((s) => {
                const picked = pickedSkills.some((p) => p.id === s.id);
                return (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => setPickedSkills((prev) => (picked ? prev.filter((p) => p.id !== s.id) : [...prev, s]))}
                    className={`flex items-center gap-2 text-xs px-3 py-1.5 rounded-full border transition-colors ${picked ? 'bg-blue-600 text-white border-blue-600' : 'bg-white text-slate-600 border-slate-200 hover:border-blue-300'}`}
                  >
                    {s.nom}
                  </button>
                );
              })}
            </div>
          )}
        </Field>
        <label className="flex items-center gap-2 text-xs font-semibold text-slate-600">
          <input type="checkbox" name="is_active" defaultChecked className="rounded" />
          Active member
        </label>
        <div className="flex justify-end">
          <button type="submit" disabled={busy} className="text-xs font-semibold bg-blue-600 text-white px-4 py-2 rounded-xl hover:bg-blue-700 disabled:opacity-50 inline-flex items-center gap-2">
            {busy ? (<>Saving <LoadingDots /></>) : 'Save member'}
          </button>
        </div>
      </form>
    </div>
  );
}
AddMemberPage.propTypes = {
  onSave: PropTypes.func.isRequired,
  onCancel: PropTypes.func.isRequired,
  specialties: PropTypes.array,
  skills: PropTypes.array,
};

// ── Add Event page with member picker ───────────────────────────────────────
export function AddEventPage({ members, onSave, onCancel }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [picked, setPicked] = useState([]); // member objects
  const [banner, setBanner] = useState(null);
  const bannerRef = useRef(null);

  // Pool = all members minus the picked ones, filtered by search.
  const pool = members
    .filter((m) => !picked.some((p) => p.id === m.id))
    .filter((m) => {
      const q = search.trim().toLowerCase();
      if (!q) return true;
      return m.name.toLowerCase().includes(q) || m.role.toLowerCase().includes(q);
    })
    // Rank by engagement score (highest first), nulls last.
    .sort((a, b) => (b.score ?? -1) - (a.score ?? -1));

  function togglePick(m) {
    setPicked((prev) => (prev.some((p) => p.id === m.id) ? prev.filter((p) => p.id !== m.id) : [...prev, m]));
  }

  function onPickBanner(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setBanner(reader.result);
    reader.readAsDataURL(file);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const f = new FormData(e.target);
    setBusy(true);
    setError(null);
    try {
      await onSave({
        titre: f.get('titre').trim(),
        date: f.get('date'),
        type: f.get('type'),
        description: f.get('description')?.trim() || null,
        banner,
        participants: picked.map((m) => m.id),
      });
    } catch (err) {
      setError(err.message || 'Could not save the event.');
      setBusy(false);
    }
  }

  return (
    <div className="max-w-4xl">
      <PageHeader
        title="Add Event"
        subtitle="Create an event and check in participants"
        actions={<button onClick={onCancel} className="text-xs font-semibold text-slate-600 px-3 py-2 rounded-xl hover:bg-slate-100">Cancel</button>}
      />
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <p role="alert" className="text-xs text-red-600 bg-red-50 rounded-xl px-3 py-2">{error}</p>}

        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 grid grid-cols-1 md:grid-cols-3 gap-4">
          <Field label="Title">
            <input name="titre" required className={inputCls} placeholder="IEEE Day 2026" />
          </Field>
          <Field label="Date">
            <input name="date" type="date" required className={inputCls} />
          </Field>
          <Field label="Type">
            <select name="type" className={inputCls} defaultValue="Workshop">
              {EVENT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </Field>
          <div className="md:col-span-3">
            <Field label="Description (optional)">
              <textarea name="description" rows={3} className={inputCls} placeholder="What is this event about? Agenda, speakers, prerequisites…" />
            </Field>
          </div>
          {/* Banner picker */}
          <div className="md:col-span-3">
            <Field label="Banner image (optional)">
              <div className="flex items-center gap-4">
                <div className="w-28 h-16 rounded-xl bg-slate-100 flex items-center justify-center overflow-hidden">
                  {banner ? (
                    <img src={banner} alt="Banner preview" className="w-full h-full object-cover" />
                  ) : (
                    <ImageIcon size={20} className="text-slate-400" />
                  )}
                </div>
                <div>
                  <input ref={bannerRef} type="file" accept="image/*" onChange={onPickBanner} className="hidden" data-testid="banner-input" />
                  <button
                    type="button"
                    onClick={() => bannerRef.current?.click()}
                    className="text-xs font-semibold text-blue-600 bg-blue-50 px-3 py-1.5 rounded-xl hover:bg-blue-100"
                  >
                    Attach banner
                  </button>
                  {banner && (
                    <button type="button" onClick={() => setBanner(null)} className="text-xs text-slate-400 ml-2 hover:text-red-500">
                      Remove
                    </button>
                  )}
                </div>
              </div>
            </Field>
          </div>
        </div>

        {/* Participants picker */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-bold text-slate-900 text-sm">Participants</h3>
            <span className="text-xs text-slate-400">{picked.length} checked in</span>
          </div>
          <input
            type="text"
            placeholder="Search members by name or specialty…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className={`${inputCls} mb-4`}
            data-testid="participant-search"
          />

          {picked.length > 0 && (
            <div className="flex flex-wrap gap-2 mb-4">
              {picked.map((m) => (
                <span key={m.id} className="flex items-center gap-1.5 text-xs bg-blue-50 text-blue-700 font-semibold px-2.5 py-1 rounded-full">
                  {m.name}
                  <button type="button" aria-label={`Remove ${m.name}`} onClick={() => togglePick(m)}>
                    <X size={12} />
                  </button>
                </span>
              ))}
            </div>
          )}

          <div className="flex flex-wrap gap-2 max-h-64 overflow-y-auto">
            {pool.length === 0 && (
              <p className="text-xs text-slate-400 py-4">No members match.</p>
            )}
            {pool.map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => togglePick(m)}
                className={`flex items-center gap-2 text-xs px-3 py-1.5 rounded-full border transition-colors ${
                  picked.some((p) => p.id === m.id)
                    ? 'bg-blue-600 text-white border-blue-600'
                    : 'bg-white text-slate-600 border-slate-200 hover:border-blue-300'
                }`}
              >
                <span className={`w-1.5 h-1.5 rounded-full ${m.status === 'Active' ? 'bg-emerald-400' : 'bg-slate-300'}`} />
                {m.name}
                <span className="text-[10px] opacity-70">· {m.score != null ? m.score.toFixed(1) : '—'}</span>
              </button>
            ))}
          </div>
          <p className="text-[11px] text-slate-400 mt-3">
            Members are ranked by engagement score (highest first).
          </p>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={busy} className="text-xs font-semibold bg-blue-600 text-white px-4 py-2 rounded-xl hover:bg-blue-700 disabled:opacity-50 inline-flex items-center gap-2">
            {busy ? (<>Saving <LoadingDots /></>) : `Save event${picked.length ? ` with ${picked.length} participant(s)` : ''}`}
          </button>
        </div>
      </form>
    </div>
  );
}
AddEventPage.propTypes = {
  members: PropTypes.arrayOf(PropTypes.shape({
    id: PropTypes.string.isRequired,
    name: PropTypes.string.isRequired,
    role: PropTypes.string,
    score: PropTypes.number,
    status: PropTypes.string,
  })).isRequired,
  onSave: PropTypes.func.isRequired,
  onCancel: PropTypes.func.isRequired,
};

// ── Event detail page ───────────────────────────────────────────────────────
export function EventDetailPage({ event, participants, allMembers, onAddParticipants, onRemoveParticipant, onSaveInfo, onBack }) {
  const [tab, setTab] = useState('info');
  const [search, setSearch] = useState('');
  const [picked, setPicked] = useState([]);
  const [busy, setBusy] = useState(false);
  const [editError, setEditError] = useState(null);
  const [banner, setBanner] = useState(event.banner || null);
  const bannerRef = useRef(null);

  const participantIds = new Set(participants.map((p) => p.id));
  const candidates = allMembers
    .filter((m) => !participantIds.has(m.id))
    .filter((m) => {
      const q = search.trim().toLowerCase();
      if (!q) return true;
      return m.name.toLowerCase().includes(q) || m.role.toLowerCase().includes(q);
    })
    .sort((a, b) => (b.score ?? -1) - (a.score ?? -1));

  function togglePick(m) {
    setPicked((prev) => (prev.some((p) => p.id === m.id) ? prev.filter((p) => p.id !== m.id) : [...prev, m]));
  }

  async function addCheckedIn() {
    if (picked.length === 0) return;
    setBusy(true);
    try {
      await onAddParticipants(picked.map((m) => m.id));
      setPicked([]);
    } finally {
      setBusy(false);
    }
  }

  function onPickBanner(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setBanner(reader.result);
    reader.readAsDataURL(file);
  }

  async function handleInfoSubmit(e) {
    e.preventDefault();
    const f = new FormData(e.target);
    setBusy(true);
    setEditError(null);
    try {
      await onSaveInfo({
        titre: f.get('titre').trim(),
        date: f.get('date'),
        type: f.get('type'),
        description: f.get('description')?.trim() || null,
        banner,
      });
    } catch (err) {
      setEditError(err.message || 'Could not save.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title={event.titre}
        subtitle={`${event.type} · ${event.date}`}
        actions={<button onClick={onBack} className="text-xs font-semibold text-slate-600 px-3 py-2 rounded-xl hover:bg-slate-100">← Back to Events</button>}
      />

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-white border border-slate-200 rounded-xl p-1 w-fit max-w-full overflow-x-auto">
        {['info', 'attendees'].map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`text-xs font-semibold px-4 py-1.5 rounded-lg transition-colors ${tab === t ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
          >
            {t === 'info' ? 'Information' : `Attendees (${participants.length})`}
          </button>
        ))}
      </div>

      {tab === 'info' && (
        <form onSubmit={handleInfoSubmit} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 max-w-xl space-y-4">
          {editError && <p role="alert" className="text-xs text-red-600 bg-red-50 rounded-xl px-3 py-2">{editError}</p>}

          {/* Banner */}
          <div>
            <Field label="Banner image (optional)">
              <div className="flex items-center gap-4">
                <div className="w-28 h-16 rounded-xl bg-slate-100 flex items-center justify-center overflow-hidden">
                  {banner ? (
                    <img src={banner} alt="Banner preview" className="w-full h-full object-cover" />
                  ) : (
                    <ImageIcon size={20} className="text-slate-400" />
                  )}
                </div>
                <div>
                  <input ref={bannerRef} type="file" accept="image/*" onChange={onPickBanner} className="hidden" data-testid="banner-input" />
                  <button
                    type="button"
                    onClick={() => bannerRef.current?.click()}
                    className="text-xs font-semibold text-blue-600 bg-blue-50 px-3 py-1.5 rounded-xl hover:bg-blue-100"
                  >
                    Attach banner
                  </button>
                  {banner && (
                    <button type="button" onClick={() => setBanner(null)} className="text-xs text-slate-400 ml-2 hover:text-red-500">
                      Remove
                    </button>
                  )}
                </div>
              </div>
            </Field>
          </div>

          <Field label="Title">
            <input name="titre" required defaultValue={event.titre} className={inputCls} />
          </Field>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Date">
              <input name="date" type="date" required defaultValue={event.date} className={inputCls} />
            </Field>
            <Field label="Type">
              <select name="type" className={inputCls} defaultValue={event.type}>
                {EVENT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </Field>
          </div>
          <Field label="Description">
            <textarea name="description" rows={4} defaultValue={event.description || ''} className={inputCls} placeholder="What is this event about?" />
          </Field>
          <p className="text-[11px] text-slate-400">Checked-in members: {participants.length}</p>
          <div className="flex justify-end">
            <button type="submit" disabled={busy} className="text-xs font-semibold bg-blue-600 text-white px-4 py-2 rounded-xl hover:bg-blue-700 disabled:opacity-50 inline-flex items-center gap-2">
              {busy ? (<>Saving <LoadingDots /></>) : 'Save changes'}
            </button>
          </div>
        </form>
      )}

      {tab === 'attendees' && (
        <div className="space-y-4">
          {/* Checked-in members (flexbox cards) */}
          <div className="flex flex-wrap gap-3">
            {participants.length === 0 && (
              <p className="text-xs text-slate-400 py-4">No members checked in yet.</p>
            )}
            {participants.map((m) => (
              <div key={m.id} className="flex items-center gap-3 bg-white border border-slate-200 rounded-2xl px-4 py-3 shadow-sm">
                <div className="w-9 h-9 bg-blue-600 text-white rounded-xl flex items-center justify-center font-bold text-xs">
                  {m.name.split(' ').map((n) => n[0]).join('').slice(0, 2)}
                </div>
                <div>
                  <p className="text-xs font-bold text-slate-800">{m.name}</p>
                  <p className="text-[10px] text-slate-400">{m.role} · score {m.score != null ? m.score.toFixed(1) : '—'}</p>
                </div>
                <button
                  aria-label={`Remove ${m.name}`}
                  onClick={() => onRemoveParticipant(m.id)}
                  className="text-slate-300 hover:text-red-500 ml-1"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))}
          </div>

          {/* Add participants */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-bold text-slate-900 text-sm flex items-center gap-1.5"><Plus size={14} /> Check in members</h3>
              {picked.length > 0 && (
                <button
                  onClick={addCheckedIn}
                  disabled={busy}
                  className="text-xs font-semibold bg-blue-600 text-white px-3 py-1.5 rounded-xl hover:bg-blue-700 disabled:opacity-50"
                >
                  {busy ? (<>Adding <LoadingDots /></>) : `Check in ${picked.length} member(s)`}
                </button>
              )}
            </div>
            <input
              type="text"
              placeholder="Search members by name or specialty…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className={`${inputCls} mb-4`}
              data-testid="participant-search"
            />
            <div className="flex flex-wrap gap-2 max-h-64 overflow-y-auto">
              {candidates.length === 0 && <p className="text-xs text-slate-400 py-2">Everyone is already checked in.</p>}
              {candidates.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => togglePick(m)}
                  className={`flex items-center gap-2 text-xs px-3 py-1.5 rounded-full border transition-colors ${
                    picked.some((p) => p.id === m.id)
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-white text-slate-600 border-slate-200 hover:border-blue-300'
                  }`}
                >
                  <span className={`w-1.5 h-1.5 rounded-full ${m.status === 'Active' ? 'bg-emerald-400' : 'bg-slate-300'}`} />
                  {m.name}
                  <span className="text-[10px] opacity-70">· {m.score != null ? m.score.toFixed(1) : '—'}</span>
                </button>
              ))}
            </div>
            <p className="text-[11px] text-slate-400 mt-3">Ranked by engagement score (highest first).</p>
          </div>
        </div>
      )}
    </div>
  );
}
EventDetailPage.propTypes = {
  event: PropTypes.shape({
    id: PropTypes.number.isRequired,
    titre: PropTypes.string.isRequired,
    date: PropTypes.string.isRequired,
    type: PropTypes.string.isRequired,
    description: PropTypes.string,
    banner: PropTypes.string,
  }).isRequired,
  participants: PropTypes.arrayOf(PropTypes.shape({
    id: PropTypes.string.isRequired,
    name: PropTypes.string.isRequired,
    role: PropTypes.string,
    score: PropTypes.number,
    status: PropTypes.string,
  })).isRequired,
  allMembers: PropTypes.array.isRequired,
  onAddParticipants: PropTypes.func.isRequired,
  onRemoveParticipant: PropTypes.func.isRequired,
  onSaveInfo: PropTypes.func.isRequired,
  onBack: PropTypes.func.isRequired,
};

// ── v2 analytics: radar + segment/risk badges ──────────────────────────────
const VECTOR_LABELS = {
  v_activity: 'Activity',
  v_contribution: 'Contribution',
  v_learning: 'Learning',
  v_consistency: 'Consistency',
  v_tenure: 'Tenure',
};

export function VectorRadar({ vectors, size = 190 }) {
  // Hand-rolled SVG radar (5 axes), consistent with the app's other charts.
  const keys = Object.keys(VECTOR_LABELS);
  const cx = size / 2;
  const cy = size / 2;
  const r = size / 2 - 26;
  const angle = (i) => (Math.PI * 2 * i) / keys.length - Math.PI / 2;
  const pt = (i, val) => [cx + r * (val / 10) * Math.cos(angle(i)), cy + r * (val / 10) * Math.sin(angle(i))];

  const poly = keys.map((k, i) => pt(i, vectors[k] ?? 0).join(',')).join(' ');

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label="Engagement vector radar">
      {[2.5, 5, 7.5, 10].map((lvl) => (
        <polygon
          key={lvl}
          points={keys.map((_, i) => pt(i, lvl).join(',')).join(' ')}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth={1}
        />
      ))}
      {keys.map((_, i) => {
        const [x, y] = pt(i, 10);
        return <line key={i} x1={cx} y1={cy} x2={x} y2={y} stroke="#e2e8f0" strokeWidth={1} />;
      })}
      <polygon points={poly} fill="rgba(59,130,246,0.25)" stroke="#3b82f6" strokeWidth={2} />
      {keys.map((k, i) => {
        const [x, y] = pt(i, 12.2);
        return (
          <text
            key={k}
            x={x}
            y={y}
            textAnchor="middle"
            dominantBaseline="middle"
            className="fill-slate-400"
            style={{ fontSize: 8, fontWeight: 600 }}
          >
            {VECTOR_LABELS[k]}
          </text>
        );
      })}
    </svg>
  );
}
VectorRadar.propTypes = { vectors: PropTypes.object.isRequired, size: PropTypes.number };

function VectorBadges({ vectors }) {
  const riskLevel = vectors.risk_pct >= 15 ? 'High' : vectors.risk_pct >= 8 ? 'Medium' : 'Low';
  const riskCls = riskLevel === 'High' ? 'bg-red-50 text-red-600' : riskLevel === 'Medium' ? 'bg-amber-50 text-amber-600' : 'bg-emerald-50 text-emerald-600';
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-600">{vectors.segment}</span>
      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${riskCls}`} data-testid="risk-badge">
        Attrition risk: {riskLevel} ({vectors.risk_pct}%)
      </span>
      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-600">
        v2 composite: {vectors.composite}/10
      </span>
    </div>
  );
}
VectorBadges.propTypes = { vectors: PropTypes.object.isRequired };

// ── Member detail page (edit info / skills / certs / photo) ─────────────────
export function MemberDetailPage({ profile, skills, recommendations, onSaveInfo, onAddSkill, onRemoveSkill, onAddCertification, onDeleteCertification, onRecalculate, vectors, onClose, specialties = [] }) {
  const [tab, setTab] = useState('info');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [photo, setPhoto] = useState(profile.photo || null);
  const [newSkill, setNewSkill] = useState('');
  const [recalcState, setRecalcState] = useState('idle'); // idle | saving | done
  const fileRef = useRef(null);

  async function handleInfoSubmit(e) {
    e.preventDefault();
    const f = new FormData(e.target);
    setBusy(true);
    setError(null);
    try {
      await onSaveInfo({
        prenom: f.get('prenom').trim(),
        nom: f.get('nom').trim(),
        email: f.get('email').trim(),
        annee: f.get('annee'),
        specialite: f.get('specialite'),
        date_adhesion: f.get('date_adhesion'),
        is_active: f.get('is_active') === 'on',
        photo,
      });
    } catch (err) {
      setError(err.message || 'Could not save.');
    } finally {
      setBusy(false);
    }
  }

  function onPickPhoto(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setPhoto(reader.result);
    reader.readAsDataURL(file);
  }

  async function handleAddCert(e) {
    e.preventDefault();
    const f = new FormData(e.target);
    setBusy(true);
    setError(null);
    try {
      await onAddCertification({
        nom: f.get('nom').trim(),
        date_obtention: f.get('date_obtention'),
        validee: f.get('validee') === 'on',
      });
      e.target.reset();
    } catch (err) {
      setError(err.message || 'Could not add the certification.');
    } finally {
      setBusy(false);
    }
  }

  const currentScore = profile.current_score;

  return (
    <div>
      <PageHeader
        title={`${profile.prenom} ${profile.nom}`}
        subtitle={`${profile.specialite} · ${profile.annee} · joined ${profile.date_adhesion}`}
        actions={<button onClick={onClose} className="text-xs font-semibold text-slate-600 px-3 py-2 rounded-xl hover:bg-slate-100">← Back to Members</button>}
      />

      {/* Header card with photo + score */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 mb-6 flex items-center gap-5">
        <div className="w-20 h-20 rounded-2xl bg-slate-100 flex items-center justify-center overflow-hidden font-bold text-slate-400 text-xl">
          {photo ? (
            <img src={photo} alt={`${profile.prenom} ${profile.nom}`} className="w-full h-full object-cover" />
          ) : (
            `${profile.prenom[0] || ''}${profile.nom[0] || ''}`
          )}
        </div>
        <div className="flex-1">
          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${profile.is_active ? 'bg-emerald-50 text-emerald-600' : 'bg-slate-100 text-slate-500'}`}>
            {profile.is_active ? 'Active' : 'Inactive'}
          </span>
          <p className="text-xs text-slate-500 mt-1">{profile.email}</p>
          <p className="text-xs text-slate-400">Skills: {profile.skills.length} · Certifications: {profile.certifications.length}</p>
        </div>
        <div className="text-right">
          <span className="text-3xl font-bold text-blue-600">{currentScore != null ? currentScore : '—'}</span>
          <p className="text-[10px] text-slate-400 uppercase">score /10</p>
          <button
            onClick={async () => {
              setRecalcState('saving');
              try {
                await onRecalculate();
                setRecalcState('done');
                setTimeout(() => setRecalcState('idle'), 2500);
              } catch {
                setRecalcState('idle');
              }
            }}
            disabled={recalcState !== 'idle'}
            className="mt-1 flex items-center gap-1 text-[11px] font-semibold text-blue-600 hover:text-blue-700 disabled:opacity-50 disabled:cursor-wait"
          >
            {recalcState === 'saving' ? (
              <><RefreshCw size={11} className="animate-spin" /> Recalculating…</>
            ) : recalcState === 'done' ? (
              <><Check size={11} className="text-emerald-600" /> Score updated</>
            ) : (
              <><Save size={11} /> Recalculate</>
            )}
          </button>
        </div>
      </div>

      {/* v2 analytics: radar + segment/risk (only when the cache has a row) */}
      {vectors && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 mb-6 flex flex-wrap items-center gap-6 max-w-3xl">
          <VectorRadar vectors={vectors} />
          <div className="flex-1 min-w-[220px] space-y-3">
            <h3 className="font-bold text-slate-900 text-sm">Engagement profile (v2)</h3>
            <VectorBadges vectors={vectors} />
            <div className="space-y-1.5">
              {Object.entries(VECTOR_LABELS).map(([k, label]) => (
                <div key={k} className="flex items-center gap-2">
                  <span className="text-[10px] font-semibold text-slate-500 w-20">{label}</span>
                  <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                    <div className="h-full bg-blue-500 rounded-full" style={{ width: `${vectors[k] * 10}%` }} />
                  </div>
                  <span className="text-[10px] font-bold text-slate-600 w-8 text-right">{vectors[k]}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Recommendations */}
      {recommendations && recommendations.length > 0 && (
        <div className="mb-6 max-w-xl space-y-2">
          {recommendations.map((rec, idx) => (
            <div key={idx} className="flex items-start gap-2 text-xs bg-blue-50 text-blue-700 rounded-xl px-3 py-2">
              <Sparkles size={12} className="mt-0.5 shrink-0" />
              <span>{rec.message}</span>
            </div>
          ))}
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-white border border-slate-200 rounded-xl p-1 w-fit max-w-full overflow-x-auto">
        {[
          ['info', 'Information'],
          ['skills', `Skills (${profile.skills.length})`],
          ['certs', `Certifications (${profile.certifications.length})`],
        ].map(([t, label]) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`text-xs font-semibold px-4 py-1.5 rounded-lg transition-colors ${tab === t ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
          >
            {label}
          </button>
        ))}
      </div>

      {error && <p role="alert" className="text-xs text-red-600 bg-red-50 rounded-xl px-3 py-2 mb-4 max-w-xl">{error}</p>}

      {tab === 'info' && (
        <form onSubmit={handleInfoSubmit} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 max-w-xl space-y-4">
          {/* Photo */}
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-slate-100 flex items-center justify-center overflow-hidden">
              {photo ? <img src={photo} alt="Preview" className="w-full h-full object-cover" /> : <Camera size={20} className="text-slate-400" />}
            </div>
            <div>
              <input ref={fileRef} type="file" accept="image/*" onChange={onPickPhoto} className="hidden" data-testid="photo-input" />
              <button type="button" onClick={() => fileRef.current?.click()} className="text-xs font-semibold text-blue-600 bg-blue-50 px-3 py-1.5 rounded-xl hover:bg-blue-100">
                Attach photo
              </button>
              {photo && <button type="button" onClick={() => setPhoto(null)} className="text-xs text-slate-400 ml-2 hover:text-red-500">Remove</button>}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="First name">
              <input name="prenom" required defaultValue={profile.prenom} className={inputCls} />
            </Field>
            <Field label="Last name">
              <input name="nom" required defaultValue={profile.nom} className={inputCls} />
            </Field>
          </div>
          <Field label="Email">
            <input name="email" type="email" required defaultValue={profile.email} className={inputCls} />
          </Field>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Year">
              <select name="annee" className={inputCls} defaultValue={profile.annee}>
                {ANNEES.map((a) => <option key={a} value={a}>{a}</option>)}
              </select>
            </Field>
            <Field label="Specialty">
              <select name="specialite" className={inputCls} defaultValue={profile.specialite}>
                {profile.specialite && !specialties.some((s) => s.nom === profile.specialite) && !SPECIALITES.includes(profile.specialite) && (
                  <option value={profile.specialite}>{profile.specialite}</option>
                )}
                {(specialties.length > 0 ? specialties.map((s) => s.nom) : SPECIALITES).map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </Field>
          </div>
          <Field label="Joining date">
            <input name="date_adhesion" type="date" required defaultValue={profile.date_adhesion} className={inputCls} />
          </Field>
          <label className="flex items-center gap-2 text-xs font-semibold text-slate-600">
            <input type="checkbox" name="is_active" defaultChecked={profile.is_active} className="rounded" />
            Active member
          </label>
          <div className="flex justify-end">
            <button type="submit" disabled={busy} className="text-xs font-semibold bg-blue-600 text-white px-4 py-2 rounded-xl hover:bg-blue-700 disabled:opacity-50 inline-flex items-center gap-2">
              {busy ? (<>Saving <LoadingDots /></>) : 'Save changes'}
            </button>
          </div>
        </form>
      )}

      {tab === 'skills' && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 max-w-xl space-y-4">
          <div className="flex flex-wrap gap-2">
            {profile.skills.length === 0 && <p className="text-xs text-slate-400">No skills yet.</p>}
            {profile.skills.map((s) => (
              <span key={s} className="flex items-center gap-1.5 text-xs bg-blue-50 text-blue-700 font-semibold px-2.5 py-1 rounded-full">
                {s}
                <button type="button" aria-label={`Remove skill ${s}`} onClick={() => onRemoveSkill(s)}><X size={12} /></button>
              </span>
            ))}
          </div>
          <div className="flex gap-2">
            <select value={newSkill} onChange={(e) => setNewSkill(e.target.value)} className={inputCls} data-testid="skill-select">
              <option value="">Choose a skill…</option>
              {skills
                .filter((s) => !profile.skills.includes(s.nom))
                .map((s) => <option key={s.id} value={s.nom}>{s.nom}</option>)}
            </select>
            <button
              type="button"
              disabled={!newSkill}
              onClick={async () => { await onAddSkill(newSkill); setNewSkill(''); }}
              className="text-xs font-semibold bg-blue-600 text-white px-4 py-2 rounded-xl hover:bg-blue-700 disabled:opacity-50 whitespace-nowrap"
            >
              Add skill
            </button>
          </div>
        </div>
      )}

      {tab === 'certs' && (
        <div className="max-w-xl space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-2">
            <h3 className="font-bold text-slate-900 text-sm mb-2">Certifications</h3>
            {profile.certifications.length === 0 && <p className="text-xs text-slate-400">No certifications yet.</p>}
            {profile.certifications.map((c) => (
              <div key={c.id} className="flex items-center justify-between text-xs bg-slate-50 rounded-xl px-3 py-2">
                <span className="font-semibold text-slate-700 truncate pr-2">{c.nom}</span>
                <span className="flex items-center gap-1.5 whitespace-nowrap">
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${c.validee ? 'bg-emerald-50 text-emerald-600' : 'bg-amber-50 text-amber-600'}`}>
                    {c.validee ? 'Validated' : 'Pending'}
                  </span>
                  <button aria-label={`Delete certification ${c.nom}`} onClick={() => onDeleteCertification(c.id)} className="text-slate-300 hover:text-red-500">
                    <Trash2 size={12} />
                  </button>
                </span>
              </div>
            ))}
          </div>
          <form onSubmit={handleAddCert} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-3">
            <h3 className="font-bold text-slate-900 text-sm">Add certification</h3>
            <Field label="Name">
              <input name="nom" required className={inputCls} placeholder="IEEE Cloud Computing" />
            </Field>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 items-end">
              <Field label="Obtained on">
                <input name="date_obtention" type="date" required className={inputCls} />
              </Field>
              <label className="flex items-center gap-2 text-xs font-semibold text-slate-600 pb-2">
                <input type="checkbox" name="validee" defaultChecked className="rounded" />
                Validated
              </label>
            </div>
            <div className="flex justify-end">
              <button type="submit" disabled={busy} className="text-xs font-semibold bg-blue-600 text-white px-4 py-2 rounded-xl hover:bg-blue-700 disabled:opacity-50 inline-flex items-center gap-2">
                {busy ? (<>Saving <LoadingDots /></>) : 'Add certification'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
MemberDetailPage.propTypes = {
  profile: PropTypes.shape({
    id: PropTypes.string.isRequired,
    prenom: PropTypes.string.isRequired,
    nom: PropTypes.string.isRequired,
    email: PropTypes.string.isRequired,
    annee: PropTypes.string.isRequired,
    specialite: PropTypes.string.isRequired,
    date_adhesion: PropTypes.string.isRequired,
    is_active: PropTypes.bool.isRequired,
    photo: PropTypes.string,
    skills: PropTypes.arrayOf(PropTypes.string).isRequired,
    certifications: PropTypes.arrayOf(PropTypes.shape({
      id: PropTypes.number.isRequired,
      nom: PropTypes.string.isRequired,
      date_obtention: PropTypes.string.isRequired,
      validee: PropTypes.bool.isRequired,
    })).isRequired,
    current_score: PropTypes.number,
    score_history: PropTypes.array,
  }).isRequired,
  skills: PropTypes.arrayOf(PropTypes.shape({ id: PropTypes.number.isRequired, nom: PropTypes.string.isRequired })).isRequired,
  recommendations: PropTypes.arrayOf(PropTypes.shape({
    type: PropTypes.string,
    message: PropTypes.string,
  })),
  onSaveInfo: PropTypes.func.isRequired,
  onAddSkill: PropTypes.func.isRequired,
  onRemoveSkill: PropTypes.func.isRequired,
  onAddCertification: PropTypes.func.isRequired,
  onDeleteCertification: PropTypes.func.isRequired,
  onRecalculate: PropTypes.func.isRequired,
  vectors: PropTypes.object,
  onClose: PropTypes.func.isRequired,
  specialties: PropTypes.array,
};
