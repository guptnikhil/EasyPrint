import { useState, useRef, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Menu, Search, Bell, Sun, Moon, ChevronDown,
  User, Settings, LogOut, Store,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { useAuth } from '../../context/AuthContext';
import './Topbar.css';

const PAGE_TITLES = {
  '/':           'Overview',
  '/orders':     'Orders',
  '/customers':  'Customers',
  '/pricing':    'Pricing',
  '/printers':   'Printers',
  '/print-jobs': 'Print Jobs',
  '/analytics':  'Analytics',
  '/settings':   'Settings',
};

const MOCK_NOTIFICATIONS = [
  { id: 1, text: 'New order EP-1031 received',          time: '2 min ago',  unread: true  },
  { id: 2, text: 'Order EP-1028 marked as completed',   time: '18 min ago', unread: true  },
  { id: 3, text: 'Print job #J-204 failed on HP LaserJet', time: '45 min ago', unread: true },
  { id: 4, text: 'Order EP-1025 payment confirmed',     time: '1 hr ago',   unread: false },
  { id: 5, text: 'Printer "Epson L3250" went offline',  time: '2 hr ago',   unread: false },
];

function formatDate() {
  return new Date().toLocaleDateString('en-IN', {
    weekday: 'short', day: 'numeric', month: 'short', year: 'numeric',
  });
}

export default function Topbar() {
  const { theme, toggleTheme, openMobileSidebar, shopProfile } = useApp();
  const { shop, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const title = PAGE_TITLES[location.pathname] ?? 'EasyPrint';
  const displayName = shop?.name || shopProfile.name;
  const displayEmail = shop?.email || shopProfile.email;

  function handleLogout() {
    logout();
    navigate('/login');
  }

  const [notifOpen, setNotifOpen]     = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifications, setNotifications] = useState(MOCK_NOTIFICATIONS);

  const notifRef   = useRef(null);
  const profileRef = useRef(null);

  const unreadCount = notifications.filter(n => n.unread).length;

  // Close dropdowns on outside click
  useEffect(() => {
    function handleClick(e) {
      if (notifRef.current && !notifRef.current.contains(e.target))   setNotifOpen(false);
      if (profileRef.current && !profileRef.current.contains(e.target)) setProfileOpen(false);
    }
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  function markAllRead() {
    setNotifications(prev => prev.map(n => ({ ...n, unread: false })));
  }

  return (
    <header className="topbar">
      {/* Left */}
      <div className="topbar__left">
        <button
          className="topbar__menu-btn"
          onClick={openMobileSidebar}
          aria-label="Open menu"
        >
          <Menu size={18} />
        </button>
        <h1 className="topbar__title">{title}</h1>
      </div>

      {/* Center — search */}
      <div className="topbar__search-wrap">
        <div className="input-wrapper topbar__search">
          <Search size={14} className="input-icon" />
          <input
            type="text"
            className="input"
            placeholder="Search orders, customers…"
            aria-label="Global search"
          />
        </div>
      </div>

      {/* Right */}
      <div className="topbar__right">
        <span className="topbar__date">{formatDate()}</span>

        {/* Theme toggle */}
        <button
          className="icon-btn topbar__icon-btn"
          onClick={toggleTheme}
          aria-label="Toggle theme"
          title={theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode'}
        >
          {theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}
        </button>

        {/* Notifications */}
        <div className="topbar__dropdown-wrap" ref={notifRef}>
          <button
            className="icon-btn topbar__icon-btn topbar__notif-btn"
            onClick={() => { setNotifOpen(o => !o); setProfileOpen(false); }}
            aria-label="Notifications"
          >
            <Bell size={16} />
            {unreadCount > 0 && (
              <span className="topbar__notif-badge">{unreadCount}</span>
            )}
          </button>

          {notifOpen && (
            <div className="topbar__dropdown topbar__notif-panel">
              <div className="topbar__dropdown-header">
                <span className="topbar__dropdown-title">Notifications</span>
                {unreadCount > 0 && (
                  <button className="topbar__dropdown-action" onClick={markAllRead}>
                    Mark all read
                  </button>
                )}
              </div>
              <ul className="topbar__notif-list">
                {notifications.map(n => (
                  <li
                    key={n.id}
                    className={`topbar__notif-item ${n.unread ? 'topbar__notif-item--unread' : ''}`}
                    onClick={() =>
                      setNotifications(prev =>
                        prev.map(x => x.id === n.id ? { ...x, unread: false } : x)
                      )
                    }
                  >
                    <div className="topbar__notif-dot-wrap">
                      {n.unread && <span className="topbar__notif-dot" />}
                    </div>
                    <div className="topbar__notif-content">
                      <p className="topbar__notif-text">{n.text}</p>
                      <span className="topbar__notif-time">{n.time}</span>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Profile dropdown */}
        <div className="topbar__dropdown-wrap" ref={profileRef}>
          <button
            className="topbar__profile-btn"
            onClick={() => { setProfileOpen(o => !o); setNotifOpen(false); }}
            aria-label="Profile menu"
          >
            <div className="topbar__profile-avatar">
              {displayName.charAt(0).toUpperCase()}
            </div>
            <div className="topbar__profile-info">
              <span className="topbar__profile-name">{displayName}</span>
            </div>
            <ChevronDown size={14} className={`topbar__chevron ${profileOpen ? 'topbar__chevron--open' : ''}`} />
          </button>

          {profileOpen && (
            <div className="topbar__dropdown topbar__profile-panel">
              <div className="topbar__dropdown-header topbar__dropdown-header--profile">
                <div className="topbar__profile-avatar topbar__profile-avatar--lg">
                  {displayName.charAt(0).toUpperCase()}
                </div>
                <div>
                  <p className="topbar__dropdown-name">{displayName}</p>
                  <p className="topbar__dropdown-email">{displayEmail}</p>
                </div>
              </div>
              <ul className="topbar__profile-menu">
                <li><button><User size={14} /><span>My Profile</span></button></li>
                <li><button><Store size={14} /><span>Shop Settings</span></button></li>
                <li><button><Settings size={14} /><span>Preferences</span></button></li>
              </ul>
              <div className="topbar__dropdown-divider" />
              <ul className="topbar__profile-menu">
                <li className="topbar__profile-menu--danger">
                  <button onClick={handleLogout}><LogOut size={14} /><span>Logout</span></button>
                </li>
              </ul>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
