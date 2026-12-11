import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.core.logging import setup_logging
from backend.app.database.session import SessionLocal
from backend.app.services.multi_agent_coordinator import coordinator


def main() -> None:
    setup_logging()
    stress = sys.argv[1] if len(sys.argv) > 1 else "normal"
    db = SessionLocal()
    try:
        res = coordinator.run_coordination_cycle(db=db, scenario_stress=stress)
        print(json.dumps(res, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
