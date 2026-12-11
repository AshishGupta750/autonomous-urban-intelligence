import React, { useEffect, useRef } from "react";
import L from "leaflet";

const ZONE_COORDS = {
  "CHD-Z1": [30.7415, 76.768],
  "CHD-Z2": [30.7649, 76.7747],
  "CHD-Z3": [30.722, 76.7675],
  "CHD-Z4": [30.7421, 76.8188],
  "CHD-Z5": [30.7046, 76.8013]
};

export default function CityMap({ zones, emergencies, onMapClick }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerGroupRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current).setView([30.735, 76.785], 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18
    }).addTo(map);

    map.on("click", (e) => {
      if (onMapClick) {
        onMapClick({
          lat: Number(e.latlng.lat.toFixed(5)),
          lng: Number(e.latlng.lng.toFixed(5))
        });
      }
    });

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [onMapClick]);

  useEffect(() => {
    const group = layerGroupRef.current;
    if (!group) return;
    group.clearLayers();

    zones.forEach((z) => {
      const coords =
        z.center_lat && z.center_lon
          ? [z.center_lat, z.center_lon]
          : ZONE_COORDS[z.zone_code] || [30.735, 76.785];

      const circle = L.circle(coords, {
        radius: 1350,
        color: z.zone_code === "CHD-Z2" ? "#38bdf8" : "#6366f1",
        fillColor: z.zone_code === "CHD-Z5" ? "#f59e0b" : "#4f46e5",
        fillOpacity: 0.24,
        weight: 2
      });

      circle.bindPopup(
        `<div style="color:#0f172a">
          <strong>${z.zone_code}: ${z.name}</strong><br/>
          Type: ${z.zone_type}<br/>
          Base Load: ${z.base_energy_mw} MW<br/>
          Flood Susceptibility: ${z.flood_susceptibility}
        </div>`
      );
      circle.addTo(group);
    });

    emergencies
      .filter((e) => e.status !== "resolved")
      .forEach((ev) => {
        const marker = L.circleMarker([ev.latitude, ev.longitude], {
          radius: 9,
          color: "#fecdd3",
          fillColor: "#e11d48",
          fillOpacity: 0.95,
          weight: 2
        });
        marker.bindPopup(
          `<div style="color:#0f172a">
            <strong>EMERGENCY (${ev.incident_type.toUpperCase()})</strong><br/>
            Severity: ${ev.severity}/5<br/>
            Responder: ${ev.assigned_facility_name}<br/>
            ETA: ${ev.estimated_eta_s}s
          </div>`
        );
        marker.addTo(group);
      });
  }, [zones, emergencies]);

  return (
    <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-2.5">
        <h2 className="text-sm font-semibold text-slate-200">
          Chandigarh Spatial Digital Twin (Click map to set incident coordinates)
        </h2>
        <span className="text-xs text-slate-400">SRID 4326 • PostGIS</span>
      </div>
      <div ref={containerRef} className="h-[420px] w-full" />
    </div>
  );
}
