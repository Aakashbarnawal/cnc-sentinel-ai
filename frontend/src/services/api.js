import axios from 'axios';
import { resolveApiBaseUrl, setApiBaseUrl } from './apiConfig';

const apiClient = axios.create({
  baseURL: resolveApiBaseUrl(import.meta.env.VITE_API_BASE_URL, import.meta.env.PROD, window),
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Response interceptor to format errors cleanly
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const rawDetail = error.response?.data?.detail;
    const detail = Array.isArray(rawDetail)
      ? rawDetail.map((item) => item.msg).filter(Boolean).join('; ')
      : rawDetail || error.message || 'API Request Failed';
    return Promise.reject(new Error(detail));
  }
);

export const api = {
  getBaseUrl: () => apiClient.defaults.baseURL,
  setBaseUrl: (url) => setApiBaseUrl(apiClient, url, import.meta.env.PROD),

  // System Health & Readiness
  getHealth: () => apiClient.get('/health'),
  getReadiness: () => apiClient.get('/ready'),

  // Machines API
  getMachines: (params = { limit: 100, offset: 0 }) => apiClient.get('/api/v1/machines', { params }),
  getMachineById: (machineId) => apiClient.get(`/api/v1/machines/${machineId}`),
  registerMachine: (data) => apiClient.post('/api/v1/machines', data),

  // Telemetry API
  getTelemetry: (params = { limit: 100, offset: 0 }) => apiClient.get('/api/v1/telemetry', { params }),
  getTelemetryById: (id) => apiClient.get(`/api/v1/telemetry/${id}`),
  submitTelemetry: (data) => apiClient.post('/api/v1/telemetry', data),
  submitTelemetryBatch: (data) => apiClient.post('/api/v1/telemetry/batch', data),

  // Predictions API
  getPredictions: (params = { limit: 100, offset: 0 }) => apiClient.get('/api/v1/predictions', { params }),
  getPredictionById: (id) => apiClient.get(`/api/v1/predictions/${id}`),
  getLatestPrediction: (machineId) => apiClient.get(`/api/v1/predictions/latest/${machineId}`),
  executePrediction: (data) => apiClient.post('/api/v1/predictions', data),
  explainPrediction: (data) => apiClient.post('/api/v1/predictions/explain', data),

  // Maintenance API
  getMaintenanceEvents: (params = { limit: 100, offset: 0 }) => apiClient.get('/api/v1/maintenance', { params }),
  getMaintenanceById: (id) => apiClient.get(`/api/v1/maintenance/${id}`),
  createMaintenanceEvent: (data) => apiClient.post('/api/v1/maintenance', data),

  // Notifications Integration API (Email & Telegram)
  getNotificationStatus: () => apiClient.get('/api/v1/notifications/status'),
  sendTestEmail: (data) => apiClient.post('/api/v1/notifications/test-email', data),
  testSmtpConnection: () => apiClient.post('/api/v1/notifications/email/test-connection'),
  sendHealthReportEmail: (data) => apiClient.post('/api/v1/reports/email', data),
  getTelegramStatus: () => apiClient.get('/api/v1/telegram/status'),
  testTelegramMessage: () => apiClient.post('/api/v1/telegram/test'),

  // Digital Twin Simulator Manager API
  getSimulatorStatus: () => apiClient.get('/api/v1/simulator/status'),
  startSimulator: () => apiClient.post('/api/v1/simulator/start'),
  stopSimulator: () => apiClient.post('/api/v1/simulator/stop'),
  setSimulatorScenario: (data) => apiClient.post('/api/v1/simulator/scenario', data),
  setSimulatorSpeed: (data) => apiClient.post('/api/v1/simulator/speed', data),

  // Equipment Diagnostics API
  evaluateDiagnostics: (data) => apiClient.post('/api/v1/diagnostics', data),
};

export default api;
