"""Create intersection/road/demand/scenario tables and relationships.

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-15
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "intersections",
        sa.Column("code", sa.String(20), primary_key=True),
        sa.Column("name", sa.String(140), nullable=False, unique=True),
    )
    op.create_table(
        "roads",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("source", sa.String(20), sa.ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("target", sa.String(20), sa.ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("length_km", sa.Float(), nullable=False),
        sa.Column("speed_kmh", sa.Integer(), nullable=False),
        sa.Column("lanes", sa.Integer(), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("green_ratio", sa.Float(), nullable=False),
        sa.CheckConstraint("source <> target", name="ck_roads_different_nodes"),
        sa.CheckConstraint("length_km > 0 AND length_km <= 30", name="ck_roads_length"),
        sa.CheckConstraint("speed_kmh >= 10 AND speed_kmh <= 120", name="ck_roads_speed"),
        sa.CheckConstraint("lanes >= 1 AND lanes <= 8", name="ck_roads_lanes"),
        sa.CheckConstraint("capacity >= 100 AND capacity <= 10000", name="ck_roads_capacity"),
        sa.CheckConstraint("green_ratio >= 0.2 AND green_ratio <= 0.9", name="ck_roads_signal"),
    )
    op.create_index("ix_roads_source", "roads", ["source"])
    op.create_index("ix_roads_target", "roads", ["target"])
    op.create_index("uq_roads_name_lower", "roads", [sa.text("lower(name)")], unique=True)
    op.create_table(
        "demands",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("origin", sa.String(20), sa.ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("destination", sa.String(20), sa.ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("vehicles", sa.Integer(), nullable=False),
        sa.CheckConstraint("origin <> destination", name="ck_demands_different_nodes"),
        sa.CheckConstraint("vehicles >= 1 AND vehicles <= 10000", name="ck_demands_vehicles"),
    )
    op.create_index("ix_demands_origin", "demands", ["origin"])
    op.create_index("ix_demands_destination", "demands", ["destination"])
    op.create_table(
        "scenarios",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("scenario_type", sa.String(20), nullable=False),
        sa.Column("road_id", sa.Integer(), sa.ForeignKey("roads.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("green_ratio", sa.Float(), nullable=True),
        sa.CheckConstraint("scenario_type IN ('closure', 'bus_lane', 'traffic_light')", name="ck_scenario_type"),
        sa.CheckConstraint(
            "(scenario_type = 'traffic_light' AND green_ratio BETWEEN 0.2 AND 0.9) "
            "OR (scenario_type <> 'traffic_light' AND green_ratio IS NULL)",
            name="ck_scenario_signal_fields",
        ),
    )
    op.create_index("ix_scenarios_road_id", "scenarios", ["road_id"])
    op.create_index("uq_scenarios_name_lower", "scenarios", [sa.text("lower(name)")], unique=True)


def downgrade():
    op.drop_index("uq_scenarios_name_lower", table_name="scenarios")
    op.drop_index("ix_scenarios_road_id", table_name="scenarios")
    op.drop_table("scenarios")
    op.drop_index("ix_demands_destination", table_name="demands")
    op.drop_index("ix_demands_origin", table_name="demands")
    op.drop_table("demands")
    op.drop_index("uq_roads_name_lower", table_name="roads")
    op.drop_index("ix_roads_target", table_name="roads")
    op.drop_index("ix_roads_source", table_name="roads")
    op.drop_table("roads")
    op.drop_table("intersections")
