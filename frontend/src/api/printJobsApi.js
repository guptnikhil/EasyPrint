import api from './client';

export const printJobsApi = {
  list: (params = {}) =>
    api.get('/api/dashboard/print-jobs', { params }),

  updateStatus: (id, status) =>
    api.patch(`/api/dashboard/print-jobs/${id}/status`, { body: { status } }),

  // Convenience shortcuts
  start:   (id) => printJobsApi.updateStatus(id, 'processing'),
  complete:(id) => printJobsApi.updateStatus(id, 'completed'),
  fail:    (id) => printJobsApi.updateStatus(id, 'failed'),
  cancel:  (id) => printJobsApi.updateStatus(id, 'cancelled'),
  retry:   (id) => printJobsApi.updateStatus(id, 'queued'),
};
