from datetime import datetime, timezone
import logging
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
from typing import Any, Dict, List, Optional
import xml.etree.ElementTree as ET

import osmnx as ox
from sqlalchemy.orm import Session

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.database.models import (
    DataOrigin,
    DataSourceHealth,
    Intersection,
    QualityStatus,
    Road,
    TrafficObservation,
)

logger = logging.getLogger("aui.traffic_twin")

SUMO_DIR = PROJECT_ROOT / "data" / "sumo"
NET_FILE = SUMO_DIR / "chandigarh.net.xml"
ROU_FILE = SUMO_DIR / "chandigarh.rou.xml"
CFG_FILE = SUMO_DIR / "chandigarh.sumocfg"


def _find_sumo_binary(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    sumo_home = os.environ.get("SUMO_HOME", "")
    if sumo_home:
        candidate = Path(sumo_home) / "bin" / name
        if candidate.exists():
            return str(candidate)
    for prefix in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"):
        candidate = Path(prefix) / name
        if candidate.exists():
            return str(candidate)
    return None


def _build_traffic_obs(
    intersection_id: int,
    observed_at: datetime,
    vehicle_count: int,
    avg_speed_kph: float,
    congestion_index: float,
    queue_length_m: float,
    waiting_time_s: float,
    source_name: str,
) -> TrafficObservation:
    valid_cols = {c.name for c in TrafficObservation.__table__.columns}
    payload: Dict[str, Any] = {
        "intersection_id": intersection_id,
        "observed_at": observed_at,
        "vehicle_count": vehicle_count,
        "avg_speed_kph": avg_speed_kph,
        "queue_length_m": queue_length_m,
        "waiting_time_s": waiting_time_s,
        "congestion_index": congestion_index,
        "source_name": source_name,
        "data_origin": DataOrigin.SIMULATED.value,
        "quality_status": QualityStatus.VALID.value,
    }
    return TrafficObservation(**{k: v for k, v in payload.items() if k in valid_cols})


class TrafficDigitalTwin:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.traci_active: bool = False
        self.sim_step_count: int = 0
        self.road_meta: Dict[int, Dict[str, Any]] = {}
        self.intersection_ids: List[int] = []
        self.tls_overrides: Dict[str, float] = {}
        self.active_tls_ids: List[str] = []
        self._traci = None

    def ensure_sumo_network_built(self, db: Session, force_rebuild: bool = False) -> bool:
        SUMO_DIR.mkdir(parents=True, exist_ok=True)
        netconvert_bin = _find_sumo_binary("netconvert")
        if not netconvert_bin:
            logger.warning("`netconvert` binary not found; Traffic Twin will use BPR macroscopic mode.")
            return False

        if NET_FILE.exists() and ROU_FILE.exists() and CFG_FILE.exists() and not force_rebuild:
            return True

        graphml_path = PROJECT_ROOT / "data" / "raw" / "chandigarh_drive.graphml"
        if not graphml_path.exists():
            return False

        G = ox.load_graphml(graphml_path)
        arterial_types = {"motorway", "trunk", "primary", "secondary", "tertiary", "trunk_link", "primary_link", "secondary_link"}
        keep_edges = [
            (u, v, k)
            for u, v, k, data in G.edges(keys=True, data=True)
            if str(data.get("highway", "")[0] if isinstance(data.get("highway"), list) else data.get("highway", "")) in arterial_types
        ]
        G_sub = G.edge_subgraph(keep_edges).copy() if keep_edges else G
        osm_xml_path = SUMO_DIR / "chandigarh_arterial.osm"
        ox.save_graph_xml(G_sub, filepath=osm_xml_path)

        cmd = [
            netconvert_bin,
            "--osm-files", str(osm_xml_path),
            "--output-file", str(NET_FILE),
            "--geometry.remove", "true",
            "--roundabouts.guess", "true",
            "--ramps.guess", "true",
            "--junctions.join", "true",
            "--tls.guess-signals", "true",
            "--tls.default-type", "actuated",
            "--no-turnarounds", "true",
            "--no-warnings", "true",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not NET_FILE.exists():
            return False

        tree = ET.parse(NET_FILE)
        valid_edges = [
            edge.get("id")
            for edge in tree.getroot().findall("edge")
            if edge.get("function") is None and edge.get("id")
        ]

        rng = random.Random(42)
        routes_root = ET.Element("routes")
        ET.SubElement(routes_root, "vType", id="passenger", accel="2.6", decel="4.5", sigma="0.5", length="4.5", maxSpeed="16.67")
        ET.SubElement(routes_root, "vType", id="bus", accel="1.2", decel="3.5", sigma="0.5", length="11.0", maxSpeed="13.89", guiShape="bus")

        if len(valid_edges) >= 2:
            for veh_idx in range(320):
                trip_el = ET.SubElement(
                    routes_root,
                    "trip",
                    id=f"chd_veh_{veh_idx}",
                    type="bus" if veh_idx % 9 == 0 else "passenger",
                    depart=str(round(veh_idx * 4.5, 1)),
                    to=rng.choice(valid_edges),
                )
                trip_el.set("from", rng.choice(valid_edges))

        ET.ElementTree(routes_root).write(ROU_FILE, encoding="utf-8", xml_declaration=True)

        cfg_root = ET.Element("configuration")
        inp = ET.SubElement(cfg_root, "input")
        ET.SubElement(inp, "net-file", value=NET_FILE.name)
        ET.SubElement(inp, "route-files", value=ROU_FILE.name)
        tm = ET.SubElement(cfg_root, "time")
        ET.SubElement(tm, "begin", value="0")
        ET.SubElement(tm, "end", value="7200")
        ET.SubElement(tm, "step-length", value="1.0")
        rep = ET.SubElement(cfg_root, "report")
        ET.SubElement(rep, "no-step-log", value="true")
        ET.SubElement(rep, "no-warnings", value="true")
        ET.ElementTree(cfg_root).write(CFG_FILE, encoding="utf-8", xml_declaration=True)
        return True

    def _load_topology_mapping(self, db: Session) -> None:
        if not self.intersection_ids:
            sig_ids = [
                r.id
                for r in db.query(Intersection.id)
                .filter(Intersection.has_traffic_signal.is_(True))
                .limit(150)
                .all()
            ]
            other_ids = [
                r.id
                for r in db.query(Intersection.id)
                .filter(Intersection.has_traffic_signal.is_(False))
                .limit(150)
                .all()
            ]
            self.intersection_ids = sig_ids + other_ids

        if not self.road_meta:
            roads = (
                db.query(Road)
                .filter(Road.highway_type.in_(["primary", "secondary", "tertiary", "trunk"]))
                .limit(250)
                .all()
            )
            for r in roads:
                self.road_meta[r.id] = {
                    "id": r.id,
                    "name": r.name,
                    "highway_type": r.highway_type,
                    "lanes": r.lanes,
                    "maxspeed_kph": r.maxspeed_kph,
                    "length_m": r.length_m,
                }

    def start_traci_if_available(self, db: Session) -> bool:
        if self.traci_active and self._traci is not None:
            return True
        sumo_bin = _find_sumo_binary("sumo")
        if not sumo_bin or not self.ensure_sumo_network_built(db):
            return False
        try:
            import traci

            traci.start([sumo_bin, "-c", str(CFG_FILE), "--start", "--quit-on-end"], label="aui_twin")
            self._traci = traci.getConnection("aui_twin")
            self.traci_active = True
            self.active_tls_ids = list(self._traci.trafficlight.getIDList())
            return True
        except Exception as exc:
            logger.warning("SUMO TraCI startup fallback to BPR mode: %s", exc)
            self.traci_active = False
            return False

    def apply_signal_phase_override(self, tls_id: str, green_duration_s: float) -> Dict[str, Any]:
        clamped_s = max(15.0, min(90.0, float(green_duration_s)))
        self.tls_overrides[tls_id] = clamped_s

        if self.traci_active and self._traci is not None:
            target_id = tls_id if tls_id in self.active_tls_ids else (self.active_tls_ids[0] if self.active_tls_ids else None)
            if target_id:
                self._traci.trafficlight.setPhaseDuration(target_id, clamped_s)
                return {
                    "status": "applied_traci",
                    "tls_id": target_id,
                    "new_green_duration_s": clamped_s,
                    "engine": "SUMO_TraCI",
                }

        return {
            "status": "applied_twin_controller",
            "tls_id": tls_id,
            "new_green_duration_s": clamped_s,
            "engine": "BPR_Signal_Twin",
        }

    def step_simulation(self, db: Session, ticks: int = 10, demand_multiplier: float = 1.0) -> Dict[str, Any]:
        self._load_topology_mapping(db)
        if not self.intersection_ids:
            raise RuntimeError("No intersections found in database; run scripts/ingest_city_geo.py first.")

        start_ts = datetime.now(timezone.utc)
        use_traci = self.start_traci_if_available(db)
        road_ids = list(self.road_meta.keys())

        if use_traci and self._traci is not None:
            for _ in range(max(1, ticks)):
                self._traci.simulationStep()
                self.sim_step_count += 1

            edge_ids = [e for e in self._traci.edge.getIDList() if not e.startswith(":")][: len(self.intersection_ids)]
            observations: List[TrafficObservation] = []
            now_utc = datetime.now(timezone.utc)
            total_vehicles = 0
            congestion_vals: List[float] = []

            for idx, eid in enumerate(edge_ids):
                int_id = self.intersection_ids[idx % len(self.intersection_ids)]
                r_id = road_ids[idx % len(road_ids)]
                meta = self.road_meta[r_id]
                veh_count = int(round(self._traci.edge.getLastStepVehicleNumber(eid) * demand_multiplier))
                mean_speed_ms = float(self._traci.edge.getLastStepMeanSpeed(eid))
                wait_s = float(self._traci.edge.getWaitingTime(eid))
                speed_kph = round(max(3.0, min(meta["maxspeed_kph"], mean_speed_ms * 3.6)), 1)
                congestion = round(min(1.0, max(0.0, 1.0 - (speed_kph / max(meta["maxspeed_kph"], 10.0)))), 3)

                total_vehicles += veh_count
                congestion_vals.append(congestion)
                observations.append(
                    _build_traffic_obs(
                        intersection_id=int_id,
                        observed_at=now_utc,
                        vehicle_count=veh_count,
                        avg_speed_kph=speed_kph,
                        congestion_index=congestion,
                        queue_length_m=round(veh_count * 6.2, 1),
                        waiting_time_s=round(wait_s, 1),
                        source_name="Eclipse SUMO + TraCI Microscopic Twin",
                    )
                )
            if observations:
                db.bulk_save_objects(observations)
            engine_name = "SUMO_TraCI"
        else:
            self.sim_step_count += max(1, ticks)
            now_utc = datetime.now(timezone.utc)
            ist_hour = (now_utc.hour + 5.5) % 24.0
            rush_factor = (
                0.55
                + 0.45 * math.exp(-((ist_hour - 9.5) ** 2) / 3.5)
                + 0.50 * math.exp(-((ist_hour - 18.5) ** 2) / 4.0)
            ) * demand_multiplier

            signal_relief = 0.82 if self.tls_overrides else 1.0
            observations = []
            total_vehicles = 0
            congestion_vals = []
            for idx, (r_id, meta) in enumerate(list(self.road_meta.items())[:80]):
                int_id = self.intersection_ids[idx % len(self.intersection_ids)]
                cap = max(12.0, (meta["length_m"] / 7.5) * meta["lanes"])
                vc_ratio = min(1.35, max(0.08, rush_factor * signal_relief * (0.75 + (r_id % 7) * 0.06)))
                veh_count = int(round(cap * min(1.0, vc_ratio)))
                bpr_factor = 1.0 + 0.15 * (vc_ratio ** 4)
                speed_kph = round(max(6.0, meta["maxspeed_kph"] / bpr_factor), 1)
                congestion = round(min(1.0, max(0.0, 1.0 - (speed_kph / max(meta["maxspeed_kph"], 10.0)))), 3)
                wait_s = round(max(2.0, 14.0 * (vc_ratio ** 2) * signal_relief), 1)

                total_vehicles += veh_count
                congestion_vals.append(congestion)
                observations.append(
                    _build_traffic_obs(
                        intersection_id=int_id,
                        observed_at=now_utc,
                        vehicle_count=veh_count,
                        avg_speed_kph=speed_kph,
                        congestion_index=congestion,
                        queue_length_m=round(max(0.0, (vc_ratio - 0.55) * meta["length_m"] * 0.45), 1),
                        waiting_time_s=wait_s,
                        source_name="BPR Macroscopic Traffic Twin (SUMO Fallback)",
                    )
                )
            if observations:
                db.bulk_save_objects(observations)
            engine_name = "BPR_Macroscopic_Twin"

        elapsed_ms = (datetime.now(timezone.utc) - start_ts).total_seconds() * 1000.0
        health = db.query(DataSourceHealth).filter(DataSourceHealth.provider_name == "SUMO_Traffic_Twin").first()
        if not health:
            health = DataSourceHealth(
                provider_name="SUMO_Traffic_Twin",
                category="traffic_simulation",
                endpoint_url=f"local://{engine_name}",
            )
            db.add(health)
        health.status = "online"
        health.endpoint_url = f"local://{engine_name}"
        health.last_checked_at = datetime.now(timezone.utc)
        health.last_success_at = datetime.now(timezone.utc)
        health.latency_ms = round(elapsed_ms, 1)
        db.commit()

        avg_congestion = round(sum(congestion_vals) / max(len(congestion_vals), 1), 3)
        return {
            "engine": engine_name,
            "sim_step": self.sim_step_count,
            "monitored_edges": len(observations),
            "active_vehicles": total_vehicles,
            "avg_congestion_index": avg_congestion,
            "active_tls_count": len(self.active_tls_ids),
            "active_tls_overrides": self.tls_overrides,
            "data_origin": "simulated",
        }


traffic_twin = TrafficDigitalTwin()
