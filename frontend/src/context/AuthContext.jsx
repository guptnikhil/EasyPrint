import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authApi } from '../api/authApi';
import { getToken, setToken, clearToken } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [shop, setShop]       = useState(null);   // authenticated shop profile
  const [loading, setLoading] = useState(true);   // initial token check
  const [error, setError]     = useState(null);

  // On mount: if a token exists, verify it with /api/auth/me
  useEffect(() => {
    const token = getToken();
    if (!token) { setLoading(false); return; }

    authApi.me()
      .then(profile => setShop(profile))
      .catch(() => clearToken())          // token invalid/expired — wipe silently
      .finally(() => setLoading(false));
  }, []);

  const login = useCallback(async (email, password) => {
    setError(null);
    const data = await authApi.login(email, password);
    setToken(data.access_token);
    // Store minimal profile locally to avoid an extra round-trip
    const profile = await authApi.me();
    setShop(profile);
    return profile;
  }, []);

  const logout = useCallback(() => {
    clearToken();
    setShop(null);
  }, []);

  const updateShopProfile = useCallback((partial) => {
    setShop(prev => prev ? { ...prev, ...partial } : prev);
  }, []);

  return (
    <AuthContext.Provider value={{ shop, loading, error, login, logout, updateShopProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
