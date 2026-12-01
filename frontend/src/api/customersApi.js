import api from './client';

export const customersApi = {
  /** List customers with optional search + pagination. */
  list: (params = {}) =>
    api.get('/api/dashboard/customers', { params }),

  /** Get customer detail + recent orders. */
  get: (id) =>
    api.get(`/api/dashboard/customers/${id}`),
};
