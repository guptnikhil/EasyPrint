import api from './client';

export const analyticsApi = {
  /** Full analytics response for a date window (days = 7 | 30 | 90). */
  get: (days = 30) =>
    api.get('/api/dashboard/analytics', { params: { days } }),

  /** Weekly/daily order + revenue stats. */
  weekly: (days = 7) =>
    api.get('/api/dashboard/overview/weekly', { params: { days } }),
};
