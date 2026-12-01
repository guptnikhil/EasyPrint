import api from './client';

export const pricingApi = {
  /** List all price rules for the authenticated shop. */
  listRules: () =>
    api.get('/api/dashboard/pricing'),

  /** Create a new price rule. */
  createRule: (data) =>
    api.post('/api/dashboard/pricing', { body: data }),

  /** Update an existing price rule. */
  updateRule: (id, data) =>
    api.patch(`/api/dashboard/pricing/${id}`, { body: data }),

  /** Delete a price rule. */
  deleteRule: (id) =>
    api.delete(`/api/dashboard/pricing/${id}`),

  /**
   * Calculate a quote using backend pricing logic.
   * @param {Object} params - { pages, copies, color, sides, paper_size, binding, finishing, urgency }
   */
  calculateQuote: (params) =>
    api.post('/api/dashboard/pricing/quote', { body: params }),
};
