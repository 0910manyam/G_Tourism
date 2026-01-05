"""empty message

Revision ID: 2e59d447cbb5
Revises: 20260105_add_profile_image_bio_to_user, 3a5421af51a9
Create Date: 2026-01-05 11:30:03.358344

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2e59d447cbb5'
down_revision = ('20260105_add_profile_image_bio_to_user', '3a5421af51a9')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
