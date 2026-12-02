import { SpatialPoint } from '../types/spatial';
import { StatusResponse, ResultsData, ScientificPaper, PredictSimulationResponse } from '../types/summary';
import { DatasetResponse } from '../types/dataset';

export async function fetchStatus(): Promise<StatusResponse> {
  const res = await fetch('/api/status');
  if (!res.ok) throw new Error('Gagal mengambil status API');
  return res.json();
}

export async function fetchSpatialPoints(): Promise<SpatialPoint[]> {
  const res = await fetch('/api/spatial-points');
  if (!res.ok) throw new Error('Gagal mengambil titik spasial');
  return res.json();
}

export async function fetchResults(): Promise<ResultsData> {
  const res = await fetch('/api/results');
  if (!res.ok) throw new Error('Gagal mengambil data hasil ekonometrika');
  return res.json();
}

export async function fetchPapers(): Promise<ScientificPaper[]> {
  const res = await fetch('/api/papers');
  if (!res.ok) throw new Error('Gagal mengambil data paper ilmiah acuan');
  const data = await res.json();
  return data.papers || [];
}

export async function fetchDataset(): Promise<DatasetResponse> {
  const res = await fetch('/api/dataset');
  if (!res.ok) throw new Error('Gagal mengambil data kabupaten');
  return res.json();
}

export async function simulatePrediction(
  x: number,
  y: number,
  features: Record<string, number>
): Promise<PredictSimulationResponse> {
  const res = await fetch('/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ x, y, features }),
  });
  if (!res.ok) throw new Error('Gagal menjalankan simulasi prediksi spasial');
  return res.json();
}
