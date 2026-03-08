"""add registration and deletion dates

Revision ID: 002_add_dates
Revises: 001_initial
"""
from alembic import op
import sqlalchemy as sa


revision = '002_add_dates'
down_revision = '001_initial'


def upgrade():
    op.add_column('companies', sa.Column('registration_date', sa.Date(), nullable=True))
    op.add_column('companies', sa.Column('deletion_date', sa.Date(), nullable=True))


def downgrade():
    op.drop_column('companies', 'deletion_date')
    op.drop_column('companies', 'registration_date')
