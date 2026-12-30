"""Initial schema

Revision ID: 20e7231218e7
Revises: 
Create Date: 2026-12-27 16:44:44.581713

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20e7231218e7'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(100), nullable=False),
        sa.Column("password", sa.String(100), nullable=False),
        sa.Column("name", sa.String(1000), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email")
    )

    op.create_table(
        "blog_posts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(250), nullable=False),
        sa.Column("date", sa.String(250), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("author", sa.String(250), nullable=False),
        sa.Column("img_url", sa.String(250), nullable=False),
        sa.Column("subtitle", sa.String(250), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("title")
    )


def downgrade():
    op.drop_table("blog_posts")
    op.drop_table("users")

