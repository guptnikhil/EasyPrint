import { createContext, useContext, useState, useEffect, useCallback } from 'react';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  // ── Theme ──────────────────────────────────────────────
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('pf_theme') || 'light';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('pf_theme', theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme(prev => (prev === 'light' ? 'dark' : 'light'));
  }, []);

  // ── Sidebar ────────────────────────────────────────────
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    const stored = localStorage.getItem('pf_sidebar_collapsed');
    return stored ? JSON.parse(stored) : false;
  });

  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  useEffect(() => {
    localStorage.setItem('pf_sidebar_collapsed', JSON.stringify(sidebarCollapsed));
  }, [sidebarCollapsed]);

  const toggleSidebar = useCallback(() => {
    setSidebarCollapsed(prev => !prev);
  }, []);

  const openMobileSidebar  = useCallback(() => setMobileSidebarOpen(true),  []);
  const closeMobileSidebar = useCallback(() => setMobileSidebarOpen(false), []);

  // ── Toast notifications ────────────────────────────────
  const [toasts, setToasts] = useState([]);

  const addToast = useCallback((message, type = 'success', duration = 3500) => {
    const id = Date.now() + Math.random();
    setToasts(prev => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts(prev => prev.filter(t => t.id !== id));
    }, duration);
  }, []);

  const removeToast = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  }, []);

  // ── Shop profile ───────────────────────────────────────
  const [shopProfile, setShopProfile] = useState(() => {
    const stored = localStorage.getItem('pf_shop_profile');
    return stored
      ? JSON.parse(stored)
      : {
          name: 'Campus PrintHub',
          contact: '+91 98765 43210',
          address: 'Shop 4, Gate 2, DU North Campus, Delhi — 110007',
          email: 'hello@easyprint.in',
          plan: 'Pro',
        };
  });

  const updateShopProfile = useCallback((data) => {
    const updated = { ...shopProfile, ...data };
    setShopProfile(updated);
    localStorage.setItem('pf_shop_profile', JSON.stringify(updated));
  }, [shopProfile]);

  return (
    <AppContext.Provider
      value={{
        theme,
        toggleTheme,
        sidebarCollapsed,
        toggleSidebar,
        mobileSidebarOpen,
        openMobileSidebar,
        closeMobileSidebar,
        toasts,
        addToast,
        removeToast,
        shopProfile,
        updateShopProfile,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
