import { useState, useEffect, useRef } from 'react';
import PropTypes from 'prop-types';
import { DashboardSkeleton, MembersSkeleton, EventsSkeleton, PageLoader, LoadingDots, SignalLoader } from './Loading.jsx';

function SignalSplash() {
  return <SignalLoader size={72} label="Preparing your workspace" />;
}

/** Compact dashboard KPI tile: icon, value, label and a small live caption. */
function KpiCard({ icon, iconClass, value, label, caption, captionClass = 'text-slate-400' }) {
  return (
    <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm min-w-0">
      <div className={`inline-flex p-2 rounded-lg mb-2 ${iconClass}`}>{icon}</div>
      <p className="text-2xl font-bold text-slate-900 leading-none truncate">{value}</p>
      <p className="text-[11px] font-semibold text-slate-500 mt-1.5 truncate">{label}</p>
      <p className={`text-[10px] mt-0.5 truncate ${captionClass}`}>{caption}</p>
    </div>
  );
}
import { 
  LayoutDashboard, 
  Users, 
  TrendingUp, 
  Activity,
  AlertTriangle,
  Award,
  LogOut,
  CalendarDays,
  Plus,
  Trash2,
  UserPlus,
  ScrollText,
  SlidersHorizontal,
  Database,
  Menu,
  X
} from 'lucide-react';
import {
  AddMemberPage,
  AddEventPage,
  EventDetailPage,
  MemberDetailPage,
} from './Pages.jsx';
import {
  RegistrationsPage,
  AuditPage,
  PredefinedDataPage,
  ApplyPage,
} from './AdminPages.jsx';
import { ConfirmDialogHost } from './ConfirmDialog.jsx';

const YEAR_MAP = { '1A': '1st', '2A': '2nd', '3A': '3rd', '5A': 'Graduate' };

const mapAnnee = (annee) => YEAR_MAP[annee] || annee;

// ── Phase C: composition charts (mock fallbacks + palette) ────────────────
const YEAR_COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ef4444'];

const MOCK_YEAR_DIST = [
  { label: '1A', count: 28 },
  { label: '2A', count: 34 },
  { label: '3A', count: 22 },
  { label: '5A', count: 16 },
];

const MOCK_SPECIALITES = [
  { label: 'Software Engineering', count: 32 },
  { label: 'Computer Science', count: 26 },
  { label: 'Embedded Systems', count: 18 },
  { label: 'Data Science', count: 14 },
  { label: 'Electrical Engineering', count: 9 },
  { label: 'Mechanical Eng.', count: 9 },
];

const MOCK_TOP_SKILLS = [
  { skill: 'Python', count: 41 },
  { skill: 'C++', count: 33 },
  { skill: 'JavaScript', count: 28 },
  { skill: 'SQL', count: 22 },
  { skill: 'Arduino', count: 18 },
  { skill: 'React', count: 14 },
  { skill: 'Docker', count: 9 },
  { skill: 'MATLAB', count: 7 },
];

CompositionDonut.propTypes = {
  data: PropTypes.arrayOf(
    PropTypes.shape({
      label: PropTypes.string.isRequired,
      count: PropTypes.number.isRequired,
    })
  ).isRequired,
  colors: PropTypes.arrayOf(PropTypes.string),
  size: PropTypes.number,
  stroke: PropTypes.number,
};

