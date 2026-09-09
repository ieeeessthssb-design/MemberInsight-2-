# ADR-0003 — Authentification JWT auto-hébergée + RBAC officers

- **Statut :** Acceptée
- **Date :** 2026-09-05
- **Décideurs :** Équipe projet (validé avec le lead Sécu/Data Science)

## Contexte

Le cahier des charges exige une **authentification sécurisée réservée aux officers**
(sections 1, 2, 8 : « Accès réservé aux officers uniquement ») et propose deux options :
« JWT **ou** Supabase Auth ». La charte de projet inscrit explicitement JWT au Sprint 1
(« Chiffrement DB, JWT, RBAC ») et place l'API comme frontière de sécurité : « aucune donnée membre
ne quitte cette couche sans vérification du rôle (RBAC) » (UML, flux de données).

L'application ne dispose aujourd'hui d'**aucun** mécanisme d'authentification : tous les endpoints
membres/scores/stats sont publics. Il n'existe pas non plus de notion d'« officer » dans le schéma.

## Décision

1. **JWT auto-hébergé** (pas de Supabase) : la pile reste autonome (FastAPI + PostgreSQL), aucun
   service externe supplémentaire, conforme à la charte.
2. Nouvelle table **`officers`** : email unique, mot de passe haché (bcrypt/argon2), nom, rôle
   (`officer` / `admin`), dates de création/mise à jour — distincte de `members` (les officers
   sont des utilisateurs du dashboard, pas des membres gérés).
3. Routes `/api/v1/auth/*` : `register` (amorçage du premier officer via seed), `login` → JWT
   (expiration, `sub` = officer id), `me`.
4. **RBAC** via dépendance FastAPI `require_officer` appliquée à toutes les routes exposant des
   données membres : `/members*`, `/engagement-scores*`, `/stats*`, `/participations*`,
   `/travel-grants*`, export CSV. `/health`, `/auth/*` restent publics.
5. Frontend : vue Login, token stocké, header `Authorization: Bearer`, déconnexion, garde de route.

## Conséquences

- **Positives :** exigence de sécurité du cahier satisfaite ; périmètre d'accès clair et testable
  (matrice RBAC) ; indépendance vis-à-vis d'un fournisseur d'auth.
- **Négatives :** responsabilité de la sécurité côté applicatif (hachage, expiration, secret JWT
  en env) ; la gestion des officers (création/rotation) reste manuelle via seed ou register.
- **Risque :** secret JWT mal géré → mitigé par configuration via `.env` et validation en CI ;
  mots de passe → hachage fort obligatoire.

## Références

- `docs/cahier_de_charge.md` § 1, 2, 5, 8
- `docs/_charte_extract.txt` § 3, 4.1
- `docs/_ieee_extract.txt` § 2
- `docs/PLAN.md` — Phase B