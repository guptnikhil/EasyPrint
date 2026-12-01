/**
 * EasyPrint — centralized API client.
 *
 * All requests go through this module.
 * - Base URL read from VITE_API_URL env var (falls back to localhost:8000).
 * - JWT token automatically attached as Bearer header.
 * - 401 responses trigger a logout and redirect to /login.
 * - Errors are thrown as plain objects: { status, message, detail }
 *   so callers can display them without parsing.
 */

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const TOKEN_KEY = 'ep_access_token';

// ── token helpers ─────────────────────────────────────────────────────────

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem('ep_shop');
}

// ── core request ─────────────────────────────────────────────────────────

async function request(method, path, { body, params, signal } = {}) {
  const url = new URL(`${BASE_URL}${path}`);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') {
        url.searchParams.set(k, v);
      }
    });
  }

  const headers = { 'Content-Type': 'application/json' };
  const token = getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(url.toString(), {
    method,
    headers,
    body: body != null ? JSON.stringify(body) : undefined,
    signal,
  });

  // Trigger logout on expired / invalid token
  if (res.status === 401) {
    clearToken();
    // Only redirect if we're not already on the login page
    if (!window.location.pathname.startsWith('/login')) {
      window.location.href = '/login';
    }
  }

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const json = await res.json();
      detail = json.detail || json.message || detail;
    } catch (_) { /* ignore parse errors */ }
    const err = new Error(detail);
    err.status = res.status;
    err.detail = detail;
    throw err;
  }

  // 204 No Content
  if (res.status === 204) return null;

  return res.json();
}

// ── public methods ────────────────────────────────────────────────────────

export const apiClient = {
  get:    (path, options) => request('GET',    path, options),
  post:   (path, options) => request('POST',   path, options),
  patch:  (path, options) => request('PATCH',  path, options),
  delete: (path, options) => request('DELETE', path, options),
};

export default apiClient;
