"""Generate the 3 deliverable Jupyter notebooks for MemberInsight.

The notebooks document the full analysis pipeline required by the cahier
des charges (deliverable 7.3):

  01_chargement_et_nettoyage.ipynb  - loading + data-quality validation
  02_scoring.ipynb                  - engagement score barème (0-10)
  03_analyse_exploratoire.ipynb     - EDA: years, specialties, skills, trends

Run from the repository root:
    python scripts/build_notebooks.py
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).parent.parent / "notebooks"

KERNEL = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}
LANGUAGE_INFO = {"name": "python", "version": "3.12"}

BOILERPLATE = (
    "import sys\n"
    "from pathlib import Path\n"
    "\n"
    "# Resolve the repository root so the notebooks run no matter where\n"
    "# the Jupyter server was started (project root or notebooks/).\n"
    "ROOT = Path.cwd()\n"
    "while ROOT != ROOT.parent and not (ROOT / 'src').exists():\n"
    "    ROOT = ROOT.parent\n"
    "assert (ROOT / 'src').exists(), (\n"
    "    f'Project root with src/ not found above {Path.cwd()}'\n"
    ")\n"
    "# A Jupyter kernel cwd is the notebook's folder, so the repo root must\n"
    "# be on sys.path for `import src...` to work.\n"
    "if str(ROOT) not in sys.path:\n"
    "    sys.path.insert(0, str(ROOT))\n"
    "DATA_DIR = ROOT / 'src' / 'datascience_partie' / 'fake_data'\n"
    "print('Project root :', ROOT)\n"
    "print('Data dir     :', DATA_DIR)\n"
    "assert DATA_DIR.exists(), 'fake_data directory not found'\n"
)


def md(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


def notebook(cells: list[dict]) -> dict:
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": KERNEL,
            "language_info": LANGUAGE_INFO,
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def write(name: str, cells: list[dict]) -> None:
    OUT_DIR.mkdir(exist_ok=True)
    path = OUT_DIR / name
    path.write_text(json.dumps(notebook(cells), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"  wrote {path.relative_to(Path.cwd())}")


# ════════════════════════════════════════════════════════════════════════════
# Notebook 01 - Chargement & nettoyage
# ════════════════════════════════════════════════════════════════════════════
def notebook_01() -> list[dict]:
    return [
        md(
            """# 01 - Chargement & nettoyage des données

**MemberInsight** — pipeline d'analyse (livrable : notebooks commentés du cahier des charges).

Ce notebook charge les données synthétiques générées par
`src/datascience_partie/fake_data/generation.py`, valide leur structure et leur
cohérence temporelle, puis produit un état de la qualité des données.

**Données** : `src/datascience_partie/fake_data/*.csv` (8 tables)."""
        ),
        md(
            """## 1. Chargement

Les 8 fichiers CSV sont chargés dans un dictionnaire de DataFrames.
On commence par un contrôle d'existence des fichiers (les asserts servent de
garde-fou reproductible : un notebook exécutable du début à la fin)."""
        ),
        code(
            "%matplotlib inline\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "import seaborn as sns\n"
            "\n"
            + BOILERPLATE
            + "\n"
            "FILES = [\n"
            "    'members', 'skills', 'member_skill', 'certifications',\n"
            "    'events', 'event_participation', 'travel_grant_applications',\n"
            "    'engagement_scores',\n"
            "]\n"
            "\n"
            "tables = {}\n"
            "for name in FILES:\n"
            "    path = DATA_DIR / f'{name}.csv'\n"
            "    assert path.exists(), f'Missing {path}'\n"
            "    tables[name] = pd.read_csv(path)\n"
            "\n"
            "for name, df in tables.items():\n"
            "    print(f'{name:>28} : {len(df):>5} rows x {df.shape[1]} cols')"
        ),
        md(
            """## 2. Validation de schéma

