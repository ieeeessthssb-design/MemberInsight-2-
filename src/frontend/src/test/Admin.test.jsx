import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';

function jsonResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

const OFFICER = { id: 'o1', email: 'admin', nom: 'Admin', role: 'super_admin' };

// Mock backend covering the auth flow + super-admin endpoints.
function adminBackend({ role = 'super_admin' } = {}) {
  const officer = { ...OFFICER, role };
  const state = {
    requests: [
      { id: 'req-1', email: 'applicant@ieee.org', nom: 'Applicant', prenom: 'Pending', status: 'pending', created_at: '2026-09-01T10:00:00', decided_at: null },
      { id: 'req-2', email: 'accepted@ieee.org', nom: 'Accepted', prenom: 'One', status: 'accepted', created_at: '2026-08-01T10:00:00', decided_at: '2026-08-02T10:00:00' },
      { id: 'req-3', email: 'rejected@ieee.org', nom: 'Rejected', prenom: 'One', status: 'rejected', created_at: '2026-08-03T10:00:00', decided_at: '2026-08-04T10:00:00' },
    ],
    logs: [
      { id: 1, officer_email: 'admin', action: 'login', target: null, detail: null, created_at: '2026-09-07T08:00:00' },
      { id: 2, officer_email: 'applicant@ieee.org', action: 'registration.submitted', target: 'registration:req-1', detail: 'Pending Applicant', created_at: '2026-09-06T09:00:00' },
    ],
    specialties: [{ id: 1, nom: 'AI' }, { id: 2, nom: 'CyberSecurity' }],
    skills: [{ id: 1, nom: 'Python' }, { id: 2, nom: 'React' }],
    members: [],
    scores: [],
  };
  const calls = [];
  const fn = vi.fn(async (url, opts = {}) => {
    const method = opts.method || 'GET';
    const auth = opts.headers?.Authorization || '';
    calls.push({ method, url, body: opts.body ? JSON.parse(opts.body) : null });

    if (url.includes('/auth/login')) {
      const body = JSON.parse(opts.body || '{}');
      if (body.email === 'admin' && body.password === 'admin') {
        return jsonResponse({ access_token: 'tok-123', token_type: 'bearer' });
      }
      return jsonResponse({ detail: 'Invalid email or password' }, 401);
    }
    if (url.includes('/auth/me')) {
      if (auth === 'Bearer tok-123') return jsonResponse(officer);
      return jsonResponse({ detail: 'Invalid token' }, 401);
    }
    if (url.includes('/auth/logout')) return jsonResponse({ detail: 'logged out' });
    if (url.includes('/auth/apply')) {
      const body = JSON.parse(opts.body || '{}');
      if (!body.email || !body.email.includes('@')) return jsonResponse({ detail: 'invalid email' }, 422);
      if (state.requests.some((r) => r.email === body.email)) return jsonResponse({ detail: 'Email already registered or pending' }, 409);
      const req = { id: `req-${state.requests.length + 1}`, email: body.email, nom: body.nom, prenom: body.prenom, status: 'pending', created_at: new Date().toISOString(), decided_at: null };
      state.requests.push(req);
      return jsonResponse(req, 201);
    }
    if (url.includes('/admin/registrations') && method === 'POST' && url.includes('/decision')) {
      const id = url.split('/registrations/')[1].split('/decision')[0];
      const req = state.requests.find((r) => r.id === id);
      if (!req) return jsonResponse({ detail: 'not found' }, 404);
      if (req.status !== 'pending') return jsonResponse({ detail: `Request already ${req.status}` }, 409);
      req.status = JSON.parse(opts.body).decision === 'accept' ? 'accepted' : 'rejected';
      req.decided_at = new Date().toISOString();
      return jsonResponse(req);
    }
    if (url.includes('/admin/registrations')) {
      return jsonResponse(state.requests);
    }
    if (url.includes('/admin/audit')) return jsonResponse(state.logs);
    if ((url.includes('/reference/specialties') || url.includes('/admin/specialties')) && method === 'GET') {
      return jsonResponse(state.specialties);
    }
    if (url.includes('/admin/specialties') && method === 'POST') {
      const body = JSON.parse(opts.body);
      if (state.specialties.some((s) => s.nom === body.nom)) return jsonResponse({ detail: 'Specialty already exists' }, 409);
      const row = { id: state.specialties.length + 100, nom: body.nom };
      state.specialties.push(row);
      return jsonResponse(row, 201);
    }
    if (url.includes('/admin/specialties') && method === 'DELETE') {
      const id = Number(url.split('/').pop());
      state.specialties = state.specialties.filter((s) => s.id !== id);
      return new Response(null, { status: 204 });
    }
    if (url.includes('/skills') && method === 'POST') {
      const body = JSON.parse(opts.body);
      if (state.skills.some((s) => s.nom === body.nom)) return jsonResponse({ detail: 'Skill already exists' }, 409);
      const row = { id: state.skills.length + 100, nom: body.nom };
      state.skills.push(row);
      return jsonResponse(row, 201);
    }
    if (url.includes('/skills') && method === 'DELETE') {
      const id = Number(url.split('/').pop());
      state.skills = state.skills.filter((s) => s.id !== id);
      return new Response(null, { status: 204 });
    }
    if (url.includes('/members/export')) return new Response('id,nom\n', { status: 200, headers: { 'Content-Type': 'text/csv' } });
    if (url.includes('/members')) return jsonResponse(state.members);
    if (url.includes('/engagement-scores')) return jsonResponse(state.scores);
    if (url.includes('/stats/dashboard')) {
      return jsonResponse({
        kpis: { total_members: 0, active_members: 0, inactive_members: 0, scored_members: 0, avg_engagement: null, at_risk_members: 0 },
        member_growth: [], monthly_trend: [], score_distribution: [],
        heatmap: { days: [], week_starts: [], counts: [] }, top_members: [],
        members_by_year: [], members_by_specialite: [], top_skills: [],
      });
    }
    return jsonResponse({ detail: 'not found' }, 404);
  });
  fn.state = state;
  fn.calls = calls;
  return fn;
}

