import api from './client';

export const ordersApi = {
  /**
   * List orders with optional filters.
   * @param {Object} params - { page, page_size, status, search, payment_status, urgency }
   */
  list: (params = {}) =>
    api.get('/api/dashboard/orders', { params }),

  /** Get full order detail by ID. */
  get: (id) =>
    api.get(`/api/dashboard/orders/${id}`),

  /**
   * Update order status.
   * @param {number} id
   * @param {string} status - new status string
   * @param {string} [notes] - optional notes
   */
  updateStatus: (id, status, notes) =>
    api.patch(`/api/dashboard/orders/${id}/status`, { body: { status, notes } }),

  /**
   * Update order total amount (edit quotation).
   * @param {number} id
   * @param {number} totalAmount
   * @param {string} [notes]
   */
  updateAmount: (id, totalAmount, notes) =>
    api.patch(`/api/dashboard/orders/${id}/amount`, {
      body: { total_amount: totalAmount, notes },
    }),

  /** Convenience shortcuts for common status transitions. */
  approve:   (id) => ordersApi.updateStatus(id, 'approved'),
  reject:    (id, notes) => ordersApi.updateStatus(id, 'rejected', notes),
  confirm:   (id) => ordersApi.updateStatus(id, 'confirmed'),
  startPrint:(id) => ordersApi.updateStatus(id, 'printing'),
  complete:  (id) => ordersApi.updateStatus(id, 'completed'),
  cancel:    (id, notes) => ordersApi.updateStatus(id, 'cancelled', notes),
};
