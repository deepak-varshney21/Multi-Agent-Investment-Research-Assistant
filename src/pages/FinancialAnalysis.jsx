import React, { useState, useEffect, useCallback } from 'react';
import { Percent, TrendingUp, Scale, DollarSign, Search } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  ComposedChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
} from 'recharts';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { ChartCard } from '@/components/common/ChartCard';
import { ChartTooltip } from '@/components/common/ChartTooltip';
import { LoadingState } from '@/components/common/LoadingState';
import { EmptyState } from '@/components/common/EmptyState';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { cn } from '@/utils/cn';
import apiService from '@/services/api';

const QUICK_TICKERS = ['NVDA', 'MSFT', 'AAPL', 'GOOGL', 'AMZN'];

export default function FinancialAnalysis() {
  const [tickerInput, setTickerInput] = useState('NVDA');
  const [activeTicker, setActiveTicker] = useState('NVDA');
  const [basis, setBasis] = useState('annual');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadFinancials = useCallback(async (sym, b) => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiService.getCompanyFinancials(sym, b);
      setData(res);
    } catch (err) {
      setError(err.message || `Unable to load financial statements for ${sym}.`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFinancials(activeTicker, basis);
  }, [activeTicker, basis, loadFinancials]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const clean = tickerInput.trim().toUpperCase();
    if (clean) setActiveTicker(clean);
  };

  const metrics = data?.metrics || {};
  const revMap = metrics.revenue || {};
  const niMap = metrics.net_income || {};
  const epsMap = metrics.eps || {};

  const periods = Array.from(
    new Set([...Object.keys(revMap), ...Object.keys(niMap), ...Object.keys(epsMap)])
  ).sort();

  const chartSeries = periods.map((p) => ({
    period: p,
    revenueB: revMap[p] != null ? Number((revMap[p] / 1e9).toFixed(2)) : null,
    netIncomeB: niMap[p] != null ? Number((niMap[p] / 1e9).toFixed(2)) : null,
    eps: epsMap[p] != null ? Number(epsMap[p].toFixed(2)) : null,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Financial Statement Analysis"
        description={`Live deterministic Python & Pandas statement ratios for ${
          data?.company_name || activeTicker
        } (${activeTicker}) via Yahoo Finance.`}
        actions={
          <div className="flex flex-wrap items-center gap-2.5">
            <form onSubmit={handleSubmit} className="flex items-center gap-1.5">
              <Input
                value={tickerInput}
                onChange={(e) => setTickerInput(e.target.value.toUpperCase())}
                placeholder="Ticker"
                className="h-9 w-28 font-mono uppercase"
              />
              <Button type="submit" size="sm" variant="outline">
                <Search className="h-3.5 w-3.5" /> Load
              </Button>
            </form>

            <div className="inline-flex rounded-md border border-zinc-800 bg-zinc-950 p-0.5">
              {['annual', 'quarterly'].map((b) => (
                <button
                  key={b}
                  type="button"
                  onClick={() => setBasis(b)}
                  className={cn(
                    'rounded px-3 py-1 font-mono text-xs capitalize transition-colors',
                    basis === b
                      ? 'bg-emerald-600 text-white'
                      : 'text-zinc-400 hover:text-zinc-100'
                  )}
                >
                  {b}
                </button>
              ))}
            </div>
          </div>
        }
      />

      <div className="flex flex-wrap gap-1.5">
        {QUICK_TICKERS.map((sym) => (
          <button
            key={sym}
            type="button"
            onClick={() => {
              setTickerInput(sym);
              setActiveTicker(sym);
            }}
            className={cn(
              'rounded border px-2.5 py-1 font-mono text-xs transition-colors',
              activeTicker === sym
                ? 'border-emerald-500/50 bg-emerald-500/10 text-emerald-400'
                : 'border-zinc-800 bg-zinc-950 text-zinc-400 hover:text-zinc-100'
            )}
          >
            {sym}
          </button>
        ))}
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingState label={`Computing financial metrics for ${activeTicker}...`} rows={5} />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Net Profit Margin"
              value={metrics.profit_margin != null ? `${metrics.profit_margin}%` : 'Unavailable'}
              delta={metrics.financial_health || 'N/A'}
              trend="neutral"
              subtext={metrics.data_period || 'Statement period'}
              icon={Percent}
            />
            <StatCard
              label="Return on Equity (ROE)"
              value={metrics.roe != null ? `${metrics.roe}%` : 'Unavailable'}
              delta={metrics.roa != null ? `ROA ${metrics.roa}%` : 'ROA N/A'}
              trend="neutral"
              subtext="Average equity denominator"
              icon={TrendingUp}
            />
            <StatCard
              label="Debt-to-Equity"
              value={metrics.debt_to_equity != null ? `${metrics.debt_to_equity}x` : 'Unavailable'}
              delta={metrics.currency || 'USD'}
              trend="neutral"
              subtext="Total Debt / Stockholders Equity"
              icon={Scale}
            />
            <StatCard
              label="Revenue Growth (YoY)"
              value={metrics.revenue_growth != null ? `${metrics.revenue_growth}%` : 'Unavailable'}
              delta={
                metrics.net_profit_growth != null
                  ? `NI ${metrics.net_profit_growth}%`
                  : 'NI Growth N/A'
              }
              trend={
                metrics.revenue_growth == null
                  ? 'neutral'
                  : metrics.revenue_growth >= 0
                  ? 'up'
                  : 'down'
              }
              subtext={data?.sector || 'Equities'}
              icon={DollarSign}
            />
          </div>

          {chartSeries.length === 0 ? (
            <EmptyState
              title={`No ${basis} statement series available for ${activeTicker}`}
              description="Yahoo Finance did not return multi-period income statement figures for this ticker."
            />
          ) : (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <ChartCard
                title={`Revenue & Net Income (${metrics.currency || 'USD'} Billions)`}
                description={metrics.data_period}
              >
                <div className="h-[270px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartSeries} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                      <CartesianGrid stroke="#27272a" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="period" stroke="#71717a" fontSize={11} />
                      <YAxis stroke="#71717a" fontSize={11} tickFormatter={(v) => `$${v}B`} />
                      <RechartsTooltip content={<ChartTooltip valueFormatter={(v) => `$${v}B`} />} />
                      <Bar dataKey="revenueB" name="Revenue" fill="#10b981" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="netIncomeB" name="Net Income" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>

              <ChartCard
                title={`Diluted EPS Progression (${metrics.currency || 'USD'})`}
                description="Historical reported per-share earnings"
              >
                <div className="h-[270px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart
                      data={chartSeries}
                      margin={{ top: 8, right: 8, left: -12, bottom: 0 }}
                    >
                      <defs>
                        <linearGradient id="liveEpsGrad" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#6366f1" stopOpacity={0.28} />
                          <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid stroke="#27272a" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="period" stroke="#71717a" fontSize={11} />
                      <YAxis stroke="#71717a" fontSize={11} tickFormatter={(v) => `$${v}`} />
                      <RechartsTooltip
                        content={<ChartTooltip valueFormatter={(v) => `$${Number(v).toFixed(2)}`} />}
                      />
                      <Area
                        type="monotone"
                        dataKey="eps"
                        name="Diluted EPS"
                        stroke="#6366f1"
                        strokeWidth={2}
                        fill="url(#liveEpsGrad)"
                      />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          )}
        </>
      )}
    </div>
  );
}