async function login(user) {
  await user.type(screen.getByLabelText(/email/i), 'admin');
  await user.type(screen.getByLabelText(/password/i), 'admin');
  await user.click(screen.getByRole('button', { name: /sign in/i }));
}

beforeEach(() => {
  localStorage.clear();
  window.location.hash = '';
  window.confirm = () => true;
  window.alert = () => {};
});

describe('Public access-application flow', () => {
  it('shows the Request access option on the login screen', async () => {
    vi.stubGlobal('fetch', adminBackend());
    render(<App />);
    expect(screen.getByRole('button', { name: /request access/i })).toBeInTheDocument();
  });

  it('submits an application and lands on the waiting page', async () => {
    const fetchMock = adminBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /request access/i }));

    await user.type(screen.getByPlaceholderText('Sara'), 'New');
    await user.type(screen.getByPlaceholderText('Mansouri'), 'Officer');
    await user.type(screen.getByPlaceholderText('you@ieee.org'), 'new.officer@ieee.org');
    await user.type(screen.getByPlaceholderText('••••••••'), 'strong-pass-123');
    await user.click(screen.getByRole('button', { name: /send application/i }));

    expect(await screen.findByTestId('waiting-page')).toBeInTheDocument();
    expect(screen.getByTestId('apply-status')).toHaveTextContent('pending');
    expect(fetchMock.state.requests.some((r) => r.email === 'new.officer@ieee.org')).toBe(true);
  });

  it('shows the server error when the email is already pending', async () => {
    vi.stubGlobal('fetch', adminBackend());
    render(<App />);
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: /request access/i }));

    await user.type(screen.getByPlaceholderText('Sara'), 'Dup');
    await user.type(screen.getByPlaceholderText('Mansouri'), 'Email');
    await user.type(screen.getByPlaceholderText('you@ieee.org'), 'applicant@ieee.org');
    await user.type(screen.getByPlaceholderText('••••••••'), 'strong-pass-123');
    await user.click(screen.getByRole('button', { name: /send application/i }));

    expect(await screen.findByText(/already registered or pending/i)).toBeInTheDocument();
  });
});

describe('Super-admin pages', () => {
  it('lists pending registrations and accepts one', async () => {
    const fetchMock = adminBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);

    await user.click(await screen.findByRole('button', { name: 'Registrations' }));
    expect(await screen.findByTestId('registrations-page')).toBeInTheDocument();
    expect(screen.getByText(/applicant@ieee\.org/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^accept$/i }));
    // The accepted request leaves the default 'pending' filter view.
    await waitFor(() => expect(screen.queryByText(/applicant@ieee\.org/i)).not.toBeInTheDocument());
    expect(fetchMock.state.requests.find((r) => r.id === 'req-1').status).toBe('accepted');

    // Switching to 'all' shows it again with the accepted badge.
    await user.click(screen.getByRole('button', { name: /^all$/i }));
    expect(await screen.findByText(/applicant@ieee\.org/i)).toBeInTheDocument();
  });

  it('rejects a pending registration', async () => {
    const fetchMock = adminBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);

    await user.click(await screen.findByRole('button', { name: 'Registrations' }));
    await user.click(await screen.findByRole('button', { name: /^reject$/i }));
    expect(fetchMock.state.requests.find((r) => r.id === 'req-1').status).toBe('rejected');
  });

  it('shows the audit log and filters by action', async () => {
    const fetchMock = adminBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);

    await user.click(await screen.findByRole('button', { name: 'Activity Log' }));
    expect(await screen.findByTestId('audit-page')).toBeInTheDocument();
    expect(screen.getByText('login')).toBeInTheDocument();
    expect(screen.getByText('registration.submitted')).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText(/login, logout/i), 'login');
    await user.click(screen.getByRole('button', { name: /apply filters/i }));
    // The mock ignores filtering server-side; the request was issued with the param.
    expect(fetchMock.calls.some((c) => c.url.includes('action=login'))).toBe(true);
  });

  it('manages predefined specialties (add + delete)', async () => {
    const fetchMock = adminBackend();
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    const user = userEvent.setup();
    await login(user);

    await user.click(await screen.findByRole('button', { name: 'Predefined Data' }));
    expect(await screen.findByTestId('predefined-page')).toBeInTheDocument();
    expect(await screen.findByText('AI')).toBeInTheDocument();

    await user.type(screen.getAllByPlaceholderText(/e\.g\./i)[0], 'DevOps');
    await user.click(screen.getAllByRole('button', { name: /add/i })[0]);
    expect(fetchMock.state.specialties.some((s) => s.nom === 'DevOps')).toBe(true);

    await user.click(screen.getByLabelText('Delete DevOps'));
    // Confirm in the custom dialog (replaces native window.confirm).
    await user.click(await screen.findByRole('button', { name: 'Delete' }));
    expect(fetchMock.state.specialties.some((s) => s.nom === 'DevOps')).toBe(false);
  });

  it('regular officers never see the admin sidebar section', async () => {
    vi.stubGlobal('fetch', adminBackend({ role: 'officer' }));
    render(<App />);
    const user = userEvent.setup();
    await login(user);

    expect(await screen.findByRole('button', { name: 'Dashboard' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Registrations' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Activity Log' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Predefined Data' })).not.toBeInTheDocument();
  });
});
