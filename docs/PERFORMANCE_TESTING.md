# Performance testing MemberInsight

The app is a single Render free-tier web service (FastAPI + served React SPA)
in front of a Neon Postgres free-tier database. Free tier realities to keep in
mind while interpreting numbers:

- **Cold start**: after ~15 min idle the service sleeps; the first request can
  take 30–60 s. Always warm the app (`GET /api/v1/health`) before measuring.
- **Shared CPU**: absolute numbers are noisy. Compare *relative* numbers
  (before/after a change), not against production SLOs.

---

## 1. Quick browser check (2 min) — Lighthouse

Chrome DevTools → **Lighthouse** tab → categories: Performance +
Accessibility → Analyze (on a logged-out tab for cold numbers, or logged in
with a throttled CPU for app-realistic numbers).

Do it three times and keep the median — first runs are dominated by caching.

What to look for in the report:

| Metric | Meaning | Our risk |
|---|---|---|
| LCP | time until the main content paints | bundle size (253 KB JS), cold start |
| TBT | main-thread blocked by JS | React re-rendering 100-row tables |
| CLS | layout shift | skeletons added in this commit reduce CLS |

Repeat with **Network = Fast 4G** and **CPU = 4× slowdown** to simulate a
laptop on wifi — that is the realistic officer profile.

## 2. API latency baseline — k6 (load test)

Install: `choco install k6` (or `winget install k6 --source winget`).

`perf/smoke.js` — 25 virtual users for 1 minute against the live API:

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE = 'https://memberinsight.onrender.com/api/v1';

export const options = {
  vus: 25,
  duration: '60s',
  thresholds: {
    http_req_duration: ['p(95)<1500'], // free tier: be generous
    http_req_failed: ['rate<0.02'],
  },
};

export function setup() {
  const res = http.post(`${BASE}/auth/login`, JSON.stringify({
    email: __ENV.EMAIL, password: __ENV.PASSWORD,
  }), { headers: { 'Content-Type': 'application/json' } });
  return { token: res.json('access_token') };
}

export default function (data) {
  const auth = { headers: { Authorization: `Bearer ${data.token}` } };
  check(http.get(`${BASE}/members/?limit=100`, auth), { 'members 200': (r) => r.status === 200 });
  check(http.get(`${BASE}/stats/dashboard`, auth), { 'dashboard 200': (r) => r.status === 200 });
  check(http.get(`${BASE}/events`, auth), { 'events 200': (r) => r.status === 200 });
  sleep(1);
}
```

Run:

```bash
k6 run -e EMAIL=arsalenkharrat@gmail.com -e PASSWORD=... perf/smoke.js
```

Read the output: `p(95)` is the number to track. On Render free + Neon free,
expect roughly **300–900 ms p95** for the members list and **0.5–2 s p95** for
the dashboard aggregation. If it jumps after a change, that change regressed
the API.

⚠️ Load-test the deployed app lightly (≤ 25 VU). Hammering a free tier wastes
your instance hours and can trigger rate limits. For heavy loads, point
`BASE` at a local `uvicorn src.api.main:app --port 8000` with a local Postgres.

## 3. Per-endpoint timing — which route is slow?

```bash
TOKEN=$(curl -s -X POST https://memberinsight.onrender.com/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"...","password":"..."}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

for p in "members/?limit=100" "stats/dashboard" "events" "engagement-vectors/segments"; do
  curl -s -o /dev/null -w "%{time_total}s  $p\n" \
    -H "Authorization: Bearer $TOKEN" "https://memberinsight.onrender.com/api/v1/$p"
done
```

Anything consistently > 1.5 s (warm) is a candidate for optimization:
usually the dashboard aggregation or the N+1-prone member list.

## 4. Frontend rendering — React Profiler

For the "UI feels slow with 100 members" class of issues (not network):

1. `npm run dev` in `src/frontend`, log in, open the Members view.
2. Chrome DevTools → **Performance** → record while typing in the search box
   and switching filters.
3. Look for long tasks in the **User Timing** lane — React commits taking
   > 50 ms mean a list should be memoized or paginated.

Quick wins if profiling flags re-renders:
- `React.memo` the member/event card components.
- Paginate or virtualize lists (100 rows is the threshold where DOM cost shows).

## 5. Database — Neon query stats

Neon dashboard → your project → **Queries** (or run in the SQL editor):

```sql
SELECT calls, mean_exec_time::int AS ms, rows, query
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
```

The slowest queries map 1:1 to CRUD functions — optimize those first
(indexes on `members.annee`, `event_participation.event_id` already exist
via FK; check `pg_stat_user_indexes` for unused ones).

## 6. A practical acceptance checklist

Before calling performance "good enough", verify:

- [ ] Cold start recovers: health → 200 within 60 s of waking.
- [ ] Warm `GET /members/?limit=100` p95 < 1 s from k6 (10 VU).
- [ ] Dashboard aggregate p95 < 2 s (10 VU).
- [ ] Lighthouse (Fast 4G, 4× CPU) Performance ≥ 70 on the login page.
- [ ] Every fetch shows themed loading UI (splash / skeletons / PageLoader) —
      no bare flash of empty content (covered by the Loading UI tests).
- [ ] Filtering while a previous filter request is in flight never freezes
      the UI (regression test exists from the profile-freeze fix).
