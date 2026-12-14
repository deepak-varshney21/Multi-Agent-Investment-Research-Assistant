import React from 'react';
import { cn } from '@/utils/cn';

const STATUS_MAP = {
  // Agent & Report statuses
  completed: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  success: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  positive: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  connected: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  verified: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  healthy: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  optimal: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  strong: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  overweight: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',
  low: 'border-emerald-500/25 bg-emerald-500/10 text-emerald-400',

  running: 'border-sky-500/30 bg-sky-500/10 text-sky-400',
  'in progress': 'border-sky-500/30 bg-sky-500/10 text-sky-400',
  balanced: 'border-sky-500/25 bg-sky-500/10 text-sky-400',

  standby: 'border-amber-500/25 bg-amber-500/10 text-amber-400',
  partial: 'border-amber-500/25 bg-amber-500/10 text-amber-400',
  'security warning': 'border-amber-500/35 bg-amber-500/15 text-amber-300',
  'untrusted data': 'border-amber-500/35 bg-amber-500/10 text-amber-300',
  unavailable: 'border-zinc-700 bg-zinc-800/80 text-zinc-300',
  unverified: 'border-amber-500/25 bg-amber-500/10 text-amber-400',
  rate_limited: 'border-amber-500/25 bg-amber-500/10 text-amber-400',
  moderate: 'border-amber-500/25 bg-amber-500/10 text-amber-400',
  elevated: 'border-orange-500/30 bg-orange-500/10 text-orange-400',
  neutral: 'border-zinc-700 bg-zinc-800/80 text-zinc-300',
  idle: 'border-zinc-700/80 bg-zinc-800/60 text-zinc-400',
  skipped: 'border-zinc-700/70 bg-zinc-900/80 text-zinc-400',
  not_configured: 'border-zinc-700/80 bg-zinc-800/60 text-zinc-400',

  failed: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  failure: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  negative: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  high: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  underweight: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  disconnected: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  unreachable: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  invalid_credentials: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
  offline: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
};

const DOT_MAP = {
  completed: 'bg-emerald-400',
  success: 'bg-emerald-400',
  positive: 'bg-emerald-400',
  connected: 'bg-emerald-400',
  verified: 'bg-emerald-400',
  healthy: 'bg-emerald-400',
  running: 'bg-sky-400 animate-pulse',
  'in progress': 'bg-sky-400 animate-pulse',
  standby: 'bg-amber-400',
  partial: 'bg-amber-400',
  'security warning': 'bg-amber-400',
  unverified: 'bg-amber-400',
  rate_limited: 'bg-amber-400',
  idle: 'bg-zinc-500',
  skipped: 'bg-zinc-600',
  not_configured: 'bg-zinc-500',
  failed: 'bg-rose-400',
  failure: 'bg-rose-400',
  negative: 'bg-rose-400',
  disconnected: 'bg-rose-400',
  unreachable: 'bg-rose-400',
  invalid_credentials: 'bg-rose-400',
  offline: 'bg-rose-400',
};

export function StatusBadge({ status, showDot = true, className }) {
  const key = String(status || '').toLowerCase();
  const style = STATUS_MAP[key] || 'border-zinc-700 bg-zinc-800/80 text-zinc-300';
  const dot = DOT_MAP[key];

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium whitespace-nowrap',
        style,
        className
      )}
    >
      {showDot && dot && <span className={cn('h-1.5 w-1.5 rounded-full', dot)} />}
      {status}
    </span>
  );
}
