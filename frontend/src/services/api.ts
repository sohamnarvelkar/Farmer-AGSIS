import axios from 'axios';

export const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000,
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('agsis_token');
      delete api.defaults.headers.common['Authorization'];
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ─── API Functions ────────────────────────────────────────────

export const authAPI = {
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }),
  register: (email: string, password: string, fullName?: string) =>
    api.post('/auth/register', { email, password, full_name: fullName }),
  demo: () => api.post('/auth/demo'),
  me: () => api.get('/auth/me'),
};

export const profileAPI = {
  create: (data: any) => api.post('/profile', data),
  get: () => api.get('/profile'),
  update: (data: any) => api.put('/profile', data),
};

export const schemesAPI = {
  list: (params?: any) => api.get('/schemes', { params }),
  get: (id: string) => api.get(`/schemes/${id}`),
};

export const workflowAPI = {
  run: (data: any) => api.post('/workflow/run', data, { timeout: 180000 }),
  demo: (language = 'en') => api.post('/workflow/demo', null, { params: { language }, timeout: 180000 }),
  session: (id: string) => api.get(`/workflow/session/${id}`),
};

export const documentsAPI = {
  analyze: (file: File, schemeId?: string, documentType?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (schemeId) formData.append('scheme_id', schemeId);
    if (documentType) formData.append('document_type', documentType);
    return api.post('/documents/analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  confirm: (id: string, fields: any) =>
    api.post(`/documents/${id}/confirm`, fields),
  checklist: (schemeId: string) =>
    api.get(`/documents/checklist/${schemeId}`),
  remove: (id: string) =>
    api.delete(`/documents/${id}`),
};

export const assistantAPI = {
  chat: (message: string, language: string, sessionId?: string) =>
    api.post('/assistant/chat', { message, language, session_id: sessionId }),
  history: (sessionId: string) =>
    api.get('/assistant/history', { params: { session_id: sessionId } }),
};

export const healthAPI = {
  check: () => api.get('/health'),
};

export const roadmapAPI = {
  get: (sessionId: string) => api.get(`/roadmap/${sessionId}`),
  updateTask: (roadmapId: string, taskId: number, completed: boolean) =>
    api.put(`/roadmap/${roadmapId}/tasks/${taskId}`, { completed }),
};

export const adminAPI = {
  listSchemes: () => api.get('/admin/schemes'),
  createScheme: (data: any) => api.post('/admin/schemes', data),
  updateScheme: (id: string, data: any) => api.put(`/admin/schemes/${id}`, data),
  verifyScheme: (id: string) => api.post(`/admin/schemes/${id}/verify`),
  deleteScheme: (id: string) => api.delete(`/admin/schemes/${id}`),
  kbStatus: () => api.get('/admin/knowledge-base/status'),
  rebuildIndex: (forceRebuild = true) =>
    api.post('/admin/knowledge-base/ingest', { force_rebuild: forceRebuild }),
  uploadPdf: (schemeId: string, file: File, sourceUrl = '', sourceTitle = '') => {
    const fd = new FormData();
    fd.append('scheme_id', schemeId);
    fd.append('source_url', sourceUrl);
    fd.append('source_title', sourceTitle);
    fd.append('file', file);
    return api.post('/admin/knowledge-base/upload-pdf', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  ingestUrl: (schemeId: string | undefined, sourceUrl: string, sourceTitle = '') =>
    api.post('/admin/knowledge-base/ingest-url', {
      scheme_id: schemeId || null,
      source_url: sourceUrl,
      source_title: sourceTitle,
      auto_update_scheme: true,
    }),
  syncOfficialSources: () => api.post('/admin/knowledge-base/sync-official-sources'),
  queryRag: (payload: { query: string; state?: string; category?: string; jurisdiction?: string; top_k?: number }) =>
    api.post('/admin/knowledge-base/query', payload),
  analytics: () => api.get('/admin/analytics'),
};
