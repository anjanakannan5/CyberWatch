import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL !== undefined 
  ? import.meta.env.VITE_API_BASE_URL 
  : ''; // Use Vite proxy to http://127.0.0.1:5000 in dev

const client = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

client.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error.response?.data?.error || error.message || 'Request failed';
    return Promise.reject(new Error(message));
  }
);

export const cyberWatchApi = {
  getHealth: () => client.get('/api/health'),
  getOverview: () => client.get('/api/overview'),
  getEvents: (params = {}) => client.get('/api/events', { params: typeof params === 'object' && params !== null ? params : {} }),
  getEventById: (id) => client.get(`/api/events/${id}`),
  getAlerts: (params = {}) => client.get('/api/alerts', { params: typeof params === 'object' && params !== null ? params : {} }),
  getAttackDistribution: () => client.get('/api/analytics/attacks'),
  getProtocolDistribution: () => client.get('/api/analytics/protocols'),
  getWindowMetrics: (params = {}) => {
    const p = typeof params === 'number' ? { hours: params } : (params || {});
    return client.get('/api/analytics/windows', { params: p });
  },
  getMlMetrics: () => client.get('/api/ml/metrics'),
  getServicesStatus: () => client.get('/api/services/status'),
  startSimulation: (payload = {}) => client.post('/api/simulation/start', payload),
  stopSimulation: () => client.post('/api/simulation/stop'),
  getSimulationStatus: () => client.get('/api/simulation/status'),
};

export default cyberWatchApi;
