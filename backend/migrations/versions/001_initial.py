"""initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2026-03-07 17:21:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create companies table
    op.create_table('companies',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('ico', sa.String(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('legal_form', sa.String(), nullable=True),
    sa.Column('address_street', sa.String(), nullable=True),
    sa.Column('address_city', sa.String(), nullable=True),
    sa.Column('address_zip', sa.String(), nullable=True),
    sa.Column('rpvs_partner_id', sa.Integer(), nullable=False),
    sa.Column('cislo_vlozky', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('ico'),
    sa.UniqueConstraint('rpvs_partner_id')
    )
    op.create_index(op.f('ix_companies_cislo_vlozky'), 'companies', ['cislo_vlozky'], unique=False)
    op.create_index(op.f('ix_companies_ico'), 'companies', ['ico'], unique=False)
    
    # Create persons table
    op.create_table('persons',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('first_name', sa.String(), nullable=False),
    sa.Column('last_name', sa.String(), nullable=False),
    sa.Column('dob', sa.Date(), nullable=True),
    sa.Column('title_prefix', sa.String(), nullable=True),
    sa.Column('title_suffix', sa.String(), nullable=True),
    sa.Column('dedup_key', sa.String(), nullable=False),
    sa.Column('is_public_official', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('dedup_key')
    )
    op.create_index(op.f('ix_persons_dedup_key'), 'persons', ['dedup_key'], unique=False)
    
    # Create documents table
    op.create_table('documents',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('rpvs_doc_id', sa.Integer(), nullable=False),
    sa.Column('cislo_vlozky', sa.String(), nullable=False),
    sa.Column('valid_from', sa.Date(), nullable=True),
    sa.Column('valid_to', sa.Date(), nullable=True),
    sa.Column('parsed_at', sa.DateTime(), nullable=True),
    sa.Column('raw_text_hash', sa.String(), nullable=True),
    sa.Column('detected_patterns', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('kuv_type_detected', sa.Enum('MANAGEMENT_SUBSTITUTE', 'REAL_OWNER', 'UNKNOWN', name='kuvtypedetected'), nullable=True),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('rpvs_doc_id')
    )
    
    # Create red_flags table
    op.create_table('red_flags',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('person_id', sa.Integer(), nullable=True),
    sa.Column('flag_type', sa.Enum('SECTION_6A_EXEMPTION', 'KUV_MANY_COMPANIES', 'FREQUENT_KUV_CHANGES', name='flagtype'), nullable=False),
    sa.Column('severity', sa.Enum('HIGH', 'MEDIUM', 'LOW', name='severity'), nullable=False),
    sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('detected_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['person_id'], ['persons.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create kuv_entries table
    op.create_table('kuv_entries',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('person_id', sa.Integer(), nullable=False),
    sa.Column('kuv_type', sa.Enum('MANAGEMENT_SUBSTITUTE', 'REAL_OWNER', 'UNKNOWN', name='kuvtype'), nullable=False),
    sa.Column('valid_from', sa.Date(), nullable=True),
    sa.Column('valid_to', sa.Date(), nullable=True),
    sa.Column('confidence_score', sa.Float(), nullable=True),
    sa.Column('source_document_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['person_id'], ['persons.id'], ),
    sa.ForeignKeyConstraint(['source_document_id'], ['documents.id'], ),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('kuv_entries')
    op.drop_table('red_flags')
    op.drop_table('documents')
    op.drop_index(op.f('ix_persons_dedup_key'), table_name='persons')
    op.drop_table('persons')
    op.drop_index(op.f('ix_companies_ico'), table_name='companies')
    op.drop_index(op.f('ix_companies_cislo_vlozky'), table_name='companies')
    op.drop_table('companies')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS kuvtype')
    op.execute('DROP TYPE IF EXISTS kuvtypedetected')
    op.execute('DROP TYPE IF EXISTS flagtype')
    op.execute('DROP TYPE IF EXISTS severity')
