import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { SpatialPoint, LayerType } from '../../types/spatial';
import { f2, getColor } from '../../utils/formatters';
import { DEFAULT_OLS_BETAS, generatePinpointDiagnosis } from '../../utils/diagnosisEngine';

interface LeafletMapProps {
  points: SpatialPoint[];
  activeLayer: LayerType;
  selectedPoint: SpatialPoint | null;
  onSelectPoint: (p: SpatialPoint) => void;
  flyTarget: { lat: number; lon: number; zoom?: number } | null;
  olsBetas?: Record<string, number>;
}

const LAYER_LABELS: Record<LayerType, string> = {
  observed: 'Data Riil Sensus (% Lulusan Sarjana S1+)',
  local_r2: 'Kecocokan Lokal GWR (Local R²)',
  resid_ols: 'Simpangan Prediksi Model Global OLS (ŷ - y)',
  resid_gwr: 'Simpangan Prediksi Model Lokal GWR (ŷ - y)',
};

const LAYER_HINTS: Record<LayerType, string> = {
  observed: 'Biru = % Sarjana rendah, Merah = % Sarjana tinggi',
  local_r2: 'Biru = Kecocokan lokal rendah, Merah = Kecocokan tinggi (R² > 0.6)',
  resid_ols: 'Biru = Prediksi terlalu rendah (ŷ < y), Tengah = ≈ 0, Merah = Ketinggian (ŷ > y)',
  resid_gwr: 'Skala simetris nol: Biru = Terlalu rendah, Tengah = ≈ 0 (Tepat), Merah = Ketinggian',
};

const US_LANDMARKS = [
  { name: 'Washington D.C.', lat: 38.9072, lon: -77.0369 },
  { name: 'New York', lat: 40.7128, lon: -74.006 },
  { name: 'Chicago', lat: 41.8781, lon: -87.6298 },
  { name: 'Atlanta', lat: 33.749, lon: -84.388 },
  { name: 'Los Angeles', lat: 34.0522, lon: -118.2437 },
  { name: 'Denver', lat: 39.7392, lon: -104.9903 },
];

function formatTermSign(val: number): string {
  return `${val >= 0 ? '+ ' : '- '}${f2(Math.abs(val))}`;
}

