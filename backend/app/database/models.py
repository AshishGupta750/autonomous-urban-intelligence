from datetime import datetime, timezone
from enum import Enum as PyEnum

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DataOrigin(str, PyEnum):
    LIVE = "live"
    DELAYED = "delayed"
    HISTORICAL = "historical"
    AI_PREDICTION = "ai_prediction"
    SIMULATED = "simulated"


class QualityStatus(str, PyEnum):
    VALID = "valid"
    STALE = "stale"
    DEGRADED = "degraded"
    INVALID = "invalid"


class City(Base):
    __tablename__ = "cities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    state: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(120), nullable=False)
    timezone_name: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lon: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_geom = mapped_column(Geometry(geometry_type="POLYGON", srid=4326), nullable=True)
    config_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    zones: Mapped[list["GeographicalZone"]] = relationship(back_populates="city", cascade="all, delete-orphan")


class GeographicalZone(Base):
    __tablename__ = "geographical_zones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    zone_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    zone_type: Mapped[str] = mapped_column(String(64), nullable=False)
    population_est: Mapped[int] = mapped_column(Integer, default=0)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lon: Mapped[float] = mapped_column(Float, nullable=False)
    base_energy_mw: Mapped[float] = mapped_column(Float, default=20.0)
    base_water_m3h: Mapped[float] = mapped_column(Float, default=500.0)
    flood_susceptibility: Mapped[float] = mapped_column(Float, default=0.2)
    geom = mapped_column(Geometry(geometry_type="POLYGON", srid=4326), nullable=True)

    city: Mapped["City"] = relationship(back_populates="zones")


class Road(Base):
    __tablename__ = "roads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    osm_way_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), default="Unnamed Road")
    highway_type: Mapped[str] = mapped_column(String(64), nullable=False)
    lanes: Mapped[int] = mapped_column(Integer, default=2)
    maxspeed_kph: Mapped[float] = mapped_column(Float, default=40.0)
    length_m: Mapped[float] = mapped_column(Float, default=0.0)
    flood_susceptibility: Mapped[float] = mapped_column(Float, default=0.1)
    geom = mapped_column(Geometry(geometry_type="LINESTRING", srid=4326), nullable=False)


class Intersection(Base):
    __tablename__ = "intersections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    osm_node_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    has_traffic_signal: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    sumo_junction_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    geom = mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=False)


class PublicFacility(Base):
    __tablename__ = "public_facilities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    osm_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    facility_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=100)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    geom = mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=False)


