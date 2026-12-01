import api from './client';

export const printersApi = {
  list: () =>
    api.get('/api/dashboard/printers'),

  create: (data) =>
    api.post('/api/dashboard/printers', { body: data }),

  update: (id, data) =>
    api.patch(`/api/dashboard/printers/${id}`, { body: data }),

  delete: (id) =>
    api.delete(`/api/dashboard/printers/${id}`),
};
