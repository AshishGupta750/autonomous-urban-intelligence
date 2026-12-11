from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ProvenanceRecord(BaseModel):
    source_name: str
    data_origin: str = Field(description="live | delayed | historical | ai_prediction | simulated")
    quality_status: str = Field(description="valid | stale | degraded | invalid")
    observed_at: datetime
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    unit: str


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    database_connected: bool
    database_detail: str
    active_city: str
    advisory_only_mode: bool
    timestamp_utc: datetime


class CitySummaryResponse(BaseModel):
    city_name: str
    state: str
    country: str
    center_lat: float
    center_lon: float
    zone_count: int
    road_count: int
    intersection_count: int
    facility_count: int
    zones: List[Dict[str, Any]]
