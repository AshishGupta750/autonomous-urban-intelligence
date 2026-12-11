import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.core.logging import setup_logging
from backend.app.database.session import SessionLocal
from backend.app.services.osm_ingestion import ingest_city_geospatial_data


def main() -> None:
    setup_logging()
    parser = argparse.ArgumentParser(description="Ingest real OpenStreetMap spatial data into PostGIS.")
    parser.add_argument("--force-refresh", action="store_true", help="Re-download from Overpass API even if cached.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        result = ingest_city_geospatial_data(db=db, force_refresh=args.force_refresh)
        print(json.dumps(result, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
