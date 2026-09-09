# ADR-0005 — Déploiement : démo locale Docker validée d'abord, déploiement gratuit décidé ensuite

- **Statut :** Acceptée
- **Date :** 2026-09-05
- **Décideurs :** Équipe projet (validé avec le lead Sécu/Data Science)

## Contexte

Le livrable 7.2 du cahier des charges autorise : « Dashboard web déployé (Vercel/Render) **ou**
démo locale documentée ». L'équipe a choisi de **valider la démo locale (Docker Compose) en
premier**, puis de décider d'un éventuel déploiement sur un service gratuit **en fonction de la
taille du projet** (discussion à part entière, non tranchée aujourd'hui).

Un `Dockerfile` et un `docker-compose.yml` existent mais n'ont pas encore été validés de bout en bout.

## Décision

1. **Primaire :** démo locale **Docker Compose** (API FastAPI + PostgreSQL + frontend build),
   validée par un smoke test complet (seed → login → dashboard → recherche → export), documentée
   pas à pas dans le README racine.
2. **Secondaire (après validation locale) :** évaluer un déploiement sur un service gratuit
   (ex. Render pour l'API, Vercel/Netlify pour le frontend) en fonction du volume réel du projet
   (taille de l'image, ressources, budget de données). La décision finale fait l'objet d'une
   mise à jour de cette ADR.
3. Aucun compte/service externe n'est créé avant cette évaluation.

## Conséquences

- **Positives :** zéro dépendance externe pour terminer le projet ; la démo Docker est
  reproductible (critère « qualité du code et reproductibilité », 20 %) ; migration vers un
  hébergement facilitée par la conteneurisation.
- **Négatives :** pas de démo en ligne pour la soutenance (la démo locale reste acceptable selon
  le cahier des charges) ; le déploiement réel, s'il est décidé, ajoute du travail de config CI/env.
- **Risque :** Docker non fonctionnel sur la machine de démo → mitigé par la validation G.1/G.2
  et la documentation des prérequis.

## Références

- `docs/cahier_de_charge.md` § 7.2
- `docs/PLAN.md` — Phase G