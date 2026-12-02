import React, { useEffect, useState, useMemo } from 'react';
import { CountyRecord, DatasetSummary } from '../../types/dataset';
import { fetchDataset } from '../../services/api';
import { f1 } from '../../utils/formatters';
import {
  Search,
  Download,
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  Database,
  GraduationCap,
  Users,
  MapPin,
  ExternalLink,
  Link2,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';

type SortKey =
  | 'County_Name'
  | 'State_Abbr'
  | 'Population_ACS2022'
  | 'Pct_Bachelor_Degree'
  | 'Pct_Poverty'
  | 'Rurality_Score'
  | 'Unemployment_Rate';
type SortOrder = 'asc' | 'desc';

const PAGE_SIZE = 50;

export const DatasetPage: React.FC = () => {
  const [records, setRecords] = useState<CountyRecord[]>([]);
  const [summary, setSummary] = useState<DatasetSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRegion, setSelectedRegion] = useState<string>('all');
  const [sortKey, setSortKey] = useState<SortKey>('Pct_Bachelor_Degree');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');
  const [currentPage, setCurrentPage] = useState(1);

  useEffect(() => {
    fetchDataset()
      .then((res) => {
        setRecords(res.records);
        setSummary(res.summary);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Gagal memuat dataset');
        setLoading(false);
      });
  }, []);

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortKey(key);
      setSortOrder(key === 'County_Name' || key === 'State_Abbr' ? 'asc' : 'desc');
    }
    setCurrentPage(1);
  };

  const filteredAndSortedRecords = useMemo(() => {
    let result = [...records];

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase().trim();
      result = result.filter(
        (r) =>
          r.County_Name.toLowerCase().includes(q) ||
          r.State_Abbr.toLowerCase().includes(q) ||
          r.Full_County_Label.toLowerCase().includes(q) ||
          String(r.FIPS_Code).includes(q)
      );
    }

    if (selectedRegion === 'metro_omb') {
      result = result.filter((r) => r.OMB_Designation === 'Metropolitan');
    } else if (selectedRegion === 'nonmetro_omb') {
      result = result.filter((r) => r.OMB_Designation === 'Nonmetro');
    } else if (selectedRegion === 'rural_pelosok') {
      result = result.filter((r) => r.Region_Type.includes('Pedesaan') || r.Region_Type.includes('Pelosok'));
    }

    result.sort((a, b) => {
      const valA = a[sortKey];
      const valB = b[sortKey];

      if (typeof valA === 'string' && typeof valB === 'string') {
        const cmp = valA.localeCompare(valB);
        return sortOrder === 'asc' ? cmp : -cmp;
      }

      const numA = Number(valA);
      const numB = Number(valB);
      return sortOrder === 'asc' ? numA - numB : numB - numA;
    });

    return result;
  }, [records, searchQuery, selectedRegion, sortKey, sortOrder]);

  const totalPages = Math.max(1, Math.ceil(filteredAndSortedRecords.length / PAGE_SIZE));
  const safePage = Math.min(currentPage, totalPages);
  const paginatedRecords = useMemo(() => {
    const startIdx = (safePage - 1) * PAGE_SIZE;
    return filteredAndSortedRecords.slice(startIdx, startIdx + PAGE_SIZE);
  }, [filteredAndSortedRecords, safePage]);

  if (loading) {
    return (
      <div className="container" style={{ padding: '80px 0', textAlign: 'center' }}>
        <p className="lead">Memuat tabel dataset pendidikan tinggi 3.097 kabupaten AS...</p>
      </div>
    );
  }

  if (error || !summary) {
    return (
      <div className="container" style={{ padding: '80px 0', textAlign: 'center' }}>
        <div className="card empty">
          <h2 className="h-sm">Gagal memuat dataset</h2>
          <p>{error || 'Terjadi kesalahan sistem'}</p>
        </div>
      </div>
    );
  }

  const renderSortIcon = (key: SortKey) => {
    if (sortKey !== key) {
      return <ArrowUpDown size={14} style={{ opacity: 0.4, marginLeft: '4px' }} />;
    }
    return sortOrder === 'asc' ? (
      <ArrowUp size={14} style={{ color: 'var(--indigo)', marginLeft: '4px' }} />
    ) : (
      <ArrowDown size={14} style={{ color: 'var(--indigo)', marginLeft: '4px' }} />
    );
  };

  return (
    <main>
      {/* Hero Header */}
      <section className="hero hero-slim">
        <div className="container">
          <div className="badge badge-primary mb-xs">Data Sensus ACS 2022 &amp; USDA RUCC 2023</div>
          <h1 className="display">Jelajah Dataset Pendidikan Tinggi AS</h1>
          <p className="script">{summary.total_count.toLocaleString()} observasi kabupaten untuk analisis disparitas kelulusan sarjana (S1+)</p>
          <p className="lead" style={{ maxWidth: '820px', marginTop: '8px', marginLeft: 0, marginRight: 'auto', textAlign: 'left' }}>
            Memperluas studi kanonikal 159 kabupaten Georgia (1990) menjadi <strong>{summary.total_count.toLocaleString()} kabupaten modern (2022&ndash;2023)</strong> setelah penyaringan <em>data hygiene</em> (mengeluarkan 3 kabupaten mikro &lt;200 penduduk dewasa 25+). Mengukur persentase lulusan Sarjana (<code>Pct_Bachelor_Degree</code>), tingkat kemiskinan (<code>Pct_Poverty</code>), skor ruralitas resmi USDA RUCC 2023 (<code>Rurality_Score</code>), dan tingkat pengangguran (<code>Unemployment_Rate</code>).
          </p>

          {/* Tautan Sumber Resmi */}
          <div
            style={{
              marginTop: '16px',
              display: 'flex',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '10px',
            }}
          >
            <span style={{ fontSize: '12px', fontWeight: 600, color: '#666', display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
              <Link2 size={14} color="var(--indigo)" /> Sumber Resmi &amp; Repositori Data:
            </span>
            <a
              href="https://github.com/data-poems/us-inequality-dataset"
              target="_blank"
              rel="noopener noreferrer"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                fontSize: '12px',
                color: 'var(--indigo)',
                background: 'rgba(26, 86, 219, 0.06)',
                border: '1px solid rgba(26, 86, 219, 0.2)',
                borderRadius: '6px',
                padding: '4px 10px',
                textDecoration: 'none',
                fontWeight: 600,
              }}
            >
              <span>Census ACS 2022 (Education &amp; Poverty)</span>
              <ExternalLink size={12} />
            </a>
            <a
              href="https://github.com/cwimpy/rurality"
              target="_blank"
              rel="noopener noreferrer"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                fontSize: '12px',
                color: '#2e7d32',
                background: 'rgba(46, 125, 50, 0.06)',
                border: '1px solid rgba(46, 125, 50, 0.2)',
                borderRadius: '6px',
                padding: '4px 10px',
                textDecoration: 'none',
                fontWeight: 600,
              }}
            >
              <span>USDA ERS RUCC 2023 &amp; Rurality Index</span>
              <ExternalLink size={12} />
            </a>
            <a
              href="https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/"
              target="_blank"
              rel="noopener noreferrer"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                fontSize: '12px',
                color: '#b45309',
                background: 'rgba(180, 83, 9, 0.06)',
                border: '1px solid rgba(180, 83, 9, 0.2)',
                borderRadius: '6px',
                padding: '4px 10px',
                textDecoration: 'none',
                fontWeight: 600,
              }}
            >
              <span>U.S. Census 2023 Gazetteer</span>
              <ExternalLink size={12} />
            </a>
          </div>
        </div>
      </section>

      {/* 4 Pilar Statistik Dataset */}
      <section className="section" style={{ paddingBottom: '16px' }}>
        <div className="container">
          <div className="stats" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px' }}>
            <div className="card stat-card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                <Database size={16} color="var(--indigo)" />
                <p className="label" style={{ margin: 0 }}>Total Observasi (2022-23)</p>
              </div>
              <div className="stat-row">
                <span className="stat-main">{summary.total_count.toLocaleString()}</span>
                <span className="badge badge-primary">{summary.states_count} Yurisdiksi AS</span>
              </div>
              <p className="hint">{summary.metro_omb_count} Metro &bull; {summary.nonmetro_omb_count} Non-Metro (OMB)</p>
            </div>

            <div className="card stat-card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                <GraduationCap size={16} color="#d97706" />
                <p className="label" style={{ margin: 0 }}>Target: Lulusan Sarjana (Y)</p>
              </div>
              <div className="stat-row">
                <span className="stat-main text-gold">{f1(summary.avg_bachelor)}%</span>
                <span className="badge badge-secondary">Rata-rata</span>
              </div>
              <p className="hint">Rentang: {f1(summary.min_bachelor)}% &ndash; {f1(summary.max_bachelor)}%</p>
            </div>

            <div className="card stat-card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                <Users size={16} color="#c0392b" />
                <p className="label" style={{ margin: 0 }}>Kemiskinan Federal (X₁)</p>
              </div>
              <div className="stat-row">
                <span className="stat-main" style={{ color: '#c0392b' }}>{f1(summary.avg_poverty)}%</span>
                <span className="badge badge-secondary">Rata-rata</span>
              </div>
              <p className="hint">Rentang: {f1(summary.min_poverty)}% &ndash; {f1(summary.max_poverty)}%</p>
            </div>

            <div className="card stat-card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                <MapPin size={16} color="#2e7d32" />
                <p className="label" style={{ margin: 0 }}>Skor Ruralitas RUCC (X₂)</p>
              </div>
              <div className="stat-row">
                <span className="stat-main" style={{ color: '#2e7d32' }}>{f1(summary.avg_rurality)}</span>
                <span className="badge badge-success">Skala 0&ndash;100</span>
              </div>
              <p className="hint">Rata-rata Pengangguran (X₃): {f1(summary.avg_unemployment)}%</p>
            </div>
          </div>
        </div>
      </section>

      {/* Tabel Interaktif & Unduhan Mentah */}
      <section className="section" style={{ paddingTop: '10px' }}>
        <div className="container">
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px', marginBottom: '18px' }}>
              <div>
                <span className="badge badge-primary">Tabel Data Terstandarisasi &amp; Data Mentah Asli</span>
                <h2 className="h-sm mt-xs">Eksplorasi {summary.total_count.toLocaleString()} Kabupaten AS</h2>
                <p className="hint" style={{ marginTop: '2px' }}>
                  Unduh dataset olahan siap model maupun seluruh berkas mentah asli dari Census ACS &amp; USDA RUCC 2023.
                </p>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <a
                  className="btn btn-fill"
                  href="/api/download-dataset"
                  download="us_counties_education_2023.csv"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '9px 14px', fontSize: '12px' }}
                >
                  <Download size={14} />
                  <span>CSV Olahan ({summary.total_count.toLocaleString()})</span>
                </a>
                <a
                  className="btn btn-outline"
                  href="/api/download-raw/education"
                  download="acs2022_education_by_county_raw.csv"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '8px 12px', fontSize: '11.5px' }}
                >
                  <Download size={13} />
                  <span>Mentah Pendidikan</span>
                </a>
                <a
                  className="btn btn-outline"
                  href="/api/download-raw/poverty"
                  download="acs2022_poverty_by_county_raw.csv"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '8px 12px', fontSize: '11.5px' }}
                >
                  <Download size={13} />
                  <span>Mentah Kemiskinan</span>
                </a>
                <a
                  className="btn btn-outline"
                  href="/api/download-raw/rurality"
                  download="county_rurality_2023_raw.csv"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '8px 12px', fontSize: '11.5px' }}
                >
                  <Download size={13} />
                  <span>Mentah Ruralitas (RUCC 2023)</span>
                </a>
                <a
                  className="btn btn-outline"
                  href="/api/download-raw/inequality"
                  download="acs2022_inequality_master_raw.csv"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '8px 12px', fontSize: '11.5px' }}
                >
                  <Download size={13} />
                  <span>Mentah Pengangguran (ACS)</span>
                </a>
                <a
                  className="btn btn-outline"
                  href="/api/download-raw/rucc2023"
                  download="usda_rucc_2023_raw.csv"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '8px 12px', fontSize: '11.5px' }}
                >
                  <Download size={13} />
                  <span>Mentah USDA RUCC</span>
                </a>
                <a
                  className="btn btn-outline"
                  href="/api/download-raw/gazetteer"
                  download="2023_Gaz_counties_national.txt"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '8px 12px', fontSize: '11.5px' }}
                >
                  <Download size={13} />
                  <span>Mentah Koordinat Gazetteer</span>
                </a>
              </div>
            </div>

            {/* Filter Controls Bar */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px', background: '#faf8f5', padding: '14px 16px', borderRadius: '8px', border: '1px solid rgba(0,0,0,0.06)', marginBottom: '16px' }}>
              <div style={{ position: 'relative', minWidth: '280px', flex: '1 1 280px' }}>
                <Search size={15} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: '#888' }} />
                <input
                  type="text"
                  className="input-field"
                  placeholder="Cari nama kabupaten, negara bagian (CA, GA, NY), atau FIPS..."
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    setCurrentPage(1);
                  }}
                  style={{ paddingLeft: '36px', fontSize: '13px', width: '100%', background: 'white' }}
                />
              </div>

              <div className="pill-row" role="radiogroup" style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className={`pill ${selectedRegion === 'all' ? 'active' : ''}`}
                  onClick={() => {
                    setSelectedRegion('all');
                    setCurrentPage(1);
                  }}
                  style={{ fontSize: '12px' }}
                >
                  Semua ({summary.total_count.toLocaleString()})
                </button>
                <button
                  type="button"
                  className={`pill ${selectedRegion === 'metro_omb' ? 'active' : ''}`}
                  onClick={() => {
                    setSelectedRegion('metro_omb');
                    setCurrentPage(1);
                  }}
                  style={{ fontSize: '12px' }}
                >
                  Metro Resmi OMB ({summary.metro_omb_count})
                </button>
                <button
                  type="button"
                  className={`pill ${selectedRegion === 'nonmetro_omb' ? 'active' : ''}`}
                  onClick={() => {
                    setSelectedRegion('nonmetro_omb');
                    setCurrentPage(1);
                  }}
                  style={{ fontSize: '12px' }}
                >
                  Non-Metro OMB ({summary.nonmetro_omb_count})
                </button>
                <button
                  type="button"
                  className={`pill ${selectedRegion === 'rural_pelosok' ? 'active' : ''}`}
                  onClick={() => {
                    setSelectedRegion('rural_pelosok');
                    setCurrentPage(1);
                  }}
                  style={{ fontSize: '12px' }}
                >
                  Pedesaan &amp; Pelosok ({summary.rural_count})
                </button>
              </div>
            </div>

            {/* Status counter */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
              <span className="hint" style={{ fontSize: '12px' }}>
                Menampilkan baris <strong>{filteredAndSortedRecords.length ? (safePage - 1) * PAGE_SIZE + 1 : 0}</strong>&ndash;<strong>{Math.min(safePage * PAGE_SIZE, filteredAndSortedRecords.length)}</strong> dari <strong>{filteredAndSortedRecords.length.toLocaleString()}</strong> kabupaten
              </span>
              {(searchQuery || selectedRegion !== 'all') && (
                <button
                  type="button"
                  className="btn-link"
                  onClick={() => {
                    setSearchQuery('');
                    setSelectedRegion('all');
                    setCurrentPage(1);
                  }}
                  style={{ fontSize: '12px', color: 'var(--indigo)', background: 'none', border: 'none', cursor: 'pointer' }}
                >
                  Reset Filter
                </button>
              )}
            </div>

            {/* Tabel Data */}
            <div className="scroll-x" style={{ border: '1px solid rgba(0,0,0,0.08)', borderRadius: '8px', overflow: 'hidden' }}>
              <table className="tbl tbl-compact" style={{ width: '100%', fontSize: '12.5px', margin: 0 }}>
                <thead>
                  <tr style={{ background: '#f8f6f0', borderBottom: '2px solid rgba(0,0,0,0.08)' }}>
                    <th style={{ width: '50px', textAlign: 'center' }}>No</th>
                    <th style={{ cursor: 'pointer', userSelect: 'none' }} onClick={() => handleSort('County_Name')}>
                      <div style={{ display: 'inline-flex', alignItems: 'center' }}>
                        <span>Kabupaten</span>
                        {renderSortIcon('County_Name')}
                      </div>
                    </th>
                    <th style={{ cursor: 'pointer', userSelect: 'none', width: '75px' }} onClick={() => handleSort('State_Abbr')}>
                      <div style={{ display: 'inline-flex', alignItems: 'center' }}>
                        <span>State</span>
                        {renderSortIcon('State_Abbr')}
                      </div>
                    </th>
                    <th style={{ width: '175px' }}>Klasifikasi (RUCC 2023)</th>
                    <th style={{ cursor: 'pointer', userSelect: 'none', textAlign: 'right' }} onClick={() => handleSort('Population_ACS2022')}>
                      <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'flex-end', width: '100%' }}>
                        <span>Populasi</span>
                        {renderSortIcon('Population_ACS2022')}
                      </div>
                    </th>
                    <th style={{ cursor: 'pointer', userSelect: 'none', textAlign: 'right' }} onClick={() => handleSort('Pct_Bachelor_Degree')}>
                      <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'flex-end', width: '100%' }}>
                        <span>% Sarjana (Y)</span>
                        {renderSortIcon('Pct_Bachelor_Degree')}
                      </div>
                    </th>
                    <th style={{ cursor: 'pointer', userSelect: 'none', textAlign: 'right' }} onClick={() => handleSort('Pct_Poverty')}>
                      <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'flex-end', width: '100%' }}>
                        <span>% Miskin (X₁)</span>
                        {renderSortIcon('Pct_Poverty')}
                      </div>
                    </th>
                    <th style={{ cursor: 'pointer', userSelect: 'none', textAlign: 'right' }} onClick={() => handleSort('Rurality_Score')}>
                      <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'flex-end', width: '100%' }}>
                        <span>Ruralitas (X₂)</span>
                        {renderSortIcon('Rurality_Score')}
                      </div>
                    </th>
                    <th style={{ cursor: 'pointer', userSelect: 'none', textAlign: 'right' }} onClick={() => handleSort('Unemployment_Rate')}>
                      <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'flex-end', width: '100%' }}>
                        <span>Pengangguran (X₃)</span>
                        {renderSortIcon('Unemployment_Rate')}
                      </div>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {paginatedRecords.map((r, idx) => {
                    const rowNum = (safePage - 1) * PAGE_SIZE + idx + 1;
                    let badgeBg = '#fff3e0';
                    let badgeColor = '#c05621';
                    if (r.Region_Type.includes('Metropolitan')) {
                      badgeBg = '#e8f5e9';
                      badgeColor = '#1b5e20';
                    } else if (r.Region_Type.includes('Sub-Urban')) {
                      badgeBg = '#e8eaf6';
                      badgeColor = '#283593';
                    } else if (r.Region_Type.includes('Transisi')) {
                      badgeBg = '#f3e8ff';
                      badgeColor = '#6b21a8';
                    }

                    return (
                      <tr key={r.FIPS_Code} style={{ borderBottom: '1px solid rgba(0,0,0,0.05)' }}>
                        <td style={{ textAlign: 'center', color: '#888', fontWeight: 600 }}>{rowNum}</td>
                        <td>
                          <strong style={{ color: 'var(--indigo)' }}>{r.County_Name}</strong>
                          <span style={{ fontSize: '10.5px', color: '#888', marginLeft: '6px', fontFamily: 'monospace' }}>
                            #{r.FIPS_Code}
                          </span>
                        </td>
                        <td style={{ fontWeight: 600, color: '#444' }}>{r.State_Abbr}</td>
                        <td>
                          <span
                            style={{
                              display: 'inline-block',
                              padding: '2px 7px',
                              borderRadius: '4px',
                              fontSize: '11px',
                              fontWeight: 600,
                              background: badgeBg,
                              color: badgeColor,
                            }}
                          >
                            {r.Region_Type} &bull; RUCC {r.RUCC_2023}
                          </span>
                        </td>
                        <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                          {r.Population_ACS2022.toLocaleString()}
                        </td>
                        <td style={{ textAlign: 'right', fontWeight: 700, color: r.Pct_Bachelor_Degree >= 35 ? '#b45309' : 'inherit' }}>
                          {f1(r.Pct_Bachelor_Degree)}%
                        </td>
                        <td style={{ textAlign: 'right', color: r.Pct_Poverty >= 22 ? '#c0392b' : 'inherit', fontWeight: r.Pct_Poverty >= 22 ? 600 : 400 }}>
                          {f1(r.Pct_Poverty)}%
                        </td>
                        <td style={{ textAlign: 'right' }}>
                          {f1(r.Rurality_Score)}
                        </td>
                        <td style={{ textAlign: 'right', fontFamily: 'monospace' }}>
                          {f1(r.Unemployment_Rate)}%
                        </td>
                      </tr>
                    );
                  })}
                  {paginatedRecords.length === 0 && (
                    <tr>
                      <td colSpan={9} style={{ textAlign: 'center', padding: '36px', color: '#888' }}>
                        Tidak ada kabupaten yang sesuai dengan filter pencarian &ldquo;{searchQuery}&rdquo;.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination Bar */}
            {totalPages > 1 && (
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '14px', flexWrap: 'wrap', gap: '10px' }}>
                <span className="hint" style={{ fontSize: '12px' }}>
                  Halaman <strong>{safePage}</strong> dari <strong>{totalPages}</strong>
                </span>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={safePage <= 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '6px 12px', fontSize: '12px' }}
                  >
                    <ChevronLeft size={14} /> Sebelumnya
                  </button>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={safePage >= totalPages}
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '6px 12px', fontSize: '12px' }}
                  >
                    Berikutnya <ChevronRight size={14} />
                  </button>
                </div>
              </div>
            )}

            {/* Catatan Kaki Metodologi */}
            <div style={{ marginTop: '20px', background: '#fcfcfc', border: '1px solid rgba(0,0,0,0.06)', borderRadius: '8px', padding: '14px 18px', fontSize: '12px', lineHeight: 1.6, color: '#555' }}>
              <strong style={{ color: 'var(--indigo)' }}>Catatan Metodologi &amp; Keaslian Sumber (ACS 2022 &amp; USDA RUCC 2023):</strong>
              <p style={{ margin: '4px 0 0' }}>
                Seluruh nilai pendidikan (<code>B15003</code>), kemiskinan (<code>C17002</code>), dan pengangguran (<code>B23025</code>) berasal langsung dari data mentah <em>U.S. Census Bureau ACS 5-Year 2022</em> di <code>data/raw/</code>. Klasifikasi pedesaan memakai kode resmi <strong>USDA Rural-Urban Continuum Codes (RUCC) 2023</strong> dan indeks ruralitas komposit (<code>Rurality_Score</code>), diproses bersih oleh <code>spatial_gwr_ml/preprocess_data.py</code> dengan filter populasi dewasa &ge; 200 jiwa (3.097 kabupaten valid).
              </p>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
};