class TrafficObservation(Base):
    __tablename__ = "traffic_observations"
    __table_args__ = (Index("ix_traffic_obs_time_node", "intersection_id", "observed_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    intersection_id: Mapped[int] = mapped_column(ForeignKey("intersections.id", ondelete="CASCADE"), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    vehicle_count: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_speed_kph: Mapped[float] = mapped_column(Float, nullable=False)
    queue_length_m: Mapped[float] = mapped_column(Float, nullable=False)
    waiting_time_s: Mapped[float] = mapped_column(Float, nullable=False)
    congestion_index: Mapped[float] = mapped_column(Float, default=0.0)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(32), default=DataOrigin.SIMULATED.value, nullable=False)
    quality_status: Mapped[str] = mapped_column(String(32), default=QualityStatus.VALID.value, nullable=False)


class WeatherObservation(Base):
    __tablename__ = "weather_observations"
    __table_args__ = (Index("ix_weather_obs_city_time", "city_id", "observed_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    zone_id: Mapped[int | None] = mapped_column(ForeignKey("geographical_zones.id", ondelete="SET NULL"), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    humidity_pct: Mapped[float] = mapped_column(Float, nullable=False)
    precipitation_mm: Mapped[float] = mapped_column(Float, default=0.0)
    wind_speed_kmh: Mapped[float] = mapped_column(Float, default=0.0)
    solar_radiation_wm2: Mapped[float] = mapped_column(Float, default=0.0)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(32), default=DataOrigin.LIVE.value, nullable=False)
    quality_status: Mapped[str] = mapped_column(String(32), default=QualityStatus.VALID.value, nullable=False)


class EnvironmentalMeasurement(Base):
    __tablename__ = "environmental_measurements"
    __table_args__ = (Index("ix_env_obs_zone_time", "zone_id", "observed_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    zone_id: Mapped[int | None] = mapped_column(ForeignKey("geographical_zones.id", ondelete="SET NULL"), nullable=True)
    station_name: Mapped[str] = mapped_column(String(160), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    pm25: Mapped[float | None] = mapped_column(Float, nullable=True)
    pm10: Mapped[float | None] = mapped_column(Float, nullable=True)
    no2: Mapped[float | None] = mapped_column(Float, nullable=True)
    co: Mapped[float | None] = mapped_column(Float, nullable=True)
    aqi_index: Mapped[float] = mapped_column(Float, nullable=False)
    ndvi_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(32), default=DataOrigin.LIVE.value, nullable=False)
    quality_status: Mapped[str] = mapped_column(String(32), default=QualityStatus.VALID.value, nullable=False)


class EnergyObservation(Base):
    __tablename__ = "energy_observations"
    __table_args__ = (Index("ix_energy_obs_zone_time", "zone_id", "observed_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    zone_id: Mapped[int] = mapped_column(ForeignKey("geographical_zones.id", ondelete="CASCADE"), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    demand_mw: Mapped[float] = mapped_column(Float, nullable=False)
    capacity_mw: Mapped[float] = mapped_column(Float, nullable=False)
    load_factor: Mapped[float] = mapped_column(Float, nullable=False)
    renewable_share_pct: Mapped[float] = mapped_column(Float, default=18.0)
    anomaly_score: Mapped[float] = mapped_column(Float, default=0.0)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(32), default=DataOrigin.SIMULATED.value, nullable=False)
    quality_status: Mapped[str] = mapped_column(String(32), default=QualityStatus.VALID.value, nullable=False)


class WaterObservation(Base):
    __tablename__ = "water_observations"
    __table_args__ = (Index("ix_water_obs_zone_time", "zone_id", "observed_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    zone_id: Mapped[int] = mapped_column(ForeignKey("geographical_zones.id", ondelete="CASCADE"), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    demand_m3h: Mapped[float] = mapped_column(Float, nullable=False)
    supply_m3h: Mapped[float] = mapped_column(Float, nullable=False)
    reservoir_level_pct: Mapped[float] = mapped_column(Float, nullable=False)
    pressure_bar: Mapped[float] = mapped_column(Float, nullable=False)
    leakage_suspicion_score: Mapped[float] = mapped_column(Float, default=0.0)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(32), default=DataOrigin.SIMULATED.value, nullable=False)
    quality_status: Mapped[str] = mapped_column(String(32), default=QualityStatus.VALID.value, nullable=False)


class EmergencyEvent(Base):
    __tablename__ = "emergency_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    incident_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[int] = mapped_column(Integer, default=3)
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    location_geom = mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=True)
    assigned_facility_id: Mapped[int | None] = mapped_column(ForeignKey("public_facilities.id"), nullable=True)
    route_geom = mapped_column(Geometry(geometry_type="LINESTRING", srid=4326), nullable=True)
    estimated_eta_s: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    data_origin: Mapped[str] = mapped_column(String(32), default=DataOrigin.SIMULATED.value, nullable=False)


class AIPrediction(Base):
    __tablename__ = "ai_predictions"
    __table_args__ = (Index("ix_ai_pred_agent_time", "agent_name", "prediction_timestamp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_metric: Mapped[str] = mapped_column(String(80), nullable=False)
    zone_id: Mapped[int | None] = mapped_column(ForeignKey("geographical_zones.id", ondelete="SET NULL"), nullable=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    prediction_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    horizon_minutes: Mapped[int] = mapped_column(Integer, default=60)
    predicted_value: Mapped[float] = mapped_column(Float, nullable=False)
    ci_lower: Mapped[float | None] = mapped_column(Float, nullable=True)
    ci_upper: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False)


class AgentDecision(Base):
    __tablename__ = "agent_decisions"
    __table_args__ = (Index("ix_agent_decision_time", "agent_name", "decision_timestamp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("simulation_sessions.id", ondelete="SET NULL"), nullable=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    decision_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    action_type: Mapped[str] = mapped_column(String(80), nullable=False)
    action_payload_json: Mapped[dict] = mapped_column(JSON, default=dict)
    reward_estimate: Mapped[float] = mapped_column(Float, default=0.0)
    explanation_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_coordinated: Mapped[bool] = mapped_column(Boolean, default=False)
    is_advisory_only: Mapped[bool] = mapped_column(Boolean, default=True)


class SimulationSession(Base):
    __tablename__ = "simulation_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    scenario_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    control_mode: Mapped[str] = mapped_column(String(64), nullable=False)
    parameters_json: Mapped[dict] = mapped_column(JSON, default=dict)
    metrics_summary_json: Mapped[dict] = mapped_column(JSON, default=dict)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DataSourceHealth(Base):
    __tablename__ = "data_source_health"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    endpoint_url: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False)
    last_checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error_msg: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
