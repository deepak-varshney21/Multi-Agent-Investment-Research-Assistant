import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Menu, FilePlus2, Activity, Sparkles, LogOut } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useApp } from '@/context/AppContext';
import apiService from '@/services/api';
import { NAV_SECTIONS } from './Sidebar';

function resolveCurrentRouteTitle(pathname) {
  for (const section of NAV_SECTIONS) {
    for (const item of section.items) {
      if (item.to === '/' && pathname === '/') {
        return { section: section.title, title: item.label };
      }
      if (item.to !== '/' && pathname.startsWith(item.to)) {
        return { section: section.title, title: item.label };
      }
    }
  }
  return { section: 'WORKSPACE', title: 'The Research Desk' };
}

export function Navbar({ onOpenMobileMenu }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { settings, agents, user, logout } = useApp();
  const routeInfo = resolveCurrentRouteTitle(location.pathname);
  const [backendStatus, setBackendStatus] = useState({ online: false, primary: null });

  useEffect(() => {
    let mounted = true;
    apiService
      .getHealth()
      .then((res) => {
        if (mounted) {
          setBackendStatus({
            online: res?.status === 'healthy',
            configured: res?.llm_configured_providers ?? 0,
          });
        }
      })
      .catch(() => {
        if (mounted) {
          setBackendStatus({ online: false, configured: 0 });
        }
      });
    return () => {
      mounted = false;
    };
  }, []);

  const runningCount = agents.filter((a) => a.status === 'Running').length;

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-zinc-800/90 bg-[#09090b]/90 px-4 backdrop-blur-md sm:px-6">
      {/* Left: Mobile Menu + Breadcrumb */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-zinc-800 bg-zinc-900 text-zinc-300 hover:bg-zinc-800 hover:text-white lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>

        <div className="flex items-center gap-2 text-xs">
          <span className="hidden font-mono text-[10px] tracking-wider text-zinc-500 sm:inline">
            {routeInfo.section}
          </span>
          <span className="hidden text-zinc-700 sm:inline">/</span>
          <span className="font-medium text-zinc-200">{routeInfo.title}</span>
        </div>
      </div>

      {/* Right: Live Demo Indicators + Quick Action */}
      <div className="flex items-center gap-2.5 sm:gap-3">
        <button
          type="button"
          onClick={() => navigate('/system/agents')}
          className="hidden sm:inline-flex items-center gap-2 rounded-md border border-zinc-800 bg-zinc-900/80 px-2.5 py-1 text-[11px] text-zinc-300 hover:border-zinc-700 transition-colors"
        >
          <Activity className="h-3.5 w-3.5 text-emerald-400" />
          <span className="font-mono tabular-nums">
            {runningCount > 0 ? `${runningCount} Agents Running` : '7 Agents Ready'}
          </span>
        </button>

        <button
          type="button"
          onClick={() => navigate('/system/llm')}
          className="hidden md:inline-flex items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900/80 px-2.5 py-1 text-[11px] text-zinc-300 hover:border-zinc-700 transition-colors"
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              backendStatus.online ? 'bg-emerald-400' : 'bg-amber-400'
            }`}
          />
          <Sparkles className="h-3 w-3 text-sky-400" />
          <span className="text-zinc-400">API:</span>
          <span className="font-medium text-zinc-200">
            {backendStatus.online
              ? `Online (${backendStatus.configured} LLMs)`
              : settings.preferredProvider}
          </span>
        </button>

        {user && (
          <Button
            variant="ghost"
            size="sm"
            onClick={logout}
            className="hidden sm:inline-flex h-8 px-2.5 text-xs text-zinc-400 hover:text-rose-400"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span className="hidden xl:inline">Sign Out</span>
          </Button>
        )}

        <Button
          size="sm"
          onClick={() => navigate('/research/new')}
          className="h-8 px-3 text-xs font-medium"
        >
          <FilePlus2 className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">New Research</span>
        </Button>
      </div>
    </header>
  );
}
