import React, { useEffect, useRef, useState } from 'react';
import { Menu, Search, Bell, HelpCircle, Shield, X, LogOut, Moon, Sun, ArrowUpRight } from 'lucide-react';
import { Breadcrumb } from '../common/Breadcrumb';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { ApiNotification, getNotifications, markAllNotificationsRead, markNotificationRead } from '../../services/api';

interface NavbarProps {
  sidebarOpen: boolean;
  onToggleSidebar: () => void;
  dark: boolean;
  onToggleTheme: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onToggleSidebar, sidebarOpen, dark, onToggleTheme }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [showSearch, setShowSearch] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeLinkIndex, setActiveLinkIndex] = useState(0);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showHelpModal, setShowHelpModal] = useState(false);
  const [notifications, setNotifications] = useState<ApiNotification[]>([]);
  const [notificationError, setNotificationError] = useState('');
  const searchDialog = useRef<HTMLDialogElement>(null);
  const searchInput = useRef<HTMLInputElement>(null);
  const helpDialog = useRef<HTMLDialogElement>(null);
  const notice = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!showSearch) return;
    const dialog = searchDialog.current;
    dialog?.showModal();
    searchInput.current?.focus();
    return () => { dialog?.close(); };
  }, [showSearch]);
  useEffect(() => {
    if (showSearch) searchDialog.current?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: 'nearest' });
  }, [showSearch, activeLinkIndex]);
  useEffect(() => {
    if (!showNotifications) return;
    const closeOutside = (event: PointerEvent) => {
      if (!notice.current?.contains(event.target as Node)) setShowNotifications(false);
    };
    const closeEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setShowNotifications(false);
        notice.current?.querySelector('button')?.focus();
      }
    };
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('keydown', closeEscape);
    return () => {
      document.removeEventListener('pointerdown', closeOutside);
      document.removeEventListener('keydown', closeEscape);
    };
  }, [showNotifications]);

  useEffect(() => {
    if (!showNotifications) return;
    getNotifications()
      .then(setNotifications)
      .catch(() => setNotificationError('Notifications could not be loaded.'));
  }, [showNotifications]);

  useEffect(() => {
    if (!showHelpModal) return;
    const dialog = helpDialog.current;
    dialog?.showModal();
    return () => { dialog?.close(); };
  }, [showHelpModal]);

  useEffect(() => {
    const openSearchShortcut = (event: KeyboardEvent) => {
      if (showHelpModal || event.defaultPrevented) return;
      const target = event.target as HTMLElement | null;
      const isEditing = target?.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target?.tagName ?? '');
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setShowSearch(true);
        searchInput.current?.focus();
        return;
      }
      if (event.key === '/' && !isEditing && !event.altKey && !event.ctrlKey && !event.metaKey) {
        event.preventDefault();
        setShowSearch(true);
      }
    };
    window.addEventListener('keydown', openSearchShortcut);
    return () => window.removeEventListener('keydown', openSearchShortcut);
  }, [showHelpModal]);

  const openNotification = async (item: ApiNotification) => {
    if (!item.readAt) {
      try {
        await markNotificationRead(item.id);
        setNotifications((current) =>
          current.map((entry) =>
            entry.id === item.id ? { ...entry, readAt: new Date().toISOString() } : entry
          )
        );
      } catch {
        setNotificationError('Could not mark this notification as read.');
      }
    }
    setShowNotifications(false);
    if (item.findingId && item.datasetId) navigate(`/leakage-analysis/${item.datasetId}`);
    else if (item.operationId && item.datasetId) navigate(`/repair/${item.datasetId}`);
    else if (item.datasetId) navigate(`/datasets/${item.datasetId}`);
  };

  const markAllRead = async () => {
    try {
      await markAllNotificationsRead();
      setNotifications((current) =>
        current.map((item) => ({ ...item, readAt: item.readAt || new Date().toISOString() }))
      );
    } catch {
      setNotificationError('Could not mark notifications as read.');
    }
  };

  const quickLinks = [
    { label: 'Overview', path: '/dashboard', aliases: 'home dashboard security intelligence' },
    { label: 'Datasets', path: '/datasets', aliases: 'upload profile scan leakage findings repair split' },
    { label: 'Models', path: '/model-integrity', aliases: 'model registry integrity verification golden fingerprint drift' },
    { label: 'Predictions', path: '/inference-provenance', aliases: 'inference provenance evidence' },
    { label: 'Model evaluation', path: '/model-evaluation', aliases: 'comparison metrics' },
    { label: 'Distribution shift', path: '/distribution-shift', aliases: 'comparison ood' },
    { label: 'Partition comparison', path: '/distribution-analysis', aliases: 'comparison splits' },
    { label: 'Impact analysis', path: '/impact-analysis', aliases: 'comparison effect' },
    { label: 'Reports', path: '/reports', aliases: 'assurance exports' },
    { label: 'Settings', path: '/account', aliases: 'account profile activity history' },
  ];
  const filteredLinks = quickLinks.filter(({ label, aliases }) =>
    searchQuery.trim().toLowerCase().split(/\s+/).every(word => `${label} ${aliases}`.toLowerCase().includes(word))
  );
  const handleSearchKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActiveLinkIndex((index) => filteredLinks.length ? (index + 1) % filteredLinks.length : 0);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActiveLinkIndex((index) => filteredLinks.length ? (index - 1 + filteredLinks.length) % filteredLinks.length : 0);
    } else if (event.key === 'Enter' && filteredLinks[activeLinkIndex]) {
      event.preventDefault();
      navigate(filteredLinks[activeLinkIndex].path);
      setShowSearch(false);
      setSearchQuery('');
    }
  };

  return (
    <>
      <header className="app-header workspace-header sticky top-0 z-30">
        {/* Left Section: Mobile Menu & Breadcrumb */}
        <div className="flex min-w-0 items-center gap-2">
          <button
            onClick={onToggleSidebar}
            className="icon-button workspace-mobile-trigger lg:hidden"
            id="workspace-menu-trigger"
            aria-expanded={sidebarOpen}
            aria-controls="workspace-navigation"
            aria-label="Open navigation"
          >
            <Menu className="w-5 h-5" />
          </button>
          <div className="hidden min-w-0 overflow-hidden lg:block">
            <Breadcrumb />
          </div>
        </div>

        {/* Center / Search Button */}
        <div className="workspace-search-slot">
          <button
            onClick={() => { setShowSearch(true); setActiveLinkIndex(0); }}
            className="header-search flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs transition-colors"
            aria-label="Open page search"
          >
            <Search className="w-3.5 h-3.5 text-slate-500" />
            <span className="truncate">Find a page</span>
            <kbd className="hidden sm:inline-block ml-auto rounded border border-slate-200 bg-white px-1.5 py-0.5 text-[10px] font-medium text-slate-500">
              Ctrl K
            </kbd>
          </button>
        </div>

        {/* Right Section: Notifications, Help, User */}
        <div className="flex items-center justify-end gap-1">
          <button type="button" className="icon-button workspace-theme-toggle" aria-label="Dark theme" aria-pressed={dark} title={dark ? 'Switch to light theme' : 'Switch to dark theme'} onClick={onToggleTheme}>
            {dark ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}
          </button>
          {/* Notifications */}
          <div ref={notice} className="workspace-notices">
            <button
            onClick={() => setShowNotifications(!showNotifications)}
            className="icon-button relative"
            aria-label="Notifications"
            aria-expanded={showNotifications}
            aria-controls={showNotifications ? 'workspace-notifications' : undefined}
            >
              <Bell className="w-4 h-4" />
              {notifications.some((item) => !item.readAt) && (
                <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-blue-600" />
              )}
            </button>

            {showNotifications && (
              <div id="workspace-notifications" role="region" aria-label="Integrity alerts" className="workspace-notice-panel bg-white border border-slate-200 rounded-xl p-3">
                <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-100">
                  <span className="text-xs font-semibold text-slate-900">Integrity Alerts</span>
              <span className="text-[11px] text-indigo-700 font-medium">
                    {notifications.filter((item) => !item.readAt).length} Unread
                  </span>
                  <button onClick={() => void markAllRead()} className="text-xs text-slate-500 hover:text-indigo-700">
                    Mark all read
                  </button>
                </div>
                <div className="space-y-1.5">
                  {notificationError && (
                    <p role="alert" className="p-2 text-xs text-rose-700">{notificationError}</p>
                  )}
                  {!notificationError && notifications.length === 0 && (
                    <p className="p-2 text-xs text-slate-500">No notifications yet.</p>
                  )}
                  {notifications.map((n) => (
                    <button
                      type="button"
                      key={n.id}
                      className={`block w-full rounded-lg border border-slate-200/60 p-3 text-left transition-colors hover:bg-violet-50 ${n.readAt ? 'bg-white' : 'bg-slate-50'}`}
                      onClick={() => void openNotification(n)}
                    >
                      <p className="text-xs text-slate-800 font-medium">{n.title}</p>
                      <p className="text-[11px] text-slate-600">{n.message}</p>
                      <span className="text-[10px] text-slate-400">{new Date(n.createdAt).toLocaleString()}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Help Modal Trigger */}
          <button
            onClick={() => setShowHelpModal(true)}
            className="icon-button"
            title="Integrity Framework Help"
            aria-label="Open framework help"
          >
            <HelpCircle className="w-4 h-4" />
          </button>

          {/* User profile quick tag */}
          <div className="hidden md:flex items-center gap-2 pl-2 border-l border-slate-200">
              <div className="header-avatar flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold">
              {user?.name ? user.name.slice(0, 2).toUpperCase() : 'U'}
            </div>
            <span className="hidden xl:block text-xs text-slate-700 font-medium max-w-[100px] truncate">
              {user?.name || user?.email || 'Account'}
            </span>
            <button
              onClick={() => {
                void logout().catch(() => undefined).finally(() => navigate('/login'));
              }}
              title="Sign Out"
              aria-label="Sign out"
              className="icon-button"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </header>

      {/* Global Search Modal */}
      {showSearch && (
        <dialog ref={searchDialog} className="workspace-command" aria-label="Find a page" onCancel={(event) => { event.preventDefault(); setShowSearch(false); }} onClick={(event) => { if (event.target === event.currentTarget) setShowSearch(false); }}>
          <div className="bg-white border border-slate-200 rounded-xl max-w-lg w-full shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-100 bg-slate-50">
              <Search className="w-4 h-4 text-blue-600" />
              <input
                type="text"
                ref={searchInput}
                aria-label="Find a page"
                placeholder="Find a page..."
                value={searchQuery}
                onChange={(e) => { setSearchQuery(e.target.value); setActiveLinkIndex(0); }}
                onKeyDown={handleSearchKeyDown}
                className="w-full bg-transparent text-sm text-slate-900 placeholder-slate-400 focus:outline-none"
              />
              <button
                onClick={() => setShowSearch(false)}
                className="text-slate-400 hover:text-slate-600"
                aria-label="Close page search"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-3 max-h-80 overflow-y-auto">
              <p className="px-2 pb-2 text-xs text-slate-600">Workspace pages</p>
              <div className="space-y-1">
                {filteredLinks.map((item, index) => (
                  <button
                    key={item.path}
                    onClick={() => {
                      setShowSearch(false);
                      setSearchQuery('');
                      navigate(item.path);
                    }}
                    aria-current={activeLinkIndex === index ? 'true' : undefined}
                    className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition-colors ${activeLinkIndex === index ? 'bg-violet-50 text-indigo-800' : 'text-slate-700 hover:bg-slate-50'}`}
                  >
                    <span>{item.label}</span>
                    <ArrowUpRight size={14} aria-hidden="true" />
                  </button>
                ))}
                {filteredLinks.length === 0 && (
                  <p className="px-3 py-4 text-sm text-slate-500">No pages match “{searchQuery}”.</p>
                )}
              </div>
            </div>
          </div>
        </dialog>
      )}

      {/* Framework Help Modal */}
      {showHelpModal && (
        <dialog ref={helpDialog} className="workspace-command" aria-label="Framework help" onCancel={(event) => { event.preventDefault(); setShowHelpModal(false); }} onClick={(event) => { if (event.target === event.currentTarget) setShowHelpModal(false); }}>
          <div className="bg-white border border-slate-200 rounded-xl max-w-xl w-full p-6 shadow-2xl relative">
            <button
              onClick={() => setShowHelpModal(false)}
              aria-label="Close framework help"
              className="absolute top-4 right-4 text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="flex items-center gap-2 mb-3">
              <Shield className="w-5 h-5 text-blue-700" />
              <h3 className="text-base font-bold text-slate-900">How to use DataLeakGuard</h3>
            </div>
            <div className="space-y-3 text-sm text-slate-600 leading-relaxed">
              <p>Upload a dataset, scan for possible leakage, review findings, and apply a supported repair when needed.</p>
              <p>Model tools check file integrity and compare behavior against approved tests. A passing check does not prove model accuracy or overall safety.</p>
              <p className="rounded-lg bg-slate-50 p-3">Results describe configured checks and observed evidence. Review findings before taking action.</p>
            </div>

            <div className="mt-5 pt-3 border-t border-slate-100 flex justify-end">
              <button
                onClick={() => setShowHelpModal(false)}
                className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors button-primary"
              >
                Close
              </button>
            </div>
          </div>
        </dialog>
      )}
    </>
  );
};
