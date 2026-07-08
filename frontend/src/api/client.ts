import axios from 'axios';

const API_BASE = '/api/v1';

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

// 请求拦截器：自动附加 access token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 响应拦截器：token 过期自动刷新
let isRefreshing = false;
let failedQueue: Array<{
  resolve: (value?: unknown) => void;
  reject: (reason?: unknown) => void;
}> = [];

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // 跳过无 config 的错误（如网络错误）
    if (!originalRequest) {
      return Promise.reject(error);
    }

    if (error.response?.status === 401 && !originalRequest._retry) {
      // 避免在登录/注册/刷新接口上重试
      if (originalRequest.url?.includes('/auth/login') ||
          originalRequest.url?.includes('/auth/register') ||
          originalRequest.url?.includes('/auth/refresh')) {
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        }).then((token) => {
          originalRequest.headers.Authorization = `Bearer ${token}`;
          return api(originalRequest);
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      const refreshToken = localStorage.getItem('refresh_token');
      if (!refreshToken) {
        isRefreshing = false;
        processQueue(error, null);
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.dispatchEvent(new Event('auth:logged_out'));
        return Promise.reject(error);
      }

      try {
        const { data } = await axios.post(`${API_BASE}/auth/refresh`, {
          refresh_token: refreshToken,
        });
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        processQueue(null, data.access_token);
        originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
        return api(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.dispatchEvent(new Event('auth:logged_out'));
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  },
);

// ===== Auth =====
export const authApi = {
  register: (data: { username: string; email: string; password: string }) =>
    api.post('/auth/register', data),
  login: (data: { login: string; password: string }) =>
    api.post('/auth/login', data),
  refresh: (refresh_token: string) =>
    api.post('/auth/refresh', { refresh_token }),
  logout: (token: string) => api.post('/auth/logout', { token }),
};

// ===== Users =====
export const usersApi = {
  getMe: () => api.get('/users/me'),
  updateMe: (data: { email?: string }) => api.put('/users/me', data),
  list: (params?: Record<string, string | number>) =>
    api.get('/users', { params }),
  getById: (id: number) => api.get(`/users/${id}`),
  updateRole: (id: number, role_id: number) =>
    api.put(`/users/${id}/role`, { role_id }),
  delete: (id: number) => api.delete(`/users/${id}`),
};

// ===== Resources =====
export const resourcesApi = {
  upload: (formData: FormData) =>
    api.post('/resources/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  uploadBatch: (formData: FormData) =>
    api.post('/resources/upload/batch', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  list: (params?: Record<string, string | number | boolean>) =>
    api.get('/resources', { params }),
  getById: (id: number) => api.get(`/resources/${id}`),
  update: (id: number, data: Record<string, unknown>) =>
    api.put(`/resources/${id}`, data),
  delete: (id: number) => api.delete(`/resources/${id}`),
  getDownloadUrl: (id: number) => api.get(`/resources/${id}/download`),
  share: (id: number, expires_in_hours?: number) =>
    api.post(`/resources/${id}/share`, { expires_in_hours }),
  getComments: (id: number) => api.get(`/resources/${id}/comments`),
  addComment: (id: number, content: string) =>
    api.post(`/resources/${id}/comments`, { content }),
};

// ===== Search =====
export const searchApi = {
  search: (params: Record<string, string | number>) =>
    api.get('/search', { params }),
};

// ===== Categories =====
export const categoriesApi = {
  create: (data: { name: string; parent_id?: number | null }) =>
    api.post('/categories', data),
  list: () => api.get('/categories'),
  update: (id: number, name: string) =>
    api.put(`/categories/${id}`, { name }),
  delete: (id: number) => api.delete(`/categories/${id}`),
};

// ===== Tags =====
export const tagsApi = {
  create: (name: string) => api.post('/tags', { name }),
  list: (params?: { q?: string }) => api.get('/tags', { params }),
  update: (id: number, name: string) => api.put(`/tags/${id}`, { name }),
  delete: (id: number) => api.delete(`/tags/${id}`),
};

// ===== Analytics =====
export const analyticsApi = {
  uploadTrends: (params?: Record<string, string>) =>
    api.get('/analytics/upload-trends', { params }),
  hotResources: (params?: { limit?: number }) =>
    api.get('/analytics/hot-resources', { params }),
  userActivity: () => api.get('/analytics/user-activity'),
  storageSummary: () => api.get('/analytics/storage-summary'),
};

// ===== Admin =====
export const adminApi = {
  logs: (params?: Record<string, string | number>) =>
    api.get('/admin/logs', { params }),
  recycleBin: (params?: Record<string, string | number>) =>
    api.get('/admin/recycle-bin', { params }),
  restore: (id: number) => api.post(`/admin/recycle-bin/${id}/restore`),
  permanentDelete: (id: number) =>
    api.delete(`/admin/recycle-bin/${id}/permanent`),
  updateSettings: (data: { default_storage_quota_mb: number }) =>
    api.put('/admin/settings', data),
};

export default api;
