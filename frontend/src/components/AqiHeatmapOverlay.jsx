import { useEffect } from "react";
import L from "leaflet";

// CPCB NAQI Color Ramp (RGB)
function aqiToRgba(aqi, alpha = 148) {
  if (aqi <= 50) return [34, 197, 94, alpha];       // Good
  if (aqi <= 100) return [132, 204, 22, alpha];    // Satisfactory
  if (aqi <= 200) return [250, 204, 21, alpha];    // Moderate
  if (aqi <= 300) return [251, 146, 60, alpha];    // Poor
  if (aqi <= 400) return [239, 68, 68, alpha];     // Very Poor
  return [153, 27, 27, alpha];                     // Severe
}

export default function AqiHeatmapOverlay({ map, stations = [], visible = false }) {
  useEffect(() => {
    if (!map || !visible || !stations.length) return;

    const validStations = stations.filter((s) => typeof s.aqi === "number");
    if (!validStations.length) return;

    const AqiCanvasLayer = L.Layer.extend({
      onAdd(m) {
        this._map = m;
        const canvas = L.DomUtil.create("canvas", "leaflet-aqi-heatmap-layer");
        canvas.style.position = "absolute";
        canvas.style.pointerEvents = "none";
        canvas.style.zIndex = "350";
        this._canvas = canvas;
        m.getPanes().overlayPane.appendChild(canvas);
        m.on("moveend zoomend resize", this._redraw, this);
        this._redraw();
      },
      onRemove(m) {
        m.off("moveend zoomend resize", this._redraw, this);
        if (this._canvas && this._canvas.parentNode) {
          this._canvas.parentNode.removeChild(this._canvas);
        }
      },
      _redraw() {
        const m = this._map;
        const size = m.getSize();
        const topLeft = m.containerPointToLayerPoint([0, 0]);
        L.DomUtil.setPosition(this._canvas, topLeft);
        this._canvas.width = size.x;
        this._canvas.height = size.y;

        const ctx = this._canvas.getContext("2d");
        ctx.clearRect(0, 0, size.x, size.y);

        // Project stations to pixel space
        const pts = validStations.map((st) => {
          const p = m.latLngToContainerPoint([st.lat, st.lon]);
          return { x: p.x, y: p.y, aqi: st.aqi };
        });

        // Scale max influence radius (~260 km in pixels) so unmonitored regions stay transparent/unavailable
        const metersPerPixel =
          (40075016.686 * Math.abs(Math.cos((22.5 * Math.PI) / 180))) /
          Math.pow(2, m.getZoom() + 8);
        const maxRadiusPx = Math.max(45, 260000 / metersPerPixel);
        const maxRadiusSq = maxRadiusPx * maxRadiusPx;

        const step = 6; // 6px grid for crisp 60fps pan/zoom
        for (let y = 0; y < size.y; y += step) {
          for (let x = 0; x < size.x; x += step) {
            let num = 0;
            let den = 0;
            let minDistSq = Infinity;

            for (let i = 0; i < pts.length; i++) {
              const dx = x - pts[i].x;
              const dy = y - pts[i].y;
              const dSq = dx * dx + dy * dy;
              if (dSq < minDistSq) minDistSq = dSq;
              if (dSq <= maxRadiusSq) {
                const w = 1.0 / (dSq + 36.0);
                num += w * pts[i].aqi;
                den += w;
              }
            }

            if (den > 0 && minDistSq <= maxRadiusSq) {
              const estAqi = num / den;
              // Fade smoothly near edge of station coverage
              const edgeFade = Math.max(0.15, 1.0 - Math.sqrt(minDistSq) / maxRadiusPx);
              const [r, g, b, a] = aqiToRgba(estAqi, Math.round(145 * edgeFade));
              ctx.fillStyle = `rgba(${r},${g},${b},${a / 255})`;
              ctx.fillRect(x, y, step, step);
            }
          }
        }
      }
    });

    const layer = new AqiCanvasLayer();
    layer.addTo(map);
    return () => {
      layer.remove();
    };
  }, [map, stations, visible]);

  return null;
}
