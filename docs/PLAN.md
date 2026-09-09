# MemberInsight — Plan de fin de projet (Roadmap vers le livrable final)

> **Source des exigences :** `docs/cahier_de_charge.md` (transcription OCR du cahier des charges scan).
> **Décisions d'architecture :** `docs/adr/` (ADR-0001 → ADR-0005).
> **Vocabulaire :** `docs/glossary.md`.
>
> **Périmètre retenu :** MVP complet (fonctionnalités obligatoires du cahier des charges) + polish.
> Bonus (PDF auto, clustering, attrition, graphe réseau) **hors périmètre** — voir ADR-0004.

---

## État des lieux — fait vs. manquant

| # | Exigence (cahier des charges) | Statut | Réf. phase |
|---|---|---|---|
| 3.1 | KPI dashboard (total, actifs) + courbe d'évolution | ✅ Fait (endpoint `/api/v1/stats/dashboard` + UI) | — |
| 3.1 | Répartition par **année** et **spécialité** (camemberts/histo) | ❌ Manquant | C |
| 3.1 | **Top compétences** (histogramme) | ❌ Manquant | C |
| 3.2 | Fiche membre (nom, promo, spécialité, événements, certifs) | ⚠️ API partielle, **aucune UI** | D |
| 3.2 | **Score 0–10 selon le barème** | ❌ Scores aléatoires 0–100 aujourd'hui | A |
| 3.2 | **Recommandations** (certifications/formations) | ❌ Manquant | D |
| 3.3 | Recherche (nom, spécialité, année, compétence, niveau) | ❌ Manquant | E |
| 3.3 | Filtres combinables (ex. 2ᵉ année CS, score > 7/10) | ❌ Manquant | E |
| 3.3 | **Export CSV** du résultat filtré | ❌ Manquant | E |
| — | **Auth officers (JWT/RBAC)** | ❌ Aucun code d'auth | B |
| 7.3 | Notebooks Jupyter commentés | ❌ Aucun notebook | A.6 |
| 7.4 | Documentation technique (schéma BDD, endpoints) | ⚠️ Partiel (`src/api/README.md`) | F |
| 7.5 | Rapport de stage format PFE | ❌ À rédiger | F |
| 7.6 | Présentation de soutenance + démo | ❌ À préparer | F |
| 7.2 | Docker / démo locale + déploiement | ⚠️ Dockerfile existe, non validé | G |
| — | Suite de tests verte (2 échecs pré-existants) | ❌ 2 tests de génération échouent | A.1 |

---

## Phases (ordre d'exécution)

### Phase A — Moteur de scoring réel (0–10, barème) + notebooks

**Objectif :** remplacer les scores aléatoires 0–100 par le score 0–10 du barème, calculé par un
pipeline Python et **mis en cache dans PostgreSQL** (ADR-0001, ADR-0002).

