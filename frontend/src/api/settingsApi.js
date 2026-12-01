import api from './client';

export const settingsApi = {
  /** Get the authenticated shop's full profile. */
  getProfile: () =>
    api.get('/api/dashboard/settings'),

  /** Update shop profile fields (all optional). */
  updateProfile: (data) =>
    api.patch('/api/dashboard/settings', { body: data }),
};
