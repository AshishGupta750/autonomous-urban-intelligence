import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";

export default function IndiaInteractiveMap({
  title = "India National Infrastructure Map",
  location,
  roads = [],
  facilities = [],
  powerStates = [],
  riverBasins = [],
  incidents = [],
  dispatchResult = null,
  activeLayers = { traffic: true, power: true, flood: true, emergency: true },
  onSelectCoordinates,
  heightClass = "h-[430px]",
  showLayerControls = true
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const tileRef = useRef(null);
  const layersRef = useRef({});

  const [basemap, setBasemap] = useState("street");
  const [selectedRoad, setSelectedRoad] = useState(null);
  const [layers, setLayers] = useState(activeLayers);

  useEffect(() => {
    setLayers(activeLayers);
  }, [activeLayers]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, { zoomControl: true }).setView([22.9734, 78.6569], 5);

    const tile = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19
    }).addTo(map);
    tileRef.current = tile;

    layersRef.current = {
      boundary: L.layerGroup().addTo(map),
      traffic: L.layerGroup().addTo(map),
      power: L.layerGroup().addTo(map),
      flood: L.layerGroup().addTo(map),
      emergency: L.layerGroup().addTo(map),
      route: L.layerGroup().addTo(map)
    };

    map.on("click", (e) => {
      if (onSelectCoordinates) {
        onSelectCoordinates(
          Number(e.latlng.lat.toFixed(5)),
          Number(e.latlng.lng.toFixed(5))
        );
      }
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [onSelectCoordinates]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !tileRef.current) return;
    tileRef.current.remove();
    const url =
      basemap === "satellite"
        ? "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        : "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
    tileRef.current = L.tileLayer(url, {
      attribution: basemap === "satellite" ? "&copy; Esri" : "&copy; OpenStreetMap",
      maxZoom: 19
    }).addTo(map);
  }, [basemap]);

  // Boundary & center zoom
  useEffect(() => {
    const map = mapRef.current;
    const grp = layersRef.current.boundary;
    if (!map || !grp || !location?.lat || !location?.lon) return;
    grp.clearLayers();

    if (location.geojson) {
      try {
        const geo = L.geoJSON(location.geojson, {
          style: {
            color: "#38bdf8",
            weight: 2.5,
            fillColor: "#0284c7",
            fillOpacity: 0.1,
            dashArray: "6, 4"
          }
        }).addTo(grp);
        const b = geo.getBounds();
        if (b.isValid()) {
          map.fitBounds(b, { padding: [28, 28], maxZoom: 13 });
        } else {
          map.setView([location.lat, location.lon], 12);
        }
      } catch {
        map.setView([location.lat, location.lon], 12);
      }
    } else {
      map.setView([location.lat, location.lon], 12);
    }

    L.circleMarker([location.lat, location.lon], {
      radius: 7,
      color: "#ffffff",
      fillColor: "#0ea5e9",
      fillOpacity: 1,
      weight: 2
    })
      .bindPopup(
        `<div style="color:#0f172a"><strong>${location.short_name}</strong><br/>${location.state || "India"}</div>`
      )
      .addTo(grp);
  }, [location]);

  // Traffic Road Network Layer
  useEffect(() => {
    const grp = layersRef.current.traffic;
    if (!grp) return;
    grp.clearLayers();
    setSelectedRoad(null);
    if (!layers.traffic) return;

    roads.forEach((r) => {
      if (!r.coordinates || r.coordinates.length < 2) return;
      const latLngs = r.coordinates.map(([lon, lat]) => [lat, lon]);
      const line = L.polyline(latLngs, {
        color: r.color || "#22c55e",
        weight: 5,
        opacity: 0.88
      });
      line.on("click", (e) => {
        L.DomEvent.stopPropagation(e);
        setSelectedRoad(r);
      });
      line.bindTooltip(`${r.name} • ${r.condition} (${r.speed_kph} km/h)`, { sticky: true });
      line.addTo(grp);
    });
  }, [roads, layers.traffic]);

  // Electricity State Markers Layer
  useEffect(() => {
    const grp = layersRef.current.power;
    if (!grp) return;
    grp.clearLayers();
    if (!layers.power) return;

    powerStates.forEach((st) => {
      const marker = L.circleMarker([st.lat, st.lon], {
        radius: 8,
        color: "#ffffff",
        fillColor: st.color || "#f59e0b",
        fillOpacity: 0.9,
        weight: 1.5
      });
      marker.bindPopup(
        `<div style="color:#0f172a">
          <strong>⚡ ${st.state} (${st.code})</strong><br/>
          Demand: ${st.demand_mw} MW / ${st.supply_capacity_mw} MW<br/>
          Load: ${st.utilization_pct}% (${st.status})
        </div>`
      );
      marker.addTo(grp);
    });
  }, [powerStates, layers.power]);

  // River Basins & Flood Layer
  useEffect(() => {
    const grp = layersRef.current.flood;
    if (!grp) return;
    grp.clearLayers();
    if (!layers.flood) return;

    riverBasins.forEach((rv) => {
      const marker = L.circleMarker([rv.lat, rv.lon], {
        radius: 8,
        color: "#e0f2fe",
        fillColor: rv.color || "#0ea5e9",
        fillOpacity: 0.92,
        weight: 2
      });
      marker.bindPopup(
        `<div style="color:#0f172a">
          <strong>🌊 ${rv.station}</strong><br/>
          River: ${rv.river} (${rv.state})<br/>
          Discharge: ${rv.current_discharge_m3s} m³/s • ${rv.status}
        </div>`
      );
      marker.addTo(grp);
    });
  }, [riverBasins, layers.flood]);

  // Emergency Facilities & Verified Seismic Incidents Layer
  useEffect(() => {
    const grp = layersRef.current.emergency;
    if (!grp) return;
    grp.clearLayers();
    if (!layers.emergency) return;

    facilities.forEach((fac) => {
      const isFire = fac.facility_type === "fire_station";
      L.circleMarker([fac.lat, fac.lon], {
        radius: 6,
        color: "#ffffff",
        fillColor: isFire ? "#f97316" : "#10b981",
        fillOpacity: 0.95,
        weight: 1.5
      })
        .bindPopup(
          `<div style="color:#0f172a">
            <strong>${isFire ? "🚒" : "🏥"} ${fac.name}</strong><br/>
            Type: ${fac.facility_type.replace("_", " ").toUpperCase()}<br/>
            Source: ${fac.source}
          </div>`
        )
        .addTo(grp);
    });

    incidents
      .filter((inc) => inc.lat && inc.lon)
      .forEach((inc) => {
        L.circleMarker([inc.lat, inc.lon], {
          radius: 9,
          color: "#fef08a",
          fillColor: "#dc2626",
          fillOpacity: 0.95,
          weight: 2
        })
          .bindPopup(
            `<div style="color:#0f172a">
              <strong>🚨 ${inc.title}</strong><br/>
              Severity: ${inc.severity} • ${inc.verification}<br/>
              Time: ${inc.reported_time}
            </div>`
          )
          .addTo(grp);
      });
  }, [facilities, incidents, layers.emergency]);

  // OSRM Road Routing Polylines
  useEffect(() => {
    const map = mapRef.current;
    const grp = layersRef.current.route;
    if (!map || !grp) return;
    grp.clearLayers();
    if (!dispatchResult) return;

    (dispatchResult.routes || []).slice().reverse().forEach((rt) => {
      if (!rt.geometry?.coordinates) return;
      const latLngs = rt.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
      L.polyline(latLngs, {
        color: rt.route_index === 0 ? "#ef4444" : "#3b82f6",
        weight: rt.route_index === 0 ? 6 : 4,
        opacity: rt.route_index === 0 ? 0.95 : 0.78,
        dashArray: rt.route_index === 0 ? null : "8, 6"
      })
        .bindPopup(
          `<div style="color:#0f172a">
            <strong>${rt.label}</strong><br/>
            Distance: ${(rt.distance_m / 1000).toFixed(2)} km • ~${Math.max(1, Math.round(rt.duration_s / 60))} min
          </div>`
        )
        .addTo(grp);
    });
  }, [dispatchResult]);

  const toggleLayer = (k) => setLayers((prev) => ({ ...prev, [k]: !prev[k] }));

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800 bg-[#0d1633] shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-4 py-2.5">
        <div className="text-xs font-bold text-white">{title}</div>

        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          {showLayerControls && (
            <>
              {[
                { key: "traffic", label: "Roads" },
                { key: "power", label: "Power" },
                { key: "flood", label: "Rivers" },
                { key: "emergency", label: "Emergency" }
              ].map((l) => (
                <button
                  key={l.key}
                  onClick={() => toggleLayer(l.key)}
                  className={`rounded-lg px-2 py-1 font-medium ${
                    layers[l.key] ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-400"
                  }`}
                >
                  {l.label}
                </button>
              ))}
            </>
          )}
          <button
            onClick={() => setBasemap(basemap === "street" ? "satellite" : "street")}
            className="rounded-lg bg-slate-800 px-2.5 py-1 font-medium text-slate-200 hover:bg-slate-700"
          >
            {basemap === "street" ? "Satellite" : "Street"}
          </button>
          <button
            onClick={() => mapRef.current?.setView([22.9734, 78.6569], 5)}
            className="rounded-lg bg-slate-800 px-2.5 py-1 font-medium text-sky-300 hover:bg-slate-700"
          >
            India View
          </button>
        </div>
      </div>

      <div ref={containerRef} className={`${heightClass} w-full`} />

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 bg-[#090f22] px-4 py-2 text-[11px] text-slate-300">
        <div className="flex flex-wrap items-center gap-3">
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#22c55e]" /> Normal</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#eab308]" /> Moderate</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#f97316]" /> Heavy</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#ef4444]" /> Severe / Route</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#3b82f6]" /> Alt Route</span>
        </div>
        <span className="text-slate-400">Click road or point to inspect</span>
      </div>

      {selectedRoad && (
        <div className="border-t border-sky-500/30 bg-slate-900 px-4 py-2.5 text-xs text-white">
          <div className="flex items-center justify-between">
            <strong>{selectedRoad.name}</strong>
            <button onClick={() => setSelectedRoad(null)} className="text-slate-400 hover:text-white">✕</button>
          </div>
          <div className="mt-1 flex flex-wrap gap-4 text-[11px] text-slate-300">
            <span>Condition: <strong className="text-amber-300">{selectedRoad.condition}</strong></span>
            <span>Speed: <strong>{selectedRoad.speed_kph} km/h</strong></span>
            <span>Congestion: <strong>{Math.round(selectedRoad.congestion_level * 100)}%</strong></span>
          </div>
        </div>
      )}
    </div>
  );
}
