import React, { useEffect, useRef, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import {
  LayoutDashboard,
  TrendingUp,
  Boxes,
  Warehouse,
  Truck,
  Users,
  ShieldAlert,
  Sparkles,
  FileBarChart2,
  Settings,
  Search,
  Bell,
  Sun,
  Moon,
  ChevronLeft,
  ChevronRight,
  Building2,
  Calendar,
  LogOut,
  Menu,
  X,
  CheckCheck,
} from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { useTheme } from '@/hooks/useTheme';
import { apiFetch } from '@/services/api';
import { Badge } from '@/components/ui/Primitives';
import { EASE_ENTERPRISE } from '@/components/ui/Motion';
import { cn } from '@/utils/format';

interface SearchResult {
  type: string;
  title: string;
  subtitle: string;
  path: string;
}

interface NotificationItem {
  id: number;
  title: string;
  message: string;
  severity: string;
  module: string;
  is_read: boolean;
  created_at: string;
}

interface OrgItem {
  id: number;
  code: string;
  name: string;
  active: boolean;
}

const NAV_GROUPS = [
  {
    title: 'Operations',
    items: [
      { to: '/', label: 'Overview', icon: LayoutDashboard },
      { to: '/forecasting', label: 'Demand Forecasting', icon: TrendingUp },
      { to: '/inventory', label: 'Inventory', icon: Boxes },
    ],
  },
  {
    title: 'Network & Logistics',
    items: [
      { to: '/warehouses', label: 'Warehouses', icon: Warehouse },
      { to: '/suppliers', label: 'Suppliers', icon: Users },
      { to: '/transportation', label: 'Transportation', icon: Truck },
    ],
  },
  {
    title: 'Intelligence & Admin',
    items: [
      { to: '/risk-monitoring', label: 'Risk Monitoring', icon: ShieldAlert },
      { to: '/insights', label: 'AI Insights', icon: Sparkles },
      { to: '/reports', label: 'Reports', icon: FileBarChart2 },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

const ALL_NAV_ITEMS = NAV_GROUPS.flatMap((g) => g.items);

export const AppShell: React.FC<{
  dateRangeDays: number;
  onDateRangeChange: (days: number) => void;
}> = ({ dateRangeDays, onDateRangeChange }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const reduced = useReducedMotion();
  const navigate = useNavigate();
  const location = useLocation();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [searchOpen, setSearchOpen] = useState(false);
  const searchRef = useRef<HTMLDivElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);

  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const notifRef = useRef<HTMLDivElement>(null);

  const [orgs, setOrgs] = useState<OrgItem[]>([]);
  const [selectedOrgCode, setSelectedOrgCode] = useState(user?.organization_code || 'NEXUS-IN');
  const [profileOpen, setProfileOpen] = useState(false);
  const profileRef = useRef<HTMLDivElement>(null);

  const loadNotifications = async () => {
    try {
      const data = await apiFetch<{ unread_count: number; items: NotificationItem[] }>('/notifications');
      setNotifications(data.items);
      setUnreadCount(data.unread_count);
    } catch {
      // ignore transient errors
    }
  };

  useEffect(() => {
    loadNotifications();
    apiFetch<OrgItem[]>('/auth/organizations')
      .then((list) => setOrgs(list))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === '/' && document.activeElement?.tagName !== 'INPUT' && document.activeElement?.tagName !== 'TEXTAREA') {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  useEffect(() => {
    const handleOutside = (e: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) setSearchOpen(false);
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) setNotifOpen(false);
      if (profileRef.current && !profileRef.current.contains(e.target as Node)) setProfileOpen(false);
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  useEffect(() => {
    const trimmed = searchQuery.trim();
    if (!trimmed) {
      setSearchResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await apiFetch<{ results: SearchResult[] }>(`/dashboard/search?q=${encodeURIComponent(trimmed)}`);
        setSearchResults(res.results);
        setSearchOpen(true);
      } catch {
        setSearchResults([]);
      }
    }, 200);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const markNotificationRead = async (id: number) => {
    await apiFetch(`/notifications/${id}/read`, { method: 'PATCH' });
    loadNotifications();
  };

  const markAllRead = async () => {
    await apiFetch('/notifications/mark-all-read', { method: 'POST' });
    loadNotifications();
  };

  const currentNav = ALL_NAV_ITEMS.find((n) => n.to === location.pathname) || ALL_NAV_ITEMS[0];

  const SidebarContent = (
    <div className="flex h-full flex-col select-none">
      <div className="flex h-14 items-center justify-between border-b border-nexus-border px-3.5">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-blue-600 text-[11px] font-bold tracking-tight text-white">
            NX
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="text-xs font-semibold tracking-wide text-nexus-text">NEXUS SCM</div>
              <div className="text-[10px] text-nexus-muted">Supply Chain OS</div>
            </div>
          )}
        </div>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="hidden lg:inline-flex rounded p-1 text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text"
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden rounded p-1 text-nexus-muted hover:bg-nexus-elevated"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-4 overflow-y-auto px-2.5 py-3.5">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            {!collapsed && (
              <div className="mb-1 px-2.5 text-[10px] font-semibold uppercase tracking-wider text-nexus-muted/75">
                {group.title}
              </div>
            )}
            <div className="space-y-0.5">
              {group.items.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  title={collapsed ? label : undefined}
                  className={({ isActive }) =>
                    cn(
                      'relative flex items-center gap-2.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors',
                      isActive
                        ? 'bg-blue-600/10 text-blue-500 dark:text-blue-400'
                        : 'text-nexus-muted hover:bg-nexus-elevated/70 hover:text-nexus-text'
                    )
                  }
                >
                  {({ isActive }) => (
                    <>
                      {isActive && (
                        <motion.span
                          layoutId="sidebar-active-pill"
                          transition={reduced ? { duration: 0 } : { type: 'spring', stiffness: 450, damping: 36 }}
                          className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-r bg-blue-500"
                        />
                      )}
                      <Icon className="h-4 w-4 shrink-0" />
                      {!collapsed && <span className="truncate">{label}</span>}
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-nexus-border p-3">
        {!collapsed ? (
          <div className="rounded-md border border-nexus-border bg-nexus-bg/70 px-2.5 py-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-teal-500 dark:text-teal-400">
                DEMO DATA
              </span>
              <span className="h-1.5 w-1.5 rounded-full bg-teal-400" />
            </div>
            <p className="mt-0.5 text-[11px] text-nexus-muted truncate">Indian Logistics Network</p>
          </div>
        ) : (
          <div className="flex justify-center" title="Demo Environment Active">
            <span className="h-2 w-2 rounded-full bg-teal-400" />
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-nexus-bg text-nexus-text">
      <motion.aside
        animate={{ width: collapsed ? 62 : 228 }}
        transition={{ duration: 0.16, ease: 'easeInOut' }}
        className="hidden lg:block shrink-0 border-r border-nexus-border bg-nexus-sidebar"
      >
        <div className="sticky top-0 h-screen">{SidebarContent}</div>
      </motion.aside>

      <AnimatePresence>
        {mobileOpen && (
          <div className="fixed inset-0 z-50 lg:hidden">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              className="fixed inset-0 bg-slate-950/70"
            />
            <motion.aside
              initial={{ x: -240 }}
              animate={{ x: 0 }}
              exit={{ x: -240 }}
              transition={{ duration: 0.16 }}
              className="fixed inset-y-0 left-0 w-60 border-r border-nexus-border bg-nexus-sidebar"
            >
              {SidebarContent}
            </motion.aside>
          </div>
        )}
      </AnimatePresence>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-nexus-border bg-nexus-sidebar/95 px-4 sm:px-6 backdrop-blur-sm">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-md p-1.5 text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-nexus-muted">
              <span className="font-medium text-nexus-text">{currentNav.label}</span>
              <span className="text-nexus-border">/</span>
              <span className="font-mono text-[11px] truncate">{selectedOrgCode}</span>
            </div>

            <div ref={searchRef} className="relative ml-1 w-48 sm:w-72">
              <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-nexus-muted" />
              <input
                ref={searchInputRef}
                type="text"
                value={searchQuery}
                onFocus={() => searchResults.length > 0 && setSearchOpen(true)}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search SKU, hub, supplier..."
                className="h-8 w-full rounded-md border border-nexus-border bg-nexus-bg pl-8 pr-7 text-xs text-nexus-text placeholder:text-nexus-muted focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30"
              />
              <kbd className="pointer-events-none absolute right-2 top-1.5 hidden sm:inline-flex h-5 items-center rounded border border-nexus-border bg-nexus-card px-1.5 font-mono text-[10px] text-nexus-muted">
                /
              </kbd>
              <AnimatePresence>
                {searchOpen && searchResults.length > 0 && (
                  <motion.div
                    initial={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.985 }}
                    animate={reduced ? { opacity: 1 } : { opacity: 1, y: 0, scale: 1 }}
                    exit={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.985 }}
                    transition={{ duration: 0.12, ease: EASE_ENTERPRISE }}
                    className="absolute left-0 right-0 top-9 z-40 rounded-md border border-nexus-border bg-nexus-card py-1 shadow-xl"
                  >
                    {searchResults.map((item, idx) => (
                      <button
                        key={idx}
                        onClick={() => {
                          setSearchOpen(false);
                          setSearchQuery('');
                          navigate(item.path);
                        }}
                        className="flex w-full items-center justify-between px-3 py-2 text-left hover:bg-nexus-elevated/70"
                      >
                        <div className="min-w-0">
                          <div className="truncate text-xs font-medium text-nexus-text">{item.title}</div>
                          <div className="truncate text-[11px] text-nexus-muted">{item.subtitle}</div>
                        </div>
                        <Badge tone="blue" className="ml-2 shrink-0">
                          {item.type}
                        </Badge>
                      </button>
                    ))}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <div className="hidden md:flex h-8 items-center gap-1.5 rounded-md border border-nexus-border bg-nexus-bg px-2.5">
              <Building2 className="h-3.5 w-3.5 text-nexus-muted" />
              <select
                value={selectedOrgCode}
                onChange={(e) => setSelectedOrgCode(e.target.value)}
                className="bg-transparent text-xs font-medium text-nexus-text focus:outline-none"
                aria-label="Organization Selector"
              >
                {orgs.length > 0 ? (
                  orgs.map((o) => (
                    <option key={o.id} value={o.code} className="bg-nexus-card text-nexus-text">
                      {o.code}
                    </option>
                  ))
                ) : (
                  <option value="NEXUS-IN">NEXUS-IN</option>
                )}
              </select>
            </div>

            <div className="hidden sm:flex h-8 items-center gap-1.5 rounded-md border border-nexus-border bg-nexus-bg px-2.5">
              <Calendar className="h-3.5 w-3.5 text-nexus-muted" />
              <select
                value={dateRangeDays}
                onChange={(e) => onDateRangeChange(Number(e.target.value))}
                className="bg-transparent text-xs text-nexus-text focus:outline-none"
                aria-label="Date Range"
              >
                <option value={30} className="bg-nexus-card">Last 30 Days</option>
                <option value={90} className="bg-nexus-card">Last 90 Days</option>
                <option value={180} className="bg-nexus-card">Last 180 Days</option>
              </select>
            </div>

            <button
              onClick={toggleTheme}
              className="flex h-8 w-8 items-center justify-center rounded-md border border-nexus-border bg-nexus-bg text-nexus-muted hover:text-nexus-text"
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
            >
              {theme === 'dark' ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            </button>

            <div ref={notifRef} className="relative">
              <button
                onClick={() => setNotifOpen((o) => !o)}
                className="relative flex h-8 w-8 items-center justify-center rounded-md border border-nexus-border bg-nexus-bg text-nexus-muted hover:text-nexus-text"
                aria-label="Notifications"
              >
                <Bell className="h-3.5 w-3.5" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-blue-600 px-1 text-[10px] font-semibold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>
              <AnimatePresence>
                {notifOpen && (
                  <motion.div
                    initial={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.985 }}
                    animate={reduced ? { opacity: 1 } : { opacity: 1, y: 0, scale: 1 }}
                    exit={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.985 }}
                    transition={{ duration: 0.12, ease: EASE_ENTERPRISE }}
                    className="absolute right-0 top-10 z-40 w-80 rounded-md border border-nexus-border bg-nexus-card shadow-xl"
                  >
                    <div className="flex items-center justify-between border-b border-nexus-border px-3.5 py-2.5">
                      <span className="text-xs font-semibold">Notifications</span>
                      <button
                        onClick={markAllRead}
                        className="inline-flex items-center gap-1 text-[11px] text-blue-500 hover:text-blue-400"
                      >
                        <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                      </button>
                    </div>
                    <div className="max-h-72 divide-y divide-nexus-border overflow-y-auto">
                      {notifications.length === 0 ? (
                        <div className="px-4 py-6 text-center text-xs text-nexus-muted">No notifications</div>
                      ) : (
                        notifications.map((n) => (
                          <div
                            key={n.id}
                            onClick={() => !n.is_read && markNotificationRead(n.id)}
                            className={cn(
                              'cursor-pointer px-3.5 py-2.5 hover:bg-nexus-elevated/60',
                              !n.is_read && 'bg-blue-500/5'
                            )}
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-xs font-medium text-nexus-text">{n.title}</span>
                              {!n.is_read && <span className="h-1.5 w-1.5 rounded-full bg-blue-500 shrink-0" />}
                            </div>
                            <p className="mt-0.5 text-[11px] text-nexus-muted">{n.message}</p>
                            <div className="mt-1 flex items-center justify-between text-[10px] text-nexus-muted">
                              <span>{n.module}</span>
                              <span>{n.created_at}</span>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            <div ref={profileRef} className="relative">
              <button
                onClick={() => setProfileOpen((o) => !o)}
                className="flex h-8 items-center gap-2 rounded-md border border-nexus-border bg-nexus-bg px-2 text-left hover:bg-nexus-elevated"
              >
                <div className="flex h-5 w-5 items-center justify-center rounded bg-blue-600/20 text-[10px] font-semibold text-blue-500">
                  {user?.full_name?.slice(0, 2).toUpperCase() || 'AM'}
                </div>
                <div className="hidden md:block leading-none">
                  <div className="text-[11px] font-medium text-nexus-text">{user?.full_name}</div>
                  <div className="mt-0.5 text-[10px] text-nexus-muted capitalize">{user?.role}</div>
                </div>
              </button>
              <AnimatePresence>
                {profileOpen && (
                  <motion.div
                    initial={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.985 }}
                    animate={reduced ? { opacity: 1 } : { opacity: 1, y: 0, scale: 1 }}
                    exit={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.985 }}
                    transition={{ duration: 0.12, ease: EASE_ENTERPRISE }}
                    className="absolute right-0 top-10 z-40 w-56 rounded-md border border-nexus-border bg-nexus-card py-1 shadow-xl"
                  >
                    <div className="border-b border-nexus-border px-3 py-2">
                      <div className="text-xs font-medium">{user?.full_name}</div>
                      <div className="text-[11px] text-nexus-muted truncate">{user?.email}</div>
                    </div>
                    <button
                      onClick={() => {
                        setProfileOpen(false);
                        navigate('/settings');
                      }}
                      className="flex w-full items-center gap-2 px-3 py-2 text-xs text-nexus-text hover:bg-nexus-elevated"
                    >
                      <Settings className="h-3.5 w-3.5 text-nexus-muted" /> Profile & Settings
                    </button>
                    <button
                      onClick={logout}
                      className="flex w-full items-center gap-2 px-3 py-2 text-xs text-rose-500 hover:bg-nexus-elevated"
                    >
                      <LogOut className="h-3.5 w-3.5" /> Sign Out
                    </button>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1600px] flex-1 p-4 sm:p-6">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 5 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.14 }}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
};
