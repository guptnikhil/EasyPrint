import api from './client';

export const overviewApi = {
  /** KPI stats for the overview dashboard. */
  stats: () =>
    api.get('/api/dashboard/overview'),

  /** Daily breakdown for the chart (defaults to 7 days). */
  weekly: (days = 7) =>
    api.get('/api/dashboard/overview/weekly', { params: { days } }),
};
