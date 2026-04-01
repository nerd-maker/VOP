/**
 * Axios API client for VirtualPharma-India backend.
 */
import axios from 'axios';
import type {
  ADMETPredictionResponse,
  AuditLogEntry,
  BridgingReportResponse,
  BridgingRequest,
  ComparisonResponse,
  Drug,
  DrugCreate,
  DrugListItem,
  DrugVersion,
  DrugVersionCreate,
  PopulationListItem,
  PopulationProfile,
  ProjectCreate,
  ProjectDetail,
  ProjectListItem,
  RegCheckPushResponse,
  MonteCarloDispatchResponse,
  MonteCarloRequest,
  MonteCarloResultResponse,
  Simulation,
  SimulationBatch,
  SimulationBatchCreate,
  SimulationCreate,
  TokenResponse,
  TranslationResponse,
  IntegrityVerificationResponse,
} from './types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('vp_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export const authApi = {
  register: (email: string, password: string, full_name?: string) =>
    api.post<{ id: string; email: string }>('/auth/register', { email, password, full_name }),
  login: (email: string, password: string) => {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);
    return api.post<TokenResponse>('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
  },
};

export const projectApi = {
  list: () => api.get<ProjectListItem[]>('/projects/'),
  get: (id: string) => api.get<ProjectDetail>(`/projects/${id}`),
  create: (data: ProjectCreate) => api.post<ProjectDetail>('/projects/', data),
};

export const drugApi = {
  list: (params?: { drug_class?: string; project_id?: string; skip?: number; limit?: number }) =>
    api.get<DrugListItem[]>('/drugs/', { params }),
  get: (id: string) => api.get<Drug>(`/drugs/${id}`),
  create: (data: DrugCreate) => api.post<Drug>('/drugs/', data),
  createInProject: (projectId: string, data: DrugCreate) =>
    api.post<Drug>(`/projects/${projectId}/drugs`, data),
};

export const drugVersionApi = {
  create: (drugId: string, data: DrugVersionCreate) =>
    api.post<DrugVersion>(`/drugs/${drugId}/versions`, data),
  list: (drugId: string) => api.get<DrugVersion[]>(`/drugs/${drugId}/versions`),
};

export const admetApi = {
  predict: (smiles: string, drug_version_id?: string) =>
    api.post<ADMETPredictionResponse>('/admet/predict', { smiles, drug_version_id }),
};

export const populationApi = {
  list: (params?: { region?: string; state?: string; age_group?: string; sex?: string }) =>
    api.get<PopulationListItem[]>('/population/profiles', { params }),
  get: (id: string) => api.get<PopulationProfile>(`/population/profiles/${id}`),
};

export const batchApi = {
  create: (data: SimulationBatchCreate) => api.post<SimulationBatch>('/simulation-batches/', data),
  get: (id: string) => api.get<SimulationBatch>(`/simulation-batches/${id}`),
  getRuns: (id: string) => api.get<SimulationBatch['runs']>(`/simulation-batches/${id}/runs`),
};

export const comparisonApi = {
  compare: (run_ids: string[]) => api.post<ComparisonResponse>('/simulations/compare', { run_ids }),
};

export const translationApi = {
  translateRatToIndian: (ratRunId: string, population_profile_id: string) =>
    api.post<TranslationResponse>(`/translation/rat-to-indian/${ratRunId}`, null, {
      params: { population_profile_id },
    }),
};

export const bridgingApi = {
  create: (projectId: string, data: BridgingRequest) =>
    api.post<BridgingReportResponse>(`/projects/${projectId}/bridging`, data),
};

export const simulationApi = {
  dispatch: (data: SimulationCreate) => api.post<Simulation>('/simulations/', data),
  get: (jobId: string) => api.get<Simulation>(`/simulations/${jobId}`),
  getResult: (jobId: string) => api.get<Simulation>(`/simulations/${jobId}/result`),
  cancel: (jobId: string) => api.delete<Simulation>(`/simulations/${jobId}`),
  dispatchMonteCarlo: (data: MonteCarloRequest) => api.post<MonteCarloDispatchResponse>('/simulations/monte-carlo', data),
  getMonteCarloResult: (batchId: string) => api.get<MonteCarloResultResponse>(`/simulations/monte-carlo/${batchId}`),
};

export const reportApi = {
  downloadDocx: (batchId: string, sponsor_name?: string) =>
    api.get<Blob>(`/simulation-batches/${batchId}/report/docx`, { params: { sponsor_name }, responseType: 'blob' }),
  downloadPdf: (batchId: string, sponsor_name?: string) =>
    api.get<Blob>(`/simulation-batches/${batchId}/report/pdf`, { params: { sponsor_name }, responseType: 'blob' }),
  pushToRegCheck: (batchId: string) => api.post<RegCheckPushResponse>(`/simulation-batches/${batchId}/push-to-regcheck`),
  getAuditTrail: (batchId: string) => api.get<AuditLogEntry[]>(`/simulation-batches/${batchId}/audit`),
  verifyIntegrity: (batchId: string) => api.post<IntegrityVerificationResponse>(`/simulation-batches/${batchId}/verify-integrity`),
};

export const healthApi = {
  check: () => axios.get<{ status: string; version: string }>(`${API_BASE}/health`),
};

export default api;
