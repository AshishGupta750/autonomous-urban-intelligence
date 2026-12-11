from abc import ABC, abstractmethod
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database.models import DataSourceHealth

logger = logging.getLogger("aui.adapters")


class StandardizedRecord(BaseModel):
    """Strict provenance-enforced telemetry record produced by every adapter."""
    domain: str
    zone_code: Optional[str] = None
    station_name: str
    latitude: float
    longitude: float
    observed_at: datetime
    metrics: Dict[str, Any]
    units: Dict[str, str]
    source_name: str
    data_origin: str = Field(description="live | delayed | historical | ai_prediction | simulated")
    quality_status: str = Field(description="valid | stale | degraded | invalid")


class BaseDataAdapter(ABC):
    provider_name: str = "base_provider"
    category: str = "general"
    endpoint_url: str = ""

    @abstractmethod
    def fetch_records(self, db: Session, city_cfg: Dict[str, Any]) -> List[StandardizedRecord]:
        """Fetch and normalize observations from external API or calibrated model."""
        raise NotImplementedError

    def record_health(
        self,
        db: Session,
        status: str,
        latency_ms: Optional[float] = None,
        error_msg: Optional[str] = None,
    ) -> None:
        now = datetime.now(timezone.utc)
        health = (
            db.query(DataSourceHealth)
            .filter(DataSourceHealth.provider_name == self.provider_name)
            .first()
        )
        if not health:
            health = DataSourceHealth(
                provider_name=self.provider_name,
                category=self.category,
                endpoint_url=self.endpoint_url,
            )
            db.add(health)

        health.status = status
        health.last_checked_at = now
        if status == "online":
            health.last_success_at = now
            health.last_error_msg = None
        else:
            health.last_error_msg = error_msg[:500] if error_msg else "Unknown provider error"
        if latency_ms is not None:
            health.latency_ms = round(latency_ms, 1)
        db.flush()
