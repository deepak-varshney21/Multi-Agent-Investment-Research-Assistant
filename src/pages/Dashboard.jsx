import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileText,
  Building2,
  Bot,
  Eye,
  FilePlus2,
  ArrowRight,
  Server,
  ArrowUpRight,
  ArrowDownRight,
} from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { StatusBadge } from '@/components/common/StatusBadge';
import { LoadingState } from '@/components/common/LoadingState';
import { EmptyState } from '@/components/common/EmptyState';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { useApp } from '@/context/AppContext';
import { formatCurrency, formatPercent } from '@/utils/formatters';
import apiService from '@/services/api';

export default function Dashboard() {
  const navigate = useNavigate();
  const { user, settings } = useApp();

  const [loading, setLoading] = useState(true);
  const [summary, setSummary] = useState(null);
  const [watchlist, setWatchlist] = useState([]);
  const [systemTelemetry, setSystemTelemetry] = useState({
    online: false,
    llmStatus: null,
  });

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      apiService.getDashboardSummary().catch(() => null),
      apiService.getWatchlist(true).catch(() => ({ items: [] })),
      apiService.getHealth().catch(() => null),
      apiService.getLlmStatus(false).catch(() => null),
    ])
      .then(([dashRes, watchRes, healthRes, llmRes]) => {
        if (!active) return;
        setSummary(dashRes);
        setWatchlist(watchRes?.items || []);
        setSystemTelemetry({
          online: healthRes?.status === 'healthy',
          llmStatus: llmRes,
        });
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const stats = [
    {
      label: 'Total Research Reports',
      value: String(summary?.total_reports ?? 0),
      delta: 'PostgreSQL',
      trend: 'up',
      subtext: 'Persisted private reports',
      icon: FileText,
    },
    {
      label: 'Companies Analyzed',
      value: String(summary?.companies_analyzed ?? 0),
      delta: 'Unique Tickers',
      trend: 'up',
      subtext: 'Across your research history',
      icon: Building2,
    },
    {
      label: 'AI Agent Pipeline',
      value: '7 Agents',
      delta: 'LangGraph DAG',
      trend: 'neutral',
      subtext: 'Parallel + conditional flow',
      icon: Bot,
    },
    {
      label: 'Watchlist Companies',
      value: String(summary?.watchlist_count ?? watchlist.length),
      delta: `${watchlist.filter((w) => (w.change_pct ?? 0) >= 0).length} Advancing`,
      trend: 'up',
      subtext: 'Live Yahoo Finance quotes',
      icon: Eye,
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.name || settings.analystName}`}
        description={`Production investment intelligence workspace (${settings.deskName}).`}
        actions={
          <Button onClick={() => navigate('/research/new')} className="gap-2">
            <FilePlus2 className="h-4 w-4" />
            New Research
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat) => (
          <StatCard key={stat.label} {...stat} />
        ))}
      </div>

      {/* Live Backend & LLM System Status Strip */}
      <Card className="border-zinc-800/90 bg-[#111115]">
        <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-zinc-800 bg-zinc-900 text-emerald-400">
              <Server className="h-4 w-4" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-zinc-100">
                  Production Backend & Centralized LLM Status
                </span>
                <StatusBadge status={systemTelemetry.online ? 'healthy' : 'offline'} />
              </div>
              <p className="mt-0.5 font-mono text-[11px] text-zinc-400">
                {systemTelemetry.online
                  ? `Primary: ${systemTelemetry.llmStatus?.primary_provider?.toUpperCase()} • Fallback: ${systemTelemetry.llmStatus?.fallback_chain?.join(' → ')} • Requests: ${systemTelemetry.llmStatus?.statistics?.successful_requests ?? 0} OK / ${systemTelemetry.llmStatus?.statistics?.failed_requests ?? 0} Failed`
                  : 'Backend service currently unreachable'}
              </p>
            </div>
          </div>

          <Button
            variant="outline"
            size="sm"
            className="shrink-0 text-xs"
            onClick={() => navigate('/system/llm')}
          >
            LLM Monitor <ArrowRight className="ml-1 h-3.5 w-3.5" />
          </Button>
        </CardContent>
      </Card>

      {loading ? (
        <LoadingState label="Loading your persisted research & watchlist..." rows={4} />
      ) : (
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
          {/* Recent Research Reports from DB */}
          <Card className="xl:col-span-7 border-zinc-800/90 bg-[#111115]">
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <div>
                <CardTitle>Recent Research Reports</CardTitle>
                <CardDescription>Your latest persisted multi-agent runs</CardDescription>
              </div>
              <Button
                variant="ghost"
                size="sm"
                className="h-7 text-xs"
                onClick={() => navigate('/research/history')}
              >
                View All
              </Button>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {(summary?.recent_research || []).length === 0 ? (
                <EmptyState
                  title="No research reports yet"
                  description="Start your first multi-agent equity analysis to populate your private repository."
                  action={
                    <Button size="sm" onClick={() => navigate('/research/new')}>
                      Start New Research
                    </Button>
                  }
                />
              ) : (
                summary.recent_research.map((rpt) => (
                  <div
                    key={rpt.research_id}
                    onClick={() => navigate(`/research/report/${rpt.research_id}`)}
                    className="flex cursor-pointer items-center justify-between gap-3 rounded-md border border-zinc-800/80 bg-zinc-950/60 px-3.5 py-2.5 transition-colors hover:border-zinc-700 hover:bg-zinc-900/60"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-emerald-400">
                          {rpt.ticker}
                        </span>
                        <p className="truncate text-xs font-semibold text-zinc-100">
                          {rpt.company_name}
                        </p>
                      </div>
                      <p className="mt-1 truncate text-[11px] text-zinc-400">
                        {(rpt.research_type || '').replace(/_/g, ' ')} •{' '}
                        {(rpt.created_at || '').slice(0, 10)}
                      </p>
                    </div>
                    <StatusBadge status={rpt.status} />
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          {/* Watchlist Preview from DB */}
          <Card className="xl:col-span-5 border-zinc-800/90 bg-[#111115]">
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <div>
                <CardTitle>Watchlist Preview</CardTitle>
                <CardDescription>Tracked coverage & live daily move</CardDescription>
              </div>
              <Button
                variant="ghost"
                size="sm"
                className="h-7 text-xs"
                onClick={() => navigate('/watchlist')}
              >
                Manage
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {watchlist.length === 0 ? (
                <EmptyState
                  title="Watchlist empty"
                  description="Add tickers on the Watchlist page to track live prices."
                  action={
                    <Button size="sm" variant="outline" onClick={() => navigate('/watchlist')}>
                      Open Watchlist
                    </Button>
                  }
                />
              ) : (
                watchlist.slice(0, 5).map((item) => {
                  const isUp = (item.change_pct ?? 0) >= 0;
                  return (
                    <div
                      key={item.ticker_symbol}
                      className="flex items-center justify-between rounded-md border border-zinc-800/70 bg-zinc-950/60 px-3 py-2"
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-bold text-zinc-100">
                            {item.ticker_symbol}
                          </span>
                          <span className="truncate text-[11px] text-zinc-400">
                            {item.company_name}
                          </span>
                        </div>
                      </div>
                      <div className="text-right font-mono tabular-nums">
                        <p className="text-xs font-semibold text-zinc-100">
                          {item.current_price != null ? formatCurrency(item.current_price) : '—'}
                        </p>
                        {item.change_pct != null && (
                          <p
                            className={`inline-flex items-center gap-0.5 text-[11px] ${
                              isUp ? 'text-emerald-400' : 'text-rose-400'
                            }`}
                          >
                            {isUp ? (
                              <ArrowUpRight className="h-3 w-3" />
                            ) : (
                              <ArrowDownRight className="h-3 w-3" />
                            )}
                            {formatPercent(item.change_pct)}
                          </p>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
