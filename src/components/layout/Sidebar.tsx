import React, { useEffect, useRef } from 'react';
import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity, BarChart3, ChevronDown, ChevronLeft, ChevronRight, ClipboardCheck, Database,
  FileClock, FileText, LayoutDashboard, LogOut, Network, Shield, X,
} from 'lucide-react';
import { BrandMark } from '../common/BrandMark';
import { useAuth } from '../../context/AuthContext';

interface SidebarProps {
  isOpen: boolean;
  collapsed: boolean;
  onToggleCollapsed: () => void;
  onClose: () => void;
}

const groups = [
  {
    label: 'Workspace',
    items: [
      { label: 'Overview', to: '/dashboard', icon: LayoutDashboard },
      { label: 'Datasets', to: '/datasets', icon: Database },
    ],
  },
  {
    label: 'Model security',
    items: [
      { label: 'Models', to: '/model-integrity', icon: Shield },
      { label: 'Predictions', to: '/inference-provenance', icon: ClipboardCheck },
    ],
  },
  {
    label: 'Insights',
    items: [
      { label: 'Model evaluation', to: '/model-evaluation', icon: BarChart3 },
      { label: 'Distribution shift', to: '/distribution-shift', icon: Activity },
      { label: 'Partition comparison', to: '/distribution-analysis', icon: Network },
      { label: 'Impact analysis', to: '/impact-analysis', icon: BarChart3 },
      { label: 'Reports', to: '/reports', icon: FileText },
    ],
  },
];

