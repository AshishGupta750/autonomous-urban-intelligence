# Autonomous Urban Intelligence — India Digital Twin Platform (v2.0)

An **AI-Powered National Smart City Digital Twin & Autonomous Urban Intelligence Platform** built for **India**, enabling real-time exploration, forecasting, multi-agent coordination, and road-network emergency dispatch across any Indian state, city, district, town, locality, or PIN code.

## Key Capabilities

1. **India-Wide Geospatial Search & Real Map Geometry**
   - Search any Indian location (e.g., `New Delhi`, `Mumbai`, `Bengaluru`, `Dehri-on-Sone, Bihar`, `Chandigarh`, or PIN codes) or click anywhere on the map.
   - Displays real **OpenStreetMap administrative polygon boundaries**, **color-coded road segments** (Green = Normal, Yellow = Moderate, Orange = Heavy, Red = Severe, Blue = Alternative Route), and real hospitals & fire stations.
2. **Transparent Multi-Source Data Provenance**
   - **Observed:** Live temperature, humidity, rainfall, wind speed, and PM2.5 / PM10 / AQI from Open-Meteo APIs, plus real road/facility geometry from OpenStreetMap Overpass.
   - **Reported:** Live regional civic, flood, and traffic headlines via Google News India RSS (explicitly separated from verified sensor readings).
   - **AI Prediction:** 1-hour to 3-hour forecasts for traffic congestion, electricity demand (`MW`), air quality, and flood risk, plus anomaly flags (`Unusual Reading Detected`).
   - **Simulated:** Coordinated interventions from five specialist AI agents (**TrafficAgent**, **EnergyAgent**, **WaterAgent**, **EnvironmentAgent**, **DisasterAgent**) governed by safety guardrails.
3. **Nearest Emergency Unit Dispatch & OSRM Road Routing**
   - Identifies the nearest hospital or fire station anywhere in India and renders the actual **OSRM primary (red) and alternative (blue) road routes** with congestion-adjusted arrival times.

## Quickstart (2 Terminals)

### Terminal 1 — Backend API & Database
```bash
docker compose up -d
uvicorn backend.app.main:app --reload --port 8000
