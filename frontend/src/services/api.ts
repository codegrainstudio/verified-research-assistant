import axios from 'axios'

// Centralized FastAPI connection
const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    'http://127.0.0.1:8000/api/v1',

  timeout: 300000,

  headers: {
    'Content-Type': 'application/json',
  },
})

// System endpoints
export const systemAPI = {
  health: () => api.get('/health'),

  capabilities: () => api.get('/capabilities'),

  sources: () => api.get('/research/sources'),

  publishers: () => api.get('/research/publishers'),

  performance: () => api.get('/analytics/performance'),
}

// Research endpoints
export const researchAPI = {
  search: (data: Record<string, unknown>) =>
    api.post('/research/search', data),
}

// Citation endpoints
export const citationAPI = {
  verify: (doi: string) =>
    api.post('/citations/verify', { doi }),

  generate: (doi: string, style: string = 'apa') =>
    api.post('/citations/generate', { doi, style }),

  integrity: (doi: string) =>
    api.post('/integrity/check', { doi }),

  network: (doi: string, limit: number = 10) =>
    api.post('/analytics/citation-network', {
      doi,
      limit,
    }),
}

export default api