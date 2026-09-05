import { useState, useEffect } from 'react';
import PropTypes from 'prop-types';
import { 
  LayoutDashboard, 
  Users, 
  TrendingUp, 
  Lightbulb, 
  FileText, 
  Settings, 
  HelpCircle, 
  Bell, 
  Search, 
  ArrowUpRight,
  Activity,
  AlertTriangle,
  Clock,
  Award,
  LogOut,
  X,
  Sparkles,
  CalendarDays
} from 'lucide-react';

const YEAR_MAP = { '1A': '1st', '2A': '2nd', '3A': '3rd', '4A': '4th', '5A': 'Graduate' };

const mapAnnee = (annee) => YEAR_MAP[annee] || annee;

// ── Phase C: composition charts (mock fallbacks + palette) ────────────────
const YEAR_COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ef4444'];

const MOCK_YEAR_DIST = [
  { label: '1A', count: 24 },
  { label: '2A', count: 31 },
  { label: '3A', count: 22 },
  { label: '4A', count: 18 },
  { label: '5A', count: 13 },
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

const REC_STYLES = {
  certification: 'border-blue-100 bg-blue-50 text-blue-700',
  events: 'border-emerald-100 bg-emerald-50 text-emerald-700',
  reactivation: 'border-red-100 bg-red-50 text-red-700',
};

const fmtDate = (iso) =>
  new Date(iso).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });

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
  const [currentView, setCurrentView] = useState('dashboard');
  const [showNotifications, setShowNotifications] = useState(false);

  // States للفلترة في الـ Members (فلتر واحد برك من كل catégorie)
  const [selectedYear, setSelectedYear] = useState(null);
  const [selectedStatus, setSelectedStatus] = useState(null);
  const [selectedCommittee, setSelectedCommittee] = useState(null);

  // State للـ Tooltip في الـ Monthly Activity Trend في صفحة الـ Engagement
  const [hoveredMonth, setHoveredMonth] = useState(null);

  const [notifications, setNotifications] = useState([
    { id: 1, text: 'Amine Trabelsi is at risk – 73 days inactive', time: '10m ago', unread: true },
    { id: 2, text: 'Nour Khelifi joined the Outreach committee', time: '1h ago', unread: true },
    { id: 3, text: 'Sara Mansouri earned Media Star badge', time: '3h ago', unread: false },
    { id: 4, text: 'New monthly engagement report is ready', time: '1d ago', unread: false },
  ]);

  const MOCK_MEMBERS = [
    { id: 1, name: 'Sara Mansouri', role: 'Software Engineering', year: '2nd', status: 'Active', committee: 'Media', score: 7.4, events: 12, lastActive: '20 Jul', badges: ['Media Star', 'Event Attendee'] },
    { id: 2, name: 'Nour Khelifi', role: 'Computer Science', year: '1st', status: 'Active', committee: 'Outreach', score: 6.8, events: 9, lastActive: '29 Jul', badges: ['Rising Star'] },
    { id: 3, name: 'Amine Trabelsi', role: 'Embedded Systems', year: '3rd', status: 'At-risk', committee: 'Research', score: 5.2, events: 7, lastActive: '10 May', badges: ['Research Fellow'] },
    { id: 4, name: 'Rania Chatti', role: 'Biomedical Engineering', year: 'Graduate', status: 'Inactive', committee: 'Events', score: 3.1, events: 5, lastActive: '10 Mar', badges: ['Alumni'] },
  ];

  // ── Live backend data (FastAPI) ──────────────────────────────
  const [members, setMembers] = useState(MOCK_MEMBERS);
  const [stats, setStats] = useState(null);
  const [isLive, setIsLive] = useState(false);
  const [apiStatus, setApiStatus] = useState('connecting'); // connecting | live | offline

  // ── Officer authentication (JWT) ────────────────────────────
  const [token, setToken] = useState(() => localStorage.getItem('token'));
  const [officer, setOfficer] = useState(null);
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [loginError, setLoginError] = useState(null);
  const [loggingIn, setLoggingIn] = useState(false);

  // ── Member profile drawer (Phase D) ─────────────────────────
  const [profileMember, setProfileMember] = useState(null); // list row
  const [profile, setProfile] = useState(null); // /profile payload
  const [recommendations, setRecommendations] = useState([]);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileError, setProfileError] = useState(null);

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
    } catch (err) {
      setLoginError(err.message);
    } finally {
      setLoggingIn(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem('token');
    setToken(null);
    setOfficer(null);
    setMembers(MOCK_MEMBERS);
    setStats(null);
    setIsLive(false);
    setApiStatus('offline');
  }

  async function openProfile(member) {
    setProfileMember(member);
    setProfile(null);
    setRecommendations([]);
    setProfileError(null);
    setProfileLoading(true);
    try {
      const headers = authHeaders(token);
      const [pRes, rRes] = await Promise.all([
        fetch(`/api/v1/members/${member.id}/profile`, { headers }),
        fetch(`/api/v1/members/${member.id}/recommendations`, { headers }),
      ]);
      if (!pRes.ok) throw new Error(`API error ${pRes.status}`);
      const data = await pRes.json();
      const recs = rRes.ok ? await rRes.json() : [];
      setProfile(data);
      setRecommendations(recs);
    } catch {
      setProfileError('Profile is unavailable right now (API offline).');
    } finally {
      setProfileLoading(false);
    }
  }

  function closeProfile() {
    setProfileMember(null);
    setProfile(null);
    setRecommendations([]);
    setProfileError(null);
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

        const [memberRows, scoreRows, statsData] = await Promise.all([
          fetchAllPages('/api/v1/members/', token),
          fetchAllPages('/api/v1/engagement-scores/', token),
          fetch('/api/v1/stats/dashboard', { headers: authHeaders(token) }).then((r) => {
            if (!r.ok) throw new Error(`API error ${r.status}`);
            return r.json();
          }),
        ]);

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
          name: `${m.prenom} ${m.nom}`.trim(),
          role: m.specialite,
          year: mapAnnee(m.annee),
          status: m.is_active ? 'Active' : 'Inactive',
          score: latestScoreByMember[m.id] ? latestScoreByMember[m.id].score : null,
        }));

        if (!cancelled) {
          setOfficer(me);
          setMembers(live);
          setStats(statsData);
          setIsLive(true);
          setApiStatus('live');
        }
      } catch {
        // Backend unreachable: keep the token, show mock data.
        if (!cancelled) setApiStatus('offline');
      }
    }

    loadBackendData();
    return () => { cancelled = true; };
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

  // تصفية الأعضاء (فلتر واحد لكل نوع)
  // ── Officer login screen (no valid token yet) ──────────────
  if (!token) {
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
                type="email"
                required
                value={loginEmail}
                onChange={(e) => setLoginEmail(e.target.value)}
                placeholder="officer@ieee.org"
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
              className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-semibold py-2.5 rounded-xl text-sm transition-colors"
            >
              {loggingIn ? 'Signing in…' : 'Sign in'}
            </button>
          </form>
          <p className="text-[11px] text-slate-400 mt-6 text-center">
            Access is reserved for IEEE ESSTHS officers.
          </p>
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
  };

  const unreadCount = notifications.filter(n => n.unread).length;

  // ── Dashboard values derived from /api/v1/stats/dashboard ──
  const k = stats ? stats.kpis : null;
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

  return (
    <div className="flex h-screen bg-slate-50 font-sans text-slate-800 overflow-hidden">
      
      {/* 1. SIDEBAR */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col justify-between hidden md:flex shrink-0">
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
            <nav className="space-y-1">
              <button 
                onClick={() => setCurrentView('dashboard')}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'dashboard' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
              >
                <LayoutDashboard size={18} /> Dashboard
              </button>
              <button 
                onClick={() => setCurrentView('members')}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'members' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
              >
                <Users size={18} /> Members
              </button>
              <button 
                onClick={() => setCurrentView('engagement')}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'engagement' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
              >
                <TrendingUp size={18} /> Engagement
              </button>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <Lightbulb size={18} /> Insights
              </a>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <FileText size={18} /> Reports
              </a>
            </nav>

            <p className="text-xs font-semibold text-slate-400 px-3 mt-8 mb-3 uppercase tracking-wider">System</p>
            <nav className="space-y-1">
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <Settings size={18} /> Settings
              </a>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <HelpCircle size={18} /> Help & Support
              </a>
            </nav>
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
        <header className="bg-white border-b border-slate-200 px-8 py-4 flex items-center justify-between sticky top-0 z-20">
          <div className="flex items-center gap-4 w-1/3">
            <div className="relative w-full">
              <Search className="absolute left-3 top-2.5 text-slate-400" size={18} />
              <input 
                type="text" 
                placeholder="Search members..." 
                className="w-full bg-slate-100 pl-10 pr-4 py-2 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20"
              />
            </div>
          </div>
          
          <div className="flex items-center gap-4 relative">
            <div className="relative">
              <button 
                onClick={() => setShowNotifications(!showNotifications)}
                className="p-2 text-slate-600 hover:bg-slate-100 rounded-xl relative transition-colors"
              >
                <Bell size={20} />
                {unreadCount > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2.5 h-2.5 bg-red-500 rounded-full ring-2 ring-white"></span>
                )}
              </button>

              {showNotifications && (
                <div className="absolute right-0 mt-3 w-80 bg-white border border-slate-200 rounded-2xl shadow-xl py-3 px-4 z-50">
                  <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-3">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Notifications</h3>
                    <button 
                      onClick={() => setNotifications(notifications.map(n => ({ ...n, unread: false })))}
                      className="text-xs text-blue-600 font-semibold hover:underline"
                    >
                      Mark all as read
                    </button>
                  </div>
                  <div className="space-y-3 max-h-64 overflow-y-auto">
                    {notifications.map((notif) => (
                      <div key={notif.id} className={`p-2.5 rounded-xl text-xs transition-colors flex gap-2 items-start ${notif.unread ? 'bg-blue-50/50' : 'hover:bg-slate-50'}`}>
                        {notif.unread ? <span className="w-2 h-2 mt-1 bg-blue-600 rounded-full shrink-0"></span> : <span className="w-2 h-2 mt-1 opacity-0 shrink-0"></span>}
                        <div className="flex-1">
                          <p className="text-slate-800 font-medium leading-relaxed">{notif.text}</p>
                          <span className="text-[10px] text-slate-400 mt-1 block flex items-center gap-1"><Clock size={10} /> {notif.time}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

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

        {/* Dynamic Views Content */}
        {currentView === 'dashboard' ? (
          
          /* DASHBOARD VIEW */
          <div className="p-8 space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold text-slate-900">Dashboard</h2>
                <p className="text-xs text-slate-400">Aug 5, 2026</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl"><Users size={20} /></div>
                  <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+5.8% <ArrowUpRight size={12} /></span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">{k ? k.total_members : 108}</h3>
                <p className="text-xs text-slate-400 mt-1">Total Members</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-emerald-50 text-emerald-600 rounded-xl"><Activity size={20} /></div>
                  <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+13.2% <ArrowUpRight size={12} /></span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">{k ? k.active_members : 100}</h3>
                <p className="text-xs text-slate-400 mt-1">Active Members</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-indigo-50 text-indigo-600 rounded-xl"><TrendingUp size={20} /></div>
                  <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+0.4 <ArrowUpRight size={12} /></span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">{k && k.avg_engagement != null ? k.avg_engagement : 7.0}</h3>
                <p className="text-xs text-slate-400 mt-1">Avg Engagement</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-red-50 text-red-600 rounded-xl"><AlertTriangle size={20} /></div>
                  <span className="text-xs font-bold text-red-600 bg-red-50 px-2 py-1 rounded-lg">-2</span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">{k ? k.at_risk_members : 14}</h3>
                <p className="text-xs text-slate-400 mt-1">At-Risk Members</p>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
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
                  <div className="w-32 h-32 rounded-full border-8 border-blue-600 border-t-emerald-500 border-r-amber-500 border-b-red-500 flex items-center justify-center">
                    <span className="text-xs font-bold text-slate-600">Distribution</span>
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
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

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

        ) : currentView === 'members' ? (

          /* MEMBERS VIEW */
          <div className="flex flex-1 overflow-hidden">
            <div className="w-64 bg-white border-r border-slate-200 p-6 overflow-y-auto space-y-6">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-slate-900 text-sm">Filters</h3>
                {(selectedYear || selectedStatus || selectedCommittee) && (
                  <button onClick={clearAllFilters} className="text-xs text-blue-600 hover:underline font-semibold">Clear</button>
                )}
              </div>

              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Year</p>
                <div className="space-y-1 text-sm">
                  {['1st', '2nd', '3rd', '4th', 'Graduate'].map((yr) => (
                    <button
                      key={yr}
                      onClick={() => setSelectedYear(selectedYear === yr ? null : yr)}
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
                      onClick={() => setSelectedStatus(selectedStatus === st ? null : st)}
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
                      onClick={() => setSelectedCommittee(selectedCommittee === com ? null : com)}
                      className={`w-full text-left px-3 py-1.5 rounded-xl font-medium transition-colors ${selectedCommittee === com ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
                    >
                      {com}
                    </button>
                  ))}
                </div>
              </div>
              )}
            </div>

            <div className="flex-1 p-8 overflow-y-auto bg-slate-50 space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold text-slate-900">Members Explorer</h2>
                  <p className="text-xs text-slate-400">Aug 5, 2026</p>
                </div>
                <span className="text-xs bg-slate-200 text-slate-700 font-bold px-3 py-1 rounded-full">{filteredMembers.length} members</span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {filteredMembers.length > 0 ? (
                  filteredMembers.map((member) => (
                    <div
                      key={member.id}
                      role="button"
                      tabIndex={0}
                      onClick={() => openProfile(member)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') openProfile(member);
                      }}
                      className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4 cursor-pointer hover:border-blue-300 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500/30"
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
                        <div className="text-right">
                          <span className="text-xl font-bold text-blue-600">{member.score != null ? member.score : '—'}</span>
                          <p className="text-[10px] text-slate-400 uppercase">score</p>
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
          <div className="p-8 space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold text-slate-900">Engagement Analytics</h2>
                <p className="text-xs text-slate-400">Aug 5, 2026</p>
              </div>
            </div>

            {/* Engagement Top 4 Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl w-fit mb-3"><TrendingUp size={20} /></div>
                <h3 className="text-3xl font-bold text-slate-900">7.0</h3>
                <p className="text-xs font-semibold text-slate-800 mt-1">Average Score</p>
                <p className="text-[11px] text-slate-400">All members</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl w-fit mb-3"><Award size={20} /></div>
                <h3 className="text-3xl font-bold text-slate-900">7.9</h3>
                <p className="text-xs font-semibold text-slate-800 mt-1">Median Score</p>
                <p className="text-[11px] text-slate-400">50th percentile</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="p-2.5 bg-emerald-50 text-emerald-600 rounded-xl w-fit mb-3"><Users size={20} /></div>
                <h3 className="text-3xl font-bold text-slate-900">3</h3>
                <p className="text-xs font-semibold text-slate-800 mt-1">Top Members</p>
                <p className="text-[11px] text-slate-400">Score ≥ 8.0</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="p-2.5 bg-red-50 text-red-600 rounded-xl w-fit mb-3"><AlertTriangle size={20} /></div>
                <h3 className="text-3xl font-bold text-slate-900">1</h3>
                <p className="text-xs font-semibold text-slate-800 mt-1">Inactive Members</p>
                <p className="text-[11px] text-slate-400">Need follow-up</p>
              </div>
            </div>

            {/* Monthly Activity Trend & Score Distribution */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              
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
                  {[2, 4, 11, 16, 22, 26, 12, 4].map((val, idx) => (
                    <div key={idx} className="flex-1 flex flex-col items-center gap-2 h-full justify-end">
                      <div 
                        className="w-full bg-blue-600 rounded-t-lg transition-all hover:bg-blue-700" 
                        style={{ height: `${val * 6.5}%` }}
                      ></div>
                    </div>
                  ))}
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
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              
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

      {/* 3. MEMBER PROFILE DRAWER (Phase D) */}
      {profileMember && (
        <>
          <div className="fixed inset-0 bg-slate-900/30 z-30" onClick={closeProfile}></div>
          <aside className="fixed inset-y-0 right-0 w-full sm:w-[440px] bg-white border-l border-slate-200 shadow-2xl z-40 overflow-y-auto">
            <div className="sticky top-0 bg-white border-b border-slate-100 px-6 py-4 flex items-center justify-between z-10">
              <h3 className="font-bold text-slate-900">Member Profile</h3>
              <button
                onClick={closeProfile}
                title="Close profile"
                className="p-1.5 text-slate-400 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition-colors"
              >
                <X size={18} />
              </button>
            </div>

            <div className="p-6 space-y-6">
              {profileLoading && (
                <p className="text-sm text-slate-400">Loading profile…</p>
              )}

              {profileError && (
                <p className="text-xs font-medium text-red-600 bg-red-50 rounded-lg px-3 py-2">{profileError}</p>
              )}

              {profile && (
                <>
                  {/* Identity */}
                  <div className="flex items-start gap-3">
                    <div className="w-12 h-12 bg-blue-600 text-white rounded-2xl flex items-center justify-center font-bold">
                      {`${profile.prenom} ${profile.nom}`.split(' ').map((n) => n[0]).join('')}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="font-bold text-slate-900">{profile.prenom} {profile.nom}</h4>
                      <p className="text-xs text-slate-400">{profile.specialite} · {mapAnnee(profile.annee)} year</p>
                      <div className="flex gap-2 mt-2">
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${profile.is_active ? 'bg-emerald-50 text-emerald-600' : 'bg-slate-100 text-slate-500'}`}>
                          {profile.is_active ? 'Active' : 'Inactive'}
                        </span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-600">
                          Score {profile.current_score != null ? profile.current_score : '—'}/10
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Recommendations */}
                  <section className="space-y-2">
                    <h5 className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                      <Sparkles size={12} /> Recommendations
                    </h5>
                    {recommendations.length > 0 ? (
                      recommendations.map((rec, idx) => (
                        <div
                          key={idx}
                          className={`text-xs leading-relaxed rounded-xl border px-3 py-2.5 ${REC_STYLES[rec.type] || 'border-slate-100 bg-slate-50 text-slate-600'}`}
                        >
                          {rec.message}
                        </div>
                      ))
                    ) : (
                      <p className="text-xs text-slate-400">No recommendations — this member is on track.</p>
                    )}
                  </section>

                  {/* Skills */}
                  <section className="space-y-2">
                    <h5 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Skills</h5>
                    {profile.skills.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {profile.skills.map((s) => (
                          <span key={s} className="text-xs bg-blue-50 text-blue-600 font-semibold px-2.5 py-1 rounded-lg">{s}</span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-400">No skills recorded yet.</p>
                    )}
                  </section>

                  {/* Certifications */}
                  <section className="space-y-2">
                    <h5 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Certifications</h5>
                    {profile.certifications.length > 0 ? (
                      profile.certifications.map((c) => (
                        <div key={c.id} className="flex items-center justify-between text-xs bg-slate-50 rounded-xl px-3 py-2">
                          <span className="font-semibold text-slate-700 truncate pr-2">{c.nom}</span>
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full whitespace-nowrap ${c.validee ? 'bg-emerald-50 text-emerald-600' : 'bg-amber-50 text-amber-600'}`}>
                            {c.validee ? 'Validated' : 'Pending'}
                          </span>
                        </div>
                      ))
                    ) : (
                      <p className="text-xs text-slate-400">No certifications yet.</p>
                    )}
                  </section>

                  {/* Events */}
                  <section className="space-y-2">
                    <h5 className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                      <CalendarDays size={12} /> Events
                    </h5>
                    {profile.participations.length > 0 ? (
                      profile.participations.map((p) => (
                        <div key={`${p.event_id}-${p.date}`} className="flex items-center justify-between text-xs bg-slate-50 rounded-xl px-3 py-2">
                          <div className="min-w-0">
                            <p className="font-semibold text-slate-700 truncate">{p.event_title}</p>
                            <p className="text-[10px] text-slate-400">{fmtDate(p.date)}</p>
                          </div>
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-600 whitespace-nowrap">{p.role}</span>
                        </div>
                      ))
                    ) : (
                      <p className="text-xs text-slate-400">No event participation yet.</p>
                    )}
                  </section>

                  {/* Score history */}
                  <section className="space-y-2">
                    <h5 className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                      <TrendingUp size={12} /> Score history
                    </h5>
                    {profile.score_history.length > 0 ? (
                      <div className="bg-slate-50 rounded-xl px-3 py-3">
                        <ScoreSparkline history={profile.score_history} />
                        <div className="flex justify-between text-[10px] text-slate-400 mt-1">
                          <span>{fmtDate(profile.score_history[0].date_calcul)}</span>
                          <span>{fmtDate(profile.score_history[profile.score_history.length - 1].date_calcul)}</span>
                        </div>
                      </div>
                    ) : (
                      <p className="text-xs text-slate-400">No score computed yet.</p>
                    )}
                  </section>
                </>
              )}
            </div>
          </aside>
        </>
      )}

    </div>
  );
}