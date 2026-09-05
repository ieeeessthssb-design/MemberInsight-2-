# ADR-0002 — Pipeline de scoring Python → cache PostgreSQL (avec historique)

- **Statut :** Acceptée
- **Date :** 2026-09-05
- **Décideurs :** Équipe projet (validé avec le lead Sécu/Data Science)

## Contexte

Le document UML (`docs/_ieee_extract.txt`) spécifie l'architecture du scoring :
« Le score d'engagement est calculé côté Python (notebooks / job planifié), puis mis en cache dans
PostgreSQL — il n'est jamais recalculé à la volée sur chaque requête API. » Il précise aussi que
`EngagementScore` est une **entité dérivée** (jamais saisie) « ce qui permet de conserver un
historique des scores dans le temps » (attribut `date_calcul`).

L'implémentation actuelle charge un CSV de scores pré-générés sans pipeline de calcul, et la table
`engagement_scores` a `member_id` comme **clé primaire** (une seule ligne par membre, donc aucun
historique possible).

## Décision

1. Le score est calculé par un **pipeline Python** (`src/datascience_partie/scoring.py` + notebooks),
   à partir des données brutes (participations, certifications, candidatures Travel Grant,
   `date_adhesion`), selon le barème (ADR-0001).
2. Le pipeline **écrit le résultat dans PostgreSQL** (cache). L'API ne fait que **lire** ce cache —
   aucune logique de scoring dans la couche API ni dans React.
3. Le recalcul est déclenché par : (a) CLI `python -m src.datascience_partie.scoring` /
   notebook, (b) `POST /api/v1/engagement-scores/recalculate[/{member_id}]` après une modification
   des données sources.
4. La table `engagement_scores` évolue pour supporter l'historique : **clé primaire de
   substitution `id`**, `member_id` devient FK avec index unique (dernier calcul déterministe par
   membre, anciens calculs conservés avec leur `date_calcul`).

## Conséquences

- **Positives :** conforme à l'architecture documentée ; filtrage instantané (le score est
  pré-calculé) ; historique des scores dans le temps (courbes de score par membre possibles) ;
  reproductibilité (pipeline exécutable, tests unitaires du barème).
- **Négatives :** un job/CLI supplémentaire à exécuter après les changements de données ; migration
  Alembic nécessaire (PK de substitution, index unique).
- **Risque :** score périmé si le pipeline n'est pas relancé — mitigé par `date_calcul` exposé et
  le recalcul via l'API.

## Références

- `docs/cahier_de_charge.md` § 5, 6
- `docs/_ieee_extract.txt` § 1, 2, 3
- `docs/PLAN.md` — Phase A