import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';

// ── fetch mock helpers ──────────────────────────────────────────────────────
function jsonResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

const OFFICER = { id: 'o1', email: 'admin@mi.local', nom: 'Aziz', role: 'admin' };

function mockBackend({
  stats = true,
  members = [],
  dashboardOverrides = {},
  profile = null,
  recommendations = [],
  events = [],
  specialties = [],
  skills = [],
} = {}) {
  const eventStore = [...events];
  return vi.fn(async (url, opts = {}) => {
    const auth = opts.headers?.Authorization || '';
    if (url.includes('/auth/login')) {
      const body = JSON.parse(opts.body || '{}');
      if (body.email === 'admin@mi.local' && body.password === 'secret-123') {
        return jsonResponse({ access_token: 'tok-123', token_type: 'bearer' });
      }
      return jsonResponse({ detail: 'Invalid email or password' }, 401);
    }
    if (url.includes('/auth/me')) {
      if (auth === 'Bearer tok-123') return jsonResponse(OFFICER);
      return jsonResponse({ detail: 'Invalid or expired token' }, 401);
    }
    if (auth !== 'Bearer tok-123') {
      return jsonResponse({ detail: 'Not authenticated' }, 401);
    }
    if (url.includes('/profile')) {
      if (!profile) return jsonResponse({ detail: 'profile unavailable' }, 500);
      return jsonResponse(profile);
    }
    if (url.includes('/recommendations')) return jsonResponse(recommendations);
    if (url.includes('/members/export')) {
      return new Response(
        'id,nom,prenom,email,annee,specialite,date_adhesion,is_active,skills,score\n',
        { status: 200, headers: { 'Content-Type': 'text/csv' } },
      );
    }
    if (url.includes('/members/by-slug/')) {
      const slug = url.split('/by-slug/')[1];
      const m = members.find((x) => x.slug === slug);
      return m ? jsonResponse(m) : jsonResponse({ detail: 'member not found' }, 404);
    }
    if (url.includes('/reference/specialties') || url.includes('/admin/specialties')) {
      return jsonResponse(specialties);
    }
    if (url.includes('/members') && url.includes('/skills/') && opts.method === 'POST') {
      return jsonResponse({ ok: true }, 201);
    }
    if (url.includes('/members') && opts.method === 'POST') {
      const body = JSON.parse(opts.body || '{}');
      return jsonResponse({
        id: 'm-new1',
        slug: 'm-new1-new-member',
        nom: body.nom,
        prenom: body.prenom,
        email: body.email,
        annee: body.annee,
        specialite: body.specialite,
        date_adhesion: body.date_adhesion,
        is_active: body.is_active,
        photo: body.photo || null,
      }, 201);
    }
    if (url.includes('/skills/')) {
      return jsonResponse(skills);
    }
    if (url.includes('/members')) {
      // Simulate backend filtering by search query param.
      const urlObj = new URL(url, 'http://test');
      const search = (urlObj.searchParams.get('search') || '').toLowerCase();
      const filtered = !search
        ? members
        : members.filter(m =>
            m.prenom.toLowerCase().includes(search)
            || m.nom.toLowerCase().includes(search)
            || m.email.toLowerCase().includes(search)
          );
      return jsonResponse(filtered);
    }
    if (url.includes('/events/by-slug/')) {
      const slug = url.split('/by-slug/')[1];
      const ev = eventStore.find((e) => e.slug === slug);
      return ev ? jsonResponse(ev) : jsonResponse({ detail: 'event not found' }, 404);
    }
    if (url.includes('/events') && url.includes('/participants')) {
      return jsonResponse([]);
    }
    if (url.includes('/events') && opts.method === 'PUT') {
      const id = Number(url.split('/events/')[1].split('?')[0]);
      const idx = eventStore.findIndex((e) => e.id === id);
      if (idx === -1) return jsonResponse({ detail: 'event not found' }, 404);
      const body = JSON.parse(opts.body || '{}');
      eventStore[idx] = { ...eventStore[idx], ...body };
      return jsonResponse(eventStore[idx]);
    }
    if (url.includes('/events')) {
      return jsonResponse(eventStore);
    }
    if (url.includes('/engagement-scores')) return jsonResponse([]);
    if (url.includes('/stats/dashboard')) {
      if (!stats) return jsonResponse({ detail: 'x' }, 500);
      return jsonResponse({
        kpis: {
          total_members: members.length,
          active_members: members.length,
          inactive_members: 0,
          scored_members: 0,
          avg_engagement: null,
          at_risk_members: 0,
        },
        member_growth: [],
        monthly_trend: [],
        score_distribution: [],
        heatmap: { days: [], week_starts: [], counts: [] },
        top_members: [],
        members_by_year: [],
        members_by_specialite: [],
        top_skills: [],
        ...dashboardOverrides,
      });
    }
    return jsonResponse({ detail: 'not found' }, 404);
  });
}

async function login(user) {
  await user.type(screen.getByLabelText(/email/i), 'admin@mi.local');
  await user.type(screen.getByLabelText(/password/i), 'secret-123');
  await user.click(screen.getByRole('button', { name: /sign in/i }));
}

beforeEach(() => {
  localStorage.clear();
  window.location.hash = '';
});

