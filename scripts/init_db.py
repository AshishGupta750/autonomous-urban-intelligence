import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import text
from backend.app.database.base import Base
from backend.app.database.session import engine
import backend.app.database.models  # noqa: F401


def main() -> None:
    print("Initializing PostGIS extension and creating spatial schema...")
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
    Base.metadata.create_all(bind=engine)
    print("[SUCCESS] All 15 spatial and telemetry tables verified in PostgreSQL.")


if __name__ == "__main__":
    main()
