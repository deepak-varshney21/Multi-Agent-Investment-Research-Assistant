import React from 'react';
import { CheckCircle2, Loader2, Circle, AlertOctagon, MinusCircle } from 'lucide-react';
import { cn } from '@/utils/cn';
import { formatDuration } from '@/utils/formatters';

export function AgentTimeline({ agents, selectedId, onSelect }) {
  return (
    <div className="space-y-2">
      {agents.map((agent, idx) => {
        const isLast = idx === agents.length - 1;
        const isSelected = selectedId === agent.id;

        let StatusIcon = Circle;
        let iconClass = 'text-zinc-500';
        if (agent.status === 'Completed') {
          StatusIcon = CheckCircle2;
          iconClass = 'text-emerald-400';
        } else if (agent.status === 'Running') {
          StatusIcon = Loader2;
          iconClass = 'text-sky-400 animate-spin';
        } else if (agent.status === 'Failed') {
          StatusIcon = AlertOctagon;
          iconClass = 'text-rose-400';
        } else if (agent.status === 'Skipped') {
          StatusIcon = MinusCircle;
          iconClass = 'text-zinc-500';
        }

        return (
          <div
            key={agent.id}
            onClick={() => onSelect?.(agent)}
            className={cn(
              'relative flex cursor-pointer items-start gap-3 rounded-md border px-3 py-2.5 transition-colors',
              isSelected
                ? 'border-emerald-500/40 bg-emerald-500/[0.06]'
                : 'border-zinc-800/70 bg-zinc-950/50 hover:border-zinc-700'
            )}
          >
            {!isLast && (
              <span className="absolute left-[21px] top-8 h-[calc(100%-8px)] w-px bg-zinc-800" />
            )}

            <div className="relative z-10 mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#111115]">
              <StatusIcon className={cn('h-4 w-4', iconClass)} />
            </div>

            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <p className="truncate text-xs font-semibold text-zinc-100">
                  {agent.name}
                </p>
                <span className="font-mono text-[10px] text-zinc-500 tabular-nums">
                  {agent.executionTimeSec > 0
                    ? formatDuration(agent.executionTimeSec)
                    : agent.timestamp}
                </span>
              </div>
              <p className="mt-0.5 truncate text-[11px] text-zinc-400">
                {agent.lastActivity}
              </p>
            </div>
          </div>
        );
      })}
    </div>
  );
}