Chaque table doit posséder les colonnes attendues et ne pas être vide.
L'utilisation d'`assert` documente le contrat de données directement dans le
notebook."""
        ),
        code(
            "REQUIRED_COLUMNS = {\n"
            "    'members': ['id', 'nom', 'prenom', 'email', 'annee', 'specialite', 'date_adhesion', 'is_active'],\n"
            "    'skills': ['id', 'nom'],\n"
            "    'member_skill': ['member_id', 'skill_id'],\n"
            "    'certifications': ['id', 'member_id', 'nom', 'date_obtention', 'validee'],\n"
            "    'events': ['id', 'titre', 'date', 'type'],\n"
            "    'event_participation': ['member_id', 'event_id', 'role', 'date'],\n"
            "    'travel_grant_applications': ['id', 'member_id', 'date_soumission', 'statut'],\n"
            "    'engagement_scores': ['member_id', 'score', 'date_calcul', 'details'],\n"
            "}\n"
            "\n"
            "for name, columns in REQUIRED_COLUMNS.items():\n"
            "    assert not tables[name].empty, f'{name} is empty'\n"
            "    missing = set(columns) - set(tables[name].columns)\n"
            "    assert not missing, f'{name} missing columns: {missing}'\n"
            "print('Schema OK : toutes les tables ont les colonnes attendues.')"
        ),
        md(
            """## 3. Cohérence temporelle

Deux règles métier doivent être respectées par le générateur (elles étaient
auparavant violées aléatoirement, cf. les 2 tests de `test_data_generation.py`
corrigés) :

1. **Certification** obtenue **après** l'adhésion du membre ;
2. **Participation** datée **le jour de l'événement** référencé."""
        ),
        code(
            "members = tables['members'].copy()\n"
            "certs = tables['certifications'].copy()\n"
            "events = tables['events'].copy()\n"
            "parts = tables['event_participation'].copy()\n"
            "\n"
            "members['date_adhesion'] = pd.to_datetime(members['date_adhesion'])\n"
            "certs['date_obtention'] = pd.to_datetime(certs['date_obtention'])\n"
            "events['date'] = pd.to_datetime(events['date'])\n"
            "parts['date'] = pd.to_datetime(parts['date'])\n"
            "\n"
            "# Règle 1 : certification >= date d'adhésion\n"
            "merged = certs.merge(members, left_on='member_id', right_on='id')\n"
            "violations = merged[merged['date_obtention'] < merged['date_adhesion']]\n"
            "assert violations.empty, f'{len(violations)} certifications avant adhésion'\n"
            "print(f'Règle 1 OK : {len(merged)} certifications toutes postérieures à l\\'adhésion')\n"
            "\n"
            "# Règle 2 : participation le jour de l'événement\n"
            "aligned = parts.merge(events, left_on='event_id', right_on='id', suffixes=('_part', '_event'))\n"
            "mismatch = aligned[aligned['date_part'].dt.date != aligned['date_event'].dt.date]\n"
            "assert mismatch.empty, f'{len(mismatch)} participations mal datées'\n"
            "print(f'Règle 2 OK : {len(aligned)} participations alignées sur leur événement')"
        ),
        md(
            """## 4. Intégrité référentielle & valeurs manquantes

On vérifie que chaque clé étrangère pointe vers une ligne existante et on
compte les valeurs manquantes par table."""
        ),
        code(
            "valid_members = set(members['id'])\n"
            "valid_skills = set(tables['skills']['id'])\n"
            "valid_events = set(events['id'])\n"
            "\n"
            "fk_checks = {\n"
            "    'certifications': certs['member_id'].isin(valid_members),\n"
            "    'member_skill.member': tables['member_skill']['member_id'].isin(valid_members),\n"
            "    'member_skill.skill': tables['member_skill']['skill_id'].isin(valid_skills),\n"
            "    'event_participation.member': parts['member_id'].isin(valid_members),\n"
            "    'event_participation.event': parts['event_id'].isin(valid_events),\n"
            "    'travel_grant_applications': tables['travel_grant_applications']['member_id'].isin(valid_members),\n"
            "    'engagement_scores': tables['engagement_scores']['member_id'].isin(valid_members),\n"
            "}\n"
            "\n"
            "for label, ok in fk_checks.items():\n"
            "    assert ok.all(), f'Orphan rows in {label}'\n"
            "print('Intégrité référentielle OK : aucune ligne orpheline.')\n"
            "\n"
            "print('\\nValeurs manquantes par table :')\n"
            "for name, df in tables.items():\n"
            "    n_missing = int(df.isna().sum().sum())\n"
            "    print(f'  {name:>28} : {n_missing}')"
        ),
        md(
            """## 5. Vue d'ensemble

Récapitulatif final : le jeu de données est **propre, cohérent et prêt pour le
scoring** (notebook 02) et l'analyse exploratoire (notebook 03)."""
        ),
        code(
            "summary = pd.DataFrame({\n"
            "    'rows': [len(df) for df in tables.values()],\n"
            "    'columns': [', '.join(df.columns) for df in tables.values()],\n"
            "}, index=tables.keys())\n"
            "summary"
        ),
    ]


