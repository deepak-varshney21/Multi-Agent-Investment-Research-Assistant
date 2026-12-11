import React from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { cn } from '@/utils/cn';

export function StatCard({
  label,
  value,
  delta,
  trend = 'neutral',
  subtext,
  icon: Icon,
  className,
}) {
  const trendConfig = {
    up: {
      color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
      TrendIcon: TrendingUp,
    },
    down: {
      color: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
      TrendIcon: TrendingDown,
    },
    neutral: {
      color: 'text-zinc-300 bg-zinc-800/80 border-zinc-700/80',
      TrendIcon: Minus,
    },
  }[trend] || {
    color: 'text-zinc-300 bg-zinc-800/80 border-zinc-700/80',
    TrendIcon: Minus,
  };

  const { TrendIcon } = trendConfig;

  return (
    <Card
      className={cn(
        'group relative overflow-hidden border-zinc-800/90 bg-[#111115] p-4 transition-colors hover:border-zinc-700/90',
        className
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1">
          <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
            {label}
          </p>
          <p className="font-mono text-2xl font-semibold tracking-tight text-zinc-50 tabular-nums">
            {value}
          </p>
        </div>
        {Icon && (
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-zinc-800 bg-zinc-900/90 text-zinc-400 group-hover:border-zinc-700 group-hover:text-emerald-400 transition-colors">
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>

      {(delta || subtext) && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-zinc-800/60">
          {delta && (
            <span
              className={cn(
                'inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[11px] font-medium tabular-nums',
                trendConfig.color
              )}
            >
              <TrendIcon className="h-3 w-3" />
              {delta}
            </span>
          )}
          {subtext && <span className="text-[11px] text-zinc-500">{subtext}</span>}
        </div>
      )}
    </Card>
  );
}
