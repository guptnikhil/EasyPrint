import api from './client';

export const authApi = {
  /**
   * Authenticate with email + password.
   * Returns { access_token, token_type, shop_id, shop_name }
   */
  login: (email, password) =>
    api.post('/api/auth/login', { body: { email, password } }),

  /** First-time shop creation — only works when no shops exist. */
  setup: (data) =>
    api.post('/api/auth/setup', { body: data }),

  /** Return the current authenticated shop profile. */
  me: () =>
    api.get('/api/auth/me'),
};
