import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Outlet, useLocation, useNavigationType } from 'react-router-dom';
import { Sidebar } from '../components/layout/Sidebar';
import { Navbar } from '../components/layout/Navbar';
import './workspace.css';

const themeKey = 'dlcv.workspace.theme';
function readTheme(): 'light' | 'dark' {
  try {
    if (typeof window !== 'undefined' && window.localStorage.getItem(themeKey) === 'dark') return 'dark';
  } catch { /* Storage is optional. */ }
  return 'light';
}

export const DashboardLayout: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [theme, setTheme] = useState(readTheme);
  const location = useLocation();
  const navigationType = useNavigationType();
  const changeTheme = (next: 'light' | 'dark') => {
    setTheme(next);
    window.dispatchEvent(new CustomEvent('dlcv:theme-change', { detail: next }));
  };
  const closeSidebar = useCallback(() => {
    setSidebarOpen(false);
    if (window.matchMedia('(min-width: 64rem)').matches) return;
    window.requestAnimationFrame(() => document.getElementById('workspace-menu-trigger')?.focus());
  }, []);
  useEffect(() => {
    try { window.localStorage.setItem(themeKey, theme); } catch { /* Session-only preference. */ }
  }, [theme]);
  useEffect(() => {
    const onPreferenceChange = (event: Event) => {
      const next = (event as CustomEvent<unknown>).detail;
      if (next === 'light' || next === 'dark') setTheme(next);
    };
    window.addEventListener('dlcv:theme-change', onPreferenceChange);
    return () => window.removeEventListener('dlcv:theme-change', onPreferenceChange);
  }, []);
  useEffect(() => { setSidebarOpen(false); }, [location.pathname]);
  useEffect(() => {
    if (!sidebarOpen) return;
    const desktop = window.matchMedia('(min-width: 64rem)');
    const onResize = () => { if (desktop.matches) setSidebarOpen(false); };
    desktop.addEventListener('change', onResize);
    return () => desktop.removeEventListener('change', onResize);
  }, [sidebarOpen]);

  const previousPath = useRef<string>(location.pathname);
  useEffect(() => {
    const changedPage = previousPath.current !== location.pathname;
    previousPath.current = location.pathname;
    if (navigationType === 'POP') return;
    if (!location.hash) {
      if (changedPage) window.scrollTo(0, 0);
      return;
    }
    let id: string;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const scrollToAnchor = () => {
      const target = document.getElementById(id);
      target?.scrollIntoView({ block: 'start' });
      return Boolean(target);
    };
    if (scrollToAnchor()) return;
    const observer = new MutationObserver(() => { if (scrollToAnchor()) observer.disconnect(); });
    observer.observe(document.body, { childList: true, subtree: true });
    const timeout = window.setTimeout(() => observer.disconnect(), 3000);
    return () => { observer.disconnect(); window.clearTimeout(timeout); };
  }, [location.pathname, location.hash, navigationType]);

  return (
    <div className="app-shell min-h-screen flex flex-col" data-workspace-theme={theme}>
      <a className="workspace-skip" href="#workspace-content">Skip to content</a>
      <Sidebar
        isOpen={sidebarOpen}
        collapsed={sidebarCollapsed}
        onToggleCollapsed={() => setSidebarCollapsed((value) => !value)}
        onClose={closeSidebar}
      />

      <div className={`app-main flex flex-col min-h-screen ${sidebarCollapsed ? 'lg:pl-[4.5rem]' : 'lg:pl-60'}`} inert={sidebarOpen}>
        <Navbar onToggleSidebar={() => setSidebarOpen(true)} dark={theme === 'dark'} onToggleTheme={() => changeTheme(theme === 'dark' ? 'light' : 'dark')} />
        <main id="workspace-content" tabIndex={-1} className="page-viewport flex-1 w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
