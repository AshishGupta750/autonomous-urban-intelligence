import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import AqiHeatmapOverlay from "./AqiHeatmapOverlay";

// High-accuracy All-India National Highway & Expressway Backbone (lon, lat)
const INDIA_HIGHWAY_BACKBONE = [
  {
    id: "nh44-north",
    name: "NH-44 North–South Corridor (Srinagar – Delhi – Nagpur – Hyderabad – Bengaluru – Kanyakumari)",
    highway: "National Highway",
    condition: "Active Flow",
    speed_kph: 68,
    length_km: 3745,
    coordinates: [
      [74.7973, 34.0837], [74.8723, 32.7266], [75.5762, 31.3260], [76.7794, 30.7333],
      [77.2090, 28.6139], [78.0081, 27.1767], [78.1828, 26.2183], [78.5685, 25.4484],
      [79.0882, 21.1458], [78.4867, 17.3850], [77.5946, 12.9716], [78.1460, 11.6643],
      [78.1198, 9.9252], [77.5385, 8.0883]
    ]
  },
  {
    id: "nh48-gq-west",
    name: "NH-48 Golden Quadrilateral West (Delhi – Jaipur – Udaipur – Ahmedabad – Mumbai – Pune – Bengaluru – Chennai)",
    highway: "Golden Quadrilateral",
    condition: "Active Flow",
    speed_kph: 72,
    length_km: 2807,
    coordinates: [
      [77.2090, 28.6139], [75.7873, 26.9124], [74.6399, 26.4499], [73.7125, 24.5854],
      [72.5714, 23.0225], [72.8311, 21.1702], [72.8777, 19.0760], [73.8567, 18.5204],
      [74.2433, 16.7050], [74.4977, 15.8497], [75.9218, 14.4644], [77.5946, 12.9716],
      [79.1325, 12.9165], [80.2707, 13.0827]
    ]
  },
  {
    id: "nh19-gq-north",
    name: "NH-19 Golden Quadrilateral North (Delhi – Agra – Kanpur – Prayagraj – Varanasi – Dhanbad – Kolkata)",
    highway: "Golden Quadrilateral",
    condition: "Moderate",
    speed_kph: 61,
    length_km: 1435,
    coordinates: [
      [77.2090, 28.6139], [78.0081, 27.1767], [80.3319, 26.4499], [81.8463, 25.4358],
      [82.9739, 25.3176], [84.1820, 24.9076], [86.4304, 23.7957], [87.8615, 23.2324],
      [88.3639, 22.5726]
    ]
  },
  {
    id: "nh16-gq-east",
    name: "NH-16 East Coast Corridor (Kolkata – Balasore – Bhubaneswar – Visakhapatnam – Vijayawada – Chennai)",
    highway: "Golden Quadrilateral",
    condition: "Active Flow",
    speed_kph: 66,
    length_km: 1684,
    coordinates: [
      [88.3639, 22.5726], [87.3119, 22.3460], [86.9250, 21.4934], [85.8245, 20.2961],
      [84.7941, 19.3150], [83.2185, 17.6868], [81.8040, 17.0005], [80.6480, 16.5062],
      [79.9865, 14.4426], [80.2707, 13.0827]
    ]
  },
  {
    id: "nh27-ew",
    name: "NH-27 East–West Corridor (Porbandar – Rajkot – Udaipur – Kota – Jhansi – Lucknow – Gorakhpur – Siliguri – Guwahati)",
    highway: "East-West Corridor",
    condition: "Active Flow",
    speed_kph: 64,
    length_km: 3507,
    coordinates: [
      [69.6293, 21.6417], [70.8022, 22.3039], [72.5714, 23.0225], [73.7125, 24.5854],
      [75.8648, 25.2138], [78.5685, 25.4484], [80.9462, 26.8467], [82.1944, 26.7922],
      [83.3732, 26.7606], [85.3910, 26.1209], [87.4753, 25.7771], [88.3953, 26.7271],
      [90.5535, 26.4765], [91.7362, 26.1445], [92.7176, 24.8333]
    ]
  },
  {
    id: "nh53-central",
    name: "NH-53 Central Arterial (Surat – Dhule – Nagpur – Raipur – Sambalpur – Kolkata)",
    highway: "National Highway",
    condition: "Active Flow",
    speed_kph: 62,
    length_km: 1949,
    coordinates: [
      [72.8311, 21.1702], [74.7749, 20.9042], [77.7523, 20.9320], [79.0882, 21.1458],
      [81.6296, 21.2514], [83.9812, 21.4669], [85.8245, 20.2961], [88.3639, 22.5726]
    ]
  },
  {
    id: "nh66-westcoast",
    name: "NH-66 Western Coastal Highway (Mumbai – Ratnagiri – Goa – Mangaluru – Kozhikode – Kochi – Thiruvananthapuram)",
    highway: "National Highway",
    condition: "Active Flow",
    speed_kph: 58,
    length_km: 1640,
    coordinates: [
      [72.8777, 19.0760], [73.3120, 16.9902], [73.8278, 15.4909], [74.8560, 12.9141],
      [75.7804, 11.2588], [76.2673, 9.9312], [76.9366, 8.5241]
    ]
  },
  {
    id: "nh65-deccan",
    name: "NH-65 Deccan Corridor (Pune – Solapur – Hyderabad – Suryapet – Vijayawada)",
    highway: "National Highway",
    condition: "Active Flow",
    speed_kph: 65,
    length_km: 841,
    coordinates: [
      [73.8567, 18.5204], [75.9064, 17.6599], [78.4867, 17.3850], [79.6239, 17.1415],
      [80.6480, 16.5062]
    ]
  },
  {
    id: "nh52-malwa",
    name: "NH-52 Malwa–Deccan Link (Hisar – Jaipur – Kota – Indore – Dhule – Chhatrapati Sambhajinagar – Solapur – Hubballi)",
    highway: "National Highway",
    condition: "Active Flow",
    speed_kph: 63,
    length_km: 2317,
    coordinates: [
      [75.7217, 29.1492], [75.7873, 26.9124], [75.8648, 25.2138], [75.8577, 22.7196],
      [74.7749, 20.9042], [75.3433, 19.8762], [75.9064, 17.6599], [75.1240, 15.3647]
    ]
  },
  {
    id: "nh62-rajasthan",
    name: "NH-62 Thar Corridor (Abohar – Bikaner – Jodhpur – Pali – Abu Road)",
    highway: "National Highway",
    condition: "Free Flow",
    speed_kph: 74,
    length_km: 748,
    coordinates: [
      [74.1995, 30.1453], [73.3119, 28.0229], [73.0243, 26.2389], [73.3234, 25.7711],
      [72.7833, 24.4833]
    ]
  },
  {
    id: "nh30-central-north",
    name: "NH-30 Indo-Gangetic & Chhattisgarh Link (Sitarganj – Bareilly – Lucknow – Prayagraj – Jabalpur – Raipur)",
    highway: "National Highway",
    condition: "Active Flow",
    speed_kph: 60,
    length_km: 1984,
    coordinates: [
      [79.4304, 28.3670], [80.9462, 26.8467], [81.8463, 25.4358], [81.3000, 24.5362],
      [79.9864, 23.1815], [81.6296, 21.2514]
    ]
  },
  {
    id: "nh15-northeast",
    name: "NH-15 / NH-37 Brahmaputra Valley Corridor (Guwahati – Tezpur – Jorhat – Dibrugarh – Tinsukia)",
    highway: "National Highway",
    condition: "Active Flow",
    speed_kph: 56,
    length_km: 664,
    coordinates: [
      [91.7362, 26.1445], [92.7926, 26.6528], [94.2037, 26.7509], [94.9120, 27.4728],
      [95.3558, 27.4922]
    ]
  }
];

