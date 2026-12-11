from datetime import datetime, timezone
import logging
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.app.database.models import (
    AgentDecision,
    AIPrediction,
    City,
    EnergyObservation,
    EnvironmentalMeasurement,
    GeographicalZone,
    SimulationSession,
    WaterObservation,
)
from backend.app.services.traffic_twin import traffic_twin

logger = logging.getLogger("aui.multi_agent")


class MultiAgentUrbanCoordinator:
    """
    Coordinates 5 domain agents (Traffic, Energy, Water, Environment, Disaster)
    with deterministic safety guardrails and cross-domain conflict resolution.
    Logs each run into `simulation_sessions` and each action into `agent_decisions`.
    """

    PROTECTED_CRITICAL_ZONES = {"CHD-Z2"}  # PGIMER Medical & University Hub

    def _get_latest_predictions_map(self, db: Session) -> Dict[tuple[int, str], AIPrediction]:
        rows = db.query(AIPrediction).order_by(AIPrediction.id.desc()).limit(60).all()
        mapping: Dict[tuple[int, str], AIPrediction] = {}
        for r in rows:
            key = (r.zone_id, r.target_metric)
            if key not in mapping:
                mapping[key] = r
        return mapping

    def run_coordination_cycle(self, db: Session, scenario_stress: str = "normal") -> Dict[str, Any]:
        """
        Execute one full autonomous sense -> predict -> negotiate -> guardrail -> actuate cycle.
        `scenario_stress`: 'normal' | 'monsoon_surge' | 'heatwave_peak'
        """
        city = db.query(City).first()
        if not city:
            raise RuntimeError("No city found in database; run scripts/ingest_city_geo.py first.")

        zones = db.query(GeographicalZone).order_by(GeographicalZone.zone_code).all()
        if not zones:
            raise RuntimeError("No zones found in database; run scripts/ingest_city_geo.py first.")

        now_utc = datetime.now(timezone.utc)
        session_rec = SimulationSession(
            city_id=city.id,
            scenario_name=f"multi_agent_{scenario_stress}",
            control_mode="autonomous_coordinated",
            parameters_json={"scenario_stress": scenario_stress, "zones_count": len(zones)},
            metrics_summary_json={},
            started_at=now_utc,
        )
        db.add(session_rec)
        db.flush()

        pred_map = self._get_latest_predictions_map(db)
        proposals: List[Dict[str, Any]] = []
        guardrail_events: List[str] = []

        for z in zones:
            en = (
                db.query(EnergyObservation)
                .filter(EnergyObservation.zone_id == z.id)
                .order_by(EnergyObservation.id.desc())
                .first()
            )
            wt = (
                db.query(WaterObservation)
                .filter(WaterObservation.zone_id == z.id)
                .order_by(WaterObservation.id.desc())
                .first()
            )
            env = (
                db.query(EnvironmentalMeasurement)
                .filter(EnvironmentalMeasurement.zone_id == z.id)
                .order_by(EnvironmentalMeasurement.id.desc())
                .first()
            )

            p_cong = pred_map.get((z.id, "traffic_congestion_index"))
            p_energy = pred_map.get((z.id, "energy_demand_mw"))
            p_flood = pred_map.get((z.id, "flood_risk_index"))
            p_aqi = pred_map.get((z.id, "aqi_index"))

            cong_val = float(p_cong.predicted_value) if p_cong else 0.15
            energy_val = float(p_energy.predicted_value) if p_energy else float(en.demand_mw if en else z.base_energy_mw)
            flood_val = float(p_flood.predicted_value) if p_flood else float(z.flood_susceptibility or 0.2)
            aqi_val = float(p_aqi.predicted_value) if p_aqi else float(env.aqi_index if env else 85.0)
            water_pressure = float(wt.pressure_bar) if wt else 3.2

            if scenario_stress == "monsoon_surge":
                flood_val = min(0.95, flood_val + 0.42)
                cong_val = min(0.92, cong_val + 0.25)
            elif scenario_stress == "heatwave_peak":
                energy_val = round(energy_val * 1.28, 2)
                aqi_val = min(380.0, aqi_val + 45.0)

            base_mw = float(z.base_energy_mw or 45.0)
            load_ratio = energy_val / max(base_mw, 1.0)

            # 1. DisasterAgent evaluation
            if flood_val >= 0.45:
                advisory = flood_val >= 0.75
                proposals.append(
                    {
                        "agent_name": "DisasterAgent",
                        "zone": z,
                        "priority": 100,
                        "action_type": "ACTIVATE_STORMWATER_PUMPS",
                        "target_entity": f"{z.zone_code}-DRAIN-GRID",
                        "proposed_value": 100.0,
                        "unit": "pct_capacity",
                        "reward_estimate": round(0.85 * flood_val, 3),
                        "is_advisory_only": advisory,
                        "rationale": f"3h flood risk index at {flood_val:.2f} in {z.name}; pre-emptively activating stormwater drainage pumps.",
                    }
                )

            # 2. EnergyAgent evaluation + Hospital Feeder Guardrail
            if load_ratio >= 1.05:
                is_critical = z.zone_code in self.PROTECTED_CRITICAL_ZONES
                if is_critical:
                    guardrail_events.append(
                        f"BLOCKED_LOAD_SHED on {z.zone_code} ({z.name}): Protected critical hospital feeder (PGIMER); rerouted to battery storage."
                    )
                    proposals.append(
                        {
                            "agent_name": "EnergyAgent",
                            "zone": z,
                            "priority": 95,
                            "action_type": "DISPATCH_MICROGRID_BESS",
                            "target_entity": f"{z.zone_code}-BESS-01",
                            "proposed_value": round(max(2.5, energy_val - base_mw), 2),
                            "unit": "MW",
                            "reward_estimate": 0.92,
                            "is_advisory_only": False,
                            "rationale": f"Predicted load {energy_val:.1f} MW ({load_ratio:.2f}x base) on critical hospital zone; discharging BESS instead of load shedding.",
                        }
                    )
                else:
                    advisory = load_ratio >= 1.25
                    proposals.append(
                        {
                            "agent_name": "EnergyAgent",
                            "zone": z,
                            "priority": 80,
                            "action_type": "INDUSTRIAL_PEAK_SHAVING",
                            "target_entity": f"{z.zone_code}-SUBSTATION",
                            "proposed_value": round(min(15.0, (load_ratio - 1.0) * 100.0), 1),
                            "unit": "pct_reduction",
                            "reward_estimate": 0.78,
                            "is_advisory_only": advisory,
                            "rationale": f"Substation load ratio {load_ratio:.2f}x exceeds nominal threshold; requesting non-critical demand response.",
                        }
                    )

            # 3. TrafficAgent evaluation + Signal Bounds Guardrail [15s, 90s]
            if cong_val >= 0.12 or z.zone_code in {"CHD-Z1", "CHD-Z5"}:
                raw_green = 35.0 + cong_val * 55.0
                safe_green = round(max(15.0, min(90.0, raw_green)), 1)
                proposals.append(
                    {
                        "agent_name": "TrafficAgent",
                        "zone": z,
                        "priority": 75,
                        "action_type": "ADAPTIVE_SIGNAL_TIMING",
                        "target_entity": f"{z.zone_code}-TLS-MAIN",
                        "proposed_value": safe_green,
                        "unit": "seconds",
                        "reward_estimate": round(min(0.95, 0.55 + cong_val), 3),
                        "is_advisory_only": False,
                        "rationale": f"1h congestion forecast {cong_val:.3f}; optimizing arterial green phase to {safe_green}s within [15s, 90s] safety bounds.",
                    }
                )

            # 4. WaterAgent evaluation
            if water_pressure < 2.8 or z.zone_code == "CHD-Z4":
                proposals.append(
                    {
                        "agent_name": "WaterAgent",
                        "zone": z,
                        "priority": 70,
                        "action_type": "PRESSURE_VALVE_BALANCING",
                        "target_entity": f"{z.zone_code}-BOOSTER-01",
                        "proposed_value": 3.25,
                        "unit": "bar",
                        "reward_estimate": 0.74,
                        "is_advisory_only": False,
                        "rationale": f"Distribution pressure at {water_pressure:.2f} bar; stabilizing booster pump setpoint to 3.25 bar.",
                    }
                )

            # 5. EnvironmentAgent evaluation
            if aqi_val >= 110.0:
                proposals.append(
                    {
                        "agent_name": "EnvironmentAgent",
                        "zone": z,
                        "priority": 65,
                        "action_type": "ANTI_SMOG_MISTING_AND_ADVISORY",
                        "target_entity": f"{z.zone_code}-AQ-CORRIDOR",
                        "proposed_value": round(aqi_val, 1),
                        "unit": "NAQI",
                        "reward_estimate": 0.69,
                        "is_advisory_only": False,
                        "rationale": f"1h NAQI forecast {aqi_val:.1f} exceeds moderate threshold; activating corridor misting cannons.",
                    }
                )

        proposals.sort(key=lambda p: p["priority"], reverse=True)

        # Cross-domain conflict resolution: DisasterAgent flood alert throttles inbound TrafficAgent green phase
        flood_zones = {p["zone"].zone_code for p in proposals if p["agent_name"] == "DisasterAgent"}
        for p in proposals:
            if p["agent_name"] == "TrafficAgent" and p["zone"].zone_code in flood_zones:
                p["proposed_value"] = 20.0
                p["rationale"] += " [Coordinator Override: Throttled inbound green phase to 20s due to active DisasterAgent flood alert.]"
                guardrail_events.append(
                    f"COORDINATOR_ARBITRATION on {p['zone'].zone_code}: DisasterAgent flood priority throttled TrafficAgent inbound flow."
                )

        recorded_decisions: List[Dict[str, Any]] = []
        for prop in proposals:
            z = prop["zone"]
            advisory_only = bool(prop["is_advisory_only"])
            exec_status = "awaiting_operator" if advisory_only else "executed"

            payload_json = {
                "zone_id": z.id,
                "zone_code": z.zone_code,
                "zone_name": z.name,
                "target_entity": prop["target_entity"],
                "parameter_value": prop["proposed_value"],
                "unit": prop["unit"],
                "execution_status": exec_status,
                "priority": prop["priority"],
            }

            dec_obj = AgentDecision(
                session_id=session_rec.id,
                agent_name=prop["agent_name"],
                decision_timestamp=now_utc,
                action_type=prop["action_type"],
                action_payload_json=payload_json,
                reward_estimate=prop["reward_estimate"],
                explanation_text=prop["rationale"],
                is_coordinated=True,
                is_advisory_only=advisory_only,
            )
            db.add(dec_obj)
            db.flush()

            # Execute real digital-twin actuation for non-advisory traffic signal adjustments
            if prop["action_type"] == "ADAPTIVE_SIGNAL_TIMING" and not advisory_only:
                traffic_twin.apply_signal_phase_override(
                    tls_id=prop["target_entity"],
                    green_duration_s=prop["proposed_value"],
                )

            recorded_decisions.append(
                {
                    "decision_id": dec_obj.id,
                    "session_id": session_rec.id,
                    "agent_name": prop["agent_name"],
                    "zone_code": z.zone_code,
                    "zone_name": z.name,
                    "action_type": prop["action_type"],
                    "target_entity": prop["target_entity"],
                    "proposed_value": prop["proposed_value"],
                    "unit": prop["unit"],
                    "reward_estimate": prop["reward_estimate"],
                    "is_advisory_only": advisory_only,
                    "execution_status": exec_status,
                    "rationale": prop["rationale"],
                }
            )

        avg_reward = round(
            sum(d["reward_estimate"] for d in recorded_decisions) / max(len(recorded_decisions), 1),
            3,
        )
        session_rec.metrics_summary_json = {
            "decisions_count": len(recorded_decisions),
            "avg_reward_estimate": avg_reward,
            "guardrail_events": guardrail_events,
        }
        session_rec.completed_at = datetime.now(timezone.utc)
        db.commit()

        return {
            "session_id": session_rec.id,
            "scenario_stress": scenario_stress,
            "decisions_count": len(recorded_decisions),
            "avg_reward_estimate": avg_reward,
            "guardrail_events": guardrail_events,
            "decisions": recorded_decisions,
        }


coordinator = MultiAgentUrbanCoordinator()
