"""Initial database infrastructure & UUID extension

Revision ID: 0001_initial
Revises: 
Create Date: 2026-11-17 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable UUID extension if using PostgreSQL
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(sa.text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'))
        op.execute(sa.text('CREATE EXTENSION IF NOT EXISTS "pgcrypto";'))
    
    # Create baseline infrastructure table for deployment sanity checks
    op.create_table(
        'system_metadata',
        sa.Column('key', sa.String(length=64), primary_key=True, nullable=False),
        sa.Column('value', sa.String(length=256), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('system_metadata')
