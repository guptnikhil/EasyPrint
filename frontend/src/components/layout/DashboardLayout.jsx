import { useApp } from '../../context/AppContext';
import Sidebar from './Sidebar';
import Topbar from './Topbar';
import Toast from '../common/Toast';
import './DashboardLayout.css';

export default function DashboardLayout({ children }) {
  const { sidebarCollapsed } = useApp();

  return (
    <div className="dashboard-layout">
      <Sidebar />
      <div className={`dashboard-layout__body ${sidebarCollapsed ? 'dashboard-layout__body--collapsed' : ''}`}>
        <Topbar />
        <main className="dashboard-layout__main">
          {children}
        </main>
      </div>
      <Toast />
    </div>
  );
}
