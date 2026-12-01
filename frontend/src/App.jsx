import { Routes, Route, Navigate } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/common/ProtectedRoute';
import DashboardLayout from './components/layout/DashboardLayout';
import Login      from './pages/Login';
import Setup      from './pages/Setup';
import Overview   from './pages/Overview';
import Orders     from './pages/Orders';
import Customers  from './pages/Customers';
import Pricing    from './pages/Pricing';
import Printers   from './pages/Printers';
import PrintJobs  from './pages/PrintJobs';
import Analytics  from './pages/Analytics';
import Settings   from './pages/Settings';

function DashboardShell({ children }) {
  return (
    <ProtectedRoute>
      <DashboardLayout>{children}</DashboardLayout>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppProvider>
        <Routes>
          {/* Public */}
          <Route path="/login" element={<Login />} />
          <Route path="/setup" element={<Setup />} />

          {/* Protected dashboard routes */}
          <Route path="/"           element={<DashboardShell><Overview /></DashboardShell>} />
          <Route path="/orders"     element={<DashboardShell><Orders /></DashboardShell>} />
          <Route path="/customers"  element={<DashboardShell><Customers /></DashboardShell>} />
          <Route path="/pricing"    element={<DashboardShell><Pricing /></DashboardShell>} />
          <Route path="/printers"   element={<DashboardShell><Printers /></DashboardShell>} />
          <Route path="/print-jobs" element={<DashboardShell><PrintJobs /></DashboardShell>} />
          <Route path="/analytics"  element={<DashboardShell><Analytics /></DashboardShell>} />
          <Route path="/settings"   element={<DashboardShell><Settings /></DashboardShell>} />

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppProvider>
    </AuthProvider>
  );
}
