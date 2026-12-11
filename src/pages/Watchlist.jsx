import React, { useMemo, useState, useEffect, useCallback } from 'react';
import { Plus, Trash2, ArrowUpRight, ArrowDownRight, EyeOff, RefreshCw } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { SearchBar } from '@/components/common/SearchBar';
import { DataTable } from '@/components/common/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { EmptyState } from '@/components/common/EmptyState';
import { ConfirmationDialog } from '@/components/common/ConfirmationDialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { useApp } from '@/context/AppContext';
import { formatCurrency, formatPercent } from '@/utils/formatters';
import apiService from '@/services/api';

const SUGGESTED_TICKERS = [
  { ticker_symbol: 'NVDA', company_name: 'NVIDIA Corporation', exchange: 'NASDAQ', sector: 'Semiconductors' },
  { ticker_symbol: 'MSFT', company_name: 'Microsoft Corporation', exchange: 'NASDAQ', sector: 'Software & Cloud' },
  { ticker_symbol: 'AAPL', company_name: 'Apple Inc.', exchange: 'NASDAQ', sector: 'Consumer Tech' },
  { ticker_symbol: 'GOOGL', company_name: 'Alphabet Inc.', exchange: 'NASDAQ', sector: 'Digital Platforms' },
  { ticker_symbol: 'AMZN', company_name: 'Amazon.com, Inc.', exchange: 'NASDAQ', sector: 'Cloud & Commerce' },
  { ticker_symbol: 'JPM', company_name: 'JPMorgan Chase & Co.', exchange: 'NYSE', sector: 'Financials' },
];

