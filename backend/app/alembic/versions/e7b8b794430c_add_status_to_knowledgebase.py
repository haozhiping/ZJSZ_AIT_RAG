"""Add status to knowledgebase

Revision ID: e7b8b794430c
Revises: c8e9d1a2b3c4
Create Date: 2026-04-13 15:22:21.280891

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e7b8b794430c'
down_revision: Union[str, None] = 'c8e9d1a2b3c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('knowledgebases', sa.Column('status', sa.String(length=20), server_default='success', nullable=False))
    op.add_column('knowledgebases', sa.Column('error_msg', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('knowledgebases', 'error_msg')
    op.drop_column('knowledgebases', 'status')
