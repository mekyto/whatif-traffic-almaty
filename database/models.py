"""Persistent data model. Foreign keys and CHECKs are enforced by PostgreSQL.

Relationships include Intersection -> Road (1:N, twice) and Road -> Scenario (1:N).
"""

from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Index, Integer, String, UniqueConstraint, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(10), nullable=False, server_default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=true())

    scenarios: Mapped[list["Scenario"]] = relationship(
        back_populates="owner", passive_deletes=True
    )

    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
        Index("uq_users_username_lower", func.lower(username), unique=True),
        Index("uq_users_email_lower", func.lower(email), unique=True),
    )


class Intersection(Base):
    __tablename__ = "intersections"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)

    outgoing_roads: Mapped[list["Road"]] = relationship(
        back_populates="source_intersection", foreign_keys="Road.source", passive_deletes=True
    )
    incoming_roads: Mapped[list["Road"]] = relationship(
        back_populates="target_intersection", foreign_keys="Road.target", passive_deletes=True
    )
    originating_demands: Mapped[list["Demand"]] = relationship(
        back_populates="origin_intersection", foreign_keys="Demand.origin", passive_deletes=True
    )
    ending_demands: Mapped[list["Demand"]] = relationship(
        back_populates="destination_intersection", foreign_keys="Demand.destination", passive_deletes=True
    )


class Road(Base):
    __tablename__ = "roads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    source: Mapped[str] = mapped_column(
        String(20), ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    target: Mapped[str] = mapped_column(
        String(20), ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    length_km: Mapped[float] = mapped_column(Float, nullable=False)
    speed_kmh: Mapped[int] = mapped_column(Integer, nullable=False)
    lanes: Mapped[int] = mapped_column(Integer, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    green_ratio: Mapped[float] = mapped_column(Float, nullable=False)

    source_intersection: Mapped[Intersection] = relationship(
        back_populates="outgoing_roads", foreign_keys=[source]
    )
    target_intersection: Mapped[Intersection] = relationship(
        back_populates="incoming_roads", foreign_keys=[target]
    )
    scenarios: Mapped[list["Scenario"]] = relationship(back_populates="road", passive_deletes=True)

    __table_args__ = (
        CheckConstraint("source <> target", name="ck_roads_different_nodes"),
        CheckConstraint("length_km > 0 AND length_km <= 30", name="ck_roads_length"),
        CheckConstraint("speed_kmh >= 10 AND speed_kmh <= 120", name="ck_roads_speed"),
        CheckConstraint("lanes >= 1 AND lanes <= 8", name="ck_roads_lanes"),
        CheckConstraint("capacity >= 100 AND capacity <= 10000", name="ck_roads_capacity"),
        CheckConstraint("green_ratio >= 0.2 AND green_ratio <= 0.9", name="ck_roads_signal"),
        Index("uq_roads_name_lower", func.lower(name), unique=True),
    )


class Demand(Base):
    __tablename__ = "demands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    origin: Mapped[str] = mapped_column(
        String(20), ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    destination: Mapped[str] = mapped_column(
        String(20), ForeignKey("intersections.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    vehicles: Mapped[int] = mapped_column(Integer, nullable=False)

    origin_intersection: Mapped[Intersection] = relationship(
        back_populates="originating_demands", foreign_keys=[origin]
    )
    destination_intersection: Mapped[Intersection] = relationship(
        back_populates="ending_demands", foreign_keys=[destination]
    )

    __table_args__ = (
        CheckConstraint("origin <> destination", name="ck_demands_different_nodes"),
        CheckConstraint("vehicles >= 1 AND vehicles <= 10000", name="ck_demands_vehicles"),
    )


class Scenario(Base):
    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(20), nullable=False)
    road_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roads.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    green_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)

    # NULL only for scenarios created in V2, before users existed.
    # These legacy scenarios are accessible only to administrators.
    owner_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    road: Mapped[Road] = relationship(back_populates="scenarios")
    owner: Mapped[User | None] = relationship(back_populates="scenarios")

    __table_args__ = (
        CheckConstraint(
            "scenario_type IN ('closure', 'bus_lane', 'traffic_light')", name="ck_scenario_type"
        ),
        CheckConstraint(
            "(scenario_type = 'traffic_light' AND green_ratio BETWEEN 0.2 AND 0.9) "
            "OR (scenario_type <> 'traffic_light' AND green_ratio IS NULL)",
            name="ck_scenario_signal_fields",
        ),
        Index("uq_scenarios_name_lower", func.lower(name), unique=True),
    )