function ScoreSparkline({ history, width = 220, height = 48 }) {
  const scores = history.map((h) => h.score);
  if (scores.length < 2) return null;
  const stepX = (width - 8) / (scores.length - 1);
  const points = scores.map((s, i) => {
    const x = 4 + i * stepX;
    const clamped = Math.min(Math.max(s, 0), 10);
    const y = height - 4 - (clamped / 10) * (height - 8);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const d = points.map((p, i) => (i === 0 ? `M ${p}` : `L ${p}`)).join(' ');
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
      <path d={d} fill="none" stroke="#2563eb" strokeWidth="2.5" strokeLinecap="round" />
    </svg>
  );
}

ScoreSparkline.propTypes = {
  history: PropTypes.arrayOf(
    PropTypes.shape({ score: PropTypes.number.isRequired })
  ).isRequired,
  width: PropTypes.number,
  height: PropTypes.number,
};

function CompositionDonut({ data, colors = YEAR_COLORS, size = 150, stroke = 22 }) {
  const total = data.reduce((sum, d) => sum + d.count, 0) || 1;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const cx = size / 2;
  let offset = 0;
  return (
    <div className="relative mx-auto" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle cx={cx} cy={cx} r={r} fill="none" stroke="#f1f5f9" strokeWidth={stroke} />
        {data.map((d, i) => {
          const len = (d.count / total) * c;
          const seg = (
            <circle
              key={d.label}
              cx={cx}
              cy={cx}
              r={r}
              fill="none"
              stroke={colors[i % colors.length]}
              strokeWidth={stroke}
              strokeDasharray={`${Math.max(len - 2, 0.5)} ${c - Math.max(len - 2, 0.5)}`}
              strokeDashoffset={-offset}
              transform={`rotate(-90 ${cx} ${cx})`}
            />
          );
          offset += len;
          return seg;
        })}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
        <span className="text-xl font-bold text-slate-900">{data.reduce((sum, d) => sum + d.count, 0)}</span>
        <span className="text-[10px] text-slate-400 uppercase">members</span>
      </div>
    </div>
  );
}

async function fetchAllPages(url, token, pageSize = 100) {
  const rows = [];
  let skip = 0;
  for (;;) {
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    const res = await fetch(`${url}?skip=${skip}&limit=${pageSize}`, { headers });
    if (!res.ok) throw new Error(`API error ${res.status}`);
    const batch = await res.json();
    rows.push(...batch);
    if (batch.length < pageSize) break;
    skip += pageSize;
  }
  return rows;
}

export default function App() {
  const [currentView, setCurrentView] = useState(() => {
    const s = (window.location.hash.replace(/^#\//, '').split('/')[0] || 'dashboard');
    return ['dashboard', 'members', 'engagement', 'events', 'registrations', 'audit', 'predefined'].includes(s) ? s : 'dashboard';
  });
  // States للفلترة في الـ Members (فلتر واحد برك من كل catégorie)
  const [selectedYear, setSelectedYear] = useState(null);
  const [selectedStatus, setSelectedStatus] = useState(null);
  const [selectedCommittee, setSelectedCommittee] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');

  // Reverse map for sending year filters to the backend (1st -> 1A, etc.)
  const REVERSE_YEAR_MAP = {
    '1st': '1A', '2nd': '2A', '3rd': '3A', 'Graduate': '5A',
  };

  // Fetch members with optional backend filters (Year/Status/Search).
  async function fetchMembers(token, filters = {}) {
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    const params = new URLSearchParams();
    params.set('skip', '0');
    params.set('limit', '200');
    if (filters.annee) params.set('annee', filters.annee);
    if (filters.specialite) params.set('specialite', filters.specialite);
    if (filters.status) params.set('status', filters.status);
    if (filters.search && filters.search.trim()) params.set('search', filters.search.trim());
    const url = `/api/v1/members/?${params.toString()}`;
    const res = await fetch(url, { headers });
    if (!res.ok) throw new Error(`API error ${res.status}`);
    return res.json();
  }

  // Apply current filter UI state to the backend and re-fetch members.
  // Called when a filter changes while the API is live.
  async function applyFilters(token, overrides = {}) {
    // `overrides` avoids the stale-closure trap: clicking a different year must
    // fetch with the NEW value, not the one captured when this closure was made.
    const year = 'year' in overrides ? overrides.year : selectedYear;
    const status = 'status' in overrides ? overrides.status : selectedStatus;
    const f = {};
    if (year) f.annee = REVERSE_YEAR_MAP[year] || year;
    if (status) f.status = status;
    if (searchQuery.trim()) f.search = searchQuery.trim();
    setMembersLoading(true);
    setBackendFilters(f);
    try {
      const rows = await fetchMembers(token, f);
      // Re-attach latest scores from the cached score rows.
      const latest = {};
      scoreRows.forEach((s) => {
        const prev = latest[s.member_id];
        if (!prev || new Date(s.date_calcul) > new Date(prev.date_calcul)) {
          latest[s.member_id] = s;
        }
      });
      setMembers(rows.map((m) => ({
        id: m.id,
        slug: m.slug,
        name: `${m.prenom} ${m.nom}`.trim(),
        role: m.specialite,
        year: mapAnnee(m.annee),
        status: m.is_active ? 'Active' : 'Inactive',
        score: latest[m.id] ? latest[m.id].score : null,
      })));
    } catch {
      // If the filtered request fails, keep the existing members list.
    } finally {
      setMembersLoading(false);
    }
  }

  // State للـ Tooltip في الـ Monthly Activity Trend في صفحة الـ Engagement
  const [hoveredMonth, setHoveredMonth] = useState(null);

  // (Notification UI removed — placeholder data, not a cahier-de-charge requirement.)

  const MOCK_MEMBERS = [
    { id: 1, name: 'Sara Mansouri', role: 'Software Engineering', year: '2nd', status: 'Active', committee: 'Media', score: 7.4, events: 12, lastActive: '20 Jul', badges: ['Media Star', 'Event Attendee'] },
    { id: 2, name: 'Nour Khelifi', role: 'Computer Science', year: '1st', status: 'Active', committee: 'Outreach', score: 6.8, events: 9, lastActive: '29 Jul', badges: ['Rising Star'] },
    { id: 3, name: 'Amine Trabelsi', role: 'Embedded Systems', year: '3rd', status: 'At-risk', committee: 'Research', score: 5.2, events: 7, lastActive: '10 May', badges: ['Research Fellow'] },
    { id: 4, name: 'Rania Chatti', role: 'Biomedical Engineering', year: 'Graduate', status: 'Inactive', committee: 'Events', score: 3.1, events: 5, lastActive: '10 Mar', badges: ['Alumni'] },
  ];

  // ── Live backend data (FastAPI) ──────────────────────────────
  const [members, setMembers] = useState(MOCK_MEMBERS);
  const [scoreRows, setScoreRows] = useState([]);
  const [backendFilters, setBackendFilters] = useState({});
  const [stats, setStats] = useState(null);
  const [isLive, setIsLive] = useState(false);
  const [apiStatus, setApiStatus] = useState('connecting'); // connecting | live | offline
  const [booting, setBooting] = useState(true); // full-screen splash while the first payload loads
  const [membersLoading, setMembersLoading] = useState(false); // member list/filter refetch
  const [eventsLoading, setEventsLoading] = useState(false); // events list fetch
  const [eventDetailLoading, setEventDetailLoading] = useState(false); // deep-link event resolution
  // Mobile navigation: off-canvas drawer (< md) opened by the topbar hamburger.
  const [drawerOpen, setDrawerOpen] = useState(false);
  const closeDrawer = () => setDrawerOpen(false);
  // Members page: on <md the filter pane collapses into an on-demand dropdown
  // toggled from the header, freeing the whole screen for the member grid.
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);
  const membersListRef = useRef(null); // scroll host for the members grid

  // ── Officer authentication (JWT) ────────────────────────────
  const [token, setToken] = useState(() => localStorage.getItem('token'));
  const [officer, setOfficer] = useState(null);
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [loginError, setLoginError] = useState(null);
  const [loginScreen, setLoginScreen] = useState('login'); // login | apply | waiting
  const [appliedEmail, setAppliedEmail] = useState(null);
  const [loggingIn, setLoggingIn] = useState(false);

  // ── Member profile drawer (Phase D) ─────────────────────────
  const [profile, setProfile] = useState(null); // /profile payload
  const [recommendations, setRecommendations] = useState([]);
  const [profileError, setProfileError] = useState(null);
  const [memberVectors, setMemberVectors] = useState(null); // v2 analytics row (may be null)

  // ── Dedicated pages routing (member/event detail + create pages) ──
  const [page, setPage] = useState(null); // null | {name:'addMember'} | {name:'addEvent'} | {name:'eventDetail', eventId, slug} | {name:'memberDetail', memberId, slug}
  const [hashRoute, setHashRoute] = useState(() => {
    // Normalize on first paint: unknown/missing sections land on '#/dashboard'
    // so the URL is always a real, shareable route (never bare '/').
    const h = window.location.hash || '#/dashboard';
    const section = h.replace(/^#\/?/, '').split('/')[0] || 'dashboard';
    const known = ['dashboard', 'members', 'engagement', 'events', 'registrations', 'audit', 'predefined'];
    return known.includes(section) ? h : '#/dashboard';
  });
  const [eventDetailInfo, setEventDetailInfo] = useState(null); // event object for the detail page (deep links can't rely on the cache)
  const [eventsCache, setEventsCache] = useState([]); // events list for Events view
  const [skillsCache, setSkillsCache] = useState([]); // all skills for the member-detail picker
  const [eventParticipants, setEventParticipants] = useState([]); // detail-page attendees

  // Super-admin pages state
  const [regRequests, setRegRequests] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [auditFilters, setAuditFilters] = useState({ action: '', since: '', until: '' });
  const [auditLoading, setAuditLoading] = useState(false);
  const [specialties, setSpecialties] = useState([]);
  const [adminBusy, setAdminBusy] = useState(false);

  // v2 analytics — segment distribution for the dashboard chart
  const [segmentData, setSegmentData] = useState([]);

  // Confirm/alert dialogs (replaces native window.confirm / window.alert)
  const [dialogs, setDialogs] = useState([]);
  const resolveDialog = (id, value) => setDialogs((prev) => {
    const target = prev.find((d) => d.id === id);
    target?._resolve?.(value);
    return prev.filter((d) => d.id !== id);
  });
  const confirmDialog = (opts) => new Promise((resolve) => {
    const id = Date.now() + Math.random();
    setDialogs((prev) => [...prev, { ...opts, id, _resolve: resolve }]);
  });
  const confirmDelete = (title, message) => confirmDialog({ title, message, action: 'delete', confirmLabel: 'Delete' });
  const notify = (title, message) => confirmDialog({ title, message, action: 'notice', confirmLabel: 'OK' });

  // ── Hash router ─────────────────────────────────────────────────────────
  // Every page is URL-addressable (#/members, #/members/<slug>, #/members/new,
  // #/events, #/events/<slug>, #/events/new, #/dashboard, #/engagement), so the
  // sidebar works from anywhere, refresh keeps your place and back/forward work.
  useEffect(() => {
    // One-time normalization: a bare visit to '/' gets a real hash route,
    // so refresh / back / share always behave from the very first paint.
    if (!window.location.hash || window.location.hash === '#') window.location.hash = '#/dashboard';
    const onHashChange = () => setHashRoute(window.location.hash || '#/dashboard');
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const goTo = (path) => {
    if (window.location.hash === path) setHashRoute(path); // re-click on same route
    else window.location.hash = path; // fires hashchange -> resolver below
  };
  const goToView = (view) => goTo(`#/${view}`);
  const goToMember = (member) => { if (member.slug) goTo(`#/members/${member.slug}`); };
  const goToEvent = (ev) => { if (ev.slug) goTo(`#/events/${ev.slug}`); };

  // Resolve the current hash into view/page state (runs on every hash change).
  useEffect(() => {
    const parts = hashRoute.replace(/^#\/?/, '').split('/').filter(Boolean);
    const [section, second] = parts;
    if (section === 'members') {
      if (!second) { setCurrentView('members'); setPage(null); return; }
      if (second === 'new') { setCurrentView('members'); setPage({ name: 'addMember' }); loadSpecialties(); loadSkillsCache(); return; }
      resolveMemberSlug(second);
      return;
    }
    if (section === 'events') {
      if (!second) { setCurrentView('events'); setPage(null); return; }
      if (second === 'new') { setCurrentView('events'); setPage({ name: 'addEvent' }); return; }
      resolveEventSlug(second);
      return;
    }
    if (section === 'engagement') { setCurrentView('engagement'); setPage(null); return; }
    if (section === 'registrations') { setCurrentView('registrations'); setPage(null); loadRegistrations(); return; }
    if (section === 'audit') { setCurrentView('audit'); setPage(null); loadAuditLogs(); return; }
    if (section === 'predefined') { setCurrentView('predefined'); setPage(null); loadSpecialties(); loadSkillsCache(); return; }
    setCurrentView('dashboard'); setPage(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hashRoute, token]);

  // Post a JSON payload to the backend; throws on failure.
  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders(token) },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      let detail = `API error ${res.status}`;
      try {
        const j = await res.json();
        if (j.detail) detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail);
      } catch { /* not JSON */ }
      throw new Error(detail);
    }
    return res.json();
  }

  // Refresh the members list and dashboard stats after a mutation.
  async function refreshData() {
    if (!isLive || !token) return;
    try {
      const [memberRows, freshScoreRows, statsData] = await Promise.all([
        fetchMembers(token, backendFilters),
        fetchAllPages('/api/v1/engagement-scores/', token),
        fetch('/api/v1/stats/dashboard', { headers: authHeaders(token) }).then((r) => {
          if (!r.ok) throw new Error(`API error ${r.status}`);
          return r.json();
        }),
      ]);
      // The backend auto-recomputes scores on activity mutations, so always
      // re-pull the score cache here — otherwise a new member's updated score
      // would never show until a full page reload.
      const latest = {};
      freshScoreRows.forEach((s) => {
        const prev = latest[s.member_id];
        if (!prev || new Date(s.date_calcul) > new Date(prev.date_calcul)) {
          latest[s.member_id] = s;
        }
      });
      setScoreRows(freshScoreRows);
      setMembers(memberRows.map((m) => ({
        id: m.id,
        slug: m.slug,
        name: `${m.prenom} ${m.nom}`.trim(),
        role: m.specialite,
        year: mapAnnee(m.annee),
        status: m.is_active ? 'Active' : 'Inactive',
        score: latest[m.id] ? latest[m.id].score : null,
      })));
      setStats(statsData);
    } catch { /* keep old data on refresh failure */ }
  }

  // ── Super-admin handlers ────────────────────────────────────
  async function loadRegistrations() {
    try {
      const res = await fetch('/api/v1/admin/registrations', { headers: authHeaders(token) });
      setRegRequests(res.ok ? await res.json() : []);
    } catch { setRegRequests([]); }
  }

  async function loadAuditLogs(filters = auditFilters) {
    setAuditLoading(true);
    try {
      const params = new URLSearchParams();
      if (filters.action.trim()) params.set('action', filters.action.trim());
      if (filters.since) params.set('since', filters.since);
      if (filters.until) params.set('until', filters.until);
      params.set('limit', '200');
      const res = await fetch(`/api/v1/admin/audit?${params}`, { headers: authHeaders(token) });
      setAuditLogs(res.ok ? await res.json() : []);
    } catch { setAuditLogs([]); }
    finally { setAuditLoading(false); }
  }

  async function loadSpecialties() {
    try {
      // Read-only reference endpoint (any officer) — mutations stay on /admin/specialties.
      const res = await fetch('/api/v1/reference/specialties', { headers: authHeaders(token) });
      setSpecialties(res.ok ? await res.json() : []);
    } catch { setSpecialties([]); }
  }

  async function handleRegistrationDecision(requestId, decision) {
    setAdminBusy(true);
    try {
      const res = await fetch(`/api/v1/admin/registrations/${requestId}/decision`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHeaders(token) },
        body: JSON.stringify({ decision }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        notify('Decision failed', data.detail || 'Could not record the decision.');
        return;
      }
      await loadRegistrations();
    } finally {
      setAdminBusy(false);
    }
  }

  async function handleAddSpecialty(nom) {
    setAdminBusy(true);
    try {
      const res = await fetch('/api/v1/admin/specialties', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHeaders(token) },
        body: JSON.stringify({ nom }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        notify('Could not add the specialty', data.detail || 'Please try again.');
        return;
      }
      await loadSpecialties();
    } finally { setAdminBusy(false); }
  }

  async function handleDeleteSpecialty(s) {
    if (!(await confirmDelete(`Delete the "${s.nom}" specialty?`, 'This cannot be undone.'))) return;
    setAdminBusy(true);
    try {
      const res = await fetch(`/api/v1/admin/specialties/${s.id}`, { method: 'DELETE', headers: authHeaders(token) });
      if (res.status === 204) await loadSpecialties();
    } finally { setAdminBusy(false); }
  }

  async function handleAddSkillAdmin(nom) {
    setAdminBusy(true);
    try {
      await apiPost('/api/v1/skills/', { nom });
    } catch (err) {
      notify('Could not add the skill', err.message || 'Please try again.');
    } finally {
      await loadSkillsCache();
      setAdminBusy(false);
    }
  }

  async function handleDeleteSkillAdmin(s) {
    if (!(await confirmDelete(`Delete the "${s.nom}" skill?`, 'Members will lose it. This cannot be undone.'))) return;
    setAdminBusy(true);
    try {
      const res = await fetch(`/api/v1/skills/${s.id}`, { method: 'DELETE', headers: authHeaders(token) });
      if (!res.ok && res.status !== 204) notify('Could not delete the skill', 'Please try again.');
      await loadSkillsCache();
    } finally { setAdminBusy(false); }
  }

  // ── Dedicated-page handlers ─────────────────────────────────
  async function loadEventsCache() {
    setEventsLoading(true);
    try {
      const res = await fetch('/api/v1/events/?limit=200', { headers: authHeaders(token) });
      setEventsCache(res.ok ? await res.json() : []);
    } catch {
      setEventsCache([]);
    } finally {
      setEventsLoading(false);
    }
  }

  async function loadSkillsCache() {
    try {
      const res = await fetch('/api/v1/skills/?limit=200', { headers: authHeaders(token) });
      setSkillsCache(res.ok ? await res.json() : []);
    } catch {
      setSkillsCache([]);
    }
  }

  async function loadEventParticipants(eventId) {
    try {
      const res = await fetch(`/api/v1/events/${eventId}/participants`, { headers: authHeaders(token) });
      if (!res.ok) throw new Error('participants unavailable');
      const rows = await res.json();
      // Join with the members list to get names/scores for the flexbox cards.
      const byId = new Map(members.map((m) => [m.id, m]));
      setEventParticipants(rows.map((p) => {
        const m = byId.get(p.member_id);
        return {
          id: p.member_id,
          name: m ? m.name : `${p.member_id.slice(0, 8)}…`,
          role: m ? m.role : '',
          score: m ? m.score : null,
          status: m ? m.status : '',
          participationId: { event_id: p.event_id, role: p.role, date: p.date },
        };
      }));
    } catch {
      setEventParticipants([]);
    }
  }

  async function handleCreateMemberPage(payload) {
    const { skills = [], ...memberBody } = payload;
    const created = await apiPost('/api/v1/members/', memberBody);
    // Attach the skills picked in the creation form (same endpoint as the profile page).
    for (const skillName of skills) {
      const skill = skillsCache.find((s) => s.nom === skillName);
      if (!skill) continue;
      await apiPost(`/api/v1/members/${created.id}/skills/${skill.id}`, {});
    }
    goToView('members');
    await refreshData();
  }

  async function handleCreateEventPage(payload) {
    const { participants, ...eventBody } = payload;
    const created = await apiPost('/api/v1/events/', eventBody);
    // Check in the selected members one by one.
    for (const memberId of participants) {
      await apiPost(`/api/v1/participations/members/${memberId}`, {
        event_id: created.id,
        role: 'Participant',
        date: `${eventBody.date}T10:00:00`,
      });
    }
    goToView('events');
    await loadEventsCache();
    await refreshData();
  }

  async function handleAddParticipants(memberIds) {
    const ev = (eventDetailInfo && eventDetailInfo.id === page.eventId)
      ? eventDetailInfo
      : eventsCache.find((e) => e.id === page.eventId);
    for (const memberId of memberIds) {
      await apiPost(`/api/v1/participations/members/${memberId}`, {
        event_id: page.eventId,
        role: 'Participant',
        date: `${ev ? ev.date : new Date().toISOString().slice(0, 10)}T10:00:00`,
      });
    }
    await loadEventParticipants(page.eventId);
    await refreshData();
  }

  async function handleRemoveParticipant(memberId) {
    const p = eventParticipants.find((x) => x.id === memberId);
    if (!p) return;
    const res = await fetch(`/api/v1/participations/members/${memberId}/events/${page.eventId}`, {
      method: 'DELETE',
      headers: authHeaders(token),
    });
    if (res.status === 204) {
      await loadEventParticipants(page.eventId);
      await refreshData();
    }
  }

  async function openMemberDetail(memberId, slug = null) {
    await loadSkillsCache();
    setPage({ name: 'memberDetail', memberId, slug });
    try {
      const headers = authHeaders(token);
      const [pRes, rRes, vRes] = await Promise.all([
        fetch(`/api/v1/members/${memberId}/profile`, { headers }),
        fetch(`/api/v1/members/${memberId}/recommendations`, { headers }),
        fetch(`/api/v1/engagement-vectors/${memberId}`, { headers }),
      ]);
      if (!pRes.ok) throw new Error(`API error ${pRes.status}`);
      const data = await pRes.json();
      const recs = rRes.ok ? await rRes.json() : [];
      const vec = vRes.ok ? await vRes.json() : null; // 404 = cache empty — fine
      setProfile(data);
      setRecommendations(recs);
      setMemberVectors(vec);
      setProfileError(null);
    } catch {
      setProfile(null);
      setProfileError('Profile is unavailable right now (API offline).');
    }
  }

  async function handleSaveMemberInfo(payload) {
    await fetch(`/api/v1/members/${page.memberId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...authHeaders(token) },
      body: JSON.stringify(payload),
    }).then(async (res) => {
      if (!res.ok) {
        let detail = `API error ${res.status}`;
        try { const j = await res.json(); if (j.detail) detail = j.detail; } catch { /* ignore */ }
        throw new Error(detail);
      }
    });
    await openMemberDetail(page.memberId); // reload profile
    await refreshData();
  }

  async function handleSaveEventInfo(payload) {
    const res = await fetch(`/api/v1/events/${page.eventId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...authHeaders(token) },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      let detail = `API error ${res.status}`;
      try { const j = await res.json(); if (j.detail) detail = j.detail; } catch { /* ignore */ }
      throw new Error(detail);
    }
    const updated = await res.json();
    // Refresh both the detail-page source and the events list cache.
    setEventDetailInfo(updated);
    setEventsCache((prev) => prev.map((e) => (e.id === updated.id ? updated : e)));
  }

  async function handleAddSkill(skillName) {
    const skill = skillsCache.find((s) => s.nom === skillName);
    if (!skill) return;
    await apiPost(`/api/v1/members/${page.memberId}/skills/${skill.id}`, {});
    await openMemberDetail(page.memberId);
  }

  async function handleRemoveSkill(skillName) {
    const skill = skillsCache.find((s) => s.nom === skillName);
    if (!skill) return;
    const res = await fetch(`/api/v1/members/${page.memberId}/skills/${skill.id}`, {
      method: 'DELETE',
      headers: authHeaders(token),
    });
    if (res.ok) await openMemberDetail(page.memberId);
  }

  async function handleAddCertPage(payload) {
    await apiPost('/api/v1/certifications/', { ...payload, member_id: page.memberId });
    await openMemberDetail(page.memberId);
  }

  async function handleDeleteCertPage(certId) {
    if (!(await confirmDelete('Delete this certification?', 'This cannot be undone.'))) return;
    const res = await fetch(`/api/v1/certifications/${certId}`, {
      method: 'DELETE',
      headers: authHeaders(token),
    });
    if (res.status === 204) await openMemberDetail(page.memberId);
  }

  async function handleRecalculateScore() {
    await apiPost(`/api/v1/engagement-scores/recalculate/${page.memberId}`, {});
    await openMemberDetail(page.memberId);
    await refreshData();
  }

  async function resolveMemberSlug(slug) {
    setCurrentView('members');
    try {
      const res = await fetch(`/api/v1/members/by-slug/${slug}`, { headers: authHeaders(token) });
      if (!res.ok) throw new Error('not found');
      const m = await res.json();
      await openMemberDetail(m.id, slug);
    } catch {
      setPage({ name: 'memberDetail', memberId: null, slug });
      setProfile(null);
      setRecommendations([]);
      setProfileError('Member not found.');
    }
  }

  async function resolveEventSlug(slug) {
    setCurrentView('events');
    // Enter the detail page immediately so the themed loader shows while the
    // event resolves (deep links land here before any data exists).
    setEventDetailLoading(true);
    setPage({ name: 'eventDetail', eventId: null, slug });
    try {
      const res = await fetch(`/api/v1/events/by-slug/${slug}`, { headers: authHeaders(token) });
      if (!res.ok) throw new Error('not found');
      const ev = await res.json();
      setEventDetailInfo(ev);
      setPage({ name: 'eventDetail', eventId: ev.id, slug });
      await loadEventParticipants(ev.id);
    } catch {
      setEventDetailInfo(null);
      setPage({ name: 'eventDetail', eventId: null, slug });
    } finally {
      setEventDetailLoading(false);
    }
  }

  async function handleDeleteMember(member) {
    if (!(await confirmDelete(`Delete ${member.name}?`, 'This cannot be undone.'))) return;
    const res = await fetch(`/api/v1/members/${member.id}`, {
      method: 'DELETE',
      headers: authHeaders(token),
    });
    if (res.status === 204) {
      await refreshData();
    } else {
      notify('Could not delete the member', 'Please try again.');
    }
  }

  const authHeaders = (t) => (t ? { Authorization: `Bearer ${t}` } : {});

  async function handleLogin(e) {
    e.preventDefault();
    setLoggingIn(true);
    setLoginError(null);
    try {
      const res = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: loginEmail, password: loginPassword }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Login failed');
      localStorage.setItem('token', data.access_token);
      setToken(data.access_token);
      // Land on a canonical URL after sign-in (back button + refresh then work).
      if (!window.location.hash || window.location.hash === '#') {
        window.location.hash = '#/dashboard';
      }
      setHashRoute(window.location.hash || '#/dashboard');
    } catch (err) {
      setLoginError(err.message);
    } finally {
      setLoggingIn(false);
    }
  }

  async function handleLogout() {
    try {
      await fetch('/api/v1/auth/logout', { method: 'POST', headers: authHeaders(token) });
    } catch { /* offline — still drop the token locally */ }
    localStorage.removeItem('token');
    // Reset the URL too, so a stale member/event hash isn't restored on re-login.
    window.location.hash = '#/dashboard';
    setHashRoute('#/dashboard');
    setToken(null);
    setOfficer(null);
    setMembers(MOCK_MEMBERS);
    setStats(null);
    setIsLive(false);
    setApiStatus('offline');
  }

  useEffect(() => {
    let cancelled = false;

    if (!token) return undefined;

    async function loadBackendData() {
      try {
        const meRes = await fetch('/api/v1/auth/me', { headers: authHeaders(token) });
        if (meRes.status === 401) {
          // Expired / invalid token -> back to the login screen.
          localStorage.removeItem('token');
          if (!cancelled) setToken(null);
          return;
        }
        if (!meRes.ok) throw new Error(`API error ${meRes.status}`);
        const me = await meRes.json();

        const [memberRows, scoreRows, statsData, segmentsData] = await Promise.all([
          fetchMembers(token, backendFilters),
          fetchAllPages('/api/v1/engagement-scores/', token),
          fetch('/api/v1/stats/dashboard', { headers: authHeaders(token) }).then((r) => {
            if (!r.ok) throw new Error(`API error ${r.status}`);
            return r.json();
          }),
          // v2 analytics — optional: an empty cache must not break the dashboard.
          fetch('/api/v1/engagement-vectors/segments', { headers: authHeaders(token) })
            .then((r) => (r.ok ? r.json() : []))
            .catch(() => []),
        ]);
        setSegmentData(Array.isArray(segmentsData) ? segmentsData : []);

        // Keep the most recent engagement score per member.
        const latestScoreByMember = {};
        scoreRows.forEach((s) => {
          const prev = latestScoreByMember[s.member_id];
          if (!prev || new Date(s.date_calcul) > new Date(prev.date_calcul)) {
            latestScoreByMember[s.member_id] = s;
          }
        });

        const live = memberRows.map((m) => ({
          id: m.id,
          slug: m.slug,
          name: `${m.prenom} ${m.nom}`.trim(),
          role: m.specialite,
          year: mapAnnee(m.annee),
          status: m.is_active ? 'Active' : 'Inactive',
          score: latestScoreByMember[m.id] ? latestScoreByMember[m.id].score : null,
        }));

        if (!cancelled) {
          setOfficer(me);
          setMembers(live);
          setScoreRows(scoreRows);
          setStats(statsData);
          setIsLive(true);
          setApiStatus('live');
        }
      } catch {
        // Backend unreachable: keep the token, show mock data.
        if (!cancelled) setApiStatus('offline');
      } finally {
        if (!cancelled) setBooting(false);
      }
    }

    loadBackendData();
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  // بيانات الـ Monthly Activity Trend لصفحة الـ Engagement
  const monthlyActivityData = [
    { month: 'Aug', active: 85, score: 6.8 },
    { month: 'Sep', active: 95, score: 7.0 },
    { month: 'Oct', active: 92, score: 7.1 },
    { month: 'Nov', active: 88, score: 6.9 },
    { month: 'Dec', active: 82, score: 6.7 },
    { month: 'Jan', active: 90, score: 7.2 },
    { month: 'Feb', active: 96, score: 7.4 },
    { month: 'Mar', active: 92, score: 7.1 },
    { month: 'Apr', active: 95, score: 7.3 },
    { month: 'May', active: 94, score: 7.2 },
  ];

  // Score-band axis shared by the distribution chart (label -> count via `dist`).
  const SCORE_BANDS = ['0-2', '2-4', '4-5', '5-6', '6-7', '7-8', '8-9', '9-10'];

  // تصفية الأعضاء (فلتر واحد لكل نوع)
  // ── Officer login screen (no valid token yet) ──────────────
  if (!token) {
    // Public access-application flow (apply form / waiting page).
    if (loginScreen !== 'login') {
      return (
        <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
          <ApplyPage
            submittedEmail={loginScreen === 'waiting' ? appliedEmail : null}
            onSubmitted={async (payload) => {
              const res = await fetch('/api/v1/auth/apply', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
              });
              const data = await res.json().catch(() => ({}));
              if (!res.ok) throw new Error(data.detail || 'Could not send the application');
              setAppliedEmail(payload.email);
              setLoginScreen('waiting');
            }}
          />
        </div>
      );
    }

    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <div className="w-full max-w-sm bg-white rounded-2xl border border-slate-200 shadow-sm p-8">
          <div className="flex items-center gap-3 mb-8">
            <div className="w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center text-white font-bold">MI</div>
            <div>
              <h1 className="font-bold text-slate-900">MemberInsight</h1>
              <p className="text-xs text-slate-400">IEEE ESSTHS · Officers only</p>
            </div>
          </div>
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label htmlFor="login-email" className="text-xs font-semibold text-slate-600 block mb-1.5">Email</label>
              <input
                id="login-email"
                type="text"
                required
                value={loginEmail}
                onChange={(e) => setLoginEmail(e.target.value)}
                placeholder="admin"
                autoComplete="username"
                className="w-full bg-slate-100 px-4 py-2.5 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/30"
              />
            </div>
            <div>
              <label htmlFor="login-password" className="text-xs font-semibold text-slate-600 block mb-1.5">Password</label>
              <input
                id="login-password"
                type="password"
                required
                value={loginPassword}
                onChange={(e) => setLoginPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-slate-100 px-4 py-2.5 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/30"
              />
            </div>
            {loginError && (
              <p className="text-xs font-medium text-red-600 bg-red-50 rounded-lg px-3 py-2">{loginError}</p>
            )}
            <button
              type="submit"
              disabled={loggingIn}
              className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-semibold py-2.5 rounded-xl text-sm transition-colors inline-flex items-center justify-center gap-2"
            >
              {loggingIn ? (<>Signing in <LoadingDots /></>) : 'Sign in'}
            </button>
          </form>
          <p className="text-[11px] text-slate-400 mt-6 text-center">
            Access is reserved for IEEE ESSTHS officers.
          </p>
          <button
            onClick={() => setLoginScreen('apply')}
            className="w-full mt-3 text-xs font-semibold text-blue-600 hover:text-blue-700 py-2"
          >
            Request access →
          </button>
        </div>
      </div>
    );
  }

  const filteredMembers = members.filter(member => {
    const matchYear = selectedYear ? member.year === selectedYear : true;
    const matchStatus = selectedStatus ? member.status.toLowerCase() === selectedStatus.toLowerCase() : true;
    const matchCommittee = selectedCommittee ? member.committee.toLowerCase() === selectedCommittee.toLowerCase() : true;
    return matchYear && matchStatus && matchCommittee;
  });

  const clearAllFilters = () => {
    setSelectedYear(null);
    setSelectedStatus(null);
    setSelectedCommittee(null);
    setSearchQuery('');
    if (isLive && token) applyFilters(token);
  };
  const activeFilterCount = (selectedYear ? 1 : 0) + (selectedStatus ? 1 : 0) + (selectedCommittee ? 1 : 0);

  // ── Dashboard values derived from /api/v1/stats/dashboard ──
  const k = stats ? stats.kpis : null;

  // Real KPI captions derived from the same payload (no fake percentages).
  const pctActive = k && k.total_members ? Math.round((k.active_members / k.total_members) * 100) : null;
  const pctRisk = k && k.total_members ? Math.round((k.at_risk_members / k.total_members) * 100) : null;
  let membersThisMonth = null;
  if (stats && Array.isArray(stats.member_growth) && stats.member_growth.length >= 2) {
    membersThisMonth = stats.member_growth[stats.member_growth.length - 1].count
      - stats.member_growth[stats.member_growth.length - 2].count;
  }
  const todayLabel = new Date().toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });

  const dist = stats
    ? Object.fromEntries(stats.score_distribution.map((b) => [b.label, b.count]))
    : null;
  const scored = k && k.scored_members ? k.scored_members : 0;
  const pctInBands = (labels) => {
    if (!dist || scored === 0) return null;
    const sum = labels.reduce((acc, l) => acc + (dist[l] || 0), 0);
    return Math.round((sum / scored) * 100);
  };
  const excellentPct = pctInBands(['8-10']);
  const goodPct = pctInBands(['6-8']);
  const averagePct = pctInBands(['4-6']);
  const atRiskPct = pctInBands(['0-2', '2-4']);

  // Phase C — composition charts (year / specialty / skills), with mock
  // fallbacks when the API is offline (the backend always serves the fixed
  // 1A-5A axis, so a zero-length check is safe for the dynamic groups).
  const yearData = stats && stats.members_by_year && stats.members_by_year.length
    ? stats.members_by_year : MOCK_YEAR_DIST;
  const specialityData = stats && stats.members_by_specialite && stats.members_by_specialite.length
    ? stats.members_by_specialite : MOCK_SPECIALITES;
  const topSkillData = stats && stats.top_skills && stats.top_skills.length
    ? stats.top_skills : MOCK_TOP_SKILLS;
  const maxSegment = Math.max(...segmentData.map((s) => s.count), 1);
  const maxSpeciality = Math.max(...specialityData.map((s) => s.count), 1);
  const maxSkill = Math.max(...topSkillData.map((t) => t.count), 1);

  // Member growth polyline over the last 14 months.
  let growthD = null;
  let growthPctLabel = null;
  if (stats && stats.member_growth.length > 1) {
    const growth = stats.member_growth.map((g) => g.count);
    const max = Math.max(...growth, 1);
    const points = growth.map((v, i) => {
      const x = (i / (growth.length - 1)) * 500;
      const y = 150 - 10 - (v / max) * 130;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });
    growthD = points.map((p, i) => (i === 0 ? `M ${p}` : `L ${p}`)).join(' ');
    const first = growth[0];
    if (first > 0) {
      growthPctLabel = `${(((growth[growth.length - 1] - first) / first) * 100).toFixed(1)}%`;
    }
  }

  // First-payload splash: the branded Signal loader while auth + members +
  // scores + stats all arrive (matters most on Render cold starts).
  if (booting) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center gap-6">
        <div className="flex items-center gap-3">
          <div className="bg-blue-600 text-white p-2.5 rounded-xl font-bold text-sm">MI</div>
          <h1 className="font-bold text-slate-900 text-lg">MemberInsight</h1>
        </div>
        <SignalSplash />
      </div>
    );
  }

  // Mobile navigation drawer (< md): same links as the desktop sidebar.
  const renderNavButtons = (onNavigate) => (
    <nav className="space-y-1">
      <button 
        onClick={() => { onNavigate('dashboard'); }}
        className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'dashboard' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
      >
        <LayoutDashboard size={18} /> Dashboard
      </button>
      <button 
        onClick={() => { onNavigate('members'); }}
        className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'members' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
      >
        <Users size={18} /> Members
      </button>
      <button 
        onClick={() => { onNavigate('engagement'); }}
        className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'engagement' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
      >
        <TrendingUp size={18} /> Engagement
      </button>
      <button 
        onClick={() => { onNavigate('events'); loadEventsCache(); }}
        className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'events' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
      >
        <CalendarDays size={18} /> Events
      </button>

      {officer && officer.role === 'super_admin' && (
        <>
          <p className="text-xs font-semibold text-slate-400 px-3 mt-6 mb-3 uppercase tracking-wider">Administration</p>
          <button
            onClick={() => { onNavigate('registrations'); }}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'registrations' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
          >
            <UserPlus size={18} /> Registrations
          </button>
          <button
            onClick={() => { onNavigate('audit'); }}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'audit' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
          >
            <ScrollText size={18} /> Activity Log
          </button>
          <button
            onClick={() => { onNavigate('predefined'); }}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'predefined' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
          >
            <Database size={18} /> Predefined Data
          </button>
        </>
      )}
    </nav>
  );

  return (
    <div className="flex h-screen bg-slate-50 font-sans text-slate-800 overflow-hidden">
      
      {/* 1. SIDEBAR (desktop) */}
      <aside className="w-64 bg-white border-r border-slate-200 flex-col justify-between hidden md:flex shrink-0">
        <div>
          <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-100">
            <div className="bg-blue-600 text-white p-2 rounded-xl font-bold text-sm">MI</div>
            <div>
              <h1 className="font-bold text-slate-900 leading-tight text-sm">MemberInsight</h1>
              <span className="text-xs text-slate-400">IEEE ESSTHS</span>
            </div>
          </div>

          <div className="px-4 py-6">
            <p className="text-xs font-semibold text-slate-400 px-3 mb-3 uppercase tracking-wider">Main</p>
            {renderNavButtons((view) => goToView(view))}
          </div>
        </div>

        <div className="p-4 border-t border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-sm">
              {officer ? officer.nom.charAt(0) : 'O'}
            </div>
            <div>
              <p className="text-sm font-bold text-slate-900 leading-tight max-w-[140px] truncate">
                {officer ? officer.nom : 'Officer'}
              </p>
              <p className="text-xs text-slate-400">IEEE {officer && officer.role === 'admin' ? 'Admin' : 'Officer'}</p>
            </div>
          </div>
        </div>
      </aside>

      {/* 2. MAIN CONTENT AREA */}
      <main className="flex-1 flex flex-col h-screen overflow-y-auto">
        
        {/* Topbar */}
        <header className="bg-white border-b border-slate-200 px-4 sm:px-8 py-3 sm:py-4 flex items-center justify-between sticky top-0 z-20">
          <button
            onClick={() => setDrawerOpen(true)}
            aria-label="Open navigation menu"
            className="md:hidden p-2 -ml-2 text-slate-600 hover:bg-slate-100 rounded-xl transition-colors"
          >
            <Menu size={22} />
          </button>
          <div className="flex items-center gap-4">
            {apiStatus !== 'connecting' && (
              <span className={`text-[10px] font-bold px-2 py-1 rounded-full whitespace-nowrap ${apiStatus === 'live' ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-red-600'}`}>
                {apiStatus === 'live' ? '● API live' : '● API offline · mock data'}
              </span>
            )}

            <div className="flex items-center gap-2 border-l pl-4 border-slate-200">
              <div className="w-8 h-8 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-xs">
                {officer ? officer.nom.charAt(0) : 'O'}
              </div>
              <span className="text-sm font-semibold text-slate-700 max-w-[140px] truncate">
                {officer ? officer.nom : 'Officer'}
              </span>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="ml-1 p-1.5 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
              >
                <LogOut size={16} />
              </button>
            </div>
          </div>
        </header>

        {/* Mobile drawer (< md): off-canvas nav with overlay. */}
        {drawerOpen && (
          <div className="md:hidden fixed inset-0 z-40" role="dialog" aria-modal="true" aria-label="Navigation">
            <button
              aria-label="Close navigation menu"
              onClick={closeDrawer}
              className="absolute inset-0 w-full h-full bg-slate-900/40"
            />
            <div className="absolute left-0 top-0 h-full w-72 max-w-[85vw] bg-white shadow-2xl flex flex-col">
              <div className="flex items-center justify-between px-4 py-4 border-b border-slate-100">
                <div className="flex items-center gap-3">
                  <div className="bg-blue-600 text-white p-2 rounded-xl font-bold text-sm">MI</div>
                  <div>
                    <h1 className="font-bold text-slate-900 leading-tight text-sm">MemberInsight</h1>
                    <span className="text-xs text-slate-400">IEEE ESSTHS</span>
                  </div>
                </div>
                <button
                  onClick={closeDrawer}
                  aria-label="Close navigation panel"
                  className="p-2 text-slate-400 hover:bg-slate-100 rounded-xl transition-colors"
                >
                  <X size={20} />
                </button>
              </div>
              <div className="px-4 py-6 overflow-y-auto flex-1">
                <p className="text-xs font-semibold text-slate-400 px-3 mb-3 uppercase tracking-wider">Main</p>
                {renderNavButtons((view) => { goToView(view); closeDrawer(); })}
              </div>
              <div className="p-4 border-t border-slate-100 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-sm">
                    {officer ? officer.nom.charAt(0) : 'O'}
                  </div>
                  <div>
                    <p className="text-sm font-bold text-slate-900 leading-tight max-w-[140px] truncate">
                      {officer ? officer.nom : 'Officer'}
                    </p>
                    <p className="text-xs text-slate-400">IEEE {officer && officer.role === 'admin' ? 'Admin' : 'Officer'}</p>
                  </div>
                </div>
                <button
                  onClick={handleLogout}
                  title="Sign out"
                  className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                >
                  <LogOut size={18} />
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Dynamic Views Content */}
        {currentView === 'registrations' && officer?.role === 'super_admin' ? (
          <RegistrationsPage
            requests={regRequests}
            onDecision={handleRegistrationDecision}
            busyId={adminBusy ? 'busy' : null}
          />
        ) : currentView === 'audit' && officer?.role === 'super_admin' ? (
          <AuditPage
            logs={auditLogs}
            filters={auditFilters}
            onFilterChange={setAuditFilters}
            onRefresh={() => loadAuditLogs()}
            loading={auditLoading}
          />
        ) : currentView === 'predefined' && officer?.role === 'super_admin' ? (
          <PredefinedDataPage
            specialties={specialties}
            onAddSpecialty={handleAddSpecialty}
            onDeleteSpecialty={handleDeleteSpecialty}
            skills={skillsCache}
            onAddSkill={handleAddSkillAdmin}
            onDeleteSkill={handleDeleteSkillAdmin}
            busy={adminBusy}
          />
        ) : page?.name === 'addMember' ? (
          <div className="p-4 sm:p-8">
            <AddMemberPage
              onSave={handleCreateMemberPage}
              onCancel={() => goToView('members')}
              specialties={specialties}
              skills={skillsCache}
            />
          </div>
        ) : page?.name === 'addEvent' ? (
          <div className="p-4 sm:p-8">
            <AddEventPage
              members={members}
              onSave={handleCreateEventPage}
              onCancel={() => goToView('events')}
            />
          </div>
        ) : page?.name === 'eventDetail' ? (
          <div className="p-4 sm:p-8">
            {(() => {
              const ev = (eventDetailInfo && eventDetailInfo.id === page.eventId)
                ? eventDetailInfo
                : eventsCache.find((e) => e.id === page.eventId);
              if (!ev) {
                return eventDetailLoading
                  ? <PageLoader label="Loading event" />
                  : <p className="text-sm text-slate-400">Event not found.</p>;
              }
              return (
                <EventDetailPage
                  event={ev}
                  participants={eventParticipants}
                  allMembers={members}
                  onAddParticipants={handleAddParticipants}
                  onRemoveParticipant={handleRemoveParticipant}
                  onSaveInfo={handleSaveEventInfo}
                  onBack={() => goToView('events')}
                />
              );
            })()}
          </div>
        ) : page?.name === 'memberDetail' ? (
          <div className="p-4 sm:p-8">
            {profile ? (
              <MemberDetailPage
                key={page.memberId}
                profile={profile}
                skills={skillsCache}
                recommendations={recommendations}
                onSaveInfo={handleSaveMemberInfo}
                onAddSkill={handleAddSkill}
                onRemoveSkill={handleRemoveSkill}
                onAddCertification={handleAddCertPage}
                onDeleteCertification={handleDeleteCertPage}
                onRecalculate={handleRecalculateScore}
                vectors={memberVectors}
                specialties={specialties}
                onClose={() => goToView('members')}
              />
            ) : (
              <div>
                <button onClick={() => goToView('members')} className="text-xs font-semibold text-slate-600 px-3 py-2 rounded-xl hover:bg-slate-100 mb-4">← Back to Members</button>
                {profileError
                  ? <p role="alert" className="text-sm text-red-600 bg-red-50 rounded-xl px-4 py-3 max-w-md">{profileError}</p>
                  : <PageLoader label="Loading member profile" />}
              </div>
            )}
          </div>
        ) : currentView === 'dashboard' ? (
          
          /* DASHBOARD VIEW */
          (stats || apiStatus === 'offline') ? (
          <div className="p-4 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-2xl font-bold text-slate-900">Dashboard</h2>
                <p className="text-xs text-slate-400">{todayLabel} · branch overview</p>
              </div>
              {isLive && (
                <button
                  onClick={() => goTo('#/members/new')}
                  className="flex items-center gap-1.5 text-xs font-semibold bg-blue-600 text-white px-4 py-2 rounded-xl hover:bg-blue-700 transition-colors"
                >
                  <Plus size={14} /> Add Member
                </button>
              )}
            </div>

            {/* KPI tiles — compact 2×2 grid (4-across on wide screens) */}
            <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 xl:gap-4 max-w-2xl xl:max-w-5xl">
              <KpiCard
                icon={<Users size={16} />}
                iconClass="bg-blue-50 text-blue-600"
                value={k ? k.total_members : 108}
                label="Total Members"
                caption={membersThisMonth == null ? 'All time' : `${membersThisMonth >= 0 ? '+' : ''}${membersThisMonth} this month`}
              />
              <KpiCard
                icon={<Activity size={16} />}
                iconClass="bg-emerald-50 text-emerald-600"
                value={k ? k.active_members : 100}
                label="Active Members"
                caption={pctActive != null ? `${pctActive}% of branch` : '—'}
              />
              <KpiCard
                icon={<TrendingUp size={16} />}
                iconClass="bg-indigo-50 text-indigo-600"
                value={k && k.avg_engagement != null ? k.avg_engagement : 7.0}
                label="Avg Engagement"
                caption="score / 10"
              />
              <KpiCard
                icon={<AlertTriangle size={16} />}
                iconClass="bg-red-50 text-red-600"
                value={k ? k.at_risk_members : 14}
                label="At-Risk Members"
                caption={pctRisk != null ? `${pctRisk}% of branch` : '—'}
                captionClass="text-red-500"
              />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6">
              <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="font-bold text-slate-900 text-sm">Member Growth</h3>
                    <p className="text-xs text-slate-400">Past 14 months</p>
                  </div>
                  <span className="text-xs font-bold text-blue-600 bg-blue-50 px-2.5 py-1 rounded-lg">{growthPctLabel || '+38.8%'}</span>
                </div>
                <div className="h-48 flex items-end justify-between pt-6 border-b border-slate-100 px-2">
                  <div className="w-full h-full flex items-end">
                    <svg className="w-full h-full overflow-visible" viewBox="0 0 500 150">
                      <path d={growthD || 'M 0 120 Q 125 100 250 80 T 500 20'} fill="none" stroke="#2563eb" strokeWidth="3" />
                    </svg>
                  </div>
                </div>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <h3 className="font-bold text-slate-900 text-sm">Engagement</h3>
                <p className="text-xs text-slate-400">Score distribution</p>
                <div className="flex items-center justify-center py-4">
                  {/* conic-gradient ring colored per score band (static stops). */}
                  <div
                    className="w-32 h-32 rounded-full flex items-center justify-center"
                    style={{
                      background: `conic-gradient(#10b981 0% ${excellentPct ?? 22}%, #2563eb ${(excellentPct ?? 22)}% ${(excellentPct ?? 22) + (goodPct ?? 38)}%, #f59e0b ${(excellentPct ?? 22) + (goodPct ?? 38)}% ${(excellentPct ?? 22) + (goodPct ?? 38) + (averagePct ?? 28)}%, #ef4444 0)`,
                    }}
                  >
                    <div className="w-24 h-24 bg-white rounded-full flex flex-col items-center justify-center">
                      <span className="text-lg font-bold text-slate-900 leading-none">{excellentPct != null ? `${excellentPct}%` : '22%'}</span>
                      <span className="text-[9px] text-slate-400 font-semibold uppercase tracking-wide">excellent</span>
                    </div>
                  </div>
                </div>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-emerald-500"></span> Excellent (8+)</span> <span className="font-semibold">{excellentPct != null ? excellentPct + '%' : '22%'}</span></div>
                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-blue-600"></span> Good (6-8)</span> <span className="font-semibold">{goodPct != null ? goodPct + '%' : '38%'}</span></div>
                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-amber-500"></span> Average (4-6)</span> <span className="font-semibold">{averagePct != null ? averagePct + '%' : '28%'}</span></div>                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-red-500"></span> At Risk (&lt;4)</span> <span className="font-semibold">{atRiskPct != null ? atRiskPct + '%' : '12%'}</span></div>
                </div>
              </div>
            </div>

            {/* Phase C — member composition & skills charts */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6">

              {/* Members by Year — donut */}
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <div>
                  <h3 className="font-bold text-slate-900 text-sm">Members by Year</h3>
                  <p className="text-xs text-slate-400">Academic year composition</p>
                </div>
                <CompositionDonut data={yearData} colors={YEAR_COLORS} />
                <div className="space-y-1.5 text-xs pt-1">
                  {yearData.map((d, i) => (
                    <div key={d.label} className="flex justify-between items-center text-slate-600">
                      <span className="flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: YEAR_COLORS[i % YEAR_COLORS.length] }}></span>
                        {mapAnnee(d.label)}
                      </span>
                      <span className="font-semibold">{d.count} members</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Members by Specialty — bars */}
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <div>
                  <h3 className="font-bold text-slate-900 text-sm">Members by Specialty</h3>
                  <p className="text-xs text-slate-400">Distribution across specialties</p>
                </div>
                <div className="space-y-3 pt-2">
                  {specialityData.slice(0, 6).map((s) => (
                    <div key={s.label} className="space-y-1">
                      <div className="flex justify-between text-xs font-semibold text-slate-700">
                        <span className="truncate pr-2">{s.label}</span>
                        <span className="text-slate-400">{s.count}</span>
                      </div>
                      <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                        <div className="bg-blue-600 h-full rounded-full" style={{ width: `${(s.count / maxSpeciality) * 100}%` }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Engagement Segments (v2 analytics) — bars */}
              {segmentData.length > 0 && (
                <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4" data-testid="segments-chart">
                  <div>
                    <h3 className="font-bold text-slate-900 text-sm">Engagement Segments</h3>
                    <p className="text-xs text-slate-400">k-means profiles over the 5 engagement vectors</p>
                  </div>
                  <div className="space-y-3 pt-2">
                    {segmentData.map((s) => (
                      <div key={s.label} className="space-y-1">
                        <div className="flex justify-between text-xs font-semibold text-slate-700">
                          <span className="truncate pr-2">{s.label}</span>
                          <span className="text-slate-400">{s.count}</span>
                        </div>
                        <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                          <div className="bg-indigo-500 h-full rounded-full" style={{ width: `${(s.count / maxSegment) * 100}%` }}></div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Top Skills — bars */}
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <div>
                  <h3 className="font-bold text-slate-900 text-sm">Top Skills</h3>
                  <p className="text-xs text-slate-400">Most claimed skills</p>
                </div>
                <div className="space-y-3 pt-2">
                  {topSkillData.slice(0, 8).map((t) => (
                    <div key={t.skill} className="space-y-1">
                      <div className="flex justify-between text-xs font-semibold text-slate-700">
                        <span className="truncate pr-2">{t.skill}</span>
                        <span className="text-slate-400">{t.count}</span>
                      </div>
                      <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                        <div className="bg-emerald-500 h-full rounded-full" style={{ width: `${(t.count / maxSkill) * 100}%` }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

            </div>

          </div>
          ) : (
            <DashboardSkeleton />
          )

        ) : currentView === 'events' ? (

          /* EVENTS VIEW */
          <div className="p-4 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-xl font-bold text-slate-900">Events</h2>
                <p className="text-xs text-slate-400">All IEEE ESSTHS branch events</p>
              </div>
              {isLive && (
                <button
                  onClick={() => goTo('#/events/new')}
                  className="flex items-center gap-1 text-xs bg-blue-600 text-white px-3 py-1.5 rounded-xl font-semibold hover:bg-blue-700 transition-colors"
                >
                  <Plus size={14} /> Add Event
                </button>
              )}
            </div>
            {eventsLoading && eventsCache.length === 0 ? (
              <EventsSkeleton />
            ) : eventsCache.length === 0 ? (
              <p className="text-sm text-slate-400">No events yet{isLive ? ' — create the first one!' : ' (API offline)'}</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 sm:gap-6">
                {eventsCache.map((ev) => (
                  <button
                    key={ev.id}
                    onClick={() => goToEvent(ev)}
                    className="text-left bg-white p-6 rounded-2xl border border-slate-200 shadow-sm hover:border-blue-300 transition-colors space-y-2 overflow-hidden"
                  >
                    {ev.banner && (
                      <img src={ev.banner} alt="" className="w-full h-24 object-cover rounded-xl -mt-2 mb-1" />
                    )}
                    <div className="flex items-start justify-between">
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-600 uppercase">{ev.type}</span>
                      <span className="text-[10px] text-slate-400">{ev.date}</span>
                    </div>
                    <h3 className="font-bold text-slate-900">{ev.titre}</h3>
                    <p className="text-xs text-blue-600 font-semibold">View details & attendees →</p>
                  </button>
                ))}
              </div>
            )}
          </div>

        ) : currentView === 'members' ? (

          /* MEMBERS VIEW */
          <div className="flex flex-col md:flex-row flex-1 overflow-hidden">
            <div className={`${mobileFiltersOpen ? 'block' : 'hidden'} md:block w-full md:w-64 shrink-0 bg-white border-b md:border-b-0 md:border-r border-slate-200 p-4 sm:p-6 overflow-y-auto max-h-[60vh] md:max-h-none space-y-6`}>
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-slate-900 text-sm">Filters</h3>
                {(selectedYear || selectedStatus || selectedCommittee) && (
                  <button onClick={clearAllFilters} className="text-xs text-blue-600 hover:underline font-semibold">Clear</button>
                )}
              </div>

              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Year</p>
                <div className="space-y-1 text-sm">
                  {['1st', '2nd', '3rd', 'Graduate'].map((yr) => (
                    <button
                      key={yr}
                      onClick={() => {
                        const next = selectedYear === yr ? null : yr;
                        setSelectedYear(next);
                        if (isLive && token) applyFilters(token, { year: next });
                        setMobileFiltersOpen(false); // pick & collapse (no-op on desktop)
                      }}
                      className={`w-full text-left px-3 py-1.5 rounded-xl font-medium transition-colors ${selectedYear === yr ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
                    >
                      {yr}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Status</p>
                <div className="space-y-1 text-sm">
                  {(isLive ? ['Active', 'Inactive'] : ['Active', 'At-risk', 'Inactive']).map((st) => (
                    <button
                      key={st}
                      onClick={() => {
                        const next = selectedStatus === st ? null : st;
                        setSelectedStatus(next);
                        if (isLive && token) applyFilters(token, { status: next });
                        setMobileFiltersOpen(false);
                      }}
                      className={`w-full text-left px-3 py-1.5 rounded-xl font-medium transition-colors ${selectedStatus === st ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
                    >
                      {st}
                    </button>
                  ))}
                </div>
              </div>

              {!isLive && (
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Committee</p>
                <div className="space-y-1 text-sm">
                  {['Software', 'Hardware', 'Media', 'Outreach', 'Events', 'Research'].map((com) => (
                    <button
                      key={com}
                      onClick={() => { setSelectedCommittee(selectedCommittee === com ? null : com); setMobileFiltersOpen(false); }}
                      className={`w-full text-left px-3 py-1.5 rounded-xl font-medium transition-colors ${selectedCommittee === com ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
                    >
                      {com}
                    </button>
                  ))}
                </div>
              </div>
              )}
            </div>

            <div ref={membersListRef} className="flex-1 p-4 sm:p-8 overflow-y-auto bg-slate-50 space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex-1 min-w-[140px]">
                  <h2 className="text-xl font-bold text-slate-900">Members Explorer</h2>
                  <p className="text-xs text-slate-400">{members.length} members · updated {todayLabel}</p>
                </div>
                <div className="flex items-center gap-2 sm:gap-3 flex-wrap">
                  {/* Mobile-only Filters trigger: opens the filter pane as a dropdown. */}
                  <button
                    onClick={() => {
                      const next = !mobileFiltersOpen;
                      setMobileFiltersOpen(next);
                      // Opening while scrolled down would hide the dropdown above
                      // the viewport — bring the list back to the top.
                      // (Guarded: jsdom and older engines lack Element.scrollTo.)
                      const list = membersListRef.current;
                      if (next && list && typeof list.scrollTo === 'function') {
                        requestAnimationFrame(() => list.scrollTo({ top: 0, behavior: 'smooth' }));
                      }
                    }}
                    aria-expanded={mobileFiltersOpen}
                    className="md:hidden flex items-center gap-1.5 text-xs font-semibold border border-slate-200 bg-white text-slate-700 px-3 py-1.5 rounded-xl hover:bg-slate-50 transition-colors"
                  >
                    <SlidersHorizontal size={14} /> Filters
                    {activeFilterCount > 0 && (
                      <span className="min-w-4 h-4 px-1 bg-blue-600 text-white rounded-full text-[10px] font-bold flex items-center justify-center">
                        {activeFilterCount}
                      </span>
                    )}
                  </button>
                  <input
                    type="text"
                    placeholder="Search name or email…"
                    value={searchQuery}
                    onChange={(e) => {
                      const val = e.target.value;
                      setSearchQuery(val);
                      if (isLive && token) applyFilters(token);
                      else {
                        // Client-side search on mock/offline data
                        const q = val.toLowerCase().trim();
                        const filtered = members.filter(m =>
                          !q
                          || m.name.toLowerCase().includes(q)
                          || m.role.toLowerCase().includes(q)
                        );
                        setMembers(filtered);
                      }
                    }}
                    className="w-36 min-w-0 flex-1 sm:flex-none sm:w-48 px-3 py-1.5 text-sm border border-slate-200 rounded-xl bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400"
                  />
                  {isLive && (
                    <button
                      onClick={() => goTo('#/members/new')}
                      className="flex items-center gap-1 text-xs bg-blue-600 text-white px-3 py-1.5 rounded-xl font-semibold hover:bg-blue-700 transition-colors"
                    >
                      <Plus size={14} /> Add Member
                    </button>
                  )}
                  {isLive && (
                    <button
                      onClick={() => goTo('#/events/new')}
                      className="hidden sm:inline-flex items-center gap-1 text-xs bg-white text-slate-700 border border-slate-200 px-3 py-1.5 rounded-xl font-semibold hover:bg-slate-50 transition-colors"
                    >
                      <Plus size={14} /> Add Event
                    </button>
                  )}
                  {isLive && (
                    <button
                      onClick={() => {
                        fetch('/api/v1/members/export', {
                          method: 'POST',
                          headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
                          body: JSON.stringify(backendFilters),
                        })
                          .then((r) => r.blob())
                          .then((blob) => {
                            const url = URL.createObjectURL(blob);
                            const a = document.createElement('a');
                            a.href = url;
                            a.download = 'memberinsight_export.csv';
                            document.body.appendChild(a);
                            a.click();
                            a.remove();
                            URL.revokeObjectURL(url);
                          })
                          .catch(() => { /* export failed — ignore */ });
                      }}
                      className="hidden sm:inline-flex text-xs bg-white text-slate-700 border border-slate-200 px-3 py-1.5 rounded-xl font-semibold hover:bg-slate-50 transition-colors"
                    >
                      Export CSV
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-6">
                {membersLoading && filteredMembers.length === 0 ? (
                  <MembersSkeleton />
                ) : filteredMembers.length > 0 ? (
                  filteredMembers.map((member) => (
                    <div
                      key={member.id}
                      role="button"
                      tabIndex={0}
                      onClick={() => { if (isLive) goToMember(member); }}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && isLive) goToMember(member);
                      }}
                      className="bg-white p-4 sm:p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4 cursor-pointer hover:border-blue-300 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500/30 min-w-0"
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-12 h-12 bg-blue-600 text-white rounded-2xl flex items-center justify-center font-bold">
                            {member.name.split(' ').map(n => n[0]).join('')}
                          </div>
                          <div>
                            <h4 className="font-bold text-slate-900">{member.name}</h4>
                            <p className="text-xs text-slate-400">{member.role} · {member.year} year</p>
                          </div>
                        </div>
                        <div className="flex items-start gap-2">
                          {isLive && (
                            <button
                              aria-label={`Delete ${member.name}`}
                              title="Delete member"
                              onClick={(e) => { e.stopPropagation(); handleDeleteMember(member); }}
                              className="p-1.5 rounded-lg text-slate-300 hover:text-red-500 hover:bg-red-50 transition-colors"
                            >
                              <Trash2 size={14} />
                            </button>
                          )}
                          <div className="text-right">
                            <span className="text-xl font-bold text-blue-600">{member.score != null ? member.score : '—'}</span>
                            <p className="text-[10px] text-slate-400 uppercase">score</p>
                          </div>
                        </div>
                      </div>
                      {member.badges && member.badges.length > 0 && (
                      <div className="flex gap-2">
                        {member.badges.map((badge, idx) => (
                          <span key={idx} className="text-xs bg-blue-50 text-blue-600 font-semibold px-2.5 py-1 rounded-lg">{badge}</span>
                        ))}
                      </div>
                      )}

                      {member.events != null && (
                      <div className="flex items-center justify-between pt-4 border-t border-slate-100 text-xs text-slate-500">
                        <span>{member.events} Events</span>
                        <span>Last active: {member.lastActive}</span>
                      </div>
                      )}
                    </div>
                  ))
                ) : (
                  <div className="col-span-2 text-center py-12 text-slate-400 text-sm">
                    No members found matching the selected filters.
                  </div>
                )}
              </div>
            </div>
          </div>

        ) : (

          /* ENGAGEMENT VIEW (مع الـ Trend المتحرك، والـ Heatmap، والـ Leaderboard) */
          <div className="p-4 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-2xl font-bold text-slate-900">Engagement Analytics</h2>
                <p className="text-xs text-slate-400">{todayLabel} · score dynamics</p>
              </div>
            </div>

            {/* Engagement Top 4 Cards — same compact 2×2 style as the dashboard */}
            <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 xl:gap-4 max-w-2xl xl:max-w-5xl">
              <KpiCard
                icon={<TrendingUp size={16} />}
                iconClass="bg-blue-50 text-blue-600"
                value={k && k.avg_engagement != null ? k.avg_engagement : 7.0}
                label="Average Score"
                caption="all members"
              />
              <KpiCard
                icon={<Award size={16} />}
                iconClass="bg-blue-50 text-blue-600"
                value={dist && dist['8-10'] != null ? dist['8-10'] : 3}
                label="Excellent Members"
                caption="score 8–10"
              />
              <KpiCard
                icon={<Users size={16} />}
                iconClass="bg-emerald-50 text-emerald-600"
                value={k ? k.active_members : 100}
                label="Active Members"
                caption={pctActive != null ? `${pctActive}% of branch` : '—'}
              />
              <KpiCard
                icon={<AlertTriangle size={16} />}
                iconClass="bg-red-50 text-red-600"
                value={k ? k.at_risk_members : 14}
                label="At-Risk Members"
                caption="need follow-up"
                captionClass="text-red-500"
              />
            </div>

            {/* Monthly Activity Trend & Score Distribution */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
              
              {/* Monthly Activity Trend (متحرك بالـ Hover والتولتيب كيف ما طلبت) */}
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4 relative">
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="font-bold text-slate-900 text-sm">Monthly Activity Trend</h3>
                    <p className="text-xs text-slate-400">Active members & avg score</p>
                  </div>
                </div>

                <div className="h-56 relative flex items-end justify-between pt-8 px-2 border-b border-slate-100">
                  {/* Tooltip dynamically showing on hover */}
                  {hoveredMonth && (
                    <div className="absolute top-2 left-1/2 -translate-x-1/2 bg-slate-900 text-white text-[11px] py-1 px-3 rounded-lg shadow-lg flex gap-3 z-30 transition-all pointer-events-none">
                      <span className="font-bold">{hoveredMonth.month}</span>
                      <span>Active: <strong className="text-blue-400">{hoveredMonth.active}</strong></span>
                      <span>Avg Score: <strong className="text-emerald-400">{hoveredMonth.score}</strong></span>
                    </div>
                  )}

                  <svg className="w-full h-full overflow-visible" viewBox="0 0 500 160">
                    <path d="M 0 100 Q 60 70 120 75 T 240 110 T 360 60 T 480 65" fill="none" stroke="#2563eb" strokeWidth="3" />
                    <path d="M 0 145 Q 60 143 120 144 T 240 143 T 360 142 T 480 142" fill="none" stroke="#d97706" strokeWidth="2" />
                  </svg>
                </div>

                <div className="flex justify-between text-[11px] text-slate-400 px-2">
                  {monthlyActivityData.map((item, idx) => (
                    <span 
                      key={idx} 
                      onMouseEnter={() => setHoveredMonth(item)}
                      onMouseLeave={() => setHoveredMonth(null)}
                      className="cursor-pointer hover:text-blue-600 font-medium transition-colors"
                    >
                      {item.month}
                    </span>
                  ))}
                </div>
              </div>

              {/* Score Distribution Bar Chart */}
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <div>
                  <h3 className="font-bold text-slate-900 text-sm">Score Distribution</h3>
                  <p className="text-xs text-slate-400">Number of members by score range</p>
                </div>
                <div className="h-56 flex items-end justify-between gap-2 pt-6 px-2 border-b border-slate-100">
                  {SCORE_BANDS.map((band) => {
                    const val = dist ? (dist[band] || 0) : null;
                    const maxVal = dist ? Math.max(...SCORE_BANDS.map((b) => dist[b] || 0), 1) : 26;
                    return (
                      <div key={band} className="flex-1 flex flex-col items-center gap-2 h-full justify-end">
                        {val != null && <span className="text-[10px] font-bold text-slate-500">{val}</span>}
                        <div
                          className={`w-full rounded-t-lg transition-all ${val === 0 ? 'bg-slate-100' : 'bg-blue-600 hover:bg-blue-700'}`}
                          style={{ height: val != null ? `${Math.max((val / maxVal) * 100, 2)}%` : `${[8, 15, 42, 62, 85, 100, 46, 15][SCORE_BANDS.indexOf(band)]}%` }}
                        ></div>
                      </div>
                    );
                  })}
                </div>
                <div className="flex justify-between text-[10px] text-slate-400">
                  <span>0-2</span><span>2-4</span><span>4-5</span><span>5-6</span><span>6-7</span><span>7-8</span><span>8-9</span><span>9-10</span>
                </div>
              </div>

            </div>

            {/* Participation Heatmap (أسبوعية لمدة 12 أسبوع كيف ما ظهرت في الصورة) */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div>
                <h3 className="font-bold text-slate-900 text-sm">Participation Heatmap</h3>
                <p className="text-xs text-slate-400">Member activity over the past 12 weeks</p>
              </div>

              <div className="space-y-2 pt-2">
                {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day, dIdx) => (
                  <div key={dIdx} className="flex items-center gap-3 text-xs text-slate-500">
                    <span className="w-8">{day}</span>
                    <div className="flex gap-1.5 flex-1">
                      {[...Array(12)].map((_, wIdx) => {
                        const intensity = (dIdx + wIdx) % 4;
                        const bgColors = ['bg-slate-100', 'bg-blue-200', 'bg-blue-400', 'bg-blue-600'];
                        return (
                          <div 
                            key={wIdx} 
                            className={`h-5 flex-1 rounded-md ${bgColors[intensity]} transition-transform hover:scale-110 cursor-pointer`}
                          ></div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex items-center justify-end gap-2 text-[10px] text-slate-400 pt-2">
                <span>Less</span>
                <div className="flex gap-1">
                  <span className="w-3 h-3 bg-slate-100 rounded-sm"></span>
                  <span className="w-3 h-3 bg-blue-200 rounded-sm"></span>
                  <span className="w-3 h-3 bg-blue-400 rounded-sm"></span>
                  <span className="w-3 h-3 bg-blue-600 rounded-sm"></span>
                </div>
                <span>More</span>
              </div>
            </div>

            {/* Engagement by Committee & Top Contributors Leaderboard */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
              
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <h3 className="font-bold text-slate-900 text-sm">Engagement by Committee</h3>
                <div className="space-y-4 text-xs pt-2">
                  {[
                    { name: 'Software', members: 18, score: 8.4, width: '90%' },
                    { name: 'Hardware', members: 14, score: 7.8, width: '80%' },
                    { name: 'Events', members: 12, score: 7.5, width: '75%' },
                    { name: 'Research', members: 9, score: 7.1, width: '70%' },
                    { name: 'Media', members: 8, score: 7.0, width: '65%' },
                    { name: 'Outreach', members: 7, score: 6.8, width: '60%' },
                  ].map((com, idx) => (
                    <div key={idx} className="space-y-1">
                      <div className="flex justify-between font-semibold text-slate-700">
                        <span>{com.name}</span>
                        <span className="text-slate-400">{com.members} members · <strong className="text-blue-600">{com.score}</strong></span>
                      </div>
                      <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                        <div className="bg-blue-600 h-full rounded-full" style={{ width: com.width }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <h3 className="font-bold text-slate-900 text-sm">Top Contributors Leaderboard</h3>
                <div className="space-y-4 text-xs pt-2">
                  {[
                    { rank: 1, name: 'Lina Bouaziz', dept: 'Computer Science', score: 9.2, width: '95%' },
                    { rank: 2, name: 'Youssef Hammami', dept: 'Electrical Engineering', score: 8.6, width: '88%' },
                    { rank: 3, name: 'Khalil Ben Ali', dept: 'Mechanical Eng.', score: 8.1, width: '82%' },
                    { rank: 4, name: 'Tarek Mejri', dept: 'Software Eng.', score: 7.9, width: '78%' },
                    { rank: 5, name: 'Sara Mansouri', dept: 'Software Eng.', score: 7.4, width: '72%' },
                  ].map((user, idx) => (
                    <div key={idx} className="flex items-center justify-between gap-4">
                      <div className="flex items-center gap-3">
                        <span className="font-bold text-slate-400 w-4">{user.rank}</span>
                        <div className="w-8 h-8 bg-blue-50 text-blue-600 rounded-full flex items-center justify-center font-bold text-xs">
                          {user.name.split(' ').map(n => n[0]).join('')}
                        </div>
                        <div>
                          <p className="font-bold text-slate-900">{user.name}</p>
                          <p className="text-[10px] text-slate-400">{user.dept}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-3 w-1/3 justify-end">
                        <div className="w-16 bg-slate-100 h-2 rounded-full overflow-hidden hidden sm:block">
                          <div className="bg-emerald-500 h-full rounded-full" style={{ width: user.width }}></div>
                        </div>
                        <span className="font-bold text-blue-600 text-sm">{user.score}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

            </div>

          </div>
        )}

      </main>

      <ConfirmDialogHost dialogs={dialogs} onResolve={resolveDialog} />

    </div>
  );
}