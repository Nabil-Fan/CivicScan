export interface CountyRecord {
  FIPS_Code: string;
  County_Name: string;
  State_Abbr: string;
  Full_County_Label: string;
  RUCC_2023: number;
  OMB_Designation: string;
  Region_Type: string;
  Population_ACS2022: number;
  Adult_Pop_25plus: number;
  Median_Income_USD: number;
  Dist_Large_Metro_Mi: number;
  Pct_Bachelor_Degree: number;
  Pct_HighSchool_Plus: number;
  Pct_Poverty: number;
  Pct_Deep_Poverty: number;
  Rurality_Score: number;
  Unemployment_Rate: number;
  Pct_No_Vehicle: number;
  Latitude: number;
  Longitude: number;
  Albers_X_meters: number;
  Albers_Y_meters: number;
}

export interface DatasetSummary {
  total_count: number;
  states_count: number;
  total_population: number;
  avg_bachelor: number;
  min_bachelor: number;
  max_bachelor: number;
  avg_poverty: number;
  min_poverty: number;
  max_poverty: number;
  avg_rurality: number;
  min_rurality: number;
  max_rurality: number;
  avg_unemployment: number;
  min_unemployment: number;
  max_unemployment: number;
  metro_omb_count: number;
  nonmetro_omb_count: number;
  urban_count: number;
  suburban_count: number;
  mixed_count: number;
  rural_count: number;
}

export interface DatasetResponse {
  total: number;
  summary: DatasetSummary;
  records: CountyRecord[];
}
