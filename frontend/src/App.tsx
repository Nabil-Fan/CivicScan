import React, { useEffect, useState, useCallback, useMemo } from 'react';
import { Navbar, PageType } from './components/layout/Navbar';
import { Footer } from './components/layout/Footer';
import { HeroCentered } from './components/hero/HeroCentered';
import { VariablesSection } from './components/narrative/VariablesSection';
import { ThreeLevelsSection } from './components/narrative/ThreeLevelsSection';
import { MapStudio } from './components/studio/MapStudio';
import { MethodologySection } from './components/narrative/MethodologySection';
import { DatasetPage } from './components/dataset/DatasetPage';
import { ResultsPage } from './components/results/ResultsPage';
import { CaraKerjaPage } from './components/cara-kerja/CaraKerjaPage';
import { fetchStatus, fetchSpatialPoints, fetchResults } from './services/api';
import { SpatialPoint } from './types/spatial';
import { ResultsData, StatusResponse } from './types/summary';
import { DEFAULT_OLS_BETAS } from './utils/diagnosisEngine';

function getInitialPage(): PageType {
  if (typeof window === 'undefined') return 'studio';
  const path = window.location.pathname;
  if (path === '/dataset') return 'dataset';
  if (path === '/results') return 'results';
  if (path === '/cara-kerja') return 'cara-kerja';
  return 'studio';
}

export const App: React.FC = () => {
  const [currentPage, setCurrentPage] = useState<PageType>(getInitialPage);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [resultsData, setResultsData] = useState<ResultsData | null>(null);
  const [points, setPoints] = useState<SpatialPoint[]>([]);
  const [selectedPoint, setSelectedPoint] = useState<SpatialPoint | null>(null);

  const navigateTo = useCallback((page: PageType) => {
    setCurrentPage(page);
    const targetPath = page === 'studio' ? '/' : `/${page}`;
    if (window.location.pathname !== targetPath) {
      window.history.pushState({ page }, '', targetPath);
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, []);

  useEffect(() => {
    const handlePopState = () => {
      setCurrentPage(getInitialPage());
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  useEffect(() => {
    fetchStatus()
      .then((st) => setStatus(st))
      .catch((err) => console.error('Gagal mengambil status:', err));

    fetchResults()
      .then((res) => setResultsData(res))
      .catch((err) => console.error('Gagal mengambil ringkasan model:', err));

    fetchSpatialPoints()
      .then((pts) => {
        setPoints(pts);
        if (pts.length > 0) {
          const defaultPt =
            pts.find((p) => p.name.includes('Hinsdale County, CO')) ||
            pts.find((p) => p.name.includes('Fulton County, GA')) ||
            pts[0];
          setSelectedPoint(defaultPt);
        }
      })
      .catch((err) => console.error('Gagal mengambil titik spasial:', err));
  }, []);

  const olsBetas = useMemo(() => {
    if (!resultsData?.ols?.coefficients?.length) return DEFAULT_OLS_BETAS;
    const map: Record<string, number> = {};
    for (const c of resultsData.ols.coefficients) {
      map[c.variable] = c.coef;
    }
    return map;
  }, [resultsData]);

  const scrollToStudio = () => {
    if (currentPage !== 'studio') {
      navigateTo('studio');
    }
    setTimeout(() => {
      const el = document.getElementById('studio');
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }, 50);
  };

  const scrollToVariables = () => {
    if (currentPage !== 'studio') {
      navigateTo('studio');
    }
    setTimeout(() => {
      const el = document.getElementById('konteks-masalah');
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }, 50);
  };

  return (
    <div className="app-shell">
      <Navbar currentPage={currentPage} setCurrentPage={navigateTo} />

      {currentPage === 'studio' && (
        <main>
          <HeroCentered
            nObs={status?.n_samples ?? 3097}
            target={status?.target ?? 'Pct_Bachelor_Degree'}
            deltaAicc={status?.delta_aicc ?? -858.65}
            onExploreMap={scrollToStudio}
            onLearnVariables={scrollToVariables}
            onViewResults={() => navigateTo('results')}
          />

          <VariablesSection />

          <ThreeLevelsSection />

          <MapStudio
            points={points}
            selectedPoint={selectedPoint}
            onSelectPoint={setSelectedPoint}
            olsBetas={olsBetas}
            gwrBw={resultsData?.gwr?.bandwidth ?? 127}
          />

          <MethodologySection />
        </main>
      )}

      {currentPage === 'dataset' && <DatasetPage />}

      {currentPage === 'results' && <ResultsPage />}

      {currentPage === 'cara-kerja' && <CaraKerjaPage />}

      <Footer />
    </div>
  );
};

export default App;
