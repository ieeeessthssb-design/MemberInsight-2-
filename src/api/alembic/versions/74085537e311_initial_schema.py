"""initial schema

Revision ID: 74085537e311
Revises: 
Create Date: 2026-08-28 04:56:11.763825

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


# revision identifiers, used by Alembic.
revision: str = '74085537e311'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all tables for the MemberInsight platform."""

    # --- Members ---
    op.create_table(
        'members',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('nom', sa.String(100), nullable=False),
        sa.Column('prenom', sa.String(100), nullable=False),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('annee', sa.Integer, nullable=False),
        sa.Column('specialite', sa.String(100), nullable=False),
        sa.Column('date_adhesion', sa.Date, nullable=False),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default=sa.text('true')),
    )

    # --- Skills ---
    op.create_table(
        'skills',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('nom', sa.String(100), nullable=False, unique=True),
    )

    # --- MemberSkill (many-to-many) ---
    op.create_table(
        'member_skill',
        sa.Column('member_id', UUID(as_uuid=True), sa.ForeignKey('members.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('skill_id', sa.Integer, sa.ForeignKey('skills.id', ondelete='CASCADE'), primary_key=True),
    )

    # --- Certifications ---
    op.create_table(
        'certifications',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('member_id', UUID(as_uuid=True), sa.ForeignKey('members.id', ondelete='CASCADE'), nullable=False),
        sa.Column('nom', sa.String(200), nullable=False),
        sa.Column('date_obtention', sa.Date, nullable=False),
        sa.Column('validee', sa.Boolean, nullable=False, server_default=sa.text('false')),
    )
    op.create_index('ix_certifications_member_id', 'certifications', ['member_id'])

    # --- Events ---
    op.create_table(
        'events',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('titre', sa.String(200), nullable=False),
        sa.Column('date', sa.Date, nullable=False),
        sa.Column('type', sa.String(50), nullable=False),
    )
    op.create_index('ix_events_type', 'events', ['type'])

    # --- EventParticipation ---
    op.create_table(
        'event_participation',
        sa.Column('member_id', UUID(as_uuid=True), sa.ForeignKey('members.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('event_id', sa.Integer, sa.ForeignKey('events.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('date', sa.Date, nullable=False),
    )

    # --- Travel Grant Applications ---
    op.create_table(
        'travel_grant_applications',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('member_id', UUID(as_uuid=True), sa.ForeignKey('members.id', ondelete='CASCADE'), nullable=False),
        sa.Column('date_soumission', sa.Date, nullable=False),
        sa.Column('statut', sa.String(20), nullable=False, server_default='Pending'),
    )
    op.create_index('ix_travel_grant_applications_member_id', 'travel_grant_applications', ['member_id'])
    op.create_index('ix_travel_grant_applications_statut', 'travel_grant_applications', ['statut'])

    # --- Engagement Scores ---
    op.create_table(
        'engagement_scores',
        sa.Column('member_id', UUID(as_uuid=True), sa.ForeignKey('members.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('score', sa.Float, nullable=False),
        sa.Column('date_calcul', sa.Date, nullable=False),
        sa.Column('details', JSONB, nullable=True),
    )


def downgrade() -> None:
    """Drop all tables."""
    op.drop_table('engagement_scores')
    op.drop_table('travel_grant_applications')
    op.drop_table('event_participation')
    op.drop_table('events')
    op.drop_table('certifications')
    op.drop_table('member_skill')
    op.drop_table('skills')
    op.drop_table('members')
