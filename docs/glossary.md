# MemberInsight — Glossaire

Vocabulaire commun utilisé dans le cahier des charges, les ADR, le plan et le code.

| Terme | Définition |
|---|---|
| **MemberInsight** | Plateforme web analytique de connaissance des membres IEEE ESSTHS : dashboard réservé aux officers, score d'engagement automatique, recherche/filtres, rapports. |
| **Officer** | Utilisateur autorisé du dashboard (membre du bureau IEEE). Seul rôle ayant accès aux données membres (auth JWT + RBAC — ADR-0003). Distinct de `members`. |
| **Member** | Membre de la branche IEEE suivi dans la plateforme (profil : nom, prénom, promo/année, spécialité, date d'adhésion, statut actif). |
| **Promo / Année (`annee`)** | Niveau d'études du membre (1A → 5A). Filtre du dashboard et de la recherche. |
| **Spécialité (`specialite`)** | Filière d'études (ex. CS, Embedded Systems, Biomedical). Champ texte libre dans les données actuelles ; utilisé pour la répartition et les filtres. |
| **Date d'adhésion (`date_adhesion`)** | Date d'entrée du membre dans la branche. Base du calcul d'**ancienneté** (+0,5 pt/semestre) et de la courbe de croissance des membres. |
| **Score d'engagement** | Note **0–10** calculée selon le **barème** (jamais saisie, jamais aléatoire) : participation +1, rôle comité +2, certification validée +1,5, candidature Travel Grant +1, ancienneté +0,5/semestre, inactivité >3 mois −1. Entité dérivée, mise en cache en PostgreSQL avec historique (ADR-0001/0002). |
| **Barème** | Grille de points officielle du cahier des charges (section 4) définissant le calcul du score. |
| **At-risk** | Membre à risque d'inactivité : score **< 4/10** (bandes basses de la distribution). Seuil de référence haut du cahier : « score > 7/10 ». |
| **EventParticipation** | Table de jointure Member ↔ Event portant le **rôle** (Participant, Volontaire, Speaker, Organizer…) et la date. Le rôle détermine la pondération (+1 ou +2). Source principale du score et des tendances mensuelles/heatmap. |
| **Certification** | Certification IEEE obtenue par un membre (`validee` booléen). +1,5 pt si validée ; source des recommandations. |
| **Travel Grant Application** | Candidature au financement de voyage soumise par un membre (+1 pt quel que soit le résultat). |
| **Skill / Compétence** | Compétence déclarée d'un membre (table many-to-many `member_skills`). Alimente l'histogramme « top compétences » et la recherche par compétence. |
| **Recommandation** | Suggestion automatique de certification/formation/événement selon le profil du membre (ex. pas de certification, faible participation, score < 4). |
| **Recherche & filtres combinables** | Recherche par nom, spécialité, année, compétence ou niveau de score, avec filtres empilables (ET) — ex. « 2ᵉ année CS, score > 7/10 ». |
| **Export CSV** | Téléchargement du résultat filtré de la recherche au format CSV. |
| **KPI** | Indicateur clé du dashboard : membres totaux, actifs, inactifs, score moyen, at-risk. |
| **Dashboard** | Vue d'ensemble : KPIs, répartition année/spécialité, évolution temporelle, top compétences, distribution des scores, top membres, heatmap de participation. |
| **Scoring pipeline** | Pipeline Python (module + notebooks) qui calcule les scores depuis les données brutes et écrit le cache PostgreSQL (ADR-0002). |
| **Cache PostgreSQL** | Résultat du scoring stocké en base (`engagement_scores`) ; l'API le lit sans recalculer à la volée. |
| **RBAC** | Contrôle d'accès par rôle : `officer`/`admin`, appliqué à toutes les routes exposant des données membres. |
| **JWT** | Jeton d'authentification (JSON Web Token) émis au login, transmis via `Authorization: Bearer`. |
| **PFE** | Projet de Fin d'Études — format du rapport de stage (livrable 7.5) et de la soutenance (7.6). |
| **MVP** | Périmètre obligatoire du cahier des charges (sections 3.1–3.3 + auth) ; les bonus sont hors périmètre (ADR-0004). |
| **Démo locale** | Livrable 7.2 : application complète exécutée via Docker Compose, documentée pas à pas (ADR-0005). |