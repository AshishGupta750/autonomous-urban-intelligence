import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";

export default function IndiaDigitalMap({
  location,
  roads,
  facilities,
  dispatchResult,
  onSelectCoordinates,
  tall = false
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const boundaryLayerRef = useRef(null);
  const roadsLayerRef = useRef(null);
  const facilitiesLayerRef = useRef(null);
  const routeLayerRef = useRef(null);
  const tileLayerRef = useRef(null);

  const [mapStyle, setMapStyle] = useState("street");
  const [selectedRoad, setSelectedRoad] = useState(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, { zoomControl: true }).setView([22.9734, 78.6569], 5);

    const tile = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19
    }).addTo(map);
    tileLayerRef.current = tile;

    boundaryLayerRef.current = L.layerGroup().addTo(map);
    roadsLayerRef.current = L.layerGroup().addTo(map);
    facilitiesLayerRef.current = L.layerGroup().addTo(map);
    routeLayerRef.current = L.layerGroup().addTo(map);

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
    if (!map || !tileLayerRef.current) return;
    tileLayerRef.current.remove();
    const url =
      mapStyle === "satellite"
        ? "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        : "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
    tileLayerRef.current = L.tileLayer(url, {
      attribution: mapStyle === "satellite" ? "&copy; Esri World Imagery" : "&copy; OpenStreetMap contributors",
      maxZoom: 19
    }).addTo(map);
  }, [mapStyle]);

  useEffect(() => {
    const map = mapRef.current;
    const group = boundaryLayerRef.current;
    if (!map || !group || !location || !location.lat || !location.lon) return;
    group.clearLayers();

    if (location.geojson) {
      try {
        const geoLayer = L.geoJSON(location.geojson, {
          style: {
            color: "#38bdf8",
            weight: 2.5,
            fillColor: "#0284c7",
            fillOpacity: 0.12,
            dashArray: "6, 4"
          }
        }).addTo(group);
        const bounds = geoLayer.getBounds();
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [30, 30], maxZoom: 14 });
        } else {
          map.setView([location.lat, location.lon], 13);
        }
      } catch {
        map.setView([location.lat, location.lon], 13);
      }
    } else {
      map.setView([location.lat, location.lon], 13);
    }

    L.circleMarker([location.lat, location.lon], {
      radius: 7,
      color: "#ffffff",
      fillColor: "#0ea5e9",
      fillOpacity: 1,
      weight: 2
    })
      .bindPopup(
        `<div style="color:#0f172a">
          <strong>${location.short_name || "Selected Location"}</strong><br/>
          ${location.state || "India"}<br/>
          <small>${Number(location.lat).toFixed(4)}°N, ${Number(location.lon).toFixed(4)}°E</small>
        </div>`
      )
      .addTo(group);
  }, [location]);

  useEffect(() => {
    const group = roadsLayerRef.current;
    if (!group) return;
    group.clearLayers();
    setSelectedRoad(null);

    (roads || []).forEach((road) => {
      if (!road.coordinates || road.coordinates.length < 2) return;
      const latLngs = road.coordinates.map(([lon, lat]) => [lat, lon]);
      const line = L.polyline(latLngs, {
        color: road.color || "#22c55e",
        weight: 5,
        opacity: 0.88
      });

      line.on("click", (e) => {
        L.DomEvent.stopPropagation(e);
        setSelectedRoad(road);
      });

      line.bindTooltip(`${road.name} • ${road.condition} (${road.speed_kph} km/h)`, {
        sticky: true
      });
      line.addTo(group);
    });
  }, [roads]);

  useEffect(() => {
    const group = facilitiesLayerRef.current;
    if (!group) return;
    group.clearLayers();

    (facilities || []).forEach((fac) => {
      const isFire = fac.facility_type === "fire_station";
      const marker = L.circleMarker([fac.lat, fac.lon], {
        radius: 6,
        color: "#ffffff",
        fillColor: isFire ? "#f97316" : "#10b981",
        fillOpacity: 0.95,
        weight: 1.5
      });
      marker.bindPopup(
        `<div style="color:#0f172a">
          <strong>${fac.name}</strong><br/>
          Type: ${fac.facility_type.replace("_", " ").toUpperCase()}<br/>
          <small>Source: ${fac.source}</small>
        </div>`
      );
      marker.addTo(group);
    });
  }, [facilities]);

  useEffect(() => {
    const map = mapRef.current;
    const group = routeLayerRef.current;
    if (!map || !group) return;
    group.clearLayers();
    if (!dispatchResult) return;

    (dispatchResult.routes || []).slice().reverse().forEach((rt) => {
      if (!rt.geometry?.coordinates) return;
      const latLngs = rt.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
      const poly = L.polyline(latLngs, {
        color: rt.route_index === 0 ? "#ef4444" : "#3b82f6",
        weight: rt.route_index === 0 ? 6 : 4,
        opacity: rt.route_index === 0 ? 0.95 : 0.75,
        dashArray: rt.route_index === 0 ? null : "8, 6"
      }).addTo(group);
      poly.bindPopup(
        `<div style="color:#0f172a">
          <strong>${rt.label}</strong><br/>
          Distance: ${(rt.distance_m / 1000).toFixed(2)} km<br/>
          Travel Time: ~${Math.max(1, Math.round(rt.duration_s / 60))} min
        </div>`
      );
    });

    const incidentPin = L.circleMarker([dispatchResult.latitude, dispatchResult.longitude], {
      radius: 9,
      color: "#ffffff",
      fillColor: "#dc2626",
      fillOpacity: 1,
      weight: 2.5
    }).addTo(group);
    incidentPin.bindPopup(
      `<div style="color:#0f172a">
        <strong>Active Emergency (${dispatchResult.incident_type.toUpperCase()})</strong><br/>
        Unit: ${dispatchResult.assigned_facility?.name}<br/>
        Estimated Arrival: ~${Math.max(1, Math.round(dispatchResult.estimated_eta_s / 60))} min
      </div>`
    );

    if (dispatchResult.assigned_facility) {
      const f = dispatchResult.assigned_facility;
      const bounds = L.latLngBounds([
        [dispatchResult.latitude, dispatchResult.longitude],
        [f.lat, f.lon]
      ]);
      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 15 });
    }
  }, [dispatchResult]);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-slate-800 bg-[#0d1633] shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 px-4 py-3">
        <div className="flex items-center gap-2">
          <h2 className="text-sm font-semibold text-white">
            India Digital Twin — {location?.short_name || "National View"}
          </h2>
          <span className="hidden rounded-full bg-sky-500/15 px-2.5 py-0.5 text-[11px] font-medium text-sky-300 sm:inline">
            {roads?.length || 0} Mapped Roads • {facilities?.length || 0} Facilities
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setMapStyle("street")}
            className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
              mapStyle === "street" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"
            }`}
          >
            Road Map
          </button>
          <button
            onClick={() => setMapStyle("satellite")}
            className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
              mapStyle === "satellite" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"
            }`}
          >
            Satellite
          </button>
          <button
            onClick={() => mapRef.current?.setView([22.9734, 78.6569], 5)}
            className="rounded-lg bg-slate-800 px-2.5 py-1 text-xs text-slate-300 hover:bg-slate-700"
          >
            All India
          </button>
        </div>
      </div>

      <div ref={containerRef} className={`${tall ? "h-[560px]" : "h-[410px]"} w-full`} />

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800/80 bg-[#0a1024] px-4 py-2 text-[11px] text-slate-300">
        <div className="flex flex-wrap items-center gap-3">
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#22c55e]" /> Normal
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#eab308]" /> Moderate
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#f97316]" /> Heavy
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#ef4444]" /> Severe / Primary Route
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#3b82f6]" /> Alternative Route
          </span>
        </div>
        <span className="text-slate-400">Click any road segment or map point to inspect</span>
      </div>

      {selectedRoad && (
        <div className="border-t border-sky-500/30 bg-slate-900/95 px-4 py-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-bold text-white">{selectedRoad.name}</span>
            <button
              onClick={() => setSelectedRoad(null)}
              className="text-slate-400 hover:text-white"
            >
              Close
            </button>
          </div>
          <div className="mt-1.5 grid grid-cols-2 gap-2 sm:grid-cols-4">
            <div>
              <span className="text-slate-400">Condition: </span>
              <span className="font-semibold text-amber-300">{selectedRoad.condition}</span>
            </div>
            <div>
              <span className="text-slate-400">Est. Speed: </span>
              <span className="font-semibold text-white">{selectedRoad.speed_kph} km/h</span>
            </div>
            <div>
              <span className="text-slate-400">Congestion: </span>
              <span className="font-semibold text-white">
                {Math.round(selectedRoad.congestion_level * 100)}%
              </span>
            </div>
            <div>
              <span className="text-slate-400">Source: </span>
              <span className="text-sky-300">OSM Road Twin</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
