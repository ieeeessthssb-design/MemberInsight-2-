# MemberInsight — Cahier des Charges (transcription)

> Ce document est une transcription lisible du **cahier_de_charge.pdf** (scan sans couche texte),
> obtenue par OCR (`docs/_cahier_ocr.txt`). Il sert de référence unique pour les exigences du projet.
> Toute divergence entre ce document et le PDF original doit être arbitrée par le PDF.

**PROJET 3 — Data Science + Dashboard Web**

**MemberInsight** — Plateforme d'analyse et de connaissance des membres IEEE ESSTHS

**SDGs associés :** SDG 4 — Éducation de qualité · SDG 16 — Gouvernance transparente · SDG 9 — Innovation

---

## 1. Présentation

MemberInsight est un dashboard web analytique réservé aux **officers** de IEEE ESSTHS. Il permet de
visualiser les données des membres, de calculer un **score d'engagement automatique**, de filtrer et
rechercher des profils, et de générer des rapports. Le projet combine data science Python et
développement frontend React.

## 2. Objectifs pédagogiques

- Collecte et nettoyage de données réelles avec **Python + Pandas**
- Pipelines d'analyse reproductibles (**Jupyter Notebooks**)
- API backend Python avec **FastAPI**
- Visualisations interactives avec **React + Recharts**
- Scoring simple basé sur des **règles métier**
- **Authentification sécurisée** réservée aux officers

## 3. Périmètre fonctionnel

### MVP — Fonctionnalités obligatoires

#### 3.1 Dashboard principal
- **Vue d'ensemble :** membres totaux, actifs, répartition par année et spécialité
- **Graphiques interactifs :** camemberts et histogrammes de composition de la branche
- **Évolution temporelle :** courbe du nombre de membres par mois / semestre
- **Top compétences :** histogramme des compétences les plus représentées

#### 3.2 Profil membre & score d'engagement
- **Fiche membre :** nom, promo, spécialité, événements, certifications
- **Score d'engagement :** score **0–10** calculé automatiquement selon le barème ci-dessous
- **Recommandations :** suggestions de certifications ou formations selon le profil

#### 3.3 Recherche & filtrage
- **Recherche :** par nom, spécialité, année, compétence ou niveau d'engagement
- **Filtres combinables :** exemple — membres 2ᵉ année CS avec score > 7/10
- **Export CSV :** téléchargement du résultat de la recherche

### Bonus — Fonctionnalités avancées (si temps disponible)
- **Rapports PDF automatiques :** rapport mensuel SB, post-événement, Travel Grant en un clic
- **Graphe de réseau :** liens entre membres (collaborations, groupes de projet communs)
- **Prédiction d'attrition :** membres à risque d'inactivité — modèle ML simple
- **Clustering :** regroupement des membres par profil similaire (k-means)

## 4. Barème du score d'engagement

| Critère | Points | Description |
|---|---|---|
| Participation à un événement | **+1 pt** | Par événement IEEE assisté |
| Rôle dans un comité | **+2 pts** | Membre du comité d'organisation |
| Certification IEEE obtenue | **+1,5 pts** | Par certification validée |
| Candidature Travel Grant soumise | **+1 pt** | Peu importe le résultat |
| Ancienneté dans la branche | **+0,5 / semestre** | Depuis la date d'adhésion |
| Inactivité > 3 mois | **−1 pt** | Sans participation à aucune activité |

## 5. Architecture technique

| Composant | Technologie | Rôle |
|---|---|---|
| Analyse de données | Python + Pandas + Scikit-learn | Nettoyage, transformation, scoring |
| Notebooks | Jupyter Notebooks | Exploration et documentation |
| API backend | FastAPI (Python) | Exposition des données au frontend |
| Base de données | PostgreSQL | Stockage des données membres |
| Frontend | React.js + Recharts | Dashboard interactif, visualisations |
| Auth | JWT ou Supabase Auth | Accès réservé aux officers |
| Génération PDF (bonus) | ReportLab ou WeasyPrint | Export de rapports automatiques |

## 6. Planning (8 semaines)

| Phase | Sem. | Livrables |
|---|---|---|
| Cadrage & données | S1 | Format de données défini, données de test générées |
| Pipeline Python | S1–S3 | Notebooks Pandas : nettoyage, analyse, score d'engagement |
| API backend FastAPI | S3–S4 | Endpoints membres, scores, statistiques agrégées |
| Frontend dashboard | S4–S6 | Graphiques interactifs, tableau de bord, fiche membre |
| Recherche & filtrage | S6–S7 | Moteur de recherche, filtres, export CSV |
| Tests & polish | S7 | Tests, sécurité auth, corrections interface |
| Rapport & soutenance | S8 | Rapport PFE finalisé, pitch + démo |

## 7. Livrables finaux

1. Code source sur GitHub (notebooks + FastAPI + React)
2. Dashboard web déployé (Vercel/Render) **ou** démo locale documentée
3. Notebooks Jupyter commentés documentant toute l'analyse
4. Documentation technique (schéma BDD, endpoints API)
5. Rapport de stage format PFE
6. Présentation de soutenance avec démo live du dashboard

## 8. Critères d'évaluation

| Critère | Pondération |
|---|---|
| Pertinence et richesse des analyses | 25 % |
| Qualité des visualisations et de l'interface | 25 % |
| Qualité du code et reproductibilité | 20 % |
| Rapport de stage | 15 % |
| Soutenance et démo | 15 % |

> ⚠️ **Confidentialité :** les données réelles des membres sont confidentielles. Accès réservé aux
> officers uniquement. Les données de test peuvent être générées synthétiquement.