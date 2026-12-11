import React, { useState, useEffect, useCallback } from 'react';
import { Wallet, TrendingUp, Activity, Plus, Trash2, Play, Loader2 } from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
} from 'recharts';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { ChartCard } from '@/components/common/ChartCard';
import { ChartTooltip } from '@/components/common/ChartTooltip';
import { DataTable } from '@/components/common/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { EmptyState } from '@/components/common/EmptyState';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { formatCurrency, formatPercent } from '@/utils/formatters';
import apiService from '@/services/api';

const COLORS = ['#10b981', '#38bdf8', '#6366f1', '#f59e0b', '#a855f7', '#71717a'];

export default function PortfolioAnalysis() {
  const [holdings, setHoldings] = useState([
    { ticker: 'NVDA', quantity: '10', average_price: '120' },
    { ticker: 'MSFT', quantity: '5', average_price: '400' },
    { ticker: 'AAPL', quantity: '8', average_price: '190' },
  ]);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const runAnalysis = useCallback(async (items) => {
    const valid = items
      .filter((h) => h.ticker.trim() && Number(h.quantity) > 0 && Number(h.average_price) > 0)
      .map((h) => ({
        ticker: h.ticker.trim().toUpperCase(),
        quantity: Number(h.quantity),
        average_price: Number(h.average_price),
      }));

    if (valid.length === 0) {
      setResult(null);
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const res = await apiService.analyzePortfolio(valid);
      setResult(res);
    } catch (err) {
      setError(err.message || 'Unable to analyze portfolio.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    runAnalysis(holdings);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const sectorData = Object.entries(result?.sector_concentration || {}).map(([sector, weight], idx) => ({
    sector,
    weight,
    color: COLORS[idx % COLORS.length],
  }));

  const allocationData = Object.entries(result?.asset_allocation || {}).map(([name, value], idx) => ({
    name,
    value,
    color: COLORS[idx % COLORS.length],
  }));

  const columns = [
    {
      key: 'ticker',
      label: 'Ticker',
      render: (r) => (
        <span className="rounded border border-zinc-800 bg-zinc-900 px-2 py-0.5 font-mono text-xs font-semibold text-emerald-400">
          {r.ticker}
        </span>
      ),
    },
    {
      key: 'company_name',
      label: 'Position',
      render: (r) => (
        <div>
          <p className="font-medium text-zinc-100">{r.company_name}</p>
          <p className="text-[11px] text-zinc-500">{r.sector}</p>
        </div>
      ),
    },
    {
      key: 'quantity',
      label: 'Shares',
      align: 'right',
      render: (r) => <span className="font-mono text-xs tabular-nums">{r.quantity}</span>,
    },
    {
      key: 'current_price',
      label: 'Live Price',
      align: 'right',
      render: (r) => (
        <span className="font-mono text-xs tabular-nums">
          {r.current_price != null ? formatCurrency(r.current_price) : '—'}
        </span>
      ),
    },
    {
      key: 'market_value',
      label: 'Market Value',
      align: 'right',
      render: (r) => (
        <span className="font-mono text-xs font-semibold tabular-nums">
          {r.market_value != null ? formatCurrency(r.market_value) : '—'}
        </span>
      ),
    },
    {
      key: 'weight_pct',
      label: 'Weight',
      align: 'right',
      render: (r) => (
        <span className="font-mono text-xs tabular-nums">
          {r.weight_pct != null ? `${r.weight_pct}%` : '—'}
        </span>
      ),
    },
    {
      key: 'unrealized_return_pct',
      label: 'Unrealized Return',
      align: 'right',
      render: (r) => {
        if (r.unrealized_return_pct == null) return '—';
        return (
          <span
            className={`font-mono text-xs font-semibold tabular-nums ${
              r.unrealized_return_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            {formatPercent(r.unrealized_return_pct)}
          </span>
        );
      },
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Portfolio Analytics & Attribution"
        description="Live Python, Pandas & NumPy portfolio weights, sector concentration, 1Y annualized volatility, and Sharpe ratio."
      />

      {/* Holdings Input Editor */}
      <Card className="border-zinc-800/90 bg-[#111115]">
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <div>
            <CardTitle className="text-sm">Portfolio Holdings Input</CardTitle>
            <CardDescription>Edit positions and run live quantitative portfolio analytics</CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() =>
                setHoldings((prev) => [...prev, { ticker: '', quantity: '10', average_price: '100' }])
              }
            >
              <Plus className="h-3.5 w-3.5" /> Add Row
            </Button>
            <Button size="sm" onClick={() => runAnalysis(holdings)} disabled={loading}>
              {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              Analyze Portfolio
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-2">
          {holdings.map((h, idx) => (
            <div key={idx} className="grid grid-cols-12 items-center gap-2">
              <Input
                value={h.ticker}
                onChange={(e) =>
                  setHoldings((prev) =>
                    prev.map((row, i) =>
                      i === idx ? { ...row, ticker: e.target.value.toUpperCase() } : row
                    )
                  )
                }
                placeholder="Ticker"
                className="col-span-4 h-8 font-mono text-xs uppercase"
              />
              <Input
                type="number"
                step="any"
                value={h.quantity}
                onChange={(e) =>
                  setHoldings((prev) =>
                    prev.map((row, i) => (i === idx ? { ...row, quantity: e.target.value } : row))
                  )
                }
                placeholder="Quantity"
                className="col-span-3 h-8 font-mono text-xs"
              />
              <Input
                type="number"
                step="any"
                value={h.average_price}
                onChange={(e) =>
                  setHoldings((prev) =>
                    prev.map((row, i) =>
                      i === idx ? { ...row, average_price: e.target.value } : row
                    )
                  )
                }
                placeholder="Avg Cost"
                className="col-span-4 h-8 font-mono text-xs"
              />
              <button
                type="button"
                onClick={() => setHoldings((prev) => prev.filter((_, i) => i !== idx))}
                className="col-span-1 flex h-8 items-center justify-center rounded text-zinc-500 hover:bg-rose-500/10 hover:text-rose-400"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </CardContent>
      </Card>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingState label="Computing live portfolio weights, volatility & Sharpe ratio..." rows={4} />
      ) : !result?.available ? (
        <EmptyState
          title="No portfolio results"
          description="Add one or more valid holdings above and click Analyze Portfolio."
        />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Total Portfolio Value"
              value={result.total_value != null ? formatCurrency(result.total_value) : '—'}
              delta={
                result.total_cost_basis != null
                  ? `Cost ${formatCurrency(result.total_cost_basis)}`
                  : ''
              }
              trend="neutral"
              icon={Wallet}
            />
            <StatCard
              label="Unrealized Return"
              value={result.total_return_pct != null ? formatPercent(result.total_return_pct) : '—'}
              delta={
                result.annualized_return_pct != null
                  ? `1Y Ann. ${formatPercent(result.annualized_return_pct)}`
                  : ''
              }
              trend={(result.total_return_pct ?? 0) >= 0 ? 'up' : 'down'}
              icon={TrendingUp}
            />
            <StatCard
              label="1Y Annualized Volatility"
              value={
                result.annualized_volatility_pct != null
                  ? `${result.annualized_volatility_pct}%`
                  : 'N/A'
              }
              delta={result.sharpe_ratio != null ? `Sharpe ${result.sharpe_ratio}` : 'Sharpe N/A'}
              trend="neutral"
              icon={Activity}
            />
            <StatCard
              label="Concentration Flags"
              value={String(
                (result.concentration_risks?.length || 0) +
                  (result.diversification_issues?.length || 0)
              )}
              delta={`${result.holdings?.length || 0} Positions`}
              trend="neutral"
              icon={Activity}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            <ChartCard className="lg:col-span-5" title="Position Allocation (%)" description="Current equity weightings">
              <div className="h-[220px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={allocationData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={3}
                    >
                      {allocationData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <RechartsTooltip content={<ChartTooltip valueFormatter={(v) => `${v}%`} />} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>

            <ChartCard className="lg:col-span-7" title="Sector Concentration (%)" description="Weight distribution by GICS sector">
              <div className="h-[220px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={sectorData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                    <CartesianGrid stroke="#27272a" strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="sector" stroke="#71717a" fontSize={11} />
                    <YAxis stroke="#71717a" fontSize={11} tickFormatter={(v) => `${v}%`} />
                    <RechartsTooltip content={<ChartTooltip valueFormatter={(v) => `${v}%`} />} />
                    <Bar dataKey="weight" name="Sector Weight" fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>

          <DataTable columns={columns} data={result.holdings || []} />
        </>
      )}
    </div>
  );
}