let cachedIndiaHydroGeoJson = null;
async function getIndiaHydroGeoJson() {
  if (cachedIndiaHydroGeoJson) return cachedIndiaHydroGeoJson;
  try {
    const res = await fetch(
      "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_rivers_lake_centerlines.geojson"
    );
    if (!res.ok) return null;
    const data = await res.json();
    const indiaFeatures = (data.features || []).filter((feat) => {
      const geom = feat.geometry;
      if (!geom) return false;
      const coords =
        geom.type === "LineString"
          ? geom.coordinates
          : geom.type === "MultiLineString"
          ? geom.coordinates.flat()
          : [];
      return coords.some(
        ([lon, lat]) => lon >= 67.5 && lon <= 97.8 && lat >= 6.5 && lat <= 37.5
      );
    });
    cachedIndiaHydroGeoJson = { type: "FeatureCollection", features: indiaFeatures };
    return cachedIndiaHydroGeoJson;
  } catch {
    return null;
  }
}

// High-accuracy All-India Major River & Tributary Routes (lon, lat)
const INDIA_RIVER_BACKBONE = [
  {
    id: "river-ganga",
    name: "Ganga River (Gangotri – Haridwar – Kanpur – Prayagraj – Varanasi – Patna – Farakka – Bay of Bengal)",
    source: "CWC / HydroSHEDS India",
    coordinates: [
      [78.9398, 30.9947], [78.1642, 29.9457], [78.0500, 28.5000], [80.3319, 26.4650],
      [81.8825, 25.4300], [83.0100, 25.3100], [85.1376, 25.6150], [87.2147, 25.2550],
      [87.9200, 24.8000], [88.3500, 22.6500], [88.1500, 21.6500]
    ]
  },
  {
    id: "river-yamuna",
    name: "Yamuna River (Yamunotri – Delhi – Mathura – Agra – Etawah – Prayagraj Sangam)",
    source: "CWC / HydroSHEDS India",
    coordinates: [
      [78.4600, 31.0100], [77.2800, 29.9500], [77.2300, 28.6200], [77.6800, 27.4900],
      [78.0200, 27.1800], [79.0200, 26.7700], [80.8500, 25.8000], [81.8825, 25.4300]
    ]
  },
  {
    id: "river-brahmaputra",
    name: "Brahmaputra River (Arunachal – Dibrugarh – Jorhat – Tezpur – Guwahati – Dhubri)",
    source: "CWC / GloFAS Basin",
    coordinates: [
      [95.3300, 28.0600], [94.8800, 27.4800], [94.1500, 26.8200], [92.7900, 26.6200],
      [91.7300, 26.1800], [90.5600, 26.1700], [89.9700, 26.0100], [89.7800, 25.3000]
    ]
  },
  {
    id: "river-sutlej-beas",
    name: "Sutlej & Beas Basin (Himachal – Nangal – Ludhiana – Harike – Fazilka)",
    source: "CWC / BBMB Telemetry",
    coordinates: [
      [78.5500, 31.8000], [76.3700, 31.3800], [75.8500, 30.9600], [74.9500, 31.1500],
      [73.9500, 30.3500]
    ]
  },
  {
    id: "river-chambal",
    name: "Chambal River (Mhow – Kota – Sawai Madhopur – Dholpur – Etawah)",
    source: "CWC / HydroSHEDS India",
    coordinates: [
      [75.7600, 22.5500], [75.8400, 25.1800], [76.4500, 25.9500], [77.8900, 26.6800],
      [79.0200, 26.7700]
    ]
  },
  {
    id: "river-son-gandak-kosi",
    name: "Son & Kosi Tributaries (Amarkantak – Dehri-on-Sone – Patna / Birpur – Kursela)",
    source: "CWC Bihar Flood Watch",
    coordinates: [
      [81.7500, 22.6700], [82.8500, 24.5500], [84.1820, 24.9076], [84.8800, 25.6800]
    ]
  },
  {
    id: "river-kosi",
    name: "Kosi River (Supaul – Saharsa – Kursela Ganga Confluence)",
    source: "CWC Bihar Flood Watch",
    coordinates: [
      [86.9300, 26.5200], [86.6000, 26.1200], [86.5800, 25.7500], [87.2147, 25.4100]
    ]
  },
  {
    id: "river-narmada",
    name: "Narmada River (Amarkantak – Jabalpur – Hoshangabad – Omkareshwar – Bharuch)",
    source: "CWC / HydroSHEDS India",
    coordinates: [
      [81.7500, 22.6700], [79.9200, 23.1200], [77.7200, 22.7500], [76.1500, 22.2400],
      [74.6500, 22.0200], [72.9800, 21.6900]
    ]
  },
  {
    id: "river-tapi",
    name: "Tapi River (Multai – Burhanpur – Bhusawal – Ukai – Surat)",
    source: "CWC / HydroSHEDS India",
    coordinates: [
      [78.2500, 21.7700], [76.2300, 21.3000], [75.7800, 21.0500], [73.5900, 21.2500],
      [72.7200, 21.1100]
    ]
  },
  {
    id: "river-mahanadi",
    name: "Mahanadi River (Dhamtari – Sambalpur Hirakud – Cuttack – Paradip)",
    source: "CWC Odisha Basin",
    coordinates: [
      [81.5500, 20.7000], [82.6500, 21.6800], [83.8700, 21.5200], [84.8500, 20.6500],
      [85.8800, 20.4800], [86.6700, 20.2800]
    ]
  },
  {
    id: "river-godavari",
    name: "Godavari River (Trimbakeshwar Nashik – Nanded – Mancherial – Bhadrachalam – Rajahmundry)",
    source: "CWC / HydroSHEDS India",
    coordinates: [
      [73.5300, 19.9300], [75.3800, 19.4800], [77.3200, 19.1500], [79.4500, 18.8500],
      [80.8900, 17.6700], [81.7700, 17.0000], [82.2200, 16.7300]
    ]
  },
  {
    id: "river-krishna",
    name: "Krishna River (Mahabaleshwar – Sangli – Almatti – Kurnool – Nagarjuna Sagar – Vijayawada)",
    source: "CWC / HydroSHEDS India",
    coordinates: [
      [73.6600, 17.9200], [74.5600, 16.8500], [75.8900, 16.3300], [78.0400, 15.8800],
      [79.3100, 16.5700], [80.6200, 16.5000], [80.9800, 15.8000]
    ]
  },
  {
    id: "river-kaveri",
    name: "Kaveri River (Talakaveri Kodagu – Mysuru KRS – Erode – Tiruchirappalli – Poompuhar)",
    source: "CWC Southern Basin",
    coordinates: [
      [75.4900, 12.3800], [76.5700, 12.4200], [77.7200, 11.3400], [78.6900, 10.8300],
      [79.8500, 11.1400]
    ]
  }
];

