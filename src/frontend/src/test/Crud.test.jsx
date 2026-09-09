import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, within } from '@testing-library/react';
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

describe('CRUD pages — add member, add event + participants, member & event detail', () => {
  const SARA = {
    id: 'm1',
    slug: 'm1-sara-mansouri',
    prenom: 'Sara',
    nom: 'Mansouri',
    email: 'sara@test.com',
    specialite: 'AI',
    annee: '2A',
    is_active: true,
  };

  const PROFILE = {
    id: 'm1',
    prenom: 'Sara',
    nom: 'Mansouri',
    email: 'sara@test.com',
    annee: '2A',
    specialite: 'AI',
    date_adhesion: '2025-01-15',
    is_active: true,
    photo: null,
    skills: ['Python'],
    certifications: [{ id: 11, nom: 'IEEE AI Certification', date_obtention: '2025-06-01', validee: true }],
    participations: [{ event_id: 5, event_title: 'AI Workshop', event_type: 'Workshop', role: 'Participant', date: '2026-07-01T00:00:00' }],
    current_score: 7.4,
    score_history: [{ score: 7.4, date_calcul: '2026-08-01T10:00:00' }],
  };

  const EVENTS = [
    { id: 5, slug: 'ai-workshop-5', titre: 'AI Workshop', date: '2026-07-01', type: 'Workshop' },
    { id: 6, slug: 'ieee-day-6', titre: 'IEEE Day', date: '2026-10-01', type: 'Conference' },
  ];

  const SKILLS = [
    { id: 1, nom: 'Python' },
    { id: 2, nom: 'React' },
  ];

  // Mock backend with mutable in-memory CRUD state.
  function crudBackend() {
    const state = {
      members: [SARA],
      events: [...EVENTS],
      skills: [...SKILLS],
      profile: { ...PROFILE },
      memberSkills: { m1: [1] },
      participants: { 5: ['m1'], 6: [] },
    };
    const calls = [];
    const fn = vi.fn(async (url, opts = {}) => {
      const method = opts.method || 'GET';
      const auth = opts.headers?.Authorization || '';
      calls.push({ method, url, body: opts.body ? JSON.parse(opts.body) : null });
      if (url.includes('/auth/login')) return jsonResponse({ access_token: 'tok-123', token_type: 'bearer' });
      if (url.includes('/auth/me')) {
        if (auth === 'Bearer tok-123') return jsonResponse(OFFICER);
        return jsonResponse({ detail: 'nope' }, 401);
      }
      if (auth !== 'Bearer tok-123') return jsonResponse({ detail: 'Not authenticated' }, 401);
      if (url.includes('/recommendations')) return jsonResponse([]);
      if (url.includes('/profile')) return jsonResponse(state.profile);
      if (url.includes('/members/export')) {
        return new Response('id,nom\n', { status: 200, headers: { 'Content-Type': 'text/csv' } });
      }
      if (url.includes('/members/by-slug/')) {
        const slug = url.split('/by-slug/')[1];
        const m = state.members.find((x) => x.slug === slug);
        return m ? jsonResponse(m) : jsonResponse({ detail: 'member not found' }, 404);
      }
      if (url.includes('/events/by-slug/')) {
        const slug = url.split('/by-slug/')[1];
        const ev = state.events.find((x) => x.slug === slug);
        return ev ? jsonResponse(ev) : jsonResponse({ detail: 'event not found' }, 404);
      }
      if (url.includes('/skills')) return jsonResponse(state.skills);
      if (url.includes('/participations')) {
        if (method === 'POST') {
          const body = JSON.parse(opts.body);
          const memberMatch = url.match(/members\/([^/]+)/);
          state.participants[body.event_id] = [...(state.participants[body.event_id] || []), body.member_id || memberMatch[1]];
          return jsonResponse({ ...body }, 201);
        }
        if (method === 'DELETE') {
          const segs = url.split('/');
          const eventId = Number(segs[segs.length - 1]);
          const memberId = segs[segs.indexOf('members') + 1];
          state.participants[eventId] = (state.participants[eventId] || []).filter((id) => id !== memberId);
          return new Response(null, { status: 204 });
        }
      }
      if (/\/events\/\d+\/participants/.test(url)) {
        const eventId = Number(url.match(/\/events\/(\d+)\/participants/)[1]);
        const rows = (state.participants[eventId] || []).map((mid) => ({
          member_id: mid,
          event_id: eventId,
          role: 'Participant',
          date: '2026-07-01T10:00:00',
        }));
        return jsonResponse(rows);
      }
      if (url.includes('/events')) {
        if (method === 'POST') {
          const body = JSON.parse(opts.body);
          const ev = { id: Math.max(0, ...state.events.map((e) => e.id)) + 1, slug: `event-${Math.max(0, ...state.events.map((e) => e.id)) + 1}`, ...body };
          state.events.push(ev);
          state.participants[ev.id] = [];
          return jsonResponse(ev, 201);
        }
        return jsonResponse(state.events);
      }
      if (url.includes('/certifications')) {
        if (method === 'POST') {
          const body = JSON.parse(opts.body);
          state.profile = { ...state.profile, certifications: [...state.profile.certifications, { id: 99, nom: body.nom, date_obtention: body.date_obtention, validee: body.validee }] };
          return jsonResponse({ id: 99, ...body }, 201);
        }
        if (method === 'DELETE') {
          const id = Number(url.split('/').pop());
          state.profile = { ...state.profile, certifications: state.profile.certifications.filter((c) => c.id !== id) };
          return new Response(null, { status: 204 });
        }
      }
      if (url.includes('/engagement-scores')) return jsonResponse([]);
      if (url.includes('/stats/dashboard')) {
        return jsonResponse({
          kpis: { total_members: state.members.length, active_members: state.members.length, inactive_members: 0, scored_members: 0, avg_engagement: null, at_risk_members: 0 },
          member_growth: [], monthly_trend: [], score_distribution: [],
          heatmap: { days: [], week_starts: [], counts: [] }, top_members: [],
          members_by_year: [], members_by_specialite: [], top_skills: [],
        });
      }
      if (url.includes('/members')) {
        if (method === 'POST') {
          const body = JSON.parse(opts.body);
          state.members.push({ ...body, id: 'm-new', slug: `mnew-${body.prenom}-${body.nom}`.toLowerCase() });
          return jsonResponse({ ...body, id: 'm-new' }, 201);
        }
        if (method === 'DELETE') {
          state.members = state.members.filter((m) => m.id !== url.split('/').pop());
          return new Response(null, { status: 204 });
        }
        const urlObj = new URL(url, 'http://test');
        const search = (urlObj.searchParams.get('search') || '').toLowerCase();
        const filtered = !search
          ? state.members
          : state.members.filter((m) =>
              m.prenom.toLowerCase().includes(search)
              || m.nom.toLowerCase().includes(search)
              || (m.email || '').toLowerCase().includes(search));
        return jsonResponse(filtered);
      }
      return jsonResponse({ detail: 'not found' }, 404);
    });
    fn.state = state;
    fn.calls = calls;
    return fn;
  }

  async function login(user) {
    await user.type(screen.getByLabelText(/email/i), 'admin@mi.local');
    await user.type(screen.getByLabelText(/password/i), 'secret-123');
    await user.click(screen.getByRole('button', { name: /sign in/i }));
  }

  async function gotoMembers(user) {
    await user.click(await screen.findByRole('button', { name: 'Members' }));
  }

  async function gotoEvents(user) {
    await user.click(await screen.findByRole('button', { name: 'Events' }));
  }

  beforeEach(() => {
    localStorage.clear();
    window.location.hash = '';
  });

  it('navigates to the Add Member page, submits, and shows the new member', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByRole('button', { name: /add member/i }));
    expect(screen.getByText(/register a new ieee essths member/i)).toBeInTheDocument();

    const form = document.querySelector('form');
    await user.type(within(form).getByPlaceholderText('Sara'), 'Lina');
    await user.type(within(form).getByPlaceholderText('Mansouri'), 'Haddad');
    await user.type(within(form).getByPlaceholderText('sara@ieee.org'), 'lina@club.io');
    await user.type(form.querySelector('input[name="date_adhesion"]'), '2026-01-15');
    await user.click(screen.getByRole('button', { name: /save member/i }));

    const post = fetchMock.calls.find((c) => c.method === 'POST' && c.url.includes('/api/v1/members'));
    expect(post).toBeTruthy();
    expect(post.body).toMatchObject({ prenom: 'Lina', nom: 'Haddad', email: 'lina@club.io', annee: '1A' });

    // Back to the members list with the new member visible.
    expect(await screen.findByText(/members explorer/i)).toBeInTheDocument();
    expect(screen.getByText(/lina haddad/i)).toBeInTheDocument();
  });

  it('creates a member WITH a photo — data URI must reach the POST body intact', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByRole('button', { name: /add member/i }));
    const form = document.querySelector('form');
    await user.type(within(form).getByPlaceholderText('Sara'), 'Photo');
    await user.type(within(form).getByPlaceholderText('Mansouri'), 'Tester');
    await user.type(within(form).getByPlaceholderText('sara@ieee.org'), 'photo.tester@club.io');
    await user.type(form.querySelector('input[name="date_adhesion"]'), '2026-01-15');

    // Attach a large fake image through the hidden file input.
    // (FileReader re-encodes the file's bytes, so we assert shape + size,
    // not an exact string — the regression we guard against is truncation.)
    const bigContent = 'iVBORw0KGgo'.repeat(5000); // ~55 KB of image bytes
    const file = new File([bigContent], 'portrait.png', { type: 'image/png' });
    const input = document.querySelector('input[data-testid="photo-input"]');
    await user.upload(input, file);
    expect(await screen.findByAltText('Preview')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /save member/i }));

    const post = fetchMock.calls.find((c) => c.method === 'POST' && c.url.includes('/api/v1/members'));
    expect(post).toBeTruthy();
    expect(post.body.prenom).toBe('Photo');
    expect(post.body.photo).toMatch(/^data:image\/png;base64,/);
    expect(post.body.photo.length).toBeGreaterThan(50_000);

    expect(await screen.findByText(/members explorer/i)).toBeInTheDocument();
    expect(screen.getByText(/photo tester/i)).toBeInTheDocument();
  });

  it('creates a member WITHOUT a photo — photo field stays null and creation succeeds', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByRole('button', { name: /add member/i }));
    const form = document.querySelector('form');
    await user.type(within(form).getByPlaceholderText('Sara'), 'Plain');
    await user.type(within(form).getByPlaceholderText('Mansouri'), 'NoPhoto');
    await user.type(within(form).getByPlaceholderText('sara@ieee.org'), 'nophoto@club.io');
    await user.type(form.querySelector('input[name="date_adhesion"]'), '2026-01-15');
    await user.click(screen.getByRole('button', { name: /save member/i }));

    const post = fetchMock.calls.find((c) => c.method === 'POST' && c.url.includes('/api/v1/members'));
    expect(post).toBeTruthy();
    expect(post.body.photo).toBeFalsy();

    expect(await screen.findByText(/members explorer/i)).toBeInTheDocument();
    expect(screen.getByText(/plain nophoto/i)).toBeInTheDocument();
  });

  it('shows a server error on the Add Member page when the email already exists', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByRole('button', { name: /add member/i }));
    const form = document.querySelector('form');
    await user.type(within(form).getByPlaceholderText('Sara'), 'Dup');
    await user.type(within(form).getByPlaceholderText('Mansouri'), 'Email');
    await user.type(within(form).getByPlaceholderText('sara@ieee.org'), 'sara@test.com');
    await user.type(form.querySelector('input[name="date_adhesion"]'), '2026-01-15');

    fetchMock.mockImplementationOnce(async (url, opts = {}) => {
      if (url.includes('/api/v1/members') && opts.method === 'POST') {
        return jsonResponse({ detail: 'A member with this email already exists' }, 400);
      }
      return fetchMock(url, opts);
    });

    await user.click(screen.getByRole('button', { name: /save member/i }));
    expect(await screen.findByText(/already exists/i)).toBeInTheDocument();
    // Still on the Add Member page.
    expect(screen.getByText(/register a new ieee essths member/i)).toBeInTheDocument();
  });

  it('creates an event with checked-in participants from the Add Event page', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByRole('button', { name: /add event/i }));
    expect(screen.getByText(/create an event and check in participants/i)).toBeInTheDocument();

    // Search filters the member pool.
    await user.type(screen.getByTestId('participant-search'), 'sara');
    const poolButton = await screen.findByRole('button', { name: /sara mansouri/i });
    await user.click(poolButton);
    expect(screen.getByText('1 checked in')).toBeInTheDocument();

    const form = document.querySelector('form');
    await user.type(within(form).getByPlaceholderText('IEEE Day 2026'), 'Robotics Bootcamp');
    await user.type(form.querySelector('input[name="date"]'), '2026-11-20');
    await user.click(screen.getByRole('button', { name: /save event/i }));

    // Event created + participation for the checked-in member.
    const evPost = fetchMock.calls.find((c) => c.method === 'POST' && c.url.includes('/api/v1/events'));
    expect(evPost).toBeTruthy();
    expect(evPost.body).toMatchObject({ titre: 'Robotics Bootcamp', type: 'Workshop' });
    const partPost = fetchMock.calls.find((c) => c.method === 'POST' && c.url.includes('/participations/members/'));
    expect(partPost).toBeTruthy();
    expect(partPost.body).toMatchObject({ event_id: 7, role: 'Participant' });

    // Back to the Events list (the Add Event flow navigates there).
    expect(await screen.findByText(/all ieee essths branch events/i)).toBeInTheDocument();
  });

  it('shows the event detail page with an attendees tab and check-in flow', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoEvents(user);

    // Open the AI Workshop event detail.
    await user.click(await screen.findByText('AI Workshop'));
    expect(screen.getByText(/information/i)).toBeInTheDocument();
    expect(screen.getByText(/attendees \(1\)/i)).toBeInTheDocument();

    // Attendees tab shows the checked-in member as a flexbox card.
    await user.click(screen.getByRole('button', { name: /attendees \(1\)/i }));
    expect(screen.getByText(/sara mansouri/i)).toBeInTheDocument();

    // Check in flow: the only member (Sara) is already checked in.
    expect(screen.getByText(/everyone is already checked in/i)).toBeInTheDocument();

    // Remove the attendee.
    await user.click(screen.getByRole('button', { name: /remove sara mansouri/i }));
    expect(await screen.findByText(/no members checked in yet/i)).toBeInTheDocument();
  });

  it('opens the member detail page, edits info, and saves', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByText(/sara mansouri/i));
    expect(await screen.findByText('Certifications (1)')).toBeInTheDocument();

    // Edit the first name and save.
    const form = document.querySelector('form');
    const prenomInput = form.querySelector('input[name="prenom"]');
    await user.clear(prenomInput);
    await user.type(prenomInput, 'Sarah');
    await user.click(screen.getByRole('button', { name: /save changes/i }));

    const put = fetchMock.calls.find((c) => c.method === 'PUT' && c.url.includes('/api/v1/members/m1'));
    expect(put).toBeTruthy();
    expect(put.body).toMatchObject({ prenom: 'Sarah' });
  });

  it('adds and removes skills on the member detail page', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByText(/sara mansouri/i));
    expect(await screen.findByText('Skills (1)')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /skills \(1\)/i }));
    const select = screen.getByTestId('skill-select');
    await user.selectOptions(select, 'React');
    await user.click(screen.getByRole('button', { name: /add skill/i }));

    const post = fetchMock.calls.find((c) => c.method === 'POST' && c.url.includes('/skills/2'));
    expect(post).toBeTruthy();
  });

  it('adds and deletes certifications on the member detail page', async () => {
    const fetchMock = crudBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);
    await gotoMembers(user);

    await user.click(await screen.findByText(/sara mansouri/i));
    await user.click(await screen.findByRole('button', { name: /certifications \(1\)/i }));

    // Add a certification.
    await user.type(screen.getByPlaceholderText('IEEE Cloud Computing'), 'IEEE Cloud Practitioner');
    await user.type(document.querySelector('input[name="date_obtention"]'), '2026-09-01');
    await user.click(screen.getByRole('button', { name: /add certification/i }));

    const post = fetchMock.calls.find((c) => c.method === 'POST' && c.url.includes('/certifications'));
    expect(post).toBeTruthy();
    expect(post.body).toMatchObject({ nom: 'IEEE Cloud Practitioner', member_id: 'm1' });

    // Delete the original one, confirming in the custom dialog.
    await user.click(screen.getByRole('button', { name: /delete certification ieee ai certification/i }));
    await user.click(await screen.findByRole('button', { name: 'Delete' }));
    expect(fetchMock.calls.some((c) => c.method === 'DELETE' && c.url.includes('/certifications/11'))).toBe(true);
  });
});
