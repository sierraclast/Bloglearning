"""Add author relationship

Revision ID: 3df1eab8685c
Revises: 20e7231218e7
Create Date: 2026-12-27 17:24:31.620990

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3df1eab8685c'
down_revision = '20e7231218e7'
branch_labels = None
depends_on = None


def upgrade():

    # 1. Verify user ID 1 exists if there are existing posts
    conn = op.get_bind()

    post_count = conn.execute(
        sa.text("SELECT COUNT(*) FROM blog_posts")
    ).scalar_one()

    user_count = conn.execute(
        sa.text("SELECT COUNT(*) FROM users WHERE id = 1")
    ).scalar_one()

    if post_count > 0 and user_count != 1:
        raise RuntimeError("User ID 1 does not exist")

    # 2. Add the new column temporarily allowing NULL
    op.add_column(
        "blog_posts",
        sa.Column("author_id", sa.Integer(), nullable=True)
    )

    # 3. Assign all existing posts to user ID 1
    op.execute(
        "UPDATE blog_posts SET author_id = 1"
    )

    # 4. Apply constraints and remove the old column
    with op.batch_alter_table("blog_posts") as batch_op:

        batch_op.alter_column(
            "author_id",
            existing_type=sa.Integer(),
            nullable=False
        )

        batch_op.create_foreign_key(
            "fk_blog_posts_author_id_users",
            "users",
            ["author_id"],
            ["id"]
        )

        batch_op.drop_column("author")


def downgrade():

    # 1. Recreate the old author column
    op.add_column(
        "blog_posts",
        sa.Column("author", sa.String(250), nullable=True)
    )

    # 2. Retrieve the author's name from the users table
    op.execute("""
        UPDATE blog_posts
        SET author = (
            SELECT users.name
            FROM users
            WHERE users.id = blog_posts.author_id
        )
    """)

    # 3. Restore the original schema
    with op.batch_alter_table("blog_posts") as batch_op:

        batch_op.alter_column(
            "author",
            existing_type=sa.String(250),
            nullable=False
        )

        batch_op.drop_constraint(
            "fk_blog_posts_author_id_users",
            type_="foreignkey"
        )

        batch_op.drop_column("author_id")