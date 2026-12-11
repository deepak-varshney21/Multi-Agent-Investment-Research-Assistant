import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  FilePlus2,
  History,
  Eye,
  BarChart3,
  ShieldAlert,
  PieChart,
  Cpu,
  Network,
  Settings,
  PanelLeftClose,
  PanelLeftOpen,
  X,
  TrendingUp,
  LogOut,
  UserCheck,
} from 'lucide-react';
import { useApp } from '@/context/AppContext';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { cn } from '@/utils/cn';

export const NAV_SECTIONS = [
  {
    title: 'OVERVIEW',
    items: [
      { label: 'Dashboard', to: '/', icon: LayoutDashboard },
    ],
  },
  {
    title: 'RESEARCH',
    items: [
      { label: 'New Research', to: '/research/new', icon: FilePlus2 },
      { label: 'Research History', to: '/research/history', icon: History },
      { label: 'Watchlist', to: '/watchlist', icon: Eye },
    ],
  },
  {
    title: 'ANALYTICS',
    items: [
      { label: 'Financial Analysis', to: '/analytics/financial', icon: BarChart3 },
      { label: 'Risk Analysis', to: '/analytics/risk', icon: ShieldAlert },
      { label: 'Portfolio Analysis', to: '/analytics/portfolio', icon: PieChart },
    ],
  },
  {
    title: 'AI SYSTEM',
    items: [
      { label: 'Agent Monitoring', to: '/system/agents', icon: Cpu },
      { label: 'LLM Status', to: '/system/llm', icon: Network },
    ],
  },
  {
    title: 'SETTINGS',
    items: [
      { label: 'Settings', to: '/settings', icon: Settings },
    ],
  },
];

function SidebarItem({ item, collapsed, onNavigate }) {
  const location = useLocation();
  const Icon = item.icon;
  const isActive =
    item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.to);

  const linkEl = (
    <NavLink
      to={item.to}
      onClick={onNavigate}
      className={cn(
        'group flex items-center gap-3 rounded-md px-3 py-2 text-[13px] font-medium transition-all',
        collapsed && 'justify-center px-2',
        isActive
          ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 shadow-sm'
          : 'text-zinc-400 border border-transparent hover:bg-zinc-900/80 hover:text-zinc-100'
      )}
    >
      <Icon
        className={cn(
          'h-4 w-4 shrink-0 transition-colors',
          isActive ? 'text-emerald-400' : 'text-zinc-500 group-hover:text-zinc-200'
        )}
      />
      {!collapsed && <span className="truncate">{item.label}</span>}
    </NavLink>
  );

  if (collapsed) {
    return (
      <Tooltip delayDuration={100}>
        <TooltipTrigger asChild>{linkEl}</TooltipTrigger>
        <TooltipContent side="right" className="font-medium">
          {item.label}
        </TooltipContent>
      </Tooltip>
    );
  }

  return linkEl;
}

export function Sidebar({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}) {
  const { user, logout } = useApp();

  const sidebarBody = (isMobile = false) => {
    const isCollapsed = isMobile ? false : collapsed;

    return (
      <div className="flex h-full flex-col bg-[#0c0c0f] border-r border-zinc-800/90">
        {/* Brand Header */}
        <div
          className={cn(
            'flex h-14 items-center border-b border-zinc-800/80 px-3',
            isCollapsed ? 'justify-center' : 'justify-between px-4'
          )}
        >
          <NavLink
            to="/"
            onClick={isMobile ? onCloseMobile : undefined}
            className="flex items-center gap-2.5 overflow-hidden"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
              <TrendingUp className="h-4 w-4" />
            </div>
            {!isCollapsed && (
              <div className="flex flex-col leading-none">
                <span className="text-[12px] font-bold tracking-[0.14em] text-zinc-100">
                  THE RESEARCH DESK
                </span>
                <span className="mt-0.5 font-mono text-[10px] text-zinc-500">
                  MULTI-AGENT TERMINAL
                </span>
              </div>
            )}
          </NavLink>

          {isMobile && (
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation menu"
              className="rounded-md p-1.5 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 space-y-5 overflow-y-auto px-2.5 py-4">
          {NAV_SECTIONS.map((section) => (
            <div key={section.title} className="space-y-1">
              {!isCollapsed ? (
                <p className="px-3 pb-1 text-[10px] font-semibold tracking-widest text-zinc-500">
                  {section.title}
                </p>
              ) : (
                <div className="mx-auto my-2 h-px w-6 bg-zinc-800/80" />
              )}
              <div className="space-y-0.5">
                {section.items.map((item) => (
                  <SidebarItem
                    key={item.to}
                    item={item}
                    collapsed={isCollapsed}
                    onNavigate={isMobile ? onCloseMobile : undefined}
                  />
                ))}
              </div>
            </div>
          ))}
        </nav>

        {/* Footer User Profile & Collapse */}
        <div className="border-t border-zinc-800/80 p-2.5">
          {!isCollapsed && user && (
            <div className="mb-2.5 rounded-md border border-zinc-800/80 bg-zinc-950/70 px-3 py-2">
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 truncate text-[11px] font-semibold text-zinc-200">
                  <UserCheck className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  <span className="truncate">{user.name}</span>
                </span>
                <button
                  type="button"
                  onClick={logout}
                  title="Sign out"
                  aria-label="Sign out"
                  className="rounded p-1 text-zinc-400 hover:bg-zinc-800 hover:text-rose-400 transition-colors"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
              <p className="mt-0.5 truncate font-mono text-[10px] text-zinc-500">
                {user.email}
              </p>
            </div>
          )}

          {!isMobile && (
            <button
              type="button"
              onClick={onToggleCollapse}
              className={cn(
                'flex w-full items-center gap-2 rounded-md border border-zinc-800/80 bg-zinc-900/50 px-3 py-1.5 text-xs font-medium text-zinc-400 transition-colors hover:bg-zinc-800 hover:text-zinc-100',
                isCollapsed && 'justify-center px-0'
              )}
              aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {isCollapsed ? (
                <PanelLeftOpen className="h-4 w-4" />
              ) : (
                <>
                  <PanelLeftClose className="h-4 w-4" />
                  <span>Collapse Sidebar</span>
                </>
              )}
            </button>
          )}
        </div>
      </div>
    );
  };

  return (
    <>
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          'hidden lg:block shrink-0 transition-all duration-200',
          collapsed ? 'w-[68px]' : 'w-64'
        )}
      >
        <div className="sticky top-0 h-screen">{sidebarBody(false)}</div>
      </aside>

      {/* Mobile Drawer Overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 h-full w-64 shrink-0">
            {sidebarBody(true)}
          </aside>
        </div>
      )}
    </>
  );
}