export const LeafletMap: React.FC<LeafletMapProps> = ({
  points,
  activeLayer,
  onSelectPoint,
  flyTarget,
  olsBetas = DEFAULT_OLS_BETAS,
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);
  const canvasRendererRef = useRef<L.Canvas | null>(null);

  const [stats, setStats] = useState({ min: 0, mid: 0, max: 0 });

  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const map = L.map(mapContainerRef.current, {
      scrollWheelZoom: true,
      zoomControl: true,
      preferCanvas: true,
    }).setView([38.5, -95.5], 4);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
      subdomains: ['a', 'b', 'c'],
    }).addTo(map);

    canvasRendererRef.current = L.canvas({ padding: 0.5 });
    const markersGroup = L.layerGroup().addTo(map);
    markersLayerRef.current = markersGroup;
    mapInstanceRef.current = map;

    US_LANDMARKS.forEach((lm) => {
      L.marker([lm.lat, lm.lon], {
        icon: L.divIcon({
          className: 'map-city-label',
          html: `<span>${lm.name}</span>`,
          iconSize: [100, 20],
          iconAnchor: [50, 22],
        }),
        interactive: false,
      }).addTo(map);
    });

    setTimeout(() => {
      map.invalidateSize();
    }, 250);

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapInstanceRef.current;
    const layerGroup = markersLayerRef.current;
    const renderer = canvasRendererRef.current ?? undefined;
    if (!map || !layerGroup || !points.length) return;

    layerGroup.clearLayers();

    const isDiffLayer = activeLayer === 'resid_ols' || activeLayer === 'resid_gwr';
    const values = points.map((p) => {
      if (activeLayer === 'resid_ols') return p.pred_ols - p.observed;
      if (activeLayer === 'resid_gwr') return p.pred_gwr - p.observed;
      return Number(p[activeLayer] ?? 0);
    });

    let minVal = Math.min(...values);
    let maxVal = Math.max(...values);
    let midVal = (minVal + maxVal) / 2;
    if (isDiffLayer) {
      const maxAbs = Math.max(Math.abs(minVal), Math.abs(maxVal), 1);
      minVal = -maxAbs;
      maxVal = maxAbs;
      midVal = 0;
    }

    setStats({ min: minVal, mid: midVal, max: maxVal });

    const olsInt = olsBetas.Intercept ?? DEFAULT_OLS_BETAS.Intercept;
    const olsPov = olsBetas.Pct_Poverty ?? DEFAULT_OLS_BETAS.Pct_Poverty;
    const olsRural = olsBetas.Rurality_Score ?? DEFAULT_OLS_BETAS.Rurality_Score;
    const olsUnemp = olsBetas.Unemployment_Rate ?? DEFAULT_OLS_BETAS.Unemployment_Rate;

    const olsEq = `Y = ${f2(olsInt)} ${formatTermSign(olsPov)}(Pov) ${formatTermSign(olsRural)}(Rural) ${formatTermSign(olsUnemp)}(Unemp)`;

    points.forEach((p, idx) => {
      const val = values[idx];
      const color = getColor(val, minVal, maxVal);

      const circle = L.circleMarker([p.lat, p.lon], {
        renderer,
        radius: 4.5,
        fillColor: color,
        color: '#1e293b',
        weight: 0.65,
        opacity: 0.8,
        fillOpacity: 0.85,
      });

      const diag = generatePinpointDiagnosis(p, olsBetas);
      const diffOls = p.pred_ols - p.observed;
      const diffGwr = p.pred_gwr - p.observed;

      const bInt = p.local_betas?.Intercept ?? olsInt;
      const bPov = p.local_betas?.Pct_Poverty ?? olsPov;
      const bRural = p.local_betas?.Rurality_Score ?? olsRural;
      const bUnemp = p.local_betas?.Unemployment_Rate ?? olsUnemp;

      const labelDiff = (d: number) =>
        `${d >= 0 ? '+' : ''}${f2(d)} poin (${Math.abs(d) < 0.25 ? 'Tepat' : d < 0 ? 'Kerendahan' : 'Ketinggian'})`;

      circle.bindTooltip(
        `<div style="font-size: 11.5px; line-height: 1.5;">
          <strong>${p.name}</strong>${p.rucc ? ` <small>(RUCC ${p.rucc})</small>` : ''}<br>
          &bull; Sensus Riil: <b>${f2(p.observed)}%</b> Sarjana<br>
          &bull; Global OLS: <b>${f2(p.pred_ols)}%</b> (${labelDiff(diffOls)})<br>
          <span style="font-family: monospace; font-size: 10px; color: #475569;">${olsEq}</span><br>
          &bull; Lokal GWR: <b style="color: #c97d00;">${f2(p.pred_gwr)}%</b> (${labelDiff(diffGwr)})<br>
          <span style="font-family: monospace; font-size: 10px; color: #92400e;">Y(u,v) = ${f2(bInt)} ${formatTermSign(bPov)}(Pov) ${formatTermSign(bRural)}(Rural) ${formatTermSign(bUnemp)}(Unemp)</span><br>
          &bull; Status: <b>${diag.badgeText}</b>
        </div>`,
        { direction: 'top', offset: [0, -5] }
      );

      circle.on('click', () => {
        onSelectPoint(p);
      });

      layerGroup.addLayer(circle);
    });
  }, [points, activeLayer, onSelectPoint, olsBetas]);

  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !flyTarget) return;
    map.flyTo([flyTarget.lat, flyTarget.lon], flyTarget.zoom ?? 7, { duration: 1.1 });
  }, [flyTarget]);

  const unitSuffix = activeLayer === 'local_r2' ? '' : '%';

  return (
    <div className="card map-card">
      <div
        ref={mapContainerRef}
        id="spatial-map"
        className="map-container"
        style={{ height: '580px', borderRadius: '12px', zIndex: 1 }}
      />
      <div className="map-legend mt-sm" id="map-legend">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '6px' }}>
          <span className="hint">
            Skala Warna Peta: <strong>{LAYER_LABELS[activeLayer]}</strong>
          </span>
          <small className="hint">{LAYER_HINTS[activeLayer]}</small>
        </div>
        <div className="legend-bar mt-xs">
          <span className="legend-grad" />
          <div className="legend-labels">
            <small>Min: {f2(stats.min)}{unitSuffix}</small>
            <small>Rerata: {f2(stats.mid)}{unitSuffix}</small>
            <small>Max: {f2(stats.max)}{unitSuffix}</small>
          </div>
        </div>
      </div>
    </div>
  );
};
