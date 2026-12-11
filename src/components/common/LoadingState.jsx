import React from 'react';
import { Loader2 } from 'lucide-react';
import { cn } from '@/utils/cn';

export function LoadingState({
  label = 'Loading institutional dataset...',
  rows = 3,
  variant = 'skeleton',
  className,
}) {
  if (variant === 'spinner') {
    return (
      <div
        className={cn(
          'flex flex-col items-center justify-center gap-3 rounded-lg border border-zinc-800/80 bg-[#111115] p-10 text-center',
          className
        )}
      >
        <Loader2 className="h-6 w-6 animate-spin text-emerald-400" />
        <p className="text-xs font-medium text-zinc-400">{label}</p>
      </div>
    );
  }

  return (
    <div
      className={cn(
        'space-y-3 rounded-lg border border-zinc-800/80 bg-[#111115] p-5',
        className
      )}
    >
      <div className="flex items-center justify-between">
        <div className="h-4 w-40 animate-pulse rounded bg-zinc-800" />
        <div className="h-4 w-20 animate-pulse rounded bg-zinc-800" />
      </div>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-10 w-full animate-pulse rounded bg-zinc-900/90" />
      ))}
    </div>
  );
}
