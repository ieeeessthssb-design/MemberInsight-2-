import os
import subprocess
import sys
from pathlib import Path
import pandas as pd
import pytest

# Base paths
BASE_DIR = Path(__file__).parent.resolve()
SCRIPT_DIR = (BASE_DIR / "../src/datascience_partie/fake_data/").resolve()

# CSV File paths
MEMBERS_CSV = SCRIPT_DIR / "members.csv"
CERTS_CSV = SCRIPT_DIR / "certifications.csv"
EVENTS_CSV = SCRIPT_DIR / "events.csv"
PARTICIPATIONS_CSV = SCRIPT_DIR / "event_participation.csv"
SCORES_CSV = SCRIPT_DIR / "engagement_scores.csv"


@pytest.fixture(scope="module", autouse=True)
def run_generator_script():
    """Runs the data generation script, then the scoring pipeline.

    generation.py writes the raw CSVs (no scores anymore); scoring.py
    computes engagement_scores.csv from them per the official barème.
    """
    script_path = SCRIPT_DIR / "generation.py"

    result = subprocess.run(
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True,
        cwd=str(SCRIPT_DIR),
    )

    assert result.returncode == 0, f"Script execution failed:\n{result.stderr}"

    scoring_path = (BASE_DIR / "../src/datascience_partie/scoring.py").resolve()
    scoring_result = subprocess.run(
        [sys.executable, str(scoring_path)],
        capture_output=True,
        text=True,
        cwd=str(SCRIPT_DIR),
    )

    assert scoring_result.returncode == 0, (
        f"Scoring script execution failed:\n{scoring_result.stderr}"
    )


# -----------------------------
# 1. Test Schema & Non-Empty Files
# -----------------------------
def test_csv_files_exist_and_not_empty():
    files = [MEMBERS_CSV, CERTS_CSV, EVENTS_CSV, PARTICIPATIONS_CSV, SCORES_CSV]
    for file_path in files:
        assert file_path.exists(), f"File {file_path.name} was not created."
        df = pd.read_csv(file_path)
        assert not df.empty, f"File {file_path.name} is empty."


# -----------------------------
# 2. Test Temporal Logic (Join Date vs. Cert Date)
# -----------------------------
def test_certification_dates_after_join_date():
    members_df = pd.read_csv(MEMBERS_CSV)
    certs_df = pd.read_csv(CERTS_CSV)

    merged = certs_df.merge(
        members_df, left_on="member_id", right_on="id", suffixes=("_cert", "_member")
    )

    merged["date_adhesion"] = pd.to_datetime(merged["date_adhesion"])
    merged["date_obtention"] = pd.to_datetime(merged["date_obtention"])

    invalid_certs = merged[merged["date_obtention"] < merged["date_adhesion"]]

    assert invalid_certs.empty, (
        f"Found {len(invalid_certs)} certifications obtained before member join date!\n"
        f"Sample failures:\n{invalid_certs[['member_id', 'date_adhesion', 'date_obtention']].head()}"
    )


# -----------------------------
# 3. Test Event Participation Dates vs. Event Dates
# -----------------------------
def test_event_participation_date_alignment():
    events_df = pd.read_csv(EVENTS_CSV)
    parts_df = pd.read_csv(PARTICIPATIONS_CSV)

    merged = parts_df.merge(
        events_df, left_on="event_id", right_on="id", suffixes=("_part", "_event")
    )

    merged["date_part"] = pd.to_datetime(merged["date_part"]).dt.date
    merged["date_event"] = pd.to_datetime(merged["date_event"]).dt.date

    mismatched = merged[merged["date_part"] != merged["date_event"]]

    assert mismatched.empty, (
        f"Found {len(mismatched)} participations where participation date does not match event date!"
    )


# -----------------------------
# 4. Test Foreign Key Referential Integrity
# -----------------------------
def test_referential_integrity():
    members_df = pd.read_csv(MEMBERS_CSV)
    certs_df = pd.read_csv(CERTS_CSV)

    valid_member_ids = set(members_df["id"])
    cert_member_ids = set(certs_df["member_id"])

    orphaned_certs = cert_member_ids - valid_member_ids
    assert (
        len(orphaned_certs) == 0
    ), f"Found orphaned certifications with unknown member IDs: {orphaned_certs}"