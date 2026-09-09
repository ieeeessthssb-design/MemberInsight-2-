"""Engagement analytics v2 -- deepened multi-vector scoring (stays ADR-0002 cache).

The OFFICIAL displayed score remains the cahier-de-charge barème (scoring.py).
This module computes the ANALYTICS layer on top:

  5 vectors (each 0-10, explainable):
    v_activity      recent, time-decayed event activity (engagement NOW)
    v_contribution  role-weighted organizational contribution (quality)
    v_learning      validated certifications + skill breadth
    v_consistency   regularity of participation + momentum (trend)
    v_tenure        loyalty, deliberately capped so it cannot dominate

  composite = weighted sum of vectors - continuous inactivity penalty, 0-10.

  segment    = k-means (pure numpy, seeded) over the vectors -> named groups
  risk_pct   = logistic-regression (pure numpy) probability of going dormant

Everything is deterministic (fixed seeds) and written to engagement_vectors.csv
by the CLI, mirroring scoring.py. The API only reads the cache.

Usage:
    python -m src.datascience_partie.scoring_v2
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

# ── Configuration (single source of truth for the model) ────────────────────
VECTOR_WEIGHTS = {
    "v_activity": 0.35,
    "v_contribution": 0.25,
    "v_learning": 0.20,
    "v_consistency": 0.15,
    "v_tenure": 0.05,
}

DECAY_HALF_LIFE_DAYS = 365.0     # exponential decay for "engagement now"
ACTIVITY_TARGET = 3.0            # decayed events that map to a full 10
CONTRIBUTION_TARGET = 2.0        # role points over the last year that map to 10
ROLE_POINTS = {                  # organizational weight per role
    "Organizer": 1.0,
    "Committee": 1.0,
    "Speaker": 0.7,
    "Volunteer": 0.4,
    "Participant": 0.15,
}
CERT_TARGET = 3.0                # validated certs that saturate the learning cert part
SKILL_BREADTH_SHARE = 0.4        # weight of skill breadth inside v_learning
CONSISTENCY_MONTHS = 12          # window for the months-active ratio
MOMENTUM_SHARE = 0.3             # weight of the trend inside v_consistency
TENURE_SEMESTERS_FULL = 8.0      # semesters at which tenure saturates (4 years)
INACTIVITY_PENALTY_MAX = 2.0     # continuous penalty cap (was a flat -1 in v1)
INACTIVITY_HORIZON_DAYS = 180.0  # days over which the penalty ramps to its max

SEGMENT_NAMES = ["Leaders", "Regulars", "Dormant veterans", "Rising newcomers"]
KMEANS_K = 4
KMEANS_SEED = 42
KMEANS_ITERS = 50

VECTOR_COLS = [
    "v_activity",
    "v_contribution",
    "v_learning",
    "v_consistency",
    "v_tenure",
]

MIN_SCORE = 0.0
MAX_SCORE = 10.0

FAKE_DATA_DIR = Path(__file__).parent / "fake_data"


def _ts(value) -> pd.Timestamp:
    return pd.Timestamp(value)


def _decay_weights(dates: pd.Series, ref: pd.Timestamp) -> np.ndarray:
    """exp(-ln2 * age / half_life): an event today weighs 1, one half-life ago 0.5."""
    age_days = (ref - dates).dt.total_seconds() / 86400.0
    return np.exp(-np.log(2.0) * age_days.clip(lower=0) / DECAY_HALF_LIFE_DAYS)


# ── Vector computation ──────────────────────────────────────────────────────
def compute_vectors(
    members: pd.DataFrame,
    participations: pd.DataFrame,
    certifications: pd.DataFrame,
    applications: pd.DataFrame,
    skills: pd.DataFrame | None = None,
    member_skill: pd.DataFrame | None = None,
    ref_date=None,
) -> pd.DataFrame:
    """Compute the 5 engagement vectors + composite for every member.

    Returns a DataFrame indexed by member_id with the vector columns,
    ``composite``, ``penalty`` and a ``details`` dict column.
    """
    ref = _ts(ref_date or datetime.now())

    members = members.copy()
    members["id"] = members["id"].astype(str)
    members["date_adhesion"] = pd.to_datetime(members["date_adhesion"], errors="coerce")

    parts = participations.copy()
    parts["date"] = pd.to_datetime(parts["date"], errors="coerce")
    parts["member_id"] = parts["member_id"].astype(str)
    past_parts = parts[parts["date"] <= ref].copy()

    certs = certifications.copy()
    certs["date_obtention"] = pd.to_datetime(certs["date_obtention"], errors="coerce")
    certs["member_id"] = certs["member_id"].astype(str)
    validated = certs[certs["validee"] == True].copy()  # noqa: E712
    validated = validated[validated["date_obtention"] <= ref]

    index = pd.Index(members["id"], name="member_id")
    out = pd.DataFrame(index=index)

    # V1 — Activity: time-decayed event count (recent engagement dominates).
    if past_parts.empty:
        out["v_activity"] = 0.0
        last_activity = pd.Series(pd.NaT, index=index)
    else:
        past_parts["decay"] = _decay_weights(past_parts["date"], ref)
        decayed = past_parts.groupby("member_id")["decay"].sum()
        out["v_activity"] = (decayed.reindex(index).fillna(0.0) / ACTIVITY_TARGET).clip(upper=1.0) * 10
        last_activity = past_parts.groupby("member_id")["date"].max().reindex(index)

    # V2 — Contribution: role-weighted points over the last year.
    if past_parts.empty:
        out["v_contribution"] = 0.0
    else:
        year_ago = ref - pd.Timedelta(days=365)
        recent = past_parts[past_parts["date"] > year_ago].copy()
        recent["role_pts"] = recent["role"].map(ROLE_POINTS).fillna(0.15)
        rp = recent.groupby("member_id")["role_pts"].sum().reindex(index).fillna(0.0)
        out["v_contribution"] = (rp / CONTRIBUTION_TARGET).clip(upper=1.0) * 10

    # V3 — Learning: validated certs (saturating) + skill breadth.
    cert_counts = validated.groupby("member_id").size().reindex(index).fillna(0)
    cert_part = (cert_counts / CERT_TARGET).clip(upper=1.0)
    n_skills_total = len(skills) if skills is not None and len(skills) else 20
    if member_skill is not None and len(member_skill):
        ms = member_skill.copy()
        ms["member_id"] = ms["member_id"].astype(str)
        ms["skill_id"] = ms["skill_id"].astype(int)
        breadth = ms.groupby("member_id")["skill_id"].nunique().reindex(index).fillna(0)
        breadth_ratio = (breadth / n_skills_total).clip(upper=1.0)
    else:
        breadth_ratio = pd.Series(0.0, index=index)
    out["v_learning"] = (
        (1.0 - SKILL_BREADTH_SHARE) * cert_part + SKILL_BREADTH_SHARE * breadth_ratio
    ) * 10

    # V4 — Consistency & momentum.
    now_90 = ref - pd.Timedelta(days=90)
    prev_90 = ref - pd.Timedelta(days=180)
    if past_parts.empty:
        out["v_consistency"] = 0.0
    else:
        window_start = ref - pd.Timedelta(days=CONSISTENCY_MONTHS * 30.44)
        recent = past_parts[past_parts["date"] > window_start]
        months_active = (
            recent.assign(month=recent["date"].dt.to_period("M"))
            .groupby("member_id")["month"].nunique()
            .reindex(index).fillna(0)
        )
        months_possible = (
            (ref - members.set_index("id")["date_adhesion"].reindex(index)).dt.days / 30.44
        ).clip(lower=1.0, upper=CONSISTENCY_MONTHS).fillna(1.0)
        consistency = (months_active / months_possible).clip(upper=1.0)

        last90 = past_parts[past_parts["date"] > now_90].groupby("member_id").size()
        prev90 = past_parts[
            (past_parts["date"] > prev_90) & (past_parts["date"] <= now_90)
        ].groupby("member_id").size()
        last90 = last90.reindex(index).fillna(0)
        prev90 = prev90.reindex(index).fillna(0)

        momentum = np.where(
            (prev90 == 0) & (last90 == 0),
            0.5,  # no signal in either window -> neutral
            np.clip(last90 / np.maximum(prev90, 1.0), 0.0, 2.0) / 2.0,
        )
        out["v_consistency"] = (
            (1.0 - MOMENTUM_SHARE) * consistency + MOMENTUM_SHARE * pd.Series(momentum, index=index)
        ) * 10

    # V5 — Tenure: capped so presence can never dominate the score.
    # NOTE: assign positionally (.to_numpy()) — `out` is indexed by member_id
    # while this series carries the members frame's RangeIndex; index-aligned
    # assignment here would silently produce all-NaN.
    months_since = ((ref - members["date_adhesion"]).dt.days / 30.44).clip(lower=0).fillna(0)
    semesters = np.floor(months_since / 6.0)
    out["v_tenure"] = ((semesters / TENURE_SEMESTERS_FULL).clip(upper=1.0) * 10).to_numpy()

    # Continuous inactivity penalty (replaces the flat -1 of the barème).
    days_since = (ref - last_activity).dt.total_seconds() / 86400.0
    days_since = days_since.fillna((ref - members.set_index("id")["date_adhesion"].reindex(index)).dt.days)
    penalty = (
        pd.Series(days_since, index=index).clip(lower=0) / INACTIVITY_HORIZON_DAYS
    ).clip(upper=1.0) * INACTIVITY_PENALTY_MAX

    composite = sum(VECTOR_WEIGHTS[c] * out[c] for c in VECTOR_COLS) - penalty
    out["penalty"] = penalty.round(2)
    out["composite"] = composite.clip(MIN_SCORE, MAX_SCORE).round(2)

    for c in VECTOR_COLS:
        out[c] = out[c].round(2)
    return out.reset_index()


# ── Segments: k-means in pure numpy, deterministic ──────────────────────────
def _kmeans(X: np.ndarray, k: int, seed: int = KMEANS_SEED, iters: int = KMEANS_ITERS):
    rng = np.random.RandomState(seed)
    centroids = X[rng.choice(len(X), size=k, replace=False)]
    labels = np.zeros(len(X), dtype=int)
    for _ in range(iters):
        dists = ((X[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        new_labels = dists.argmin(axis=1)
        for j in range(k):
            members_j = X[new_labels == j]
            if len(members_j) == 0:  # re-seed an empty cluster at the farthest point
                farthest = dists[np.arange(len(X)), new_labels].argmax()
                centroids[j] = X[farthest]
            else:
                centroids[j] = members_j.mean(axis=0)
        if (new_labels == labels).all():
            break
        labels = new_labels
    return labels, centroids


def assign_segments(vectors: pd.DataFrame) -> pd.DataFrame:
    """Add a ``segment`` column: seeded k-means over the z-scored vectors,
    centroids mapped to stable, human-readable segment names."""
    df = vectors.copy()
    X = df[VECTOR_COLS].to_numpy(dtype=float)
    mu, sd = X.mean(axis=0), X.std(axis=0)
    sd[sd == 0] = 1.0
    Z = (X - mu) / sd

    if len(df) < KMEANS_K:
        df["segment"] = "Regulars"
        return df

    labels, centroids = _kmeans(Z, KMEANS_K)
    # Name clusters from their centroid profile (stable across runs):
    act = centroids[:, VECTOR_COLS.index("v_activity")]
    contrib = centroids[:, VECTOR_COLS.index("v_contribution")]
    cons = centroids[:, VECTOR_COLS.index("v_consistency")]
    ten = centroids[:, VECTOR_COLS.index("v_tenure")]

    order = []
    leaders = (act + contrib).argmax()
    order.append(leaders)
    rest = [i for i in range(KMEANS_K) if i != leaders]
    regulars = max(rest, key=lambda i: cons[i])
    order.append(regulars)
    rest = [i for i in rest if i != regulars]
    dormant = max(rest, key=lambda i: ten[i] - act[i])
    order.append(dormant)
    rest = [i for i in rest if i != dormant]
    order.append(rest[0])

    mapping = dict(zip(order, SEGMENT_NAMES))
    df["segment"] = [mapping[l] for l in labels]
    return df


# ── Attrition risk: logistic regression in pure numpy ───────────────────────
def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def _auc(y: np.ndarray, scores: np.ndarray) -> float:
    """Rank-based AUC (handles ties with mid-ranks)."""
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    # mid-ranks for ties
    vals, inv, counts = np.unique(scores, return_inverse=True, return_counts=True)
    cum = np.cumsum(counts)
    for i, c in enumerate(counts):
        if c > 1:
            mask = inv == i
            ranks[mask] = cum[i] - (c - 1) / 2.0
    pos = y.sum()
    neg = len(y) - pos
    if pos == 0 or neg == 0:
        return 0.5
    return float((ranks[y == 1].sum() - pos * (pos + 1) / 2.0) / (pos * neg))


def fit_attrition_model(vectors: pd.DataFrame, participations: pd.DataFrame, ref_date=None):
    """Fit logistic regression: which vector profiles end up dormant (no
    participation in the 90 days before ``ref``)? Returns (model, df_with_risk).

    The model is intentionally simple (5 features + intercept, gradient
    descent, fixed seed) so it is fully reproducible without sklearn.
    """
    ref = _ts(ref_date or datetime.now())
    df = vectors.copy()
    parts = participations.copy()
    parts["date"] = pd.to_datetime(parts["date"], errors="coerce")
    parts["member_id"] = parts["member_id"].astype(str)
    window_start = ref - pd.Timedelta(days=90)
    recent = set(parts[parts["date"] > window_start]["member_id"])
    y = (~df["member_id"].isin(recent)).astype(float).to_numpy()

    X = df[VECTOR_COLS].to_numpy(dtype=float)
    mu, sd = X.mean(axis=0), X.std(axis=0)
    sd[sd == 0] = 1.0
    Z = (X - mu) / sd
    Zb = np.hstack([Z, np.ones((len(Z), 1))])

    rng = np.random.RandomState(0)
    w = rng.normal(scale=0.01, size=Zb.shape[1])
    lr = 0.1
    for _ in range(500):
        p = _sigmoid(Zb @ w)
        grad = Zb.T @ (p - y) / len(y)
        w -= lr * grad

    proba = _sigmoid(Zb @ w)
    df["risk_pct"] = (proba * 100).round(1)
    model = {
        "weights": dict(zip(VECTOR_COLS, w[:-1].round(4))),
        "intercept": round(float(w[-1]), 4),
        "feature_mean": mu.round(4).tolist(),
        "feature_std": sd.round(4).tolist(),
        "auc_train": round(_auc(y, proba), 3),
        "n_positive": int(y.sum()),
    }
    return model, df


# ── Pipeline ────────────────────────────────────────────────────────────────
def load_fake_data(data_dir: Path | str | None = None) -> tuple[pd.DataFrame, ...]:
    data_dir = Path(data_dir) if data_dir else FAKE_DATA_DIR
    members = pd.read_csv(data_dir / "members.csv")
    participations = pd.read_csv(data_dir / "event_participation.csv")
    certifications = pd.read_csv(data_dir / "certifications.csv")
    applications = pd.read_csv(data_dir / "travel_grant_applications.csv")
    skills = pd.read_csv(data_dir / "skills.csv")
    member_skill = pd.read_csv(data_dir / "member_skill.csv")
    return members, participations, certifications, applications, skills, member_skill


def run_pipeline(data_dir: Path | str | None = None, ref_date=None):
    """Compute vectors -> segments -> attrition risk. Returns (df, model)."""
    members, participations, certifications, applications, skills, member_skill = (
        load_fake_data(data_dir)
    )
    vectors = compute_vectors(
        members, participations, certifications, applications,
        skills=skills, member_skill=member_skill, ref_date=ref_date,
    )
    vectors = assign_segments(vectors)
    model, vectors = fit_attrition_model(vectors, participations, ref_date=ref_date)
    vectors["date_calcul"] = _ts(ref_date or datetime.now())
    return vectors, model


def main(data_dir: Path | str | None = None) -> pd.DataFrame:
    data_dir = Path(data_dir) if data_dir else FAKE_DATA_DIR
    vectors, model = run_pipeline(data_dir)

    out_cols = ["member_id", *VECTOR_COLS, "penalty", "composite", "segment",
                "risk_pct", "date_calcul"]
    out_path = data_dir / "engagement_vectors.csv"
    vectors[out_cols].to_csv(out_path, index=False)

    print(f"Engagement vectors written to {out_path}")
    print(f"  members: {len(vectors)}")
    print(f"  composite min/max/mean: {vectors['composite'].min()} / "
          f"{vectors['composite'].max()} / {vectors['composite'].mean():.2f}")
    print("  segments:")
    for seg, n in vectors["segment"].value_counts().items():
        print(f"    {seg:<18}: {n}")
    print(f"  attrition model AUC (train): {model['auc_train']}")
    print(f"  dormant positives: {model['n_positive']}")
    return vectors


if __name__ == "__main__":
    main()
