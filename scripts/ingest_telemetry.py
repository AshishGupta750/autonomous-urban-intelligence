import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.core.logging import setup_logging
from backend.app.database.session import SessionLocal
from backend.app.services.ingestion_orchestrator import run_telemetry_ingestion_cycle


def main() -> None:
    setup_logging()
    db = SessionLocal()
    try:
        summary = run_telemetry_ingestion_cycle(db)
        print(json.dumps(summary, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
