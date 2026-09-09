from faker import Faker
import pandas as pd
import random
import uuid
import os
from datetime import datetime, time

# Write outputs next to this script, regardless of the caller's cwd.
_OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# Deterministic seeds -> reproducible datasets (see scoring/notebooks).
random.seed(42)
Faker.seed(42)
fake = Faker()

# -----------------------------
# Configuration
# -----------------------------
NB_MEMBERS = 100
NB_SKILLS = 20
NB_EVENTS = 15

# -----------------------------
# Enums
# -----------------------------
ANNEES = [
    "1A", "2A", "3A", "5A"  # 1st, 2nd, 3rd, Graduate (no 4th year in the branch)
]

SPECIALITES = [
    "AI",
    "CyberSecurity",
    "Cloud",
    "DataScience",
    "SoftwareEngineering",
    "Networks"
]

EVENT_TYPES = [
    "Workshop",
    "Hackathon",
    "Conference",
    "Training",
    "Competition"
]

APPLICATION_STATUS = [
    "Pending",
    "Approved",
    "Rejected"
]

EVENT_ROLES = [
    "Participant",
    "Volunteer",
    "Organizer",
    "Speaker"
]

# -----------------------------
# Skill
# -----------------------------
skills = []

skill_names = [
    "Python",
    "Java",
    "C++",
    "Git",
    "Docker",
    "Linux",
    "SQL",
    "Machine Learning",
    "Deep Learning",
    "TensorFlow",
    "PyTorch",
    "Flutter",
    "Android",
    "React",
    "NodeJS",
    "Cybersecurity",
    "Networking",
    "Data Analysis",
    "Cloud",
    "DevOps"
]

for i, name in enumerate(skill_names, start=1):
    skills.append({
        "id": i,
        "nom": name
    })

skills_df = pd.DataFrame(skills)

# -----------------------------
# Members
# -----------------------------
members = []

member_ids = []

today = datetime.today().date()

for _ in range(NB_MEMBERS):
    member_id = str(uuid.uuid4())
    member_ids.append(member_id)

    members.append({
        "id": member_id,
        "nom": fake.last_name(),
        "prenom": fake.first_name(),
        "email": fake.unique.email(),
        "annee": random.choice(ANNEES),
        "specialite": random.choice(SPECIALITES),
        "date_adhesion": fake.date_between(
            start_date="-4y",
            end_date="today"
        ),
        "is_active": random.choice([True, True, True, False])
    })

members_df = pd.DataFrame(members)

# -----------------------------
# Certifications
# -----------------------------
# A certification can only be obtained after the member joined the branch,
# so date_obtention is drawn between date_adhesion and today.
certifications = []

cert_id = 1

for member in members:

    adhesion = member["date_adhesion"]
    if isinstance(adhesion, str):
        adhesion = datetime.strptime(adhesion, "%Y-%m-%d").date()

    for _ in range(random.randint(0, 5)):
        certifications.append({
            "id": cert_id,
            "member_id": member["id"],
            "nom": random.choice(skill_names) + " Certification",
            "date_obtention": fake.date_between(
                start_date=adhesion,
                end_date=today
            ),
            "validee": random.choice([True, True, False])
        })

        cert_id += 1

certifications_df = pd.DataFrame(certifications)

# -----------------------------
# Events
# -----------------------------
events = []

for i in range(1, NB_EVENTS + 1):
    events.append({
        "id": i,
        "titre": fake.catch_phrase(),
        "date": fake.date_between(
            start_date="-1y",
            end_date="+1y"
        ),
        "type": random.choice(EVENT_TYPES)
    })

events_df = pd.DataFrame(events)

# -----------------------------
# EventParticipation
# -----------------------------
# A participation happens on the day of the event itself: participation.date
# is set to the referenced event's date (midday), so dates stay consistent.
def _to_date(value):
    if isinstance(value, str):
        return datetime.strptime(value, "%Y-%m-%d").date()
    return value


event_date_by_id = {
    row["id"]: _to_date(row["date"])
    for _, row in events_df.iterrows()
}

participations = []

for member in member_ids:

    nb = random.randint(1, 5)

    event_ids = random.sample(range(1, NB_EVENTS + 1), nb)

    for event in event_ids:

        event_date = event_date_by_id[event]

        participations.append({
            "member_id": member,
            "event_id": event,
            "role": random.choice(EVENT_ROLES),
            "date": datetime.combine(event_date, time(12, 0))
        })

participations_df = pd.DataFrame(participations)

# -----------------------------
# TravelGrantApplication
# -----------------------------
applications = []

app_id = 1

for member in member_ids:

    if random.random() < 0.35:

        applications.append({
            "id": app_id,
            "member_id": member,
            "date_soumission": fake.date_between(
                start_date="-2y",
                end_date=today
            ),
            "statut": random.choice(APPLICATION_STATUS)
        })

        app_id += 1

applications_df = pd.DataFrame(applications)

# NOTE: engagement_scores.csv is NOT generated here anymore.
# Scores are computed from the raw data by the scoring pipeline
# (src/datascience_partie/scoring.py) per the official bareme (0-10).

# -----------------------------
# Member-Skill (Many-to-Many)
# -----------------------------
member_skill = []

for member in member_ids:

    nb = random.randint(2, 7)

    selected = random.sample(range(1, NB_SKILLS + 1), nb)

    for skill in selected:

        member_skill.append({
            "member_id": member,
            "skill_id": skill
        })

member_skill_df = pd.DataFrame(member_skill)

# -----------------------------
# Export CSV
# -----------------------------
members_df.to_csv(os.path.join(_OUT_DIR, "members.csv"), index=False)

skills_df.to_csv(os.path.join(_OUT_DIR, "skills.csv"), index=False)

member_skill_df.to_csv(os.path.join(_OUT_DIR, "member_skill.csv"), index=False)

certifications_df.to_csv(os.path.join(_OUT_DIR, "certifications.csv"), index=False)

events_df.to_csv(os.path.join(_OUT_DIR, "events.csv"), index=False)

participations_df.to_csv(os.path.join(_OUT_DIR, "event_participation.csv"), index=False)

applications_df.to_csv(os.path.join(_OUT_DIR, "travel_grant_applications.csv"), index=False)

print("Tous les fichiers CSV ont ete generes avec succes.")
print("Run `python -m src.datascience_partie.scoring` to compute engagement scores.")