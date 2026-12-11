import React, { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Eye,
  FilePlus2,
  ChevronLeft,
  ChevronRight,
  FileSearch,
  Trash2,
  RefreshCw,
} from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { SearchBar } from '@/components/common/SearchBar';
import { FilterDropdown } from '@/components/common/FilterDropdown';
import { DataTable } from '@/components/common/DataTable';
import { StatusBadge } from '@/components/common/StatusBadge';
import { LoadingState } from '@/components/common/LoadingState';
import { EmptyState } from '@/components/common/EmptyState';
import { ConfirmationDialog } from '@/components/common/ConfirmationDialog';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { useApp } from '@/context/AppContext';
import apiService from '@/services/api';

const PAGE_SIZE = 8;

export default function ResearchHistory() {
  const navigate = useNavigate();
  const { addToast } = useApp();

  const [runs, setRuns] = useState([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [dateFrom, setDateFrom] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [pendingDelete, setPendingDelete] = useState(null);

  const fetchHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getResearchHistory({
        page: currentPage,
        page_size: PAGE_SIZE,
        search: search.trim(),
        status: statusFilter,
        date_from: dateFrom,
      });
      setRuns(data.runs || []);
      setTotal(data.total || 0);
      setTotalPages(data.total_pages || 1);
    } catch (err) {
      setError(err.message || 'Failed to load persistent research history.');
    } finally {
      setLoading(false);
    }
  }, [currentPage, search, statusFilter, dateFrom]);

  useEffect(() => {
    const timer = setTimeout(fetchHistory, 150);
    return () => clearTimeout(timer);
  }, [fetchHistory]);

  const handleDelete = async (researchId) => {
    try {
      await apiService.deleteResearchHistoryItem(researchId);
      addToast({
        title: 'Research Record Deleted',
        description: `Removed ${researchId} from persistent history.`,
        variant: 'info',
      });
      fetchHistory();
    } catch (err) {
      addToast({
        title: 'Delete Failed',
        description: err.message,
        variant: 'error',
      });
    }
  };

  const columns = [
    {
      key: 'company_name',
      label: 'Company',
      render: (row) => (
        <div>
          <p className="font-medium text-zinc-100">{row.company_name}</p>
          <p className="font-mono text-[11px] text-zinc-500">{row.research_id}</p>
        </div>
      ),
    },
    {
      key: 'ticker',
      label: 'Ticker',
      render: (row) => (
        <span className="rounded border border-zinc-800 bg-zinc-900 px-2 py-0.5 font-mono text-xs font-semibold text-emerald-400">
          {row.ticker}
        </span>
      ),
    },
    {
      key: 'created_at',
      label: 'Created Date',
      render: (row) => (
        <span className="font-mono text-xs text-zinc-300 tabular-nums">
          {(row.created_at || '').slice(0, 10)}
        </span>
      ),
    },
    {
      key: 'research_type',
      label: 'Workflow Type',
      render: (row) => (
        <span className="text-xs text-zinc-300">
          {(row.research_type || '').replace(/_/g, ' ')}
        </span>
      ),
    },
    {
      key: 'status',
      label: 'Status',
      render: (row) => (
        <div className="flex items-center gap-1.5">
          <StatusBadge status={row.status} />
          {row.partial_report && (
            <span className="rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 font-mono text-[10px] text-amber-300">
              Partial
            </span>
          )}
        </div>
      ),
    },
    {
      key: 'actions',
      label: 'Actions',
      align: 'right',
      render: (row) => (
        <div className="flex items-center justify-end gap-1.5">
          <Button
            size="sm"
            variant="outline"
            className="h-7 px-2.5 text-xs"
            onClick={(e) => {
              e.stopPropagation();
              navigate(`/research/report/${row.research_id}`);
            }}
          >
            <Eye className="h-3.5 w-3.5" />
            View
          </Button>
          <Button
            size="icon"
            variant="ghost"
            aria-label={`Delete ${row.research_id}`}
            className="h-7 w-7 text-zinc-500 hover:bg-rose-500/10 hover:text-rose-400"
            onClick={(e) => {
              e.stopPropagation();
              setPendingDelete(row);
            }}
          >
            <Trash2 className="h-3.5 w-3.5" />
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Research History"
        description="PostgreSQL-persisted repository of your multi-agent equity research reports, partial runs, and execution logs."
        actions={
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={fetchHistory}>
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
            <Button onClick={() => navigate('/research/new')}>
              <FilePlus2 className="h-4 w-4" />
              New Research
            </Button>
          </div>
        }
      />

      {/* Search & Filters */}
      <div className="flex flex-col gap-3 rounded-lg border border-zinc-800/90 bg-[#111115] p-4 lg:flex-row lg:items-center lg:justify-between">
        <SearchBar
          value={search}
          onChange={(val) => {
            setSearch(val);
            setCurrentPage(1);
          }}
          placeholder="Search company, ticker, or run ID..."
          className="w-full lg:max-w-xs"
        />

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-zinc-500">From</span>
            <Input
              type="date"
              value={dateFrom}
              onChange={(e) => {
                setDateFrom(e.target.value);
                setCurrentPage(1);
              }}
              className="h-9 w-36 font-mono text-xs"
            />
          </div>

          <FilterDropdown
            label="Status"
            value={statusFilter}
            onChange={(val) => {
              setStatusFilter(val);
              setCurrentPage(1);
            }}
            options={[
              { value: 'ALL', label: 'All Statuses' },
              { value: 'completed', label: 'Completed' },
              { value: 'completed_with_warnings', label: 'Completed (Partial)' },
              { value: 'running', label: 'Running' },
              { value: 'failed', label: 'Failed' },
            ]}
          />
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingState label="Loading persisted research records..." rows={5} />
      ) : (
        <DataTable
          columns={columns}
          data={runs}
          onRowClick={(row) => navigate(`/research/report/${row.research_id}`)}
          emptyState={
            <EmptyState
              icon={FileSearch}
              title="No saved research reports found"
              description="Launch a new multi-agent research mandate or adjust your search and status filters."
              action={
                <Button size="sm" onClick={() => navigate('/research/new')}>
                  <FilePlus2 className="h-4 w-4" />
                  Start New Research
                </Button>
              }
            />
          }
        />
      )}

      {/* Pagination */}
      {total > 0 && (
        <div className="flex flex-col items-center justify-between gap-3 rounded-lg border border-zinc-800/80 bg-[#111115] px-4 py-3 text-xs text-zinc-400 sm:flex-row">
          <span className="font-mono tabular-nums">
            Showing {(currentPage - 1) * PAGE_SIZE + 1}–
            {Math.min(currentPage * PAGE_SIZE, total)} of {total} records
          </span>
          <div className="flex items-center gap-1.5">
            <Button
              variant="outline"
              size="sm"
              className="h-8 px-2.5"
              disabled={currentPage <= 1}
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
            >
              <ChevronLeft className="h-3.5 w-3.5" />
              Prev
            </Button>
            <span className="px-2 font-mono text-zinc-200 tabular-nums">
              Page {currentPage} / {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              className="h-8 px-2.5"
              disabled={currentPage >= totalPages}
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
            >
              Next
              <ChevronRight className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      )}

      <ConfirmationDialog
        open={Boolean(pendingDelete)}
        onOpenChange={(open) => !open && setPendingDelete(null)}
        title={`Delete Research ${pendingDelete?.ticker}?`}
        description={`This permanently deletes ${pendingDelete?.research_id} and its stored agent logs and report from the database.`}
        confirmLabel="Delete Record"
        onConfirm={() => {
          if (pendingDelete) {
            handleDelete(pendingDelete.research_id);
          }
        }}
      />
    </div>
  );
}