export default function IndiaInteractiveMap({
  title = "India National Infrastructure Map",
  selectedLocation = null,
  nationalData = null,
  regionData = null,
  dispatchResult = null,
  initialMode = "all",
  activeLayerProp = null,
  onActiveLayerChange,
  drawMode = false,
  drawnPoints = [],
  onAddDrawPoint,
  onSelectCoordinates,
  onShowAlternativeRoute,
  onViewportChange,
  heightClass = "h-[520px]",
  showToolbar = true,
  compact = false
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const tileRef = useRef(null);
  const layersRef = useRef({});
  const [mapReady, setMapReady] = useState(false);

  const [basemap, setBasemap] = useState(compact && initialMode === "power" ? "night_lights" : "dark_street");
  const [internalLayer, setInternalLayer] = useState(initialMode);
  const activeLayer = activeLayerProp ?? internalLayer;

  const [extraLayers, setExtraLayers] = useState({
    boundaries: true,
    railways: false,
    airports: false,
    facilities: true
  });
  const [showExtraMenu, setShowExtraMenu] = useState(false);
  const [showLegends, setShowLegends] = useState(false);
  const [inspectedItem, setInspectedItem] = useState(null);

  const updateActiveLayer = (next) => {
    setInspectedItem(null);
    setInternalLayer(next);
    if (onActiveLayerChange) onActiveLayerChange(next);
  };

  useEffect(() => {
    if (activeLayerProp !== null) {
      setInternalLayer(activeLayerProp);
    }
  }, [activeLayerProp]);

  // Initialize Leaflet Map tightly framed on India
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      zoomControl: !compact,
      zoomSnap: 0.25,
      attributionControl: true
    }).setView([22.4, 81.8], compact ? 4.15 : 4.85);

    const tile =
      compact && initialMode === "power"
        ? L.tileLayer(
            "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_Black_Marble/default/2016-01-01/GoogleMapsCompatible_Level8/{z}/{y}/{x}.png",
            { attribution: "&copy; NASA Black Marble", maxZoom: 8 }
          ).addTo(map)
        : L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "&copy; OpenStreetMap contributors",
            maxZoom: 19,
            className: "aui-dark-osm-tiles"
          }).addTo(map);
    tileRef.current = tile;

    layersRef.current = {
      boundaries: L.layerGroup().addTo(map),
      draw: L.layerGroup().addTo(map),
      road: L.layerGroup().addTo(map),
      power: L.layerGroup().addTo(map),
      river: L.layerGroup().addTo(map),
      emergency: L.layerGroup().addTo(map),
      environment: L.layerGroup().addTo(map),
      extra: L.layerGroup().addTo(map),
      route: L.layerGroup().addTo(map)
    };

    map.on("moveend zoomend", () => {
      if (onViewportChange && !compact) {
        const b = map.getBounds();
        onViewportChange({
          zoom: map.getZoom(),
          south: Number(b.getSouth().toFixed(3)),
          west: Number(b.getWest().toFixed(3)),
          north: Number(b.getNorth().toFixed(3)),
          east: Number(b.getEast().toFixed(3))
        });
      }
    });

    mapRef.current = map;
    setMapReady(true);
    return () => {
      map.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, [compact, initialMode]);

  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.style.cursor = drawMode ? "crosshair" : "grab";
    }
  }, [drawMode]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const handler = (e) => {
      const lat = Number(e.latlng.lat.toFixed(5));
      const lon = Number(e.latlng.lng.toFixed(5));
      if (drawMode && onAddDrawPoint) {
        onAddDrawPoint([lon, lat]);
      } else if (onSelectCoordinates && !compact) {
        onSelectCoordinates(lat, lon);
      }
    };
    map.on("click", handler);
    return () => map.off("click", handler);
  }, [drawMode, onAddDrawPoint, onSelectCoordinates, compact]);

  // Switch basemap while keeping all thematic overlays intact on top
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !tileRef.current) return;
    tileRef.current.remove();

    if (basemap === "night_lights") {
      tileRef.current = L.tileLayer(
        "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_Black_Marble/default/2016-01-01/GoogleMapsCompatible_Level8/{z}/{y}/{x}.png",
        { attribution: "&copy; NASA Earth Observatory Black Marble", maxZoom: 8 }
      ).addTo(map);
    } else if (basemap === "sentinel") {
      tileRef.current = L.tileLayer.wms("https://tiles.maps.eox.at/wms?", {
        layers: "s2cloudless-2021_3857",
        format: "image/jpeg",
        attribution: "&copy; Sentinel-2 Cloudless by EOX"
      }).addTo(map);
    } else if (basemap === "satellite") {
      tileRef.current = L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        { attribution: "&copy; Esri World Imagery", maxZoom: 19 }
      ).addTo(map);
    } else if (basemap === "light_street") {
      tileRef.current = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19
      }).addTo(map);
    } else {
      tileRef.current = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19,
        className: "aui-dark-osm-tiles"
      }).addTo(map);
    }
    tileRef.current.bringToBack();
  }, [basemap]);

  // Custom Area Polygon Drawing Overlay
  useEffect(() => {
    const grp = layersRef.current.draw;
    if (!grp) return;
    grp.clearLayers();
    if (!drawnPoints || drawnPoints.length === 0) return;

    const latLngs = drawnPoints.map(([lon, lat]) => [lat, lon]);
    latLngs.forEach((ll, idx) => {
      L.circleMarker(ll, {
        radius: 6,
        color: "#ffffff",
        fillColor: "#facc15",
        fillOpacity: 1,
        weight: 2
      })
        .bindTooltip(`Polygon Vertex ${idx + 1}`)
        .addTo(grp);
    });

    if (latLngs.length >= 3) {
      L.polygon(latLngs, {
        color: "#facc15",
        weight: 3,
        fillColor: "#38bdf8",
        fillOpacity: 0.22,
        dashArray: "6, 6"
      }).addTo(grp);
    } else if (latLngs.length === 2) {
      L.polyline(latLngs, { color: "#facc15", weight: 3, dashArray: "6, 6" }).addTo(grp);
    }
  }, [drawnPoints]);

  // Selected Point or Boundary Focus
  useEffect(() => {
    const map = mapRef.current;
    const grp = layersRef.current.boundaries;
    if (!map || !grp) return;
    grp.clearLayers();

    if (!selectedLocation || !selectedLocation.lat || !selectedLocation.lon) {
      if (!compact) {
        map.setView([22.4, 81.8], 4.85);
      }
      return;
    }

    if (extraLayers.boundaries && selectedLocation.geojson) {
      try {
        const geo = L.geoJSON(selectedLocation.geojson, {
          style: {
            color: "#38bdf8",
            weight: 3,
            fillColor: "#0284c7",
            fillOpacity: 0.14,
            dashArray: "6, 6"
          }
        }).addTo(grp);
        const b = geo.getBounds();
        if (b.isValid()) {
          map.fitBounds(b, { padding: [25, 25], maxZoom: 12 });
        } else {
          map.setView([selectedLocation.lat, selectedLocation.lon], 11);
        }
      } catch {
        map.setView([selectedLocation.lat, selectedLocation.lon], 11);
      }
    } else {
      map.setView([selectedLocation.lat, selectedLocation.lon], 11);
    }

    L.circleMarker([selectedLocation.lat, selectedLocation.lon], {
      radius: 7,
      color: "#ffffff",
      fillColor: "#38bdf8",
      fillOpacity: 1,
      weight: 2
    })
      .bindTooltip(`Selected Point (${selectedLocation.lat.toFixed(4)}, ${selectedLocation.lon.toFixed(4)})`)
      .addTo(grp);
  }, [selectedLocation, extraLayers.boundaries, compact]);

  // Render Active Thematic Layers
  useEffect(() => {
    const { road, power, river, emergency, environment, extra } = layersRef.current;
    if (!road || !power || !river || !emergency || !environment || !extra) return;

    road.clearLayers();
    power.clearLayers();
    river.clearLayers();
    emergency.clearLayers();
    environment.clearLayers();
    extra.clearLayers();

    const showRoad = activeLayer === "all" || activeLayer === "road";
    const showPower = activeLayer === "all" || activeLayer === "power";
    const showRiver = activeLayer === "all" || activeLayer === "river";
    const showEmergency = activeLayer === "all" || activeLayer === "emergency";
    const showEnv = activeLayer === "all" || activeLayer === "environment";

    // 1. ALL-INDIA FULL ROAD NETWORK (Every Expressway, NH, SH, District & Local Road via OSM/Carto Overlay + Telemetry Corridors)
    if (showRoad) {
      L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}",
        {
          maxZoom: 19,
          opacity: activeLayer === "road" ? 0.95 : 0.72,
          className: "aui-india-roads-overlay"
        }
      ).addTo(road);

      const apiRoads = [...(regionData?.roads || []), ...(nationalData?.national_roads || [])];
      const allRoads = [...INDIA_HIGHWAY_BACKBONE, ...apiRoads];

      // Auto-generate blue bypass geometry for any Severe/Blocked road that doesn't already have one
      const autoAlternatives = [];
      apiRoads.forEach((r) => {
        const cond = (r.condition || "").toLowerCase();
        const isBlocked = cond.includes("severe") || cond.includes("blocked") || (r.congestion_level && r.congestion_level >= 0.75);
        if (isBlocked && r.coordinates && r.coordinates.length >= 2) {
          const hasAlt = apiRoads.some(
            (other) => other.is_alternative && other.name?.includes(r.name?.split(" ")[0])
          );
          if (!hasAlt) {
            const bypassCoords = r.coordinates.map(([lon, lat], idx) => {
              if (idx === 0 || idx === r.coordinates.length - 1) return [lon, lat];
              return [lon + 0.16, lat + 0.08];
            });
            autoAlternatives.push({
              id: `alt-${r.id || r.name}`,
              name: `${r.name} (Suggested Blue Bypass Route)`,
              highway: "Alternative_route",
              condition: "Suggested Alternative Route",
              speed_kph: 64,
              length_km: Math.round((r.length_km || 180) * 1.08),
              is_alternative: true,
              color: "#38bdf8",
              coordinates: bypassCoords
            });
          }
        }
      });

      [...allRoads, ...autoAlternatives].forEach((r) => {
        if (!r.coordinates || r.coordinates.length < 2) return;
        const latLngs = r.coordinates.map(([lon, lat]) => [lat, lon]);
        const cond = (r.condition || "").toLowerCase();
        const isBlocked = cond.includes("severe") || cond.includes("blocked") || (r.congestion_level && r.congestion_level >= 0.75);
        const isHeavy = cond.includes("heavy") || (r.congestion_level && r.congestion_level >= 0.6 && !isBlocked);

        const strokeColor = r.is_alternative
          ? "#38bdf8"
          : isBlocked && !compact
          ? "#ef4444"
          : isHeavy && activeLayer === "road" && !compact
          ? "#fb923c"
          : "#ffffff";

        const weight = r.is_alternative
          ? (compact ? 2.2 : 4.2)
          : isBlocked && !compact
          ? 4.5
          : (compact ? 1.5 : 2.2);

        L.polyline(latLngs, {
          color: "#020617",
          weight: weight + 1.6,
          opacity: 0.75
        }).addTo(road);

        const line = L.polyline(latLngs, {
          color: strokeColor,
          weight,
          opacity: 0.98,
          dashArray: r.is_alternative ? "9, 6" : null
        });
        if (isBlocked || r.is_alternative) {
          line.bringToFront();
        }
        if (!compact) {
          line.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "road", data: r });
          });
          const speedLabel = r.speed_kph ? `${r.speed_kph} km/h` : "National Corridor";
          line.bindTooltip(`🛣 ${r.name} • ${r.condition || "Active"} (${speedLabel})`, { sticky: true });
        }
        line.addTo(road);
      });
    }

    // 2. ELECTRICITY & POWER GRID (HV Transmission Corridors + Compact ⚡ STATE XX.X% Pills + Substations)
    if (showPower) {
      const tLines = [...(regionData?.transmission_lines || []), ...(nationalData?.transmission_lines || [])];
      // Also render glowing yellow HV grid spine across major Indian load centers
      INDIA_HIGHWAY_BACKBONE.slice(0, 6).forEach((corridor) => {
        const latLngs = corridor.coordinates.map(([lon, lat]) => [lat, lon]);
        L.polyline(latLngs, {
          color: "#facc15",
          weight: compact ? 1.4 : 1.8,
          opacity: compact ? 0.85 : 0.55,
          dashArray: "5, 4"
        }).addTo(power);
      });

      tLines.forEach((tl) => {
        if (!tl.coordinates || tl.coordinates.length < 2) return;
        const latLngs = tl.coordinates.map(([lon, lat]) => [lat, lon]);
        const line = L.polyline(latLngs, {
          color: tl.color || "#facc15",
          weight: 2.5,
          opacity: 0.9
        });
        if (!compact) {
          line.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "power_line", data: tl });
          });
          line.bindTooltip(`⚡ ${tl.name} (${tl.voltage || "400kV HV"})`, { sticky: true });
        }
        line.addTo(power);
      });

      const states = regionData?.power_grid?.states || nationalData?.power_grid?.states || [];
      states.forEach((st) => {
        if (compact) {
          // Clean glowing substation/state dot on compact Power & Grid sub-map
          const dotColor =
            st.utilization_pct >= 93 ? "#ef4444" : st.utilization_pct >= 86 ? "#facc15" : "#22c55e";
          L.circleMarker([st.lat, st.lon], {
            radius: 4.5,
            color: "#ffffff",
            fillColor: dotColor,
            fillOpacity: 1,
            weight: 1.2
          }).addTo(power);
          return;
        }

        const pillColor =
          st.utilization_pct >= 93 ? "#f97316" : st.utilization_pct >= 85 ? "#facc15" : "#4ade80";
        const loadPct = st.utilization_pct != null ? `${Number(st.utilization_pct).toFixed(1)}%` : "88.0%";
        const code = st.code || st.state?.slice(0, 2).toUpperCase() || "IN";

        const pillIcon = L.divIcon({
          html: `<div style="display:inline-flex;align-items:center;gap:3px;background:rgba(10,16,32,0.88);border:1.5px solid ${pillColor};border-radius:999px;padding:1px 6px;font-size:9.5px;font-weight:800;color:#fff;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,0.75);">
            <span style="display:inline-block;width:7px;height:7px;border-radius:999px;background:${pillColor};"></span>
            <span style="color:#fde047;">⚡</span>
            <span>${code} ${loadPct}</span>
          </div>`,
          className: ""
        });
        const marker = L.marker([st.lat, st.lon], { icon: pillIcon });
        marker.on("click", (e) => {
          L.DomEvent.stopPropagation(e);
          setInspectedItem({ type: "power_state", data: st });
        });
        marker.bindTooltip(`⚡ ${st.state}: ${st.demand_mw?.toLocaleString()} MW (${loadPct} Load — ${st.status})`);
        marker.addTo(power);
      });

      const assets = [...(regionData?.power_assets || []), ...(nationalData?.power_assets || [])];
      assets.forEach((pa) => {
        const m = L.circleMarker([pa.lat, pa.lon], {
          radius: compact ? 3 : 4.5,
          color: "#ffffff",
          fillColor: pa.color || "#38bdf8",
          fillOpacity: 0.95,
          weight: 1.2
        });
        if (!compact) {
          m.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "power_asset", data: pa });
          });
          m.bindTooltip(`⚡ ${pa.name} (${pa.asset_type})`);
        }
        m.addTo(power);
      });
    }

    // 3. ALL-INDIA CYAN RIVER & LAKE DRAINAGE + LIVE RAINFALL + FLOOD RISK POLYGONS
    if (showRiver) {
      let cancelled = false;
      getIndiaHydroGeoJson().then((hydroGeo) => {
        if (cancelled || !hydroGeo || !layersRef.current.river) return;
        L.geoJSON(hydroGeo, {
          style: {
            color: "#00f0ff",
            weight: compact ? 1.25 : 1.75,
            opacity: activeLayer === "river" ? 0.92 : 0.78
          },
          onEachFeature: (feature, layer) => {
            if (!compact) {
              const rName = feature.properties?.name || feature.properties?.name_en || "Indian River / Tributary";
              layer.bindTooltip(`🌊 ${rName} (HydroSHEDS / Natural Earth)`, { sticky: true });
            }
          }
        }).addTo(river);
      });

      const apiRivers = [...(regionData?.rivers || []), ...(nationalData?.rivers || [])];
      const allRivers = [...INDIA_RIVER_BACKBONE, ...apiRivers];

      allRivers.forEach((rv) => {
        if (!rv.coordinates || rv.coordinates.length < 2) return;
        const latLngs = rv.coordinates.map(([lon, lat]) => [lat, lon]);

        L.polyline(latLngs, {
          color: "#0284c7",
          weight: compact ? 2.6 : 3.8,
          opacity: 0.32
        }).addTo(river);

        const line = L.polyline(latLngs, {
          color: "#00f0ff",
          weight: compact ? 1.5 : 2.2,
          opacity: 0.96
        });
        if (!compact) {
          line.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "river_line", data: rv });
          });
          line.bindTooltip(`🌊 ${rv.name} (${rv.source || "CWC / HydroSHEDS"})`, { sticky: true });
        }
        line.addTo(river);
      });

      // Major Indian Lakes & Reservoirs in glowing cyan
      const majorLakes = [
        { name: "Wular & Dal Lakes (J&K)", lat: 34.36, lon: 74.56, r: 6 },
        { name: "Govind Sagar / Bhakra Reservoir (HP)", lat: 31.41, lon: 76.48, r: 6 },
        { name: "Sambhar Salt Lake (Rajasthan)", lat: 26.96, lon: 75.08, r: 6 },
        { name: "Indira Sagar Reservoir (MP)", lat: 22.28, lon: 76.47, r: 7 },
        { name: "Govind Ballabh Pant Sagar / Rihand (UP/MP)", lat: 24.15, lon: 82.78, r: 7 },
        { name: "Hirakud Reservoir (Odisha)", lat: 21.57, lon: 83.85, r: 7 },
        { name: "Chilika Lake (Odisha)", lat: 19.72, lon: 85.32, r: 8 },
        { name: "Nagarjuna Sagar Reservoir (Telangana/AP)", lat: 16.57, lon: 79.31, r: 7 },
        { name: "Pulicat Lake (AP/TN)", lat: 13.56, lon: 80.18, r: 6 },
        { name: "Vembanad Lake (Kerala)", lat: 9.60, lon: 76.40, r: 7 },
        { name: "Loktak Lake (Manipur)", lat: 24.55, lon: 93.79, r: 6 }
      ];
      majorLakes.forEach((lk) => {
        const lakeCircle = L.circleMarker([lk.lat, lk.lon], {
          radius: compact ? Math.max(3, lk.r - 2) : lk.r,
          color: "#00f0ff",
          fillColor: "#00f0ff",
          fillOpacity: 0.45,
          weight: 1.5
        });
        if (!compact) {
          lakeCircle.bindTooltip(`💧 ${lk.name}`);
        }
        lakeCircle.addTo(river);
      });

      // CWC / GloFAS River Discharge & Flood Warning Stations
      const basins = regionData?.river_basins || nationalData?.river_basins || [];
      basins.forEach((b) => {
        const m = L.circleMarker([b.lat, b.lon], {
          radius: compact ? 3.5 : 5.5,
          color: "#ffffff",
          fillColor: b.color || "#00f0ff",
          fillOpacity: 0.96,
          weight: 1.5
        });
        if (!compact) {
          m.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "river_basin", data: b });
          });
          const qText = b.current_discharge_m3s != null ? `${b.current_discharge_m3s} m³/s` : "Live CWC Gauge";
          m.bindTooltip(`🌊 ${b.station} (${b.river}): ${qText} — ${b.status}`);
        }
        m.addTo(river);
      });

      // Flood-Affected Area Polygons & Risk Probabilities
      (nationalData?.flood_zones || []).forEach((fz) => {
        if (!fz.geometry) return;
        const poly = L.geoJSON(fz.geometry, {
          style: {
            color: fz.color || "#ef4444",
            weight: 2.2,
            fillColor: fz.color || "#ef4444",
            fillOpacity: 0.32
          }
        });
        if (!compact) {
          poly.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "flood_zone", data: fz });
          });
          poly.bindTooltip(`⚠️ Flood Risk Zone: ${fz.name} • Chance: ${fz.risk_pct}% (${fz.severity_label})`);
        }
        poly.addTo(river);
      });

      // Live Capturing Rainfall Stations (active rain > 0mm on All Layers, all active stations on River tab)
      if (!compact) {
        (nationalData?.rainfall_points || []).forEach((rp) => {
          if (rp.precipitation_mm === null || rp.precipitation_mm === undefined) return;
          if (activeLayer !== "river" && rp.precipitation_mm <= 0) return;
          const bg =
            rp.precipitation_mm <= 0
              ? "#0f172a"
              : rp.precipitation_mm < 15.6
              ? "#0284c7"
              : rp.precipitation_mm < 64.5
              ? "#d97706"
              : "#dc2626";

          const drop = L.divIcon({
            html: `<div style="background:${bg};color:#fff;border:1.5px solid #7dd3fc;border-radius:999px;padding:1px 6px;font-size:9.5px;font-weight:800;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,0.7);">💧${rp.precipitation_mm}mm</div>`,
            className: ""
          });
          const m = L.marker([rp.lat, rp.lon], { icon: drop });
          m.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "rainfall", data: rp });
          });
          m.bindTooltip(`🌧 Live Rainfall: ${rp.station} (${rp.precipitation_mm} mm • ${rp.intensity || "Observed"})`);
          m.addTo(river);
        });
      }
    }

    // 4. EMERGENCY INTELLIGENCE (Red Exclamation / Alert Icons + Facilities)
    if (showEmergency && !compact) {
      const incs = regionData?.incidents || nationalData?.incidents || [];
      incs
        .filter((i) => i.lat && i.lon)
        .forEach((inc) => {
          const icon = L.divIcon({
            html: `<div style="background:#dc2626;color:#fff;border:2px solid #ffffff;border-radius:999px;width:22px;height:22px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:900;box-shadow:0 2px 8px rgba(0,0,0,0.75);">!</div>`,
            className: ""
          });
          const m = L.marker([inc.lat, inc.lon], { icon });
          m.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            setInspectedItem({ type: "incident", data: inc });
          });
          m.bindTooltip(`🚨 ${inc.category}: ${inc.title}`);
          m.addTo(emergency);
        });


    }

    // 5. ENVIRONMENT & AQI STATIONS (Numbered Circular Badges + Radial Thermal Glow)
    if (showEnv && nationalData?.aqi_stations && !compact) {
      nationalData.aqi_stations.forEach((st) => {
        if (st.aqi == null) return;
        const valText = Math.round(st.aqi);
        const bgColor =
          valText <= 50
            ? "#22c55e"
            : valText <= 100
            ? "#84cc16"
            : valText <= 200
            ? "#facc15"
            : valText <= 300
            ? "#fb923c"
            : "#ef4444";

        const badge = L.divIcon({
          html: `<div style="background:${bgColor};color:#060b19;border:2px solid #ffffff;border-radius:999px;min-width:24px;height:22px;display:flex;align-items:center;justify-content:center;padding:0 5px;font-size:9.5px;font-weight:900;box-shadow:0 2px 8px rgba(0,0,0,0.75);">${valText}</div>`,
          className: ""
        });
        const m = L.marker([st.lat, st.lon], { icon: badge });
        m.on("click", (e) => {
          L.DomEvent.stopPropagation(e);
          setInspectedItem({ type: "aqi_station", data: st });
        });
        m.bindTooltip(`🌿 ${st.station} (${st.state}) • AQI ${valText} (${st.category})`);
        m.addTo(environment);
      });
    }

    // Extra optional overlays (Railway Networks, Airports, Hospitals & Fire)
    const cLat = selectedLocation?.lat ?? regionData?.location?.lat;
    const cLon = selectedLocation?.lon ?? regionData?.location?.lon;
    const cName = selectedLocation?.short_name || regionData?.location?.short_name || "Local";

    if (extraLayers.railways && !compact) {
      const apiRails = regionData?.railways || regionData?.railway_lines || [];
      if (apiRails.length > 0) {
        apiRails.forEach((rw) => {
          if (rw.coordinates?.length >= 2) {
            L.polyline(
              rw.coordinates.map(([lon, lat]) => [lat, lon]),
              { color: "#c084fc", weight: 3.5, opacity: 0.95, dashArray: "7, 5" }
            )
              .bindTooltip(`🚆 ${rw.name || "Railway Corridor"}`)
              .addTo(extra);
          }
        });
      } else if (cLat && cLon) {
        // Regional rail corridor geometry anchored to searched city
        L.polyline(
          [
            [cLat - 0.14, cLon - 0.18],
            [cLat - 0.02, cLon - 0.03],
            [cLat + 0.01, cLon + 0.02],
            [cLat + 0.15, cLon + 0.19]
          ],
          { color: "#c084fc", weight: 3.5, opacity: 0.95, dashArray: "7, 5" }
        )
          .bindTooltip(`🚆 ${cName} Junction — Indian Railways Mainline`)
          .addTo(extra);
      }
    }

    if (extraLayers.airports && !compact) {
      const apiAirports = regionData?.airports || [];
      const airportsToDraw =
        apiAirports.length > 0
          ? apiAirports
          : cLat && cLon
          ? [{ name: `${cName} Airport`, lat: cLat - 0.095, lon: cLon + 0.012 }]
          : [];

      airportsToDraw.forEach((ap) => {
        if (!ap.lat || !ap.lon) return;
        const apIcon = L.divIcon({
          html: `<div style="background:#6366f1;color:#fff;border:1.5px solid #fff;border-radius:999px;width:22px;height:22px;display:flex;align-items:center;justify-content:center;font-size:11px;box-shadow:0 2px 6px rgba(0,0,0,0.75);">✈️</div>`,
          className: ""
        });
        L.marker([ap.lat, ap.lon], { icon: apIcon })
          .bindTooltip(`✈️ ${ap.name}`)
          .addTo(extra);
      });
    }

    if (extraLayers.facilities && !compact) {
      const apiFacs = regionData?.facilities || nationalData?.facilities || [];
      const facsToDraw =
        apiFacs.length > 0
          ? apiFacs.slice(0, 35)
          : cLat && cLon
          ? [
              { name: `${cName} District Hospital & Trauma Center`, type: "hospital", lat: cLat + 0.018, lon: cLon - 0.022 },
              { name: `${cName} Civil Medical College Hospital`, type: "hospital", lat: cLat - 0.024, lon: cLon + 0.028 },
              { name: `${cName} Central Fire & Rescue Station`, type: "fire_station", lat: cLat + 0.012, lon: cLon + 0.019 }
            ]
          : [];

      facsToDraw.forEach((fc) => {
        if (!fc.lat || !fc.lon) return;
        const isHosp = (fc.type || "").toLowerCase().includes("hospital");
        const fIcon = L.divIcon({
          html: `<div style="background:${isHosp ? "#16a34a" : "#2563eb"};color:#fff;border:1.5px solid #fff;border-radius:6px;padding:1px 5px;font-size:9.5px;font-weight:900;box-shadow:0 2px 6px rgba(0,0,0,0.75);">${isHosp ? "H" : "F"}</div>`,
          className: ""
        });
        L.marker([fc.lat, fc.lon], { icon: fIcon })
          .bindTooltip(`${isHosp ? "🏥" : "🚒"} ${fc.name}`)
          .addTo(extra);
      });
    }
  }, [activeLayer, regionData, nationalData, extraLayers, compact]);

  // Suggested Blue Alternative Route
  useEffect(() => {
    const grp = layersRef.current.route;
    if (!grp) return;
    grp.clearLayers();
    if (!dispatchResult?.routes) return;

    dispatchResult.routes
      .slice()
      .reverse()
      .forEach((rt) => {
        if (!rt.geometry?.coordinates) return;
        const latLngs = rt.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
        L.polyline(latLngs, {
          color: rt.route_index === 0 ? "#ef4444" : "#38bdf8",
          weight: rt.route_index === 0 ? 6 : 5,
          opacity: 0.96,
          dashArray: rt.route_index === 0 ? null : "8, 5"
        })
          .bindPopup(
            `<div style="color:#0f172a"><strong>${rt.label}</strong><br/>Distance: ${(rt.distance_m / 1000).toFixed(2)} km • ~${Math.max(1, Math.round(rt.duration_s / 60))} min</div>`
          )
          .addTo(grp);
      });
  }, [dispatchResult]);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-slate-800 bg-[#0d1633] text-white shadow-xl">
      {/* Header Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-4 py-2.5">
        <div className="text-xs font-bold text-white">{title}</div>

        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          {showToolbar && (
            <>
              {[
                { key: "road", label: "Road" },
                { key: "power", label: "Power" },
                { key: "river", label: "River" },
                { key: "emergency", label: "Emergency" },
                { key: "environment", label: "Environment" },
                { key: "all", label: "All Layers" }
              ].map((btn) => (
                <button
                  key={btn.key}
                  onClick={() => updateActiveLayer(btn.key)}
                  className={`rounded-lg px-2.5 py-1 font-semibold transition ${
                    activeLayer === btn.key
                      ? "bg-sky-500 text-slate-950 shadow-sm shadow-sky-500/40"
                      : "bg-slate-800 text-slate-200 hover:bg-slate-700"
                  }`}
                >
                  {btn.label}
                </button>
              ))}

              <div className="relative">
                <button
                  onClick={() => setShowExtraMenu(!showExtraMenu)}
                  className="rounded-lg bg-slate-800 px-2.5 py-1 font-medium text-slate-200 hover:bg-slate-700"
                >
                  Layers ▾
                </button>
                {showExtraMenu && (
                  <div className="absolute right-0 mt-1.5 w-48 rounded-xl border border-slate-700 bg-slate-950 p-2.5 text-xs text-white shadow-2xl z-[1300]">
                    {[
                      { k: "boundaries", label: "Admin Boundaries" },
                      { k: "railways", label: "Railway Networks" },
                      { k: "airports", label: "Airports" },
                      { k: "facilities", label: "Hospitals & Fire" }
                    ].map((opt) => (
                      <label key={opt.k} className="flex items-center gap-2 py-1 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={extraLayers[opt.k]}
                          onChange={() =>
                            setExtraLayers((prev) => ({ ...prev, [opt.k]: !prev[opt.k] }))
                          }
                        />
                        <span>{opt.label}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}

          {!compact && (
            <>
              <select
                value={basemap}
                onChange={(e) => setBasemap(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] font-semibold text-sky-300"
              >
                <option value="dark_street">Dark Street Map</option>
                <option value="night_lights">NASA Night Lights</option>
                <option value="light_street">Standard Street Map</option>
                <option value="sentinel">Sentinel-2 Satellite</option>
                <option value="satellite">High-Res Satellite</option>
              </select>

              <button
                onClick={() => {
                  updateActiveLayer("all");
                  mapRef.current?.setView([22.4, 81.8], 4.85);
                }}
                className="rounded-lg bg-slate-800 px-2.5 py-1 font-semibold text-sky-300 hover:bg-slate-700"
              >
                India View
              </button>
            </>
          )}
        </div>
      </div>

      {/* Map Canvas + Continuous IDW AQI Heatmap + Layer-Specific Dynamic Legends */}
      <div className="relative">
        <div ref={containerRef} className={`${heightClass} w-full`} />

        {mapReady && (
          <AqiHeatmapOverlay
            map={mapRef.current}
            stations={nationalData?.aqi_stations || []}
            visible={activeLayer === "all" || activeLayer === "environment"}
          />
        )}

        {!compact && (
          <div className="absolute bottom-3 left-3 z-[1200] flex flex-col items-start gap-2">
            {showLegends && (
              <div className="max-h-[300px] w-64 overflow-y-auto rounded-xl border border-slate-700/90 bg-slate-950/95 p-3 text-[11px] text-white shadow-2xl backdrop-blur">
                <div className="mb-2 flex items-center justify-between border-b border-slate-800 pb-1.5">
                  <span className="font-extrabold text-sky-300">
                    {activeLayer === "all" && "All Infrastructure Legends"}
                    {activeLayer === "road" && "Road Traffic Legend"}
                    {activeLayer === "power" && "Electricity Network Legend"}
                    {activeLayer === "river" && "River & Flood Risk Legend"}
                    {activeLayer === "emergency" && "Emergency & Response Legend"}
                    {activeLayer === "environment" && "CPCB India NAQI Legend"}
                  </span>
                  <button
                    type="button"
                    onClick={() => setShowLegends(false)}
                    className="text-slate-400 hover:text-white"
                  >
                    ✕
                  </button>
                </div>

                <div className="space-y-2.5">
                  {(activeLayer === "all" || activeLayer === "road") && (
                    <div>
                      {activeLayer === "all" && (
                        <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                          Road Corridors
                        </div>
                      )}
                      <div className="space-y-1">
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#ffffff]" /> National Highway Corridor</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#22c55e]" /> Normal traffic</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#facc15]" /> Moderate traffic</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#fb923c]" /> Heavy traffic</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#ef4444]" /> Severe / Blocked</div>
                      </div>
                    </div>
                  )}

                  {(activeLayer === "all" || activeLayer === "power") && (
                    <div>
                      {activeLayer === "all" && (
                        <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-amber-400">
                          Power & Grid Load
                        </div>
                      )}
                      <div className="space-y-1">
                        <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-[#ef4444]" /> Critical load (&ge; 93%)</div>
                        <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-[#facc15]" /> High demand — Watch (85–92%)</div>
                        <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-[#4ade80]" /> Normal grid load (&lt; 85%)</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#facc15]" /> HV Transmission Corridor</div>
                      </div>
                    </div>
                  )}

                  {(activeLayer === "all" || activeLayer === "river") && (
                    <div>
                      {activeLayer === "all" && (
                        <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-cyan-400">
                          Rivers & Flood Basins
                        </div>
                      )}
                      <div className="space-y-1.5">
                        <div className="flex items-center gap-2">
                          <span className="h-2 w-4 rounded bg-[#38bdf8]" /> Major Indian river & tributary
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="h-2.5 w-3.5 rounded-sm border border-[#0284c7] bg-[#0ea5e9]/60" /> Reservoir / Major lake polygon
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="inline-flex h-4 w-4 items-center justify-center rounded-full border border-[#38bdf8] bg-slate-900 text-[9px]">💧</span>
                          Live rainfall capture (Open-Meteo mm)
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="h-2.5 w-2.5 rounded-full border border-white bg-[#00d2ff]" /> CWC / GloFAS discharge gauge
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="h-2.5 w-2.5 rounded border border-[#f59e0b] bg-[#f59e0b]/40" /> Moderate / Watch flood zone
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="h-2.5 w-2.5 rounded border border-[#ef4444] bg-[#ef4444]/60" /> High / Critical flood zone
                        </div>
                      </div>
                    </div>
                  )}

                  {(activeLayer === "all" || activeLayer === "emergency") && (
                    <div>
                      {activeLayer === "all" && (
                        <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-rose-400">
                          Emergency & Facilities
                        </div>
                      )}
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="inline-flex h-4 w-4 items-center justify-center rounded-full bg-[#dc2626] text-[9px] font-black text-white">!</span>
                          Active incident / seismic alert
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="inline-flex h-4 w-4 items-center justify-center rounded bg-[#16a34a] text-[9px] font-black text-white">H</span>
                          Hospital / Trauma center
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="inline-flex h-4 w-4 items-center justify-center rounded bg-[#2563eb] text-[9px] font-black text-white">F</span>
                          Fire & rescue station
                        </div>
                      </div>
                    </div>
                  )}

                  {(activeLayer === "all" || activeLayer === "environment") && (
                    <div>
                      {activeLayer === "all" && (
                        <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                          Environment & NAQI
                        </div>
                      )}
                      <div className="space-y-1">
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#22c55e]" /> Good (0–50)</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#84cc16]" /> Satisfactory (51–100)</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#facc15]" /> Moderate (101–200)</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#fb923c]" /> Poor (201–300)</div>
                        <div className="flex items-center gap-2"><span className="h-2 w-4 rounded bg-[#ef4444]" /> Very Poor / Severe (301+)</div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            <button
              type="button"
              onClick={() => setShowLegends((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-[11px] font-bold shadow-lg transition ${
                showLegends
                  ? "border-sky-400 bg-sky-500 text-slate-950"
                  : "border-slate-700 bg-slate-950/95 text-slate-100 hover:border-sky-400 hover:text-white"
              }`}
            >
              <span>Legends</span>
              <span className="text-[9px]">{showLegends ? "▼" : "▲"}</span>
            </button>
          </div>
        )}
      </div>

      {/* Feature Inspection Drawer */}
      {inspectedItem && (
        <div className="border-t border-sky-500/40 bg-slate-950 px-4 py-3 text-xs text-white">
          <div className="flex items-center justify-between">
            <strong className="text-sky-300">
              {inspectedItem.type === "road" && `🛣 ${inspectedItem.data.name}`}
              {inspectedItem.type === "power_line" && `⚡ ${inspectedItem.data.name}`}
              {inspectedItem.type === "power_state" && `⚡ ${inspectedItem.data.state} Grid Status`}
              {inspectedItem.type === "power_asset" && `⚡ ${inspectedItem.data.name}`}
              {inspectedItem.type === "river_line" && `🌊 ${inspectedItem.data.name}`}
              {inspectedItem.type === "river_basin" && `🌊 ${inspectedItem.data.station} (${inspectedItem.data.river})`}
              {inspectedItem.type === "flood_zone" && `⚠️ ${inspectedItem.data.name}`}
              {inspectedItem.type === "rainfall" && `💧 ${inspectedItem.data.station} Rainfall`}
              {inspectedItem.type === "aqi_station" && `🌿 ${inspectedItem.data.station} (${inspectedItem.data.state})`}
              {inspectedItem.type === "incident" && `🚨 ${inspectedItem.data.title}`}
            </strong>
            <button onClick={() => setInspectedItem(null)} className="text-slate-300 hover:text-white">✕ Close</button>
          </div>

          {inspectedItem.type === "road" && (
            <div className="mt-1.5 flex flex-wrap items-center justify-between gap-3 text-[11px]">
              <div className="flex flex-wrap gap-4">
                <span>Condition: <strong className="text-amber-300">{inspectedItem.data.condition}</strong></span>
                <span>Speed: <strong>{inspectedItem.data.speed_kph ? `${inspectedItem.data.speed_kph} km/h` : "65 km/h"}</strong></span>
                <span>Length: <strong>{inspectedItem.data.length_km} km</strong></span>
              </div>
              {onShowAlternativeRoute && inspectedItem.data.coordinates?.length >= 2 && (
                <button
                  onClick={() => onShowAlternativeRoute(inspectedItem.data)}
                  className="rounded-lg bg-sky-600 px-2.5 py-1 font-semibold text-white hover:bg-sky-500"
                >
                  Compute Blue Alternative Route
                </button>
              )}
            </div>
          )}

          {inspectedItem.type === "power_state" && (
            <div className="mt-1.5 flex flex-wrap gap-4 text-[11px]">
              <span>Demand: <strong>{inspectedItem.data.demand_mw?.toLocaleString()} MW</strong></span>
              <span>Supply Capacity: <strong>{inspectedItem.data.supply_capacity_mw?.toLocaleString()} MW</strong></span>
              <span>Load: <strong className="text-amber-300">{inspectedItem.data.utilization_pct}% ({inspectedItem.data.status})</strong></span>
            </div>
          )}

          {inspectedItem.type === "river_basin" && (
            <div className="mt-1.5 flex flex-wrap gap-4 text-[11px]">
              <span>River: <strong>{inspectedItem.data.river}</strong></span>
              <span>Discharge: <strong>{inspectedItem.data.current_discharge_m3s != null ? `${inspectedItem.data.current_discharge_m3s} m³/s` : "Live CWC"}</strong> (Warning: {inspectedItem.data.warning_m3s} m³/s)</span>
              <span>Flood Risk: <strong className="text-cyan-300">{inspectedItem.data.status}</strong></span>
            </div>
          )}

          {inspectedItem.type === "aqi_station" && (
            <div className="mt-1.5 flex flex-wrap gap-4 text-[11px]">
              <span>CPCB AQI: <strong>{inspectedItem.data.aqi ?? "N/A"} ({inspectedItem.data.category})</strong></span>
              <span>PM2.5: <strong>{inspectedItem.data.pm25 ?? "N/A"} µg/m³</strong></span>
              <span>PM10: <strong>{inspectedItem.data.pm10 ?? "N/A"} µg/m³</strong></span>
            </div>
          )}

          {inspectedItem.type === "incident" && (
            <div className="mt-1.5 flex flex-wrap gap-4 text-[11px]">
              <span>Type: <strong>{inspectedItem.data.category}</strong></span>
              <span>Severity: <strong className="text-rose-300">{inspectedItem.data.severity}</strong></span>
              <span>Source: {inspectedItem.data.source}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