# ════════════════════════════════════════════════════════════════════════════
# Notebook 02 - Scoring (barème 0-10)
# ════════════════════════════════════════════════════════════════════════════
def notebook_02() -> list[dict]:
    return [
        md(
            """# 02 - Score d'engagement (barème 0-10)

Le cahier des charges (section 4) définit le score d'engagement comme un
**calcul automatique** sur une échelle **0-10**, selon le barème suivant :

| Critère | Points |
|---|---|
| Participation à un événement | +1,0 |
| Rôle dans un comité d'organisation | +2,0 |
| Certification IEEE validée | +1,5 |
| Candidature Travel Grant soumise | +1,0 |
| Ancienneté dans la branche | +0,5 / semestre |
| Inactivité > 3 mois | −1,0 |

L'implémentation vit dans `src/datascience_partie/scoring.py` (ADR-0001/0002) :
le score est **dérivé** des données brutes puis **mis en cache** en base ; l'API
ne fait que lire ce cache."""
        ),
        md(
            """## 1. Règles du barème

On importe le moteur de scoring et on affiche les constantes de chaque règle
pour les garder auditées dans le notebook."""
        ),
        code(
            "%matplotlib inline\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "import seaborn as sns\n"
            "from datetime import datetime\n"
            "\n"
            + BOILERPLATE
            + "\n"
            "from src.datascience_partie.scoring import (\n"
            "    compute_scores, load_fake_data, PARTICIPATION_POINTS, ORGANIZER_POINTS,\n"
            "    CERTIFICATION_POINTS, TRAVEL_GRANT_POINTS, SENIORITY_POINTS_PER_SEMESTER,\n"
            "    INACTIVITY_PENALTY, MIN_SCORE, MAX_SCORE,\n"
            ")\n"
            "\n"
            "pd.DataFrame({\n"
            "    'Règle': [\n"
            "        'Participation à un événement',\n"
            "        'Rôle dans un comité',\n"
            "        'Certification IEEE validée',\n"
            "        'Candidature Travel Grant',\n"
            "        'Ancienneté (par semestre)',\n"
            "        'Inactivité > 3 mois',\n"
            "    ],\n"
            "    'Points': [\n"
            "        PARTICIPATION_POINTS, ORGANIZER_POINTS, CERTIFICATION_POINTS,\n"
            "        TRAVEL_GRANT_POINTS, SENIORITY_POINTS_PER_SEMESTER, -INACTIVITY_PENALTY,\n"
            "    ],\n"
            "})"
        ),
        md(
            """## 2. Calcul du score

Le pipeline charge les données brutes et calcule un score par membre, borné
**entre 0 et 10** et arrondi à 2 décimales. Chaque score est accompagné de son
`details` (décomposition des points) — le score est donc **explicable**."""
        ),
        code(
            "members, participations, certifications, applications = load_fake_data(DATA_DIR)\n"
            "\n"
            "scores = compute_scores(\n"
            "    members, participations, certifications, applications,\n"
            "    ref_date=datetime.now(),\n"
            ")\n"
            "\n"
            "scores.head(10)"
        ),
        md(
            """## 3. Distribution des scores

Statistiques descriptives et répartition dans les bandes de l'interface
(0-2, 2-4, 4-6, 6-8, 8-10). Le seuil **« at risk »** est < 4/10."""
        ),
        code(
            "scores['score'].describe().round(2)\n"
            "\n"
            "bins = [0, 2, 4, 6, 8, 10.01]\n"
            "labels = ['0-2', '2-4', '4-6', '6-8', '8-10']\n"
            "scores['band'] = pd.cut(scores['score'], bins=bins, labels=labels, right=False)\n"
            "\n"
            "band_counts = scores['band'].value_counts().reindex(labels)\n"
            "print('Répartition par bande :')\n"
            "print(band_counts.to_string())\n"
            "print(f'\\nMembres at risk (< 4) : {(scores[\"score\"] < 4).sum()} / {len(scores)}')"
        ),
        code(
            "fig, ax = plt.subplots(figsize=(10, 5))\n"
            "sns.histplot(scores['score'], bins=20, kde=True, color='#2563eb', ax=ax)\n"
            "ax.axvline(4, color='red', linestyle='--', label='Seuil at risk (< 4)')\n"
            "ax.set_title('Distribution des scores d\\'engagement (0-10)')\n"
            "ax.set_xlabel('Score')\n"
            "ax.set_ylabel('Nombre de membres')\n"
            "ax.legend()\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
        md(
            """## 4. Mise en cache

Le résultat est écrit dans `engagement_scores.csv` : c'est ce cache que le
seeder charge en base (`python -m src.api.seed`). L'API (`/api/v1/stats/*`,
`/api/v1/members/{id}/scores`) ne lit que ce cache — jamais de recalcul à la
volée (ADR-0002)."""
        ),
        code(
            "out_path = DATA_DIR / 'engagement_scores.csv'\n"
            "scores[['member_id', 'score', 'date_calcul', 'details']].to_csv(out_path, index=False)\n"
            "print(f'Cache écrit : {out_path}')\n"
            "print(f'  membres      : {len(scores)}')\n"
            "print(f'  score min/max: {scores[\"score\"].min()} / {scores[\"score\"].max()}')\n"
            "print(f'  score moyen  : {scores[\"score\"].mean():.2f}')\n"
            "\n"
            "# Top 5 et bottom 5\n"
            "ranking = scores.assign(\n"
            "    nom=members.set_index('id').reindex(scores['member_id']).reset_index()['nom']\n"
            ")\n"
            "print('\\nTop 5 :')\n"
            "print(ranking.nlargest(5, 'score')[['nom', 'score']].to_string(index=False))\n"
            "print('\\nBottom 5 :')\n"
            "print(ranking.nsmallest(5, 'score')[['nom', 'score']].to_string(index=False))"
        ),
    ]


# ════════════════════════════════════════════════════════════════════════════
# Notebook 03 - Analyse exploratoire
# ════════════════════════════════════════════════════════════════════════════
def notebook_03() -> list[dict]:
    return [
        md(
            """# 03 - Analyse exploratoire (EDA)

Ce notebook documente l'analyse des données membres demandée par le cahier des
charges : **répartition par année et spécialité**, **top compétences**,
**évolution temporelle** des membres et de l'activité, et état des
certifications / candidatures Travel Grant."""
        ),
        md(
            """## 1. Chargement

On réutilise le même chargement que le notebook 01."""
        ),
        code(
            "%matplotlib inline\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "import seaborn as sns\n"
            "\n"
            + BOILERPLATE
            + "\n"
            "sns.set_theme(style='whitegrid')\n"
            "\n"
            "members = pd.read_csv(DATA_DIR / 'members.csv')\n"
            "members['date_adhesion'] = pd.to_datetime(members['date_adhesion'])\n"
            "skills = pd.read_csv(DATA_DIR / 'skills.csv')\n"
            "member_skill = pd.read_csv(DATA_DIR / 'member_skill.csv')\n"
            "events = pd.read_csv(DATA_DIR / 'events.csv')\n"
            "events['date'] = pd.to_datetime(events['date'])\n"
            "parts = pd.read_csv(DATA_DIR / 'event_participation.csv')\n"
            "parts['date'] = pd.to_datetime(parts['date'])\n"
            "certs = pd.read_csv(DATA_DIR / 'certifications.csv')\n"
            "apps = pd.read_csv(DATA_DIR / 'travel_grant_applications.csv')\n"
            "scores = pd.read_csv(DATA_DIR / 'engagement_scores.csv')\n"
            "print('Chargement OK')"
        ),
        md(
            """## 2. Composition de la branche

Camembert par **année** et histogramme par **spécialité** — les deux
visualisations du dashboard (section 3.1 du cahier des charges)."""
        ),
        code(
            "fig, axes = plt.subplots(1, 2, figsize=(14, 5))\n"
            "\n"
            "# Répartition par année (promo)\n"
            "year_counts = members['annee'].value_counts().reindex(['1A', '2A', '3A', '4A', '5A'])\n"
            "axes[0].pie(\n"
            "    year_counts, labels=year_counts.index, autopct='%1.0f%%',\n"
            "    colors=sns.color_palette('viridis', len(year_counts)),\n"
            ")\n"
            "axes[0].set_title('Répartition par année')\n"
            "\n"
            "# Répartition par spécialité\n"
            "spec_counts = members['specialite'].value_counts()\n"
            "sns.barplot(x=spec_counts.values, y=spec_counts.index, ax=axes[1], palette='viridis')\n"
            "axes[1].set_title('Répartition par spécialité')\n"
            "axes[1].set_xlabel('Nombre de membres')\n"
            "\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
        md(
            """## 3. Top compétences

Histogramme des **compétences les plus représentées** (section 3.1), via la
table de jointure `member_skill`."""
        ),
        code(
            "top_skills = (\n"
            "    member_skill\n"
            "    .merge(skills, left_on='skill_id', right_on='id', how='left')\n"
            "    .groupby('nom')['member_id']\n"
            "    .count()\n"
            "    .sort_values(ascending=False)\n"
            "    .head(10)\n"
            ")\n"
            "\n"
            "fig, ax = plt.subplots(figsize=(10, 6))\n"
            "sns.barplot(x=top_skills.values, y=top_skills.index, ax=ax, palette='rocket')\n"
            "ax.set_title('Top 10 des compétences')\n"
            "ax.set_xlabel('Nombre de membres')\n"
            "plt.tight_layout()\n"
            "plt.show()\n"
            "top_skills"
        ),
        md(
            """## 4. Évolution temporelle

Courbe du **nombre de membres par mois d'adhésion** et volume d'**activité**
(participations) par mois — les tendances du dashboard."""
        ),
        code(
            "fig, axes = plt.subplots(2, 1, figsize=(12, 8))\n"
            "\n"
            "# Croissance des membres (adhésions par mois)\n"
            "growth = members.set_index('date_adhesion').resample('ME').size()\n"
            "growth.plot(ax=axes[0], marker='o', color='#2563eb')\n"
            "axes[0].set_title('Nouvelles adhésions par mois')\n"
            "axes[0].set_ylabel('Membres')\n"
            "\n"
            "# Activité : participations par mois\n"
            "activity = parts.set_index('date').resample('ME').size()\n"
            "activity.plot(ax=axes[1], marker='o', color='#059669')\n"
            "axes[1].set_title('Participations par mois')\n"
            "axes[1].set_ylabel('Participations')\n"
            "\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
        md(
            """## 5. Certifications & Travel Grants

État des certifications (validées / non validées) et des candidatures
Travel Grant par statut."""
        ),
        code(
            "fig, axes = plt.subplots(1, 2, figsize=(13, 5))\n"
            "\n"
            "valid_counts = certs['validee'].map({True: 'Validée', False: 'Non validée'}).value_counts()\n"
            "valid_counts.plot(kind='bar', ax=axes[0], color=['#059669', '#d1d5db'])\n"
            "axes[0].set_title('Certifications')\n"
            "axes[0].set_ylabel('Nombre')\n"
            "\n"
            "status_counts = apps['statut'].value_counts()\n"
            "status_counts.plot(kind='bar', ax=axes[1], color=['#2563eb', '#059669', '#f59e0b'])\n"
            "axes[1].set_title('Candidatures Travel Grant')\n"
            "axes[1].set_ylabel('Nombre')\n"
            "\n"
            "plt.tight_layout()\n"
            "plt.show()"
        ),
        md(
            """## 6. Liens avec le score

Vérification finale : la distribution des scores (cache du pipeline de scoring)
reste cohérente avec la composition de la branche."""
        ),
        code(
            "score_dist = scores['score']\n"
            "print(score_dist.describe().round(2).to_string())\n"
            "print(f'\\nAt risk (< 4)  : {(score_dist < 4).sum()} membres')\n"
            "print(f'Excellent (>=8): {(score_dist >= 8).sum()} membres')\n"
            "\n"
            "print('\\n** Synthèse **')\n"
            "print(f'- {len(members)} membres, {members[\"annee\"].nunique()} promotions, '\n"
            "      f'{members[\"specialite\"].nunique()} spécialités')\n"
            "print(f'- {len(parts)} participations à {events[\"date\"].dt.year.nunique()} années '\n"
            "      f'd\\'événements')\n"
            "print(f'- {len(certs)} certifications ({int(certs[\"validee\"].sum())} validées), '\n"
            "      f'{len(apps)} candidatures Travel Grant')"
        ),
    ]


def main() -> None:
    print("Building notebooks into", OUT_DIR)
    write("01_chargement_et_nettoyage.ipynb", notebook_01())
    write("02_scoring.ipynb", notebook_02())
    write("03_analyse_exploratoire.ipynb", notebook_03())
    print("Done.")


if __name__ == "__main__":
    main()