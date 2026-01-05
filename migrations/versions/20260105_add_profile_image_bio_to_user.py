"""
Add profile_image and bio fields to User model
Revision ID: 20260105_add_profile_image_bio_to_user
Revises: None
Create Date: 2026-01-05
"""

revision = '20260105_add_profile_image_bio_to_user'
down_revision = None
branch_labels = None
depends_on = None
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.add_column('user', sa.Column('profile_image', sa.String(length=256), nullable=True))
    op.add_column('user', sa.Column('bio', sa.String(length=300), nullable=True))

def downgrade():
    op.drop_column('user', 'profile_image')
    op.drop_column('user', 'bio')
