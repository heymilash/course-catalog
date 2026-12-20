"""Add course tags.

Revision ID: 0007
Revises: 0006
"""
from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("tags",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False, unique=True))
    op.create_table("course_tags",
        sa.Column("course_id", sa.Text(), sa.ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("tag_id", sa.BigInteger(), sa.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True))
    op.create_index(op.f("course_tags_tag_id_idx"), "course_tags", ["tag_id"])


def downgrade():
    op.drop_table("course_tags")
    op.drop_table("tags")