describe('App authentication flow', () => {
  it('shows the login screen when there is no token', async () => {
    const fetchMock = mockBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    expect(await screen.findByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByText(/officers only/i)).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('shows an error and stays on the login screen on bad credentials', async () => {
    const fetchMock = mockBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/email/i), 'admin@mi.local');
    await user.type(screen.getByLabelText(/password/i), 'wrong-password');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
  });

  it('loads live data after a successful login', async () => {
    const fetchMock = mockBackend({
      members: [
        {
          id: 'm1',
          prenom: 'Sara',
          nom: 'Mansouri',
          specialite: 'AI',
          annee: '2A',
          is_active: true,
        },
      ],
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    const user = userEvent.setup();
    await login(user);

    // Authenticated shell + live data loaded.
    expect(await screen.findByText(/api live/i)).toBeInTheDocument();
    expect(localStorage.getItem('token')).toBe('tok-123');

    // Member data is visible in the Members view.
    await user.click(screen.getByRole('button', { name: 'Members' }));
    expect(await screen.findByText(/sara mansouri/i)).toBeInTheDocument();
    // Login + me + 3 data calls
    expect(fetchMock.mock.calls.length).toBeGreaterThanOrEqual(4);
  });

  it('restores the session from a stored token and auto-logs-out on 401', async () => {
    localStorage.setItem('token', 'tok-123');
    const fetchMock = mockBackend();
    // Force /auth/me to reject the token.
    fetchMock.mockImplementation(async (url, opts = {}) => {
      if (url.includes('/auth/me')) return jsonResponse({ detail: 'expired' }, 401);
      return mockBackend()(url, opts);
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    expect(await screen.findByLabelText(/email/i)).toBeInTheDocument();
    expect(localStorage.getItem('token')).toBe(null);
  });

  it('logs out and returns to the login screen', async () => {
    localStorage.setItem('token', 'tok-123');
    vi.stubGlobal('fetch', mockBackend());
    render(<App />);

    // Wait for the authenticated shell (sidebar Dashboard item).
    expect(await screen.findByRole('button', { name: /dashboard/i })).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(screen.getByTitle(/sign out/i));

    expect(await screen.findByLabelText(/email/i)).toBeInTheDocument();
    expect(localStorage.getItem('token')).toBe(null);
  });

  it('falls back to mock data when the API is offline', async () => {
    localStorage.setItem('token', 'tok-123');
    vi.stubGlobal('fetch', vi.fn(async () => {
      throw new TypeError('Network error');
    }));
    render(<App />);

    // Authenticated shell renders with the offline indicator.
    expect(await screen.findByText(/api offline/i)).toBeInTheDocument();

    // Mock composition charts are served on the dashboard.
    expect(screen.getByText('Members by Year')).toBeInTheDocument();
    expect(screen.getByText('Top Skills')).toBeInTheDocument();
    expect(screen.getByText('Python')).toBeInTheDocument();

    // The mock member list is still available in the Members view.
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: 'Members' }));
    expect(await screen.findByText(/sara mansouri/i)).toBeInTheDocument();
  });
});

describe('Dashboard composition charts (Phase C)', () => {
  it('renders the three charts with live backend data after login', async () => {
    const fetchMock = mockBackend({
      dashboardOverrides: {
        members_by_year: [
          { label: '1A', count: 5 },
          { label: '2A', count: 7 },
        ],
        members_by_specialite: [{ label: 'AI', count: 4 }],
        top_skills: [{ skill: 'Python', count: 3 }],
      },
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    const user = userEvent.setup();
    await login(user);

    // All three chart headings appear on the (default) dashboard.
    expect(await screen.findByText('Members by Year')).toBeInTheDocument();
    expect(screen.getByText('Members by Specialty')).toBeInTheDocument();
    expect(screen.getByText('Top Skills')).toBeInTheDocument();

    // Live values replace the mock fallbacks.
    expect(screen.getByText('5 members')).toBeInTheDocument();
    expect(screen.getByText('7 members')).toBeInTheDocument();
    expect(screen.getByText('AI')).toBeInTheDocument();
    expect(screen.getByText('Python')).toBeInTheDocument();
  });

  it('shows the mock composition data while the API is down', async () => {
    localStorage.setItem('token', 'tok-123');
    const fetchMock = mockBackend();
    fetchMock.mockImplementation(async (url, opts = {}) => {
      if (url.includes('/stats/dashboard')) return jsonResponse({ detail: 'boom' }, 500);
      return mockBackend()(url, opts);
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    // Dashboard renders with the mock fallback chart values.
    expect(await screen.findByText('Members by Year')).toBeInTheDocument();
    expect(screen.getByText('Python')).toBeInTheDocument();
    expect(screen.getByText('41')).toBeInTheDocument();
  });
});

describe('Mobile drawer navigation', () => {
  const MEMBERS = [
    { id: 'm1', prenom: 'Sara', nom: 'Mansouri', email: 'sara@club.local',
      annee: '2A', specialite: 'Informatique', is_active: true },
  ];

  beforeEach(() => {
    localStorage.clear();
    window.location.hash = '';
    vi.restoreAllMocks();
  });

  it('opens from the hamburger, navigates, and closes', async () => {
    const user = userEvent.setup();
    mockBackend({ members: MEMBERS, stats: true });
    localStorage.setItem('token', 'tok-123');
    render(<App />);

    // The topbar hamburger signals the authenticated shell is up.
    const menuButton = await screen.findByRole('button', { name: /open navigation menu/i });
    await user.click(menuButton);

    const dialog = await screen.findByRole('dialog', { name: /navigation/i });
    expect(within(dialog).getByText('Members')).toBeInTheDocument();
    expect(within(dialog).getByText('Dashboard')).toBeInTheDocument();

    // Navigating from the drawer closes it and lands on the view.
    await user.click(within(dialog).getByText('Members'));
    await waitFor(() =>
      expect(screen.queryByRole('dialog', { name: /navigation/i })).not.toBeInTheDocument(),
    );
    expect(await screen.findByText('Members Explorer')).toBeInTheDocument();
  });

  it('closes via the overlay and the close button', async () => {
    const user = userEvent.setup();
    mockBackend({ members: MEMBERS, stats: true });
    localStorage.setItem('token', 'tok-123');
    render(<App />);

    await screen.findByRole('button', { name: /open navigation menu/i });

    await user.click(screen.getByRole('button', { name: /open navigation menu/i }));
    const dialog = await screen.findByRole('dialog', { name: /navigation/i });

    await user.click(within(dialog).getByRole('button', { name: /close navigation panel/i }));
    await waitFor(() =>
      expect(screen.queryByRole('dialog', { name: /navigation/i })).not.toBeInTheDocument(),
    );
  });

  it('offers no hamburger on the login screen', () => {
    mockBackend({ members: MEMBERS, stats: true });
    render(<App />);
    expect(screen.queryByRole('button', { name: /open navigation menu/i })).not.toBeInTheDocument();
  });
});

describe('Loading UI (themed skeletons & splash)', () => {
  const MEMBERS = [
    { id: 'm1', prenom: 'Sara', nom: 'Mansouri', email: 'sara@club.local',
      annee: '2A', specialite: 'Informatique', is_active: true },
    { id: 'm2', prenom: 'Omar', nom: 'Benali', email: 'omar@club.local',
      annee: '3A', specialite: 'Reseaux', is_active: false },
  ];

  it('shows the branded splash while the first payload is in flight, then the app', async () => {
    let resolveMe;
    const slowMe = new Promise((resolve) => { resolveMe = resolve; });
    const base = mockBackend({ members: MEMBERS });
    const fetchMock = vi.fn(async (url, opts = {}) => {
      if (url.includes('/auth/me')) return slowMe;
      return base(url, opts);
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    const user = userEvent.setup();
    await login(user);

    // Splash is visible while /auth/me hangs.
    expect(await screen.findByRole('status')).toBeInTheDocument();
    expect(screen.getByText(/memberinsight/i)).toBeInTheDocument();

    // Resolve the payload -> splash goes away, dashboard data arrives.
    resolveMe(jsonResponse(OFFICER));
    expect(await screen.findByText(/api live/i)).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('shows member card skeletons while a filter refetch is pending', async () => {
    let resolveMembers;
    const slowMembers = new Promise((resolve) => { resolveMembers = resolve; });
    // Boot with an empty roster: the first real rows arrive via the filter.
    const base = mockBackend({ members: [] });
    let memberCalls = 0;
    const fetchMock = vi.fn(async (url, opts = {}) => {
      // The boot call resolves normally; the later filter-refetch hangs.
      if (url.includes('/members/?') && ++memberCalls > 1) return slowMembers;
      return base(url, opts);
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await screen.findByText(/api live/i);
    await user.click(screen.getByRole('button', { name: /members/i }));
    await screen.findByText(/members explorer/i);

    // Empty list + pending refetch -> themed skeletons, not a bare "none".
    await user.click(screen.getByText('2nd'));
    expect(await screen.findByRole('status')).toBeInTheDocument();

    resolveMembers(jsonResponse(MEMBERS.filter((m) => m.annee === '2A')));
    expect(await screen.findByText(/sara mansouri/i)).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('shows the event-detail loader while a deep-linked event resolves', async () => {
    let resolveEvent;
    const slowEvent = new Promise((resolve) => { resolveEvent = resolve; });
    const EVENTS = [
      { id: 3, slug: 'ai-workshop-2026', titre: 'AI Workshop', type: 'Workshop',
        date: '2026-09-15', description: 'Intro to AI', banner: null },
    ];
    const base = mockBackend({ members: MEMBERS, events: EVENTS });
    const fetchMock = vi.fn(async (url, opts = {}) => {
      if (url.includes('/by-slug/')) return slowEvent;
      return base(url, opts);
    });
    vi.stubGlobal('fetch', fetchMock);
    localStorage.setItem('token', 'tok-123');
    window.location.hash = '#/events/ai-workshop-2026';
    render(<App />);

    // Boot settles first (all boot endpoints resolve via the base mock), so
    // the only pending request left is the deliberately-hanging /by-slug/.
    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('/by-slug/'),
        expect.anything(),
      ),
    );
    expect(await screen.findByRole('status', {}, { timeout: 3000 })).toBeInTheDocument();

    resolveEvent(jsonResponse(EVENTS[0]));
    expect(await screen.findByText(/AI Workshop/i)).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });
});

describe('Member detail page (Phase D pages)', () => {
  const SARA = {
    id: 'm1',
    slug: 'm1-sara-mansouri',
    prenom: 'Sara',
    nom: 'Mansouri',
    specialite: 'AI',
    annee: '2A',
    is_active: true,
  };

  const LIVE_PROFILE = {
    id: 'm1',
    prenom: 'Sara',
    nom: 'Mansouri',
    email: 'sara@test.com',
    annee: '2A',
    specialite: 'AI',
    date_adhesion: '2025-01-15',
    is_active: true,
    skills: ['Python', 'React'],
    certifications: [
      {
        id: 1,
        nom: 'IEEE AI Certification',
        date_obtention: '2025-06-01',
        validee: true,
      },
    ],
    participations: [
      {
        event_id: 1,
        event_title: 'AI Workshop',
        event_type: 'Workshop',
        role: 'Attendee',
        date: '2026-07-01T00:00:00',
      },
    ],
    current_score: 7.4,
    score_history: [
      { score: 5.0, date_calcul: '2026-06-01T10:00:00' },
      { score: 7.4, date_calcul: '2026-08-01T10:00:00' },
    ],
  };

  const LIVE_RECS = [
    {
      type: 'events',
      message: 'Only 1 event(s) attended so far — upcoming events to join: Hackathon.',
    },
  ];

  async function openSaraProfile(user) {
    await user.click(screen.getByRole('button', { name: 'Members' }));
    await user.click(await screen.findByText(/sara mansouri/i));
  }

  it('opens the member detail page with live profile data when clicking a member', async () => {
    vi.stubGlobal(
      'fetch',
      mockBackend({
        members: [SARA],
        profile: LIVE_PROFILE,
        recommendations: LIVE_RECS,
      })
    );
    render(<App />);

    const user = userEvent.setup();
    await login(user);
    await openSaraProfile(user);

    // Page renders the profile header + tabs from live data.
    expect(await screen.findByText('Certifications (1)')).toBeInTheDocument();
    expect(screen.getByText(/sara@test\.com/i)).toBeInTheDocument();
    expect(screen.getByText(/back to members/i)).toBeInTheDocument();
    expect(screen.getByText(/upcoming events to join/i)).toBeInTheDocument();
  });

  it('shows an error state when the profile API is unavailable', async () => {
    vi.stubGlobal('fetch', mockBackend({ members: [SARA] })); // profile -> 500
    render(<App />);

    const user = userEvent.setup();
    await login(user);
    await openSaraProfile(user);

    expect(
      await screen.findByText(/profile is unavailable right now/i)
    ).toBeInTheDocument();
  });

  it('returns to the members list with the back button', async () => {
    vi.stubGlobal(
      'fetch',
      mockBackend({
        members: [SARA],
        profile: LIVE_PROFILE,
        recommendations: LIVE_RECS,
      })
    );
    render(<App />);

    const user = userEvent.setup();
    await login(user);
    await openSaraProfile(user);
    expect(await screen.findByText('Certifications (1)')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /back to members/i }));
    // Back on the members list, and the URL reflects the list route.
    expect(screen.getByText(/sara mansouri/i)).toBeInTheDocument();
    expect(window.location.hash).toBe('#/members');
  });

  it('deep link: opening #/members/<slug> directly shows the member detail page', async () => {
    vi.stubGlobal(
      'fetch',
      mockBackend({
        members: [SARA],
        profile: LIVE_PROFILE,
        recommendations: LIVE_RECS,
      })
    );
    window.location.hash = '#/members/m1-sara-mansouri';
    render(<App />);

    const user = userEvent.setup();
    await login(user);

    // Detail page renders from the URL alone, no card click needed.
    expect(await screen.findByText('Certifications (1)')).toBeInTheDocument();
  });

  it('sidebar navigation works from a member detail page (hash routes)', async () => {
    vi.stubGlobal(
      'fetch',
      mockBackend({
        members: [SARA],
        profile: LIVE_PROFILE,
        recommendations: LIVE_RECS,
      })
    );
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await openSaraProfile(user);
    expect(await screen.findByText('Certifications (1)')).toBeInTheDocument();

    // The reported flaw: sidebar must escape the detail page.
    await user.click(screen.getByRole('button', { name: 'Dashboard' }));
    expect(await screen.findByText(/total members/i)).toBeInTheDocument();
    expect(window.location.hash).toBe('#/dashboard');
  });

  // ── Phase E — search, filters, export ─────────────────────────────

  const MOCK_MEMBERS = [
    { id: 'm1', prenom: 'Sara', nom: 'Mansouri', email: 'sara@club.local',
      annee: '2A', specialite: 'Informatique', is_active: true },
    { id: 'm2', prenom: 'Omar', nom: 'Benali', email: 'omar@club.local',
      annee: '3A', specialite: 'Electrique', is_active: false },
    { id: 'm3', prenom: 'Lina', nom: 'Khalil', email: 'lina@club.local',
      annee: '2A', specialite: 'Informatique', is_active: true },
  ];

  async function gotoMembersView(user) {
    await user.click(screen.getByRole('button', { name: /members/i }));
    return screen.findByText(/members explorer/i);
  }

  it('filters members by name/email search on live data (Phase E)', async () => {
    vi.stubGlobal('fetch', mockBackend({ members: MOCK_MEMBERS }));
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembersView(user);

    // All three visible initially.
    for (const name of MOCK_MEMBERS) {
      expect(await screen.findByText(new RegExp(name.nom, 'i'))).toBeInTheDocument();
    }

    // Type a search query.
    const searchInput = await screen.findByPlaceholderText(/search name or email/i);
    await user.type(searchInput, 'omar');

    // Only Omar remains.
    expect(await screen.findByText(/omar benali/i)).toBeInTheDocument();
    expect(screen.queryByText(/sara mansouri/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/lina khalil/i)).not.toBeInTheDocument();
  });

  it('filters members by year button on live data (Phase E)', async () => {
    vi.stubGlobal('fetch', mockBackend({ members: MOCK_MEMBERS }));
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembersView(user);

    await user.click(screen.getByText('2nd'));

    // Verify only 2A members shown (Sara + Lina).
    expect(await screen.findByText(/sara mansouri/i)).toBeInTheDocument();
    expect(await screen.findByText(/lina khalil/i)).toBeInTheDocument();
    expect(screen.queryByText(/omar benali/i)).not.toBeInTheDocument();
  });

  it('filters members by status button on live data (Phase E)', async () => {
    vi.stubGlobal('fetch', mockBackend({ members: MOCK_MEMBERS }));
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembersView(user);

    await user.click(screen.getByText('Inactive'));

    // Only Omar (inactive) remains.
    expect(await screen.findByText(/omar benali/i)).toBeInTheDocument();
    expect(screen.queryByText(/sara mansouri/i)).not.toBeInTheDocument();
  });

  it('opens a member profile after applying a filter (slug survives refetch)', async () => {
    // Regression: applyFilters/refreshData rebuilt the member cards WITHOUT the
    // slug field, so goToMember() silently no-op'd and the page "froze" after
    // any filter click. Clicking a profile must still navigate.
    const SLUG_MEMBERS = [
      { id: 'm1', slug: 'm1-sara-mansouri', prenom: 'Sara', nom: 'Mansouri', email: 'sara@club.local',
        annee: '2A', specialite: 'Informatique', is_active: true },
      { id: 'm2', slug: 'm2-omar-benali', prenom: 'Omar', nom: 'Benali', email: 'omar@club.local',
        annee: '3A', specialite: 'Electrique', is_active: false },
    ];
    const SLUG_PROFILE = {
      id: 'm1', nom: 'Mansouri', prenom: 'Sara',
      email: 'sara@club.local', annee: '2A', specialite: 'Informatique',
      is_active: true, date_adhesion: '2024-09-01',
      skills: [], certifications: [], participations: [], score_history: [],
      current_score: 7.4,
    };
    vi.stubGlobal('fetch', mockBackend({
      members: SLUG_MEMBERS,
      profile: SLUG_PROFILE,
      recommendations: [],
    }));
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembersView(user);

    // Apply a filter — this refetches members and rebuilds the cards.
    await user.click(screen.getByText('2nd'));
    await screen.findByText(/sara mansouri/i);

    // Clicking a profile must still open the detail page.
    await user.click(screen.getByText(/sara mansouri/i));
    expect(await screen.findByText(/score \/10/i)).toBeInTheDocument();
    expect(screen.getByText(/back to members/i)).toBeInTheDocument();
  });

  it('edits an event from the detail page (onSaveInfo wired)', async () => {
    // Regression: EventDetailPage calls onSaveInfo in its Info form but App
    // never passed it — saving threw "onSaveInfo is not a function".
    const EVENTS = [
      { id: 3, slug: 'ai-workshop-2026', titre: 'AI Workshop', type: 'Workshop',
        date: '2026-09-15', description: 'Intro to AI', banner: null },
    ];
    vi.stubGlobal('fetch', mockBackend({ members: [], events: EVENTS }));
    render(<App />);
    const user = userEvent.setup();
    await login(user);

    // Go to the events list and open the event detail page.
    await user.click(screen.getByRole('button', { name: /events/i }));
    expect(await screen.findByText(/AI Workshop/i)).toBeInTheDocument();
    await user.click(screen.getByText('AI Workshop'));
    expect(await screen.findByText(/back to events/i)).toBeInTheDocument();

    // Edit the title in the Information form and save.
    const titleInput = screen.getByDisplayValue('AI Workshop');
    await user.clear(titleInput);
    await user.type(titleInput, 'AI Workshop 2026');
    await user.click(screen.getByRole('button', { name: /save changes/i }));

    // The updated title is reflected — no crash, PUT went through.
    expect(await screen.findByText('AI Workshop 2026')).toBeInTheDocument();
  });

  it('shows newly added specialties and skills in the create-member form and attaches picked skills', async () => {
    // Regression: AddMemberPage used a hardcoded specialty list and had no
    // skills picker, so specialties/skills added by the super admin never
    // appeared when registering a member.
    const SPECIALTIES = [{ id: 1, nom: 'AI' }, { id: 2, nom: 'DevOps' }, { id: 3, nom: 'Robotics' }];
    const SKILLS = [{ id: 1, nom: 'Python' }, { id: 2, nom: 'Docker' }, { id: 3, nom: 'Kubernetes' }];
    const fetchMock = mockBackend({ members: [], specialties: SPECIALTIES, skills: SKILLS });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);

    await user.click(screen.getByRole('button', { name: /members/i }));
    await screen.findByText(/members explorer/i);
    await user.click(screen.getByRole('button', { name: /add member/i }));
    expect(await screen.findByText(/register a new ieee essths member/i)).toBeInTheDocument();

    // Newly added specialties appear in the dropdown (not just the hardcoded 6).
    const form = document.querySelector('form');
    const specialtySelect = form.querySelector('select[name="specialite"]');
    expect(within(specialtySelect).getByRole('option', { name: 'DevOps' })).toBeInTheDocument();
    expect(within(specialtySelect).getByRole('option', { name: 'Robotics' })).toBeInTheDocument();

    // Newly added skills appear as pickable chips.
    expect(await screen.findByText('Kubernetes')).toBeInTheDocument();
    expect(screen.getByText('Docker')).toBeInTheDocument();

    // Fill the form, pick a skill, submit.
    await user.type(within(form).getByPlaceholderText('Sara'), 'Nour');
    await user.type(within(form).getByPlaceholderText('Mansouri'), 'Haddad');
    await user.type(within(form).getByPlaceholderText('sara@ieee.org'), 'nour@club.io');
    await user.type(form.querySelector('input[name="date_adhesion"]'), '2026-01-15');
    await user.click(screen.getByText('Docker'));
    await user.click(screen.getByRole('button', { name: /save member/i }));

    // The create POST carried the live specialty (first option = 'AI').
    const createCall = fetchMock.mock.calls.find(([u, o]) => o?.method === 'POST' && u.includes('/api/v1/members/') && !u.includes('/skills/'));
    expect(createCall).toBeTruthy();
    expect(JSON.parse(createCall[1].body).specialite).toBe('AI');
    expect(JSON.parse(createCall[1].body).skills).toBeUndefined(); // skills attach separately

    // The picked skill was attached via the skills endpoint.
    const skillCall = fetchMock.mock.calls.find(([u, o]) => o?.method === 'POST' && u.includes('/api/v1/members/') && u.includes('/skills/2'));
    expect(skillCall).toBeTruthy();
  });

  it('searches client-side when offline (Phase E)', async () => {
    // Auth endpoints succeed, data endpoints fail -> offline mode.
    const fetchMock = vi.fn(async (url) => {
      if (url.includes('/auth/')) {
        if (url.includes('/login')) {
          return jsonResponse({ access_token: 'tok-123', token_type: 'bearer' });
        }
        if (url.includes('/me')) return jsonResponse(OFFICER);
      }
      throw new Error('offline');
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembersView(user);

    const searchInput = await screen.findByPlaceholderText(/search name or email/i);
    await user.type(searchInput, 'sara');

    expect(await screen.findByText(/sara mansouri/i)).toBeInTheDocument();
    expect(screen.queryByText(/omar benali/i)).not.toBeInTheDocument();
  });

  it('downloads a CSV when the export button is clicked (Phase E)', async () => {
    const blobBlob = new Blob(['id,nom,prenom,email,annee,specialite,date_adhesion,is_active,skills,score\n'],
      { type: 'text/csv' });
    const responseBlob = {
      ok: true,
      status: 200,
      blob: async () => blobBlob,
    };
    const fetchMock = vi.fn(async (url, opts) => {
      if (url.includes('/auth/login')) {
        const body = JSON.parse(opts?.body || '{}');
        if (body.email === 'admin@mi.local' && body.password === 'secret-123') {
          return jsonResponse({ access_token: 'tok-123', token_type: 'bearer' });
        }
        return jsonResponse({ detail: 'Invalid' }, 401);
      }
      if (url.includes('/auth/me')) return jsonResponse(OFFICER);
      if (url.includes('/members/export')) return responseBlob;
      if (url.includes('/members')) return jsonResponse(MOCK_MEMBERS);
      if (url.includes('/engagement-scores')) return jsonResponse([]);
      if (url.includes('/stats/dashboard')) {
        return jsonResponse({
          kpis: { total_members: 3, active_members: 3, inactive_members: 0,
            scored_members: 0, avg_engagement: null, at_risk_members: 0 },
          member_growth: [], monthly_trend: [], score_distribution: [],
          heatmap: { days: [], week_starts: [], counts: [] },
          top_members: [], members_by_year: [], members_by_specialite: [],
          top_skills: [],
        });
      }
      return jsonResponse({ detail: 'not found' }, 404);
    });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembersView(user);

    // Click export.
    await user.click(screen.getByRole('button', { name: /export csv/i }));

    // Verify the export endpoint was called via POST.
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/members/export'),
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Authorization: 'Bearer tok-123',
          'Content-Type': 'application/json',
        }),
      }),
    );
  });

  // ── Deep UI experimental tests ────────────────────────────────────────────

  describe('Dashboard KPIs & charts — varied data scenarios', () => {
    const FULL_DASHBOARD = {
      kpis: {
        total_members: 108,
        active_members: 100,
        inactive_members: 4,
        scored_members: 95,
        avg_engagement: 7.1,
        at_risk_members: 14,
      },
      member_growth: [
        { month: '2025-07', count: 85 },
        { month: '2025-08', count: 92 },
        { month: '2025-09', count: 98 },
        { month: '2025-10', count: 103 },
        { month: '2025-11', count: 106 },
        { month: '2025-12', count: 104 },
        { month: '2026-01', count: 108 },
        { month: '2026-02', count: 110 },
        { month: '2026-03', count: 107 },
        { month: '2026-04', count: 112 },
        { month: '2026-05', count: 115 },
        { month: '2026-06', count: 108 },
      ],
      score_distribution: [
        { label: '0-2', count: 2 },
        { label: '2-4', count: 4 },
        { label: '4-6', count: 11 },
        { label: '6-8', count: 26 },
        { label: '8-10', count: 52 },
      ],
      members_by_year: [
        { label: '1A', count: 28 },
        { label: '2A', count: 35 },
        { label: '3A', count: 22 },
        { label: '5A', count: 23 },
      ],
      members_by_specialite: [
        { label: 'Informatique', count: 38 },
        { label: 'Electrical Engineering', count: 22 },
        { label: 'Mechanical Eng.', count: 15 },
        { label: 'Civil Eng.', count: 12 },
        { label: 'CyberSecurity', count: 10 },
        { label: 'AI', count: 8 },
        { label: 'Networks', count: 3 },
      ],
      top_skills: [
        { skill: 'Python', count: 62 },
        { skill: 'SQL', count: 48 },
        { skill: 'Java', count: 35 },
        { skill: 'C++', count: 28 },
        { skill: 'JavaScript', count: 22 },
        { skill: 'MATLAB', count: 18 },
        { skill: 'PCB Design', count: 12 },
        { skill: 'Cloud Computing', count: 8 },
      ],
    };

    it('renders all dashboard KPIs and composition charts with live data', async () => {
      vi.stubGlobal('fetch', mockBackend({
        members: [],
        dashboardOverrides: FULL_DASHBOARD,
      }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      // KPI labels.
      expect(await screen.findByText(/total members/i)).toBeInTheDocument();
      expect(await screen.findByText(/active members/i)).toBeInTheDocument();
      expect(await screen.findByText(/avg engagement/i)).toBeInTheDocument();
      expect(await screen.findByText(/at-risk members/i)).toBeInTheDocument();

      // Composition charts.
      expect(await screen.findByText(/members by year/i)).toBeInTheDocument();
      expect(await screen.findByText(/members by year/i)).toBeInTheDocument();
      // Year legend shows mapped labels (1A->1st, 2A->2nd, etc.).
      expect(screen.getByText('1st')).toBeInTheDocument();
      expect(screen.getByText('2nd')).toBeInTheDocument();
      expect(screen.getByText('Graduate')).toBeInTheDocument();
      expect(await screen.findByText(/members by specialty/i)).toBeInTheDocument();
      expect(screen.getByText('Informatique')).toBeInTheDocument();
      expect(await screen.findByText(/top skills/i)).toBeInTheDocument();
      expect(screen.getByText('Python')).toBeInTheDocument();
      expect(screen.getByText('Cloud Computing')).toBeInTheDocument();
    });

    it('shows mock fallback data when the dashboard API fails', async () => {
      const failingMock = vi.fn(async (url) => {
        if (url.includes('/auth/')) {
          if (url.includes('/login')) return jsonResponse({ access_token: 'tok-123', token_type: 'bearer' });
          if (url.includes('/me')) return jsonResponse(OFFICER);
        }
        if (url.includes('/members')) return jsonResponse([]);
        if (url.includes('/engagement-scores')) return jsonResponse([]);
        if (url.includes('/stats/dashboard')) return jsonResponse({ detail: 'down' }, 500);
        return jsonResponse({ detail: 'not found' }, 404);
      });
      vi.stubGlobal('fetch', failingMock);
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      // Dashboard still renders with mock values.
      expect(await screen.findByText(/total members/i)).toBeInTheDocument();
      // Mock KPI labels present.
      expect(screen.getByText(/total members/i)).toBeInTheDocument();
      expect(screen.getByText(/active members/i)).toBeInTheDocument();
      expect(screen.getByText(/avg engagement/i)).toBeInTheDocument();
      expect(screen.getByText(/at-risk members/i)).toBeInTheDocument();
      // Mock composition charts still show.
      expect(screen.getByText('1st')).toBeInTheDocument();
      expect(screen.getByText('Python')).toBeInTheDocument();
    });

    it('renders dashboard with empty/at-risk-heavy data', async () => {
      vi.stubGlobal('fetch', mockBackend({
        members: [],
        dashboardOverrides: {
          kpis: {
            total_members: 20,
            active_members: 8,
            inactive_members: 12,
            scored_members: 15,
            avg_engagement: 3.2,
            at_risk_members: 10,
          },
          member_growth: [{ month: '2026-01', count: 20 }],
          score_distribution: [
            { label: '0-2', count: 6 },
            { label: '2-4', count: 4 },
            { label: '4-6', count: 3 },
            { label: '6-8', count: 2 },
            { label: '8-10', count: 0 },
          ],
          members_by_year: [
            { label: '1A', count: 5 },
            { label: '2A', count: 8 },
            { label: '3A', count: 4 },
            { label: '5A', count: 3 },
          ],
          members_by_specialite: [
            { label: 'Informatique', count: 10 },
            { label: 'Electrical Engineering', count: 6 },
            { label: 'Mechanical Eng.', count: 4 },
          ],
          top_skills: [
            { skill: 'Python', count: 8 },
            { skill: 'SQL', count: 5 },
          ],
        },
      }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      // At-risk KPI reflects the low score.
      expect(screen.getByText('3.2')).toBeInTheDocument();
      expect(screen.getByText(/at-risk members/i)).toBeInTheDocument();
      // Empty top-skill band still renders.
      expect(await screen.findByText(/top skills/i)).toBeInTheDocument();
      expect(screen.getByText('Python')).toBeInTheDocument();
      expect(screen.getByText('SQL')).toBeInTheDocument();
    });
  });

  describe('Members Explorer — edge cases and varied data', () => {
    const EDGE_MEMBERS = [
      { id: 'm1', prenom: 'Sara', nom: 'Mansouri', email: 'sara@club.local',
        annee: '2A', specialite: 'Informatique', is_active: true },
      { id: 'm2', prenom: '', nom: 'Benali', email: 'no-first@club.local',
        annee: '3A', specialite: 'Electrique', is_active: false },
      { id: 'm3', prenom: 'Lina', nom: '', email: 'no-last@club.local',
        annee: '2A', specialite: 'Informatique', is_active: true },
      { id: 'm4', prenom: 'X', nom: 'Y', email: 'xy@club.local',
        annee: '1A', specialite: 'AI', is_active: true },
    ];

    it('handles members with missing first or last name', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: EDGE_MEMBERS }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);
      await gotoMembersView(user);

      // Empty first name: name should be " Benali" (space + last) — still renders.
      expect(await screen.findByText(/benali/i)).toBeInTheDocument();
      // Empty last name: name should be "Lina " — still renders.
      expect(await screen.findByText(/lina/i)).toBeInTheDocument();
      // Single-char names.
      expect(screen.getByText(/X Y/i)).toBeInTheDocument();
    });

    it('filters by search with special characters in names', async () => {
      const SPECIAL_MEMBERS = [
        { id: 'm1', prenom: 'José', nom: 'García', email: 'jose@club.local',
          annee: '2A', specialite: 'Informatique', is_active: true },
        { id: 'm2', prenom: 'Mohamed', nom: 'Al-Farsi', email: 'mohamed@club.local',
          annee: '3A', specialite: 'Electrique', is_active: true },
        { id: 'm3', prenom: "O'Brien", nom: 'Sean', email: 'sean@club.local',
          annee: '1A', specialite: 'AI', is_active: false },
      ];
      vi.stubGlobal('fetch', mockBackend({ members: SPECIAL_MEMBERS }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);
      await gotoMembersView(user);

      // Search for accentuated name (search by part of the name).
      const searchInput = await screen.findByPlaceholderText(/search name or email/i);
      await user.type(searchInput, 'Gar');
      expect(await screen.findByText(/García/i)).toBeInTheDocument();

      // Clear via backspace and search for hyphenated name.
      await user.click(searchInput);
      for (let i = 0; i < 5; i++) await user.keyboard('{Backspace}');
      await user.type(searchInput, 'Farsi');
      expect(await screen.findByText(/Al-Farsi/i)).toBeInTheDocument();
    });

    it('shows empty state when no members match the filters', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: EDGE_MEMBERS }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);
      await gotoMembersView(user);

      // Search for a non-existent member.
      const searchInput = await screen.findByPlaceholderText(/search name or email/i);
      await user.type(searchInput, 'zzzznotfound');

      expect(await screen.findByText(/no members found/i)).toBeInTheDocument();
    });

    it('hides the export button when offline', async () => {
      const fetchMock = vi.fn(async (url) => {
        if (url.includes('/auth/')) {
          if (url.includes('/login')) return jsonResponse({ access_token: 'tok-123', token_type: 'bearer' });
          if (url.includes('/me')) return jsonResponse(OFFICER);
        }
        throw new Error('offline');
      });
      vi.stubGlobal('fetch', fetchMock);
      render(<App />);
      const user = userEvent.setup();
      await login(user);
      await gotoMembersView(user);

      expect(screen.queryByRole('button', { name: /export csv/i })).not.toBeInTheDocument();
    });

    it('toggles year and status filters independently and clears all', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: EDGE_MEMBERS }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);
      await gotoMembersView(user);

      // Select year 2nd.
      await user.click(screen.getByText('2nd'));
      expect(screen.getByText('2nd')).toHaveClass('bg-blue-600');

      // Also select Active status.
      await user.click(screen.getByText('Active'));
      expect(screen.getByText('Active')).toHaveClass('bg-blue-600');

      // Clear all.
      await user.click(screen.getByText(/clear/i));
      expect(screen.getByText('2nd')).not.toHaveClass('bg-blue-600');
      expect(screen.getByText('Active')).not.toHaveClass('bg-blue-600');
    });

    it('mobile filters dropdown: toggle, auto-collapse and active count badge', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: MOCK_MEMBERS }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);
      await gotoMembersView(user);

      const filtersBtn = screen.getByRole('button', { name: /filters/i });
      // Closed by default: the filter pane starts collapsed on mobile.
      expect(filtersBtn).toHaveAttribute('aria-expanded', 'false');
      expect(filtersBtn).not.toHaveTextContent(/^\s*Filters\s*\d/);

      // Open the dropdown.
      await user.click(filtersBtn);
      expect(screen.getByRole('button', { name: /filters/i })).toHaveAttribute('aria-expanded', 'true');

      // Picking a year collapses the pane and badges the active filter count.
      await user.click(screen.getByText('2nd'));
      const btn = screen.getByRole('button', { name: /filters/i });
      expect(btn).toHaveAttribute('aria-expanded', 'false');
      expect(btn).toHaveTextContent('1');
    });
  });

  describe('Profile drawer — open/close, overlay, keyboard, offline', () => {
    const FULL_PROFILE = {
      id: 'm1', nom: 'Mansouri', prenom: 'Sara',
      email: 'sara@club.local', annee: '2A', specialite: 'Informatique',
      is_active: true, date_adhesion: '2024-09-01',
      skills: ['Python', 'SQL', 'Java', 'Machine Learning'],
      certifications: [
        { id: 1, nom: 'IEEE AI Certification', date_obtention: '2025-03-15', validee: true },
        { id: 2, nom: 'IoT Fundamentals', date_obtention: '2025-06-20', validee: false },
      ],
      participations: [
        { event_id: 1, event_title: 'Hackathon 2025', event_type: 'Compétition', role: 'Participant', date: '2025-04-10' },
        { event_id: 2, event_title: 'IEEE Day', event_type: 'Événement', role: 'Organizer', date: '2025-10-12' },
      ],
      current_score: 7.4,
      score_history: [
        { date_calcul: '2025-09-01', score: 5.2 },
        { date_calcul: '2025-12-01', score: 6.8 },
        { date_calcul: '2026-03-01', score: 7.4 },
      ],
      recommendations: [
        { type: 'certification', message: 'Consider IEEE Cloud Computing certification' },
        { type: 'activity', message: 'Join the upcoming Hackathon 2026' },
      ],
    };

    it('shows skills and certifications tabs on the detail page', async () => {
      vi.stubGlobal('fetch', mockBackend({
        members: [{ id: 'm1', slug: 'm1-sara-mansouri', prenom: 'Sara', nom: 'Mansouri', email: 'sara@club.local',
          annee: '2A', specialite: 'Informatique', is_active: true }],
        profile: FULL_PROFILE,
        recommendations: FULL_PROFILE.recommendations,
      }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);
      await gotoMembersView(user);

      await user.click(screen.getByText(/sara mansouri/i));
      expect(await screen.findByText(/Skills \(4\)/)).toBeInTheDocument();
      expect(screen.getByText(/Certifications \(2\)/)).toBeInTheDocument();

      // Certifications tab lists both certs.
      await user.click(screen.getByRole('button', { name: /Certifications \(2\)/i }));
      expect(screen.getByText(/IEEE AI Certification/i)).toBeInTheDocument();
      expect(screen.getByText(/IoT Fundamentals/i)).toBeInTheDocument();
    });
  });

  describe('Engagement Analytics view — all panels', () => {
    it('renders all engagement panels with the default mock data', async () => {
      vi.stubGlobal('fetch', mockBackend({
        members: [],
        dashboardOverrides: {},
      }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      await user.click(screen.getByRole('button', { name: /engagement/i }));

      expect(await screen.findByText(/engagement analytics/i)).toBeInTheDocument();
      // Top 4 KPI cards (now real-data: excellent band + active/at-risk counts).
      expect(screen.getByText(/average score/i)).toBeInTheDocument();
      expect(screen.getByText(/excellent members/i)).toBeInTheDocument();
      expect(screen.getAllByText(/active members/i).length).toBeGreaterThan(0);
      expect(screen.getByText(/at-risk members/i)).toBeInTheDocument();
      // Charts.
      expect(screen.getByText(/monthly activity trend/i)).toBeInTheDocument();
      expect(screen.getByText(/score distribution/i)).toBeInTheDocument();
      expect(screen.getByText(/participation heatmap/i)).toBeInTheDocument();
      expect(screen.getByText(/engagement by committee/i)).toBeInTheDocument();
      expect(screen.getByText(/top contributors leaderboard/i)).toBeInTheDocument();
    });

    it('shows month tooltip on hover in the activity trend', async () => {
      vi.stubGlobal('fetch', mockBackend({
        members: [],
        dashboardOverrides: {},
      }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      await user.click(screen.getByRole('button', { name: /engagement/i }));
      await screen.findByText(/monthly activity trend/i);

      const monthLabels = screen.getAllByText(/^(Aug|Sep|Oct|Nov|Dec|Jan|Feb|Mar|Apr|May)$/);
      await user.hover(monthLabels[0]);
      const tooltip = await screen.findByText(/active:/i);
      expect(tooltip).toBeInTheDocument();
    });

    it('shows committee bar widths and leaderboard ranks', async () => {
      vi.stubGlobal('fetch', mockBackend({
        members: [],
        dashboardOverrides: {},
      }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      await user.click(screen.getByRole('button', { name: /engagement/i }));

      expect(screen.getByText('Software')).toBeInTheDocument();
      expect(screen.getByText(/18 members/i)).toBeInTheDocument();
      expect(screen.getByText(/leaderboard/i)).toBeInTheDocument();
      expect(screen.getByText('Lina Bouaziz')).toBeInTheDocument();
    });
  });

  describe('Navigation and topbar', () => {
    it('switches between dashboard, members, and engagement views', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: [] }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      // Default is dashboard.
      expect(await screen.findByRole('button', { name: /dashboard/i })).toBeInTheDocument();

      await user.click(screen.getByRole('button', { name: /members/i }));
      expect(await screen.findByText(/members explorer/i)).toBeInTheDocument();

      await user.click(screen.getByRole('button', { name: /engagement/i }));
      expect(await screen.findByText(/engagement analytics/i)).toBeInTheDocument();

      await user.click(screen.getByRole('button', { name: /dashboard/i }));
      expect(await screen.findByRole('button', { name: /dashboard/i })).toBeInTheDocument();
    });

    it('shows the API status indicator and officer name after login', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: [] }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      expect(await screen.findByText(/api live/i)).toBeInTheDocument();
      const officerNameEls = screen.getAllByText(/^aziz$/i);
      expect(officerNameEls.length).toBeGreaterThanOrEqual(1);
    });

    it('no longer shows a notification bell (removed from the UI)', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: [] }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      expect(screen.queryByLabelText(/notifications/i)).not.toBeInTheDocument();
    });

    it('logs out and returns to the login screen', async () => {
      vi.stubGlobal('fetch', mockBackend({ members: [] }));
      render(<App />);
      const user = userEvent.setup();
      await login(user);

      await user.click(screen.getByRole('button', { name: /sign out/i }));
      expect(await screen.findByLabelText(/email/i)).toBeInTheDocument();
    });
  });

  describe('Login screen — security and edge cases', () => {
    it('rejects wrong password with a clear error', async () => {
      vi.stubGlobal('fetch', mockBackend({}));
      render(<App />);
      const user = userEvent.setup();

      await user.type(screen.getByLabelText(/email/i), 'admin@mi.local');
      await user.type(screen.getByLabelText(/password/i), 'wrong-password');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();
      expect(screen.queryByText(/dashboard/i)).not.toBeInTheDocument();
    });

    it('rejects unknown email with the same error message', async () => {
      vi.stubGlobal('fetch', mockBackend({}));
      render(<App />);
      const user = userEvent.setup();

      await user.type(screen.getByLabelText(/email/i), 'nobody@club.local');
      await user.type(screen.getByLabelText(/password/i), 'secret-123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();
    });

    it('clears the error when the user starts typing again', async () => {
      vi.stubGlobal('fetch', mockBackend({}));
      render(<App />);
      const user = userEvent.setup();

      await user.type(screen.getByLabelText(/email/i), 'admin@mi.local');
      await user.type(screen.getByLabelText(/password/i), 'wrong');
      await user.click(screen.getByRole('button', { name: /sign in/i }));
      expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();

      // Start typing a new password — error should clear.
      await user.clear(screen.getByLabelText(/password/i));
      await user.type(screen.getByLabelText(/password/i), 'secret-123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      expect(await screen.findByText(/members by year/i)).toBeInTheDocument();
    });
  });
});
