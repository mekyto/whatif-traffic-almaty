"""Users and scenario ownership; preserve all pre-existing V2 rows.

Revision ID: 0002_auth
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_auth"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(30), nullable=False, unique=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(10), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )
    op.create_index("uq_users_username_lower", "users", [sa.text("lower(username)")], unique=True)
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)
    # Nullable for backward compatibility: V2 scenarios have no owner.
    # In V3 they are restricted to admins instead of being exposed to all users.
    with op.batch_alter_table("scenarios") as batch:
        batch.add_column(sa.Column("owner_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_scenarios_owner", "users", ["owner_id"], ["id"], ondelete="RESTRICT")
        batch.create_index("ix_scenarios_owner_id", ["owner_id"])


def downgrade():
    with op.batch_alter_table("scenarios") as batch:
        batch.drop_index("ix_scenarios_owner_id")
        batch.drop_constraint("fk_scenarios_owner", type_="foreignkey")
        batch.drop_column("owner_id")
    # SQLite's batch table rebuild cannot reflect expression indexes.
    # Restore the V2 index so downgrade to base can clean up correctly.
    if op.get_bind().dialect.name == "sqlite":
        op.create_index("uq_scenarios_name_lower", "scenarios", [sa.text("lower(name)")], unique=True)
    op.drop_index("uq_users_email_lower", table_name="users")
    op.drop_index("uq_users_username_lower", table_name="users")
    op.drop_table("users")
