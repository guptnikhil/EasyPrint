import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

/**
 * Wraps any route that requires authentication.
 * - Shows nothing while the initial token check is running.
 * - Redirects to /login if the user is not authenticated, preserving
 *   the intended destination so we can redirect back after login.
 */
export default function ProtectedRoute({ children }) {
  const { shop, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="auth-loading">
        <div className="auth-loading__spinner" />
      </div>
    );
  }

  if (!shop) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}
