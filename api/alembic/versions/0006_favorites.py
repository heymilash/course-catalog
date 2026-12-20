"""Add personal course favorites.

Revision ID: 0006
Revises: 0005
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("favorites",
        sa.Column("student_id", sa.BigInteger(), sa.ForeignKey("students.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("course_id", sa.Text(), sa.ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True))
    op.create_index(op.f("favorites_course_id_idx"), "favorites", ["course_id"])


def downgrade():
    op.drop_table("favorites")
