import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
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
} = {}) {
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
    if (url.includes('/members')) return jsonResponse(members);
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

describe('Member profile drawer (Phase D)', () => {
  const SARA = {
    id: 'm1',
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

  it('opens the drawer with live profile data when clicking a member', async () => {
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

    // Drawer renders every profile block from live data.
    expect(await screen.findByText('IEEE AI Certification')).toBeInTheDocument();
    expect(screen.getByText('Validated')).toBeInTheDocument();
    expect(screen.getByText('AI Workshop')).toBeInTheDocument();
    expect(screen.getByText('Attendee')).toBeInTheDocument();
    expect(screen.getByText('Score 7.4/10')).toBeInTheDocument();
    expect(
      screen.getByText(/upcoming events to join: hackathon/i)
    ).toBeInTheDocument();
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

  it('closes the drawer with the close button', async () => {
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
    expect(await screen.findByText('IEEE AI Certification')).toBeInTheDocument();

    await user.click(screen.getByTitle(/close profile/i));
    expect(
      screen.queryByText('IEEE AI Certification')
    ).not.toBeInTheDocument();
    // Back on the members list.
    expect(screen.getByText(/sara mansouri/i)).toBeInTheDocument();
  });
});
