"""engagement_scores: surrogate id PK for score history

Revision ID: a1b2c3d4e5f6
Revises: 74085537e311
Create Date: 2026-09-05 00:00:00.000000

EngagementScore is derived data with a history (ADR-0002): the scoring
pipeline appends a new row per recalculation. The old schema used
``member_id`` as the primary key, allowing only one score per member.
This migration replaces it with an autoincrement surrogate ``id`` and
keeps an index on ``member_id`` (latest score per member is selected via
``date_calcul``, as the CRUD layer already does).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "74085537e311"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Give engagement_scores a surrogate id PK and backfill existing rows."""
    # Sequence driving the new id column (also used for future inserts).
    op.execute("CREATE SEQUENCE IF NOT EXISTS engagement_scores_id_seq")

    # Add nullable first: Postgres does not backfill rows with volatile
    # defaults (nextval), so existing rows are filled explicitly below.
    op.add_column(
        "engagement_scores",
        sa.Column(
            "id",
            sa.Integer(),
            server_default=sa.text("nextval('engagement_scores_id_seq')"),
            nullable=True,
        ),
    )
    op.execute("UPDATE engagement_scores SET id = nextval('engagement_scores_id_seq')")
    op.alter_column(
        "engagement_scores", "id", existing_type=sa.Integer(), nullable=False
    )

    # Swap the primary key from member_id to id.
    op.drop_constraint("engagement_scores_pkey", "engagement_scores", type_="primary")
    op.create_primary_key("engagement_scores_pkey", "engagement_scores", ["id"])

    # Keep member_id indexed (fast latest-score lookups per member).
    op.create_index(
        "ix_engagement_scores_member_id", "engagement_scores", ["member_id"]
    )


def downgrade() -> None:
    """Restore member_id as the PK (history collapsed to the latest row)."""
    op.drop_index("ix_engagement_scores_member_id", table_name="engagement_scores")

    # Collapse history: keep only the most recent calculation per member.
    op.execute(
        """
        DELETE FROM engagement_scores es
        USING engagement_scores es2
        WHERE es.member_id = es2.member_id
          AND es.date_calcul < es2.date_calcul
        """
    )

    op.drop_constraint("engagement_scores_pkey", "engagement_scores", type_="primary")
    op.create_primary_key("engagement_scores_pkey", "engagement_scores", ["member_id"])
    op.drop_column("engagement_scores", "id")
    op.execute("DROP SEQUENCE IF EXISTS engagement_scores_id_seq")