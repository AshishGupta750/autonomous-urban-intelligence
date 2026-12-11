from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Union

from geoalchemy2.elements import WKTElement
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.database.models import (
    City,
    DataOrigin,
    EmergencyEvent,
    PublicFacility,
    TrafficObservation,
)

logger = logging.getLogger("aui.emergency_router")

INCIDENT_TO_FACILITY = {
    "medical": ["hospital", "clinic"],
    "traffic_accident": ["hospital", "police"],
    "fire": ["fire_station"],
    "flood_rescue": ["fire_station", "police"],
}

SEVERITY_MAP = {
    "low": 1,
    "medium": 3,
    "high": 4,
    "critical": 5,
}


def _normalize_severity(severity: Union[int, str]) -> int:
    if isinstance(severity, int):
        return max(1, min(5, severity))
    s = str(severity).strip().lower()
    if s.isdigit():
        return max(1, min(5, int(s)))
    return SEVERITY_MAP.get(s, 3)


class EmergencyDispatchService:
    """
    Spatial emergency dispatch engine using PostGIS `ST_Distance` to select the closest
    responding facility and compute traffic-congestion-adjusted ETAs.
    """

    def dispatch_incident(
        self,
        db: Session,
        incident_type: str,
        severity: Union[int, str],
        latitude: float,
        longitude: float,
    ) -> Dict[str, Any]:
        city = db.query(City).first()
        if not city:
            raise RuntimeError("No city found in database; run scripts/ingest_city_geo.py first.")

        sev_int = _normalize_severity(severity)
        point_wkt = f"SRID=4326;POINT({longitude} {latitude})"
        incident_geom = WKTElement(f"POINT({longitude} {latitude})", srid=4326)

        preferred_types = INCIDENT_TO_FACILITY.get(incident_type.lower(), ["hospital", "fire_station"])

        dist_expr = func.ST_Distance(
            func.Geography(PublicFacility.geom),
            func.Geography(func.ST_GeogFromText(point_wkt)),
        ).label("distance_m")

        row = (
            db.query(PublicFacility, dist_expr)
            .filter(PublicFacility.facility_type.in_(preferred_types))
            .order_by(dist_expr.asc())
            .first()
        )
        if not row:
            row = db.query(PublicFacility, dist_expr).order_by(dist_expr.asc()).first()

        assigned_facility: Optional[PublicFacility] = row[0] if row else None
        straight_dist_m = float(row[1]) if row and row[1] is not None else 2400.0
        road_dist_m = round(straight_dist_m * 1.28, 1)

        recent_obs = db.query(TrafficObservation).order_by(TrafficObservation.id.desc()).limit(25).all()
        avg_cong = sum(o.congestion_index for o in recent_obs) / len(recent_obs) if recent_obs else 0.15

        effective_speed_kph = max(22.0, 52.0 * (1.0 - 0.45 * avg_cong))
        eta_seconds = int(round((road_dist_m / 1000.0) / effective_speed_kph * 3600.0)) + 45

        event = EmergencyEvent(
            city_id=city.id,
            incident_type=incident_type,
            severity=sev_int,
            status="dispatched",
            latitude=latitude,
            longitude=longitude,
            location_geom=incident_geom,
            assigned_facility_id=assigned_facility.id if assigned_facility else None,
            estimated_eta_s=eta_seconds,
            created_at=datetime.now(timezone.utc),
            data_origin=DataOrigin.SIMULATED.value,
        )
        db.add(event)
        db.commit()
        db.refresh(event)

        return {
            "event_id": event.id,
            "incident_type": event.incident_type,
            "severity": event.severity,
            "status": event.status,
            "latitude": event.latitude,
            "longitude": event.longitude,
            "assigned_facility": {
                "id": assigned_facility.id,
                "name": assigned_facility.name,
                "facility_type": assigned_facility.facility_type,
            } if assigned_facility else None,
            "road_distance_m": road_dist_m,
            "estimated_eta_s": eta_seconds,
            "corridor_preemption": "GREEN_WAVE_REQUESTED",
            "data_origin": event.data_origin,
        }

    def list_active_events(self, db: Session, limit: int = 20) -> List[Dict[str, Any]]:
        rows = (
            db.query(EmergencyEvent, PublicFacility)
            .outerjoin(PublicFacility, EmergencyEvent.assigned_facility_id == PublicFacility.id)
            .order_by(EmergencyEvent.id.desc())
            .limit(limit)
            .all()
        )
        items: List[Dict[str, Any]] = []
        for ev, fac in rows:
            items.append(
                {
                    "id": ev.id,
                    "incident_type": ev.incident_type,
                    "severity": ev.severity,
                    "status": ev.status,
                    "latitude": ev.latitude,
                    "longitude": ev.longitude,
                    "assigned_facility_name": fac.name if fac else "Central Dispatch Pool",
                    "facility_type": fac.facility_type if fac else "emergency",
                    "estimated_eta_s": ev.estimated_eta_s,
                    "created_at": ev.created_at,
                    "resolved_at": ev.resolved_at,
                    "data_origin": ev.data_origin,
                }
            )
        return items

    def resolve_event(self, db: Session, event_id: int) -> Optional[Dict[str, Any]]:
        ev = db.query(EmergencyEvent).filter(EmergencyEvent.id == event_id).first()
        if not ev:
            return None
        ev.status = "resolved"
        ev.resolved_at = datetime.now(timezone.utc)
        db.commit()
        return {"event_id": ev.id, "status": ev.status, "resolved_at": ev.resolved_at}


emergency_service = EmergencyDispatchService()