export default function Watchlist() {
  const { addToast } = useApp();

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [pendingRemove, setPendingRemove] = useState(null);

  const [customTicker, setCustomTicker] = useState('');
  const [customCompany, setCustomCompany] = useState('');
  const [customExchange, setCustomExchange] = useState('NASDAQ');
  const [saving, setSaving] = useState(false);

  const fetchWatchlist = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getWatchlist(true);
      setItems(data.items || []);
    } catch (err) {
      setError(err.message || 'Unable to load watchlist.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchWatchlist();
  }, [fetchWatchlist]);

  const handleAddStock = async (payload) => {
    setSaving(true);
    try {
      await apiService.addToWatchlist(payload);
      addToast({
        title: `Added ${payload.ticker_symbol} to Watchlist`,
        description: `${payload.company_name} saved to your PostgreSQL watchlist.`,
        variant: 'success',
      });
      setCustomTicker('');
      setCustomCompany('');
      setAddModalOpen(false);
      await fetchWatchlist();
    } catch (err) {
      addToast({
        title: 'Unable to Add Stock',
        description: err.message,
        variant: 'warning',
      });
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveStock = async (tickerSymbol) => {
    try {
      await apiService.removeFromWatchlist(tickerSymbol);
      addToast({
        title: `Removed ${tickerSymbol}`,
        description: `${tickerSymbol} removed from your watchlist.`,
        variant: 'info',
      });
      setItems((prev) => prev.filter((item) => item.ticker_symbol !== tickerSymbol));
    } catch (err) {
      addToast({
        title: 'Remove Failed',
        description: err.message,
        variant: 'error',
      });
    }
  };

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter(
      (item) =>
        !q ||
        item.company_name.toLowerCase().includes(q) ||
        item.ticker_symbol.toLowerCase().includes(q) ||
        (item.sector || '').toLowerCase().includes(q)
    );
  }, [items, search]);

  const columns = [
    {
      key: 'company_name',
      label: 'Company',
      render: (row) => (
        <div>
          <p className="font-medium text-zinc-100">{row.company_name}</p>
          <p className="text-[11px] text-zinc-500">
            {row.sector} • {row.exchange}
          </p>
        </div>
      ),
    },
    {
      key: 'ticker_symbol',
      label: 'Ticker',
      render: (row) => (
        <span className="rounded border border-zinc-800 bg-zinc-900 px-2 py-0.5 font-mono text-xs font-semibold text-emerald-400">
          {row.ticker_symbol}
        </span>
      ),
    },
    {
      key: 'current_price',
      label: 'Live Price',
      align: 'right',
      render: (row) => (
        <span className="font-mono text-sm font-semibold text-zinc-100 tabular-nums">
          {row.current_price != null ? formatCurrency(row.current_price) : '—'}
        </span>
      ),
    },
    {
      key: 'daily_change',
      label: 'Daily Change',
      align: 'right',
      render: (row) => {
        if (row.daily_change == null) return <span className="text-zinc-500">—</span>;
        const isUp = row.daily_change >= 0;
        return (
          <span
            className={`font-mono text-xs font-medium tabular-nums ${
              isUp ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            {isUp ? '+' : ''}
            {formatCurrency(row.daily_change)}
          </span>
        );
      },
    },
    {
      key: 'change_pct',
      label: '% Change',
      align: 'right',
      render: (row) => {
        if (row.change_pct == null) return <span className="text-zinc-500">—</span>;
        const isUp = row.change_pct >= 0;
        return (
          <span
            className={`inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 font-mono text-xs font-medium tabular-nums ${
              isUp ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'
            }`}
          >
            {isUp ? <ArrowUpRight className="h-3 w-3" /> : <ArrowDownRight className="h-3 w-3" />}
            {formatPercent(row.change_pct)}
          </span>
        );
      },
    },
    {
      key: 'market_cap',
      label: 'Market Cap',
      align: 'right',
      render: (row) => (
        <span className="font-mono text-xs text-zinc-300 tabular-nums">
          {row.market_cap != null
            ? formatCurrency(row.market_cap, { compact: true, decimals: 2 })
            : '—'}
        </span>
      ),
    },
    {
      key: 'actions',
      label: 'Remove',
      align: 'right',
      render: (row) => (
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Remove ${row.ticker_symbol} from watchlist`}
          className="h-8 w-8 text-zinc-500 hover:bg-rose-500/10 hover:text-rose-400"
          onClick={(e) => {
            e.stopPropagation();
            setPendingRemove(row);
          }}
        >
          <Trash2 className="h-4 w-4" />
        </Button>
      ),
    },
  ];

  const availableSuggestions = SUGGESTED_TICKERS.filter(
    (s) => !items.some((w) => w.ticker_symbol === s.ticker_symbol)
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Equity Watchlist"
        description="Authenticated, database-persisted equity watchlist enriched with live Yahoo Finance market quotes."
        actions={
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={fetchWatchlist}>
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh Quotes
            </Button>
            <Button onClick={() => setAddModalOpen(true)}>
              <Plus className="h-4 w-4" />
              Add to Watchlist
            </Button>
          </div>
        }
      />

      <div className="flex flex-col gap-3 rounded-lg border border-zinc-800/90 bg-[#111115] p-4 sm:flex-row sm:items-center sm:justify-between">
        <SearchBar
          value={search}
          onChange={setSearch}
          placeholder="Search ticker, company, or sector..."
          className="w-full sm:max-w-sm"
        />
        <span className="font-mono text-xs text-zinc-400">
          Saved Equities: <strong className="text-zinc-100">{items.length}</strong>
        </span>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingState label="Loading saved watchlist & live market quotes..." rows={4} />
      ) : (
        <DataTable
          columns={columns}
          data={filtered}
          emptyState={
            <EmptyState
              icon={EyeOff}
              title="Your watchlist is empty"
              description="Add equities to monitor live market prices and launch quick research mandates."
              action={
                <Button size="sm" onClick={() => setAddModalOpen(true)}>
                  <Plus className="h-4 w-4" />
                  Add to Watchlist
                </Button>
              }
            />
          }
        />
      )}

      <Dialog open={addModalOpen} onOpenChange={setAddModalOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Add Security to Watchlist</DialogTitle>
            <DialogDescription>
              Saved per-user in PostgreSQL with duplicate ticker prevention.
            </DialogDescription>
          </DialogHeader>

          {availableSuggestions.length > 0 && (
            <div className="space-y-2">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                Quick Add Equities
              </p>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {availableSuggestions.map((stock) => (
                  <button
                    key={stock.ticker_symbol}
                    type="button"
                    disabled={saving}
                    onClick={() => handleAddStock(stock)}
                    className="flex items-center justify-between rounded-md border border-zinc-800 bg-zinc-950/70 px-3 py-2 text-left transition-colors hover:border-emerald-500/40 hover:bg-zinc-900"
                  >
                    <div className="min-w-0">
                      <p className="font-mono text-xs font-bold text-emerald-400">
                        {stock.ticker_symbol}
                      </p>
                      <p className="truncate text-[11px] text-zinc-300">{stock.company_name}</p>
                    </div>
                    <Plus className="h-3.5 w-3.5 text-zinc-500" />
                  </button>
                ))}
              </div>
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!customTicker.trim() || !customCompany.trim()) {
                addToast({
                  title: 'Missing fields',
                  description: 'Provide both a stock ticker and company name.',
                  variant: 'warning',
                });
                return;
              }
              handleAddStock({
                ticker_symbol: customTicker.trim().toUpperCase(),
                company_name: customCompany.trim(),
                exchange: customExchange,
                sector: 'Equities',
              });
            }}
            className="space-y-3 border-t border-zinc-800 pt-4"
          >
            <p className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
              Custom Ticker Entry
            </p>
            <div className="grid grid-cols-3 gap-2.5">
              <Input
                value={customTicker}
                onChange={(e) => setCustomTicker(e.target.value.toUpperCase())}
                placeholder="Ticker (NVDA)"
                className="font-mono uppercase"
              />
              <Input
                value={customCompany}
                onChange={(e) => setCustomCompany(e.target.value)}
                placeholder="Company Name"
                className="col-span-2"
              />
            </div>
            <div className="flex items-center justify-between gap-2.5">
              <Input
                value={customExchange}
                onChange={(e) => setCustomExchange(e.target.value.toUpperCase())}
                placeholder="Exchange (NASDAQ)"
                className="font-mono uppercase"
              />
              <Button type="submit" disabled={saving} className="shrink-0">
                <Plus className="h-4 w-4" />
                {saving ? 'Saving...' : 'Add Stock'}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      <ConfirmationDialog
        open={Boolean(pendingRemove)}
        onOpenChange={(open) => !open && setPendingRemove(null)}
        title={`Remove ${pendingRemove?.ticker_symbol} from Watchlist?`}
        description={`${pendingRemove?.company_name} will be removed from your saved watchlist.`}
        confirmLabel="Remove Stock"
        onConfirm={() => {
          if (pendingRemove) {
            handleRemoveStock(pendingRemove.ticker_symbol);
          }
        }}
      />
    </div>
  );
}
