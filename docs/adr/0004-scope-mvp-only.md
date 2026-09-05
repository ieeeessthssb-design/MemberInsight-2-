# ADR-0004 — Périmètre : MVP obligatoire uniquement (bonus reportés)

- **Statut :** Acceptée
- **Date :** 2026-09-05
- **Décideurs :** Équipe projet (validé avec le lead Sécu/Data Science)

## Contexte

Le cahier des charges distingue le **MVP — fonctionnalités obligatoires** (dashboard, fiche membre,
score 0–10, recommandations, recherche/filtres, export CSV, auth officers) des **bonus** « si temps
disponible » (rapports PDF automatiques, graphe de réseau, prédiction d'attrition, clustering
k-means). L'objectif est de **terminer le projet** : les critères d'évaluation pondèrent l'analyse
(25 %), la qualité des visualisations/interface (25 %), le code (20 %), le rapport (15 %) et la
soutenance (15 %) — aucune fonctionnalité bonus n'est requise.

## Décision

1. Le périmètre de fin de projet est : **toutes les fonctionnalités obligatoires du MVP**, complètes
   et polies, plus les livrables documentaires (notebooks, doc technique, rapport PFE, soutenance).
2. Les fonctionnalités bonus (PDF automatiques, réseau, attrition, clustering) sont **reportées**
   — réévaluées uniquement si le MVP et les livrables sont terminés et validés.
3. Le barème de scoring (ADR-0001) et le pipeline (ADR-0002) restent simples et conformes : aucune
   complexité ML n'est introduite dans le périmètre obligatoire.

## Conséquences

- **Positives :** objectif atteignable et vérifiable (chaque exigence obligatoire a une phase, une
  implémentation et des tests) ; qualité et finition prioritaires sur la quantité de fonctionnalités ;
  alignement avec la pondération des critères d'évaluation.
- **Négatives :** les bonus ne seront probablement pas dans la démo de soutenance ; le rapport PFE
  devra les mentionner comme perspectives.
- **Risque :** tentation de glisser du périmètre → toute demande bonus passe par une réévaluation
  explicite de cette ADR.

## Références

- `docs/cahier_de_charge.md` § 3, 8
- `docs/PLAN.md` — phases A à H