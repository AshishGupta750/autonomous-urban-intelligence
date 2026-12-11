import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.core.logging import setup_logging
from backend.app.database.session import SessionLocal
from backend.app.services.emergency_router import emergency_service


def main() -> None:
    setup_logging()
    db = SessionLocal()
    try:
        res = emergency_service.dispatch_incident(
            db=db,
            incident_type="medical",
            severity="high",
            latitude=30.7415,
            longitude=76.7680,
        )
        print(json.dumps(res, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