- **A.1 — Corriger le générateur de données** (`src/datascience_partie/fake_data/generation.py`)
  - Seed aléatoire fixe (reproductibilité), cohérence des dates (certif ≥ date d'adhésion,
    participation alignée sur les dates d'événements) → **corrige les 2 tests pré-existants**
    (`tests/test_data_generation.py`).
  - Ne plus générer `engagement_scores.csv` aléatoirement : les scores seront produits par le pipeline.
- **A.2 — Créer `src/datascience_partie/scoring.py`** (moteur de scoring, fonctions pures testables)
  - Barème : participation **+1** / rôle comité **+2** / certif validée **+1,5** / candidature TG **+1** /
    ancienneté **+0,5 par semestre** (depuis `date_adhesion`) / inactivité > 3 mois **−1**.
  - Score borné **[0, 10]** ; `details` JSON (décomposition des points) ; `date_calcul` = timestamp du run.
  - CLI : `python -m src.datascience_partie.scoring` → lit les CSV bruts, écrit `engagement_scores.csv`.
- **A.3 — Historique des scores (schéma)** — l'UML exige un score dérivé **avec historique** :
  - Migration Alembic : `engagement_scores.id` (PK de substitution), `member_id` → FK + index unique
    (le dernier calcul par membre reste déterministe ; les anciens runs restent consultables).
  - `POST /api/v1/engagement-scores/recalculate[/{member_id}]` (déjà prévu dans `BACKEND_PLAN.md`)
    déclenche le pipeline via l'API et met à jour le cache.
- **A.4 — Revenir à l'échelle 0–10 dans l'endpoint stats** (`src/api/routes/stats.py`) :
  - `score_distribution` : bandes 0–2 / 2–4 / 4–6 / 6–8 / 8–10 ; `at_risk` = score **< 4**
    (exemple du cahier : « score > 7/10 » comme seuil haut).
  - Légende + seuils UI (`src/frontend/src/App.jsx`) alignés sur 0–10.
- **A.5 — Tests** : `tests/test_scoring.py` (barème unitaire : chaque règle, bornes, inactivité,
  seniority) + test d'intégration du recalcul via l'API.
- **A.6 — Notebooks (livrable 7.3)** : créer `notebooks/` commentés, exécutables :
  1. `01_chargement_et_nettoyage.ipynb` — ingestion, validation, qualité
  2. `02_scoring.ipynb` — barème, analyse de sensibilité, distribution des scores
  3. `03_analyse_exploratoire.ipynb` — répartition année/spécialité, top compétences, tendances

**Vérification :** `pytest tests/test_scoring.py tests/test_data_generation.py` verts ;
`python -m src.datascience_partie.scoring` puis API → scores 0–10 cohérents avec le barème.

---

### Phase B — Authentification officers (JWT + RBAC) *(ADR-0003)*

**Objectif :** accès réservé aux officers (exigence transversale du cahier, points 1, 2, 8).

- **B.1 — Table `officers`** : email (unique), password_hash (bcrypt/argon2), nom, rôle
  (`officer`/`admin`), dates. Migration Alembic.
- **B.2 — Routes `src/api/routes/auth.py`** :
  - `POST /api/v1/auth/register` (création du premier officer via seed, protégée ensuite)
  - `POST /api/v1/auth/login` → JWT (expiration, `sub` = officer id)
  - `GET /api/v1/auth/me` — profil du token courant
- **B.3 — Garde RBAC** (`src/api/dependencies.py`) : `get_current_user` + `require_officer` ;
  protéger `/members`, `/engagement-scores`, `/stats`, `/participations`, `/travel-grants`, export.
  Health + login/register restent publics.
- **B.4 — Frontend** : vue Login, stockage du token, wrapper fetch avec `Authorization: Bearer`,
  déconnexion, garde de route ; l'indicateur « API live » devient « API live · authentifié ».
- **B.5 — Tests** : `tests/test_auth.py` — login/register, 401 sans token, 403 pour non-officer,
  matrice RBAC sur chaque route protégée.

**Vérification :** sans token → 401 ; avec token officer → 200 ; UI redirige vers Login.

---

### Phase C — Graphiques manquants du dashboard (année, spécialité, compétences)

- **C.1 — Étendre `GET /api/v1/stats/dashboard`** (`src/api/routes/stats.py`) :
  - `members_by_year` (compte par année 1A–5A) → camembert
  - `members_by_specialite` (compte par spécialité) → histogramme
  - `top_skills` (top 10 compétences via `member_skills`) → histogramme
- **C.2 — UI** (`src/frontend/src/App.jsx`) : ajouter les 3 graphiques (Recharts), fallback mock
  si API hors-ligne ; réutiliser les composants existants.

**Vérification :** dashboard affiche les 3 graphiques avec les données réelles du seed.

---

### Phase D — Fiche membre + recommandations

- **D.1 — Agrégat profil** : `GET /api/v1/members/{id}/profile` (ou composition côté frontend des
  sous-routes existantes : skills, certifications, scores, participations) — promo, spécialité,
  événements suivis (avec dates/rôles), certifications, score actuel + historique.
- **D.2 — UI fiche membre** : vue détaillée au clic sur un membre (drawer ou page) avec ces blocs.
- **D.3 — Recommandations** : `GET /api/v1/members/{id}/recommendations` — règles métier simples :
  - aucune certification IEEE → suggérer certification selon la spécialité ;
  - peu de participations → suggérer les prochains événements ;
  - score < 4 → plan de réactivation (événements, comité) ;
  - retour : `[{type, message}]`.
- **D.4 — Tests** : règles de recommandation (cas certif manquante, inactif, actif engagé).

**Vérification :** fiche membre complète + recommandations cohérentes avec le profil.

---

### Phase E — Recherche, filtres combinables, export CSV

- **E.1 — Étendre `GET /api/v1/members`** : `q` (nom/prénom), `specialite`, `annee`, `skill`,
  `min_score`, `max_score`, `is_active` — combinables (ET), jointure sur engagement_scores pour les
  seuils, pagination conservée.
- **E.2 — Export** : `GET /api/v1/members/export` → CSV (mêmes filtres) via `StreamingResponse`
  (déclaré **avant** `/{member_id}`). En-têtes `Content-Disposition`.
- **E.3 — UI** : brancher la barre de recherche + filtres actuels (mock côté client) sur les params
  API ; bouton « Export CSV » (téléchargement blob). Exemple du cahier testé : 2ᵉ année CS, score > 7.
- **E.4 — Tests** : filtres unitaires + intégration, export CSV (en-têtes, lignes, filtres).

**Vérification :** `GET /members?annee=2&specialite=CS&min_score=7` → résultats exacts ; export
téléchargeable = même périmètre.

---

### Phase F — Livrables documentaires (7.4, 7.5, 7.6)

- **F.1 — Documentation technique** : compléter `src/api/README.md` — schéma BDD (tables + relations,
  y compris `officers` et l'historique de scores), liste complète des endpoints (méthode, params,
  auth requise).
- **F.2 — README racine** : quick-start Docker Compose (up → seed → frontend), structure du repo.
- **F.3 — Rapport PFE** (`docs/rapport/`) : squelette format PFE — contexte, méthodo Scrum, architecture,
  implémentation (scoring, auth, API, UI), difficultés, retours d'expérience, perspectives.
- **F.4 — Soutenance** : plan de présentation + script de démo live (parcours type : login →
  dashboard → recherche → fiche membre → export).

---

### Phase G — Docker : démo locale validée, puis décision de déploiement *(ADR-0005)*

- **G.1 — Valider `docker-compose.yml`** : API + PostgreSQL + frontend (build) ; corriger les
  écarts (volumes, healthchecks, variables d'env) ; documenter les étapes exactes dans le README.
- **G.2 — Smoke test conteneurisé** : seed → login → dashboard → recherche → export, tout dans Docker.
- **G.3 — Décision déploiement** : selon le volume du projet, évaluer un service gratuit
  (ex. Render pour l'API, Vercel/Netlify pour le frontend) — **à discuter ensemble après la démo locale**.

**Vérification :** `docker compose up` → application complète accessible en local.

---

### Phase H — QA finale

- **H.1** : suite complète verte (`pytest -q`), lint backend (flake8, 88 cols), lint + build frontend.
- **H.2** : smoke test E2E via proxy Vite (backend + frontend lancés).
- **H.3** : purge des artefacts temporaires (`docs/_cahier_page-*.png`, extraits bruts si obsolètes).

---

## Dépendances

```
A ──► B ──► C ──► D ──► E ──► F ──► H
       │
       └──────────► G (peut commencer dès B terminé)
```

- **A** d'abord : tout le reste (stats, UI, filtres score) dépend de l'échelle 0–10 et du cache PG.
- **B** avant D/E/G : profil, export et démo Docker exposent des données protégées.
- **C** peut être parallèle à B (aucune dépendance), mais l'UI du dashboard partage le fichier App.jsx
  avec les phases suivantes — à faire avant D/E pour limiter les conflits d'édition.

## Estimation indicative

| Phase | Effort |
|---|---|
| A — Scoring + notebooks | 2–3 j |
| B — Auth JWT + RBAC | 2 j |
| C — Graphiques | 0,5–1 j |
| D — Fiche + recommandations | 1–1,5 j |
| E — Recherche/filtres/export | 1–1,5 j |
| F — Docs, rapport, soutenance | 1,5–2 j |
| G — Docker + déploiement | 0,5–1 j |
| H — QA finale | 0,5 j |

**Total ≈ 9–12 jours ouvrés.** Les bonus (PDF auto, clustering, attrition, graphe) s'ajouteraient
+4–6 jours et restent optionnels (ADR-0004).