export const Sidebar: React.FC<SidebarProps> = ({
  isOpen, collapsed, onToggleCollapsed, onClose,
}) => {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const dataWorkflow = /^\/(analysis-setup|analysis|leakage-analysis|repair|remediation)\//.test(pathname);
  const comparisonActive = groups.find(group => group.label === 'Insights')?.items.some(item => item.to !== '/reports' && pathname === item.to);
  const navigate = useNavigate();
  const compact = collapsed && !isOpen;
  const closeButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!isOpen) return undefined;
    closeButton.current?.focus();
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [isOpen, onClose]);

  const handleLogout = () => {
    void logout().catch(() => undefined).finally(() => navigate('/login'));
  };

  return (
    <>
      {isOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          onClick={onClose}
            tabIndex={-1}
            className="sidebar-backdrop fixed inset-0 z-40 lg:hidden"
        />
      )}
      <aside
        id="workspace-navigation"
        aria-label="Main navigation"
        className={`app-sidebar fixed inset-y-0 left-0 z-50 flex flex-col transition-[width,transform] duration-200 ease-out lg:visible lg:translate-x-0 ${
          compact ? 'w-[4.5rem]' : 'w-60'
        } ${isOpen ? 'translate-x-0' : 'invisible -translate-x-full'}`}
      >
        <div className={`sidebar-brand flex h-[4rem] items-center border-b border-slate-200 ${compact ? 'justify-center px-2' : 'justify-between px-4'}`}>
          <button
            type="button"
            onClick={() => { onClose(); navigate('/dashboard'); }}
            className="flex min-w-0 items-center gap-3 rounded-lg text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-300"
            aria-label="DataLeakGuard home"
          >
            <BrandMark className="brand-mark h-9 w-9 shrink-0 rounded-xl p-1" />
            {!compact && (
              <span className="min-w-0">
                <span className="sidebar-brand-name block truncate text-sm font-semibold tracking-tight">DataLeakGuard</span>
                <span className="mt-0.5 block truncate text-[11px] text-slate-400">Data &amp; Model Security</span>
              </span>
            )}
          </button>
          <button
            ref={closeButton}
            type="button"
            onClick={onClose}
            className="icon-button sidebar-close ml-2 lg:hidden"
            aria-label="Close sidebar"
          ><X size={18} /></button>
        </div>

        <nav className="sidebar-nav min-h-0 flex-1 overflow-y-auto px-3 py-4" aria-label="Workspace">
          {groups.filter(group => group.label !== 'Insights').map((group) => (
            <section key={group.label} className="mb-5">
              {!compact && <h2 className="sidebar-group-label mb-2 px-3">{group.label}</h2>}
              <div className="space-y-1">
                {group.items.map(({ label, to, icon: Icon }) => (
                  <NavLink
                    key={`${group.label}-${label}`}
                    to={to}
                    end={to === '/dashboard'}
                    onClick={onClose}
                    title={compact ? label : undefined}
                    aria-label={compact ? label : undefined}
                    className={({ isActive }) =>
                      `sidebar-link group flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm transition-colors ${
                        compact ? 'justify-center px-0' : ''
                      } ${isActive || (to === '/datasets' && dataWorkflow) ? 'is-active' : ''}`
                    }
                  >
                    <Icon size={18} strokeWidth={1.8} aria-hidden="true" />
                    {!compact && <span className="truncate">{label}</span>}
                  </NavLink>
                ))}
              </div>
            </section>
          ))}
          <NavLink to="/reports" onClick={onClose} aria-label="Reports" className={({isActive}) => `sidebar-link flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm ${compact ? 'justify-center' : ''} ${isActive ? 'is-active' : ''}`}><FileText size={18} aria-hidden="true" />{!compact && 'Reports'}</NavLink>
          <details open={comparisonActive || undefined} className="sidebar-subnav mx-1 mt-2 text-sm">
            <summary className={`sidebar-link flex min-h-10 list-none items-center justify-between gap-2 rounded-lg px-3 py-2 ${comparisonActive ? 'is-active' : ''}`} aria-label="Comparisons" title="Comparisons">
              <span className="flex min-w-0 items-center gap-2">{!compact && <BarChart3 size={17} aria-hidden="true" />}<span>{compact ? 'More' : 'Comparisons'}</span></span>
              {!compact && <ChevronDown className="sidebar-disclosure" size={15} aria-hidden="true" />}
            </summary>
            {groups.find(group => group.label === 'Insights')?.items.filter(item => item.to !== '/reports').map(({label,to,icon: Icon}) => <NavLink onClick={onClose} key={to} to={to} title={label} aria-label={label} className={({isActive}) => `sidebar-link flex min-h-10 items-center gap-2 rounded-lg px-2 ${isActive ? 'is-active' : ''}`}><Icon size={16} aria-hidden="true" />{!compact && label}</NavLink>)}
          </details>
        </nav>

        <div className="sidebar-bottom border-t border-slate-200 p-3">
          <NavLink
            to="/account"
            onClick={onClose}
            aria-label="Settings"
            title={compact ? 'Settings' : undefined}
            className={({ isActive }) => `sidebar-link mb-2 flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm ${compact ? 'justify-center px-0' : ''} ${isActive ? 'is-active' : ''}`}
          >
            <FileClock size={18} strokeWidth={1.8} aria-hidden="true" />
            {!compact && <span>Settings</span>}
          </NavLink>
          <div className={`sidebar-user flex items-center gap-3 rounded-xl p-2 ${compact ? 'justify-center' : ''}`}>
            <span className="user-avatar grid h-9 w-9 shrink-0 place-items-center rounded-full text-xs font-semibold">
              {user?.name ? user.name.slice(0, 2).toUpperCase() : 'U'}
            </span>
            {!compact && (
              <>
                <span className="min-w-0 flex-1">
                  <span className="sidebar-user-name block truncate text-xs font-medium">{user?.name || user?.email || 'Account'}</span>
                  <span className="sidebar-user-email block truncate text-[11px] text-slate-400">{user?.email || 'Signed in'}</span>
                </span>
                <button type="button" onClick={handleLogout} className="icon-button" aria-label="Sign out" title="Sign Out">
                  <LogOut size={16} />
                </button>
              </>
            )}
          </div>
          <button
            type="button"
            onClick={onToggleCollapsed}
            className="sidebar-collapse mt-3 hidden w-full items-center justify-center gap-2 rounded-lg py-2 text-xs lg:flex"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand navigation' : 'Collapse navigation'}
          >
            {collapsed ? <ChevronRight size={16} /> : <><ChevronLeft size={16} /><span>Collapse navigation</span></>}
          </button>
        </div>
      </aside>
    </>
  );
};
