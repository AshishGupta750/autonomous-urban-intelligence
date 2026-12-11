import os
import shutil
import sys
from pathlib import Path

# Ensure project root is importable
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def check_imports() -> dict[str, str]:
    packages = [
        "fastapi",
        "sqlalchemy",
        "geoalchemy2",
        "osmnx",
        "geopandas",
        "torch",
        "xgboost",
        "lightgbm",
        "sklearn",
        "gymnasium",
        "pettingzoo",
        "stable_baselines3",
        "streamlit",
        "plotly",
        "folium",
        "traci",
        "sumolib",
    ]
    results = {}
    for pkg in packages:
        try:
            mod = __import__(pkg)
            results[pkg] = getattr(mod, "__version__", "installed")
        except ImportError as exc:
            results[pkg] = f"MISSING ({exc})"
    return results


def main() -> None:
    print("=== AUTONOMOUS URBAN INTELLIGENCE: ENVIRONMENT DIAGNOSTICS ===")
    print(f"Python Executable : {sys.executable}")
    print(f"Python Version    : {sys.version.split()[0]}")

    # 1. Check Apple Silicon MPS / PyTorch Acceleration
    import torch

    mps_available = torch.backends.mps.is_available()
    print(f"PyTorch MPS (M2)  : {'AVAILABLE' if mps_available else 'CPU ONLY'}")

    # 2. Check System Binaries
    for binary in ["psql", "sumo", "netconvert"]:
        path = shutil.which(binary)
        print(f"Binary [{binary:10s}]: {path if path else 'NOT FOUND IN PATH'}")

    print(f"SUMO_HOME         : {os.environ.get('SUMO_HOME', 'NOT SET')}")

    # 3. Check Configuration Loader
    from backend.app.core.config import get_settings

    settings = get_settings()
    city_cfg = settings.load_city_config()
    print(
        f"Loaded City Config: {city_cfg['city']['name']} "
        f"({len(city_cfg['zones'])} urban zones configured)"
    )

    # 4. Check Python Packages
    print("\n--- Python Package Verification ---")
    pkg_results = check_imports()
    missing = [k for k, v in pkg_results.items() if v.startswith("MISSING")]
    for pkg, status in pkg_results.items():
        print(f"  {pkg:20s}: {status}")

    if missing:
        print(f"\n[ERROR] Missing packages: {missing}")
        sys.exit(1)

    print("\n[SUCCESS] Phase 2 environment verification passed completely.")


if __name__ == "__main__":
    main()
