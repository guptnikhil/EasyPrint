import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard, ShoppingCart, Users, Tag, Printer,
  FileText, BarChart2, Settings, ChevronLeft, ChevronRight,
  Zap, LogOut, X,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { useAuth } from '../../context/AuthContext';
import './Sidebar.css';

const NAV_ITEMS = [
  { path: '/',           label: 'Overview',   icon: LayoutDashboard },
  { path: '/orders',     label: 'Orders',     icon: ShoppingCart },
  { path: '/customers',  label: 'Customers',  icon: Users },
  { path: '/pricing',    label: 'Pricing',    icon: Tag },
  { path: '/printers',   label: 'Printers',   icon: Printer },
  { path: '/print-jobs', label: 'Print Jobs', icon: FileText },
  { path: '/analytics',  label: 'Analytics',  icon: BarChart2 },
  { path: '/settings',   label: 'Settings',   icon: Settings },
];

export default function Sidebar() {
  const { sidebarCollapsed, toggleSidebar, mobileSidebarOpen, closeMobileSidebar, shopProfile } = useApp();
  const { shop, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  // Use real authenticated shop name when available, fall back to AppContext shopProfile
  const displayName = shop?.name || shopProfile.name;

  function handleLogout() {
    logout();
    navigate('/login');
  }

  return (
    <>
      {/* Mobile overlay */}
      {mobileSidebarOpen && (
        <div className="sidebar-overlay" onClick={closeMobileSidebar} />
      )}

      <aside className={`sidebar ${sidebarCollapsed ? 'sidebar--collapsed' : ''} ${mobileSidebarOpen ? 'sidebar--mobile-open' : ''}`}>
        {/* Brand */}
        <div className="sidebar__brand">
          <div className="sidebar__logo">
            <Zap size={18} strokeWidth={2.5} />
          </div>
          {!sidebarCollapsed && (
            <span className="sidebar__brand-name">EasyPrint</span>
          )}
          {/* Mobile close */}
          <button className="sidebar__mobile-close" onClick={closeMobileSidebar} aria-label="Close menu">
            <X size={16} />
          </button>
        </div>

        {/* Nav */}
        <nav className="sidebar__nav">
          <ul className="sidebar__nav-list">
            {NAV_ITEMS.map(({ path, label, icon: Icon }) => {
              const isActive = path === '/'
                ? location.pathname === '/'
                : location.pathname.startsWith(path);
              return (
                <li key={path}>
                  <NavLink
                    to={path}
                    onClick={closeMobileSidebar}
                    className={`sidebar__nav-item ${isActive ? 'sidebar__nav-item--active' : ''}`}
                    title={sidebarCollapsed ? label : undefined}
                  >
                    <span className="sidebar__nav-icon">
                      <Icon size={16} strokeWidth={isActive ? 2.5 : 2} />
                    </span>
                    {!sidebarCollapsed && (
                      <span className="sidebar__nav-label">{label}</span>
                    )}
                    {isActive && !sidebarCollapsed && (
                      <span className="sidebar__nav-active-dot" />
                    )}
                  </NavLink>
                </li>
              );
            })}
          </ul>
        </nav>

        {/* Footer */}
        <div className="sidebar__footer">
          <div className="sidebar__profile">
            <div className="sidebar__avatar">
              {displayName.charAt(0).toUpperCase()}
            </div>
            {!sidebarCollapsed && (
              <div className="sidebar__profile-info">
                <span className="sidebar__shop-name">{displayName}</span>
                <span className="sidebar__plan-badge">{shopProfile.plan}</span>
              </div>
            )}
          </div>

          {!sidebarCollapsed && (
            <button className="sidebar__logout" onClick={handleLogout} title="Logout">
              <LogOut size={14} />
              <span>Logout</span>
            </button>
          )}
        </div>

        {/* Collapse toggle — desktop only */}
        <button
          className="sidebar__collapse-btn"
          onClick={toggleSidebar}
          aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {sidebarCollapsed
            ? <ChevronRight size={14} />
            : <ChevronLeft size={14} />}
        </button>
      </aside>
    </>
  );
}
