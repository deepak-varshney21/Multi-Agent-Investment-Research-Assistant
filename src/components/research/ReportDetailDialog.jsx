import React from 'react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { StatusBadge } from '@/components/common/StatusBadge';
import { formatCurrency, formatNumber, formatPercent } from '@/utils/formatters';
import { CheckCircle2, Clock, Coins, Target, ShieldCheck } from 'lucide-react';

export function ReportDetailDialog({ report, open, onOpenChange }) {
  if (!report) return null;

  const upsidePct =
    report.targetPrice && report.currentPrice
      ? ((report.targetPrice - report.currentPrice) / report.currentPrice) * 100
      : null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl border-zinc-800 bg-[#111115]">
        <DialogHeader>
          <div className="flex flex-wrap items-center gap-2 pr-6">
            <span className="rounded border border-zinc-700 bg-zinc-900 px-2 py-0.5 font-mono text-xs font-semibold text-emerald-400">
              {report.ticker}
            </span>
            <DialogTitle className="text-lg text-zinc-50">
              {report.company}
            </DialogTitle>
            <StatusBadge status={report.status} />
            {report.rating && <StatusBadge status={report.rating} showDot={false} />}
          </div>
          <DialogDescription className="pt-1 font-mono text-[11px] text-zinc-400">
            {report.id} • {report.exchange} • {report.researchType} • {report.date}
          </DialogDescription>
        </DialogHeader>

        {/* Key Valuation & Execution Metrics */}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-3">
            <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
              <Target className="h-3 w-3" /> Target Price
            </span>
            <p className="mt-1 font-mono text-sm font-semibold text-zinc-100 tabular-nums">
              {formatCurrency(report.targetPrice)}
            </p>
            {upsidePct !== null && (
              <p
                className={`font-mono text-[11px] tabular-nums ${
                  upsidePct >= 0 ? 'text-emerald-400' : 'text-rose-400'
                }`}
              >
                {formatPercent(upsidePct)} implied
              </p>
            )}
          </div>

          <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-3">
            <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
              <ShieldCheck className="h-3 w-3" /> Confidence
            </span>
            <p className="mt-1 font-mono text-sm font-semibold text-zinc-100 tabular-nums">
              {report.confidence}%
            </p>
            <p className="text-[11px] text-zinc-500">Consensus score</p>
          </div>

          <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-3">
            <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
              <Clock className="h-3 w-3" /> Runtime
            </span>
            <p className="mt-1 font-mono text-sm font-semibold text-zinc-100 tabular-nums">
              {report.duration}
            </p>
            <p className="text-[11px] text-zinc-500">7-Agent Mesh</p>
          </div>

          <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-3">
            <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
              <Coins className="h-3 w-3" /> Tokens
            </span>
            <p className="mt-1 font-mono text-sm font-semibold text-zinc-100 tabular-nums">
              {formatNumber(report.tokensUsed)}
            </p>
            <p className="text-[11px] text-zinc-500">Simulated usage</p>
          </div>
        </div>

        {/* Executive Summary */}
        <div className="space-y-2 rounded-md border border-zinc-800/80 bg-zinc-950/50 p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
            Executive Research Thesis (Demonstration Output)
          </h4>
          <p className="text-sm leading-relaxed text-zinc-200">{report.summary}</p>
        </div>

        {/* Key Analytical Highlights */}
        {report.highlights && report.highlights.length > 0 && (
          <div className="space-y-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Key Agent Findings
            </h4>
            <ul className="space-y-1.5">
              {report.highlights.map((item, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2 rounded-md border border-zinc-800/60 bg-zinc-900/40 px-3 py-2 text-xs text-zinc-300"
                >
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
