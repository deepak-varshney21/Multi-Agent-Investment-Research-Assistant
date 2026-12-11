import React from 'react';
import { Clock, Cpu, Coins, Activity } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { StatusBadge } from '@/components/common/StatusBadge';
import { formatDuration, formatNumber } from '@/utils/formatters';
import { cn } from '@/utils/cn';

export function AgentCard({ agent, selected, onSelect }) {
  const isRunning = agent.status === 'Running';
  const isFailed = agent.status === 'Failed';

  return (
    <Card
      onClick={() => onSelect?.(agent)}
      className={cn(
        'cursor-pointer border transition-all p-4',
        selected
          ? 'border-emerald-500/50 bg-emerald-500/[0.04]'
          : 'border-zinc-800/90 bg-[#111115] hover:border-zinc-700',
        isRunning && !selected && 'border-sky-500/30',
        isFailed && !selected && 'border-rose-500/30'
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className={cn(
              'flex h-8 w-8 shrink-0 items-center justify-center rounded-md border font-mono text-xs font-bold',
              agent.status === 'Completed' &&
                'border-emerald-500/30 bg-emerald-500/10 text-emerald-400',
              agent.status === 'Running' &&
                'border-sky-500/30 bg-sky-500/10 text-sky-400',
              agent.status === 'Idle' &&
                'border-zinc-800 bg-zinc-900 text-zinc-500',
              agent.status === 'Failed' &&
                'border-rose-500/30 bg-rose-500/10 text-rose-400'
            )}
          >
            {String(agent.stepOrder).padStart(2, '0')}
          </div>
          <div className="min-w-0">
            <h3 className="truncate text-sm font-semibold text-zinc-100">
              {agent.name}
            </h3>
            <p className="truncate text-[11px] text-zinc-400">{agent.role}</p>
          </div>
        </div>
        <StatusBadge status={agent.status} />
      </div>

      <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-zinc-400">
        {agent.description}
      </p>

      <div className="mt-4 grid grid-cols-3 gap-2 border-t border-zinc-800/70 pt-3">
        <div className="space-y-0.5">
          <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
            <Clock className="h-3 w-3" />
            Exec Time
          </span>
          <p className="font-mono text-xs font-medium text-zinc-200 tabular-nums">
            {agent.executionTimeSec > 0 ? formatDuration(agent.executionTimeSec) : '—'}
          </p>
        </div>

        <div className="space-y-0.5">
          <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
            <Coins className="h-3 w-3" />
            Tokens
          </span>
          <p className="font-mono text-xs font-medium text-zinc-200 tabular-nums">
            {agent.tokensUsed > 0 ? formatNumber(agent.tokensUsed) : '—'}
          </p>
        </div>

        <div className="space-y-0.5">
          <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
            <Cpu className="h-3 w-3" />
            Provider
          </span>
          <p className="truncate font-mono text-xs font-medium text-zinc-200">
            {agent.llmProvider.replace('Google ', '')}
          </p>
        </div>
      </div>

      <div className="mt-3 flex items-start gap-2 rounded-md border border-zinc-800/80 bg-zinc-950/70 px-2.5 py-2">
        <Activity className="mt-0.5 h-3.5 w-3.5 shrink-0 text-zinc-500" />
        <p className="line-clamp-1 text-[11px] text-zinc-400">
          {agent.lastActivity}
        </p>
      </div>
    </Card>
  );
}
