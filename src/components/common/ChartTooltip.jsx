import React from 'react';

export function ChartTooltip({ active, payload, label, valueFormatter }) {
  if (!active || !payload || payload.length === 0) return null;

  return (
    <div className="rounded-md border border-zinc-800 bg-[#121217]/95 px-3 py-2 text-xs shadow-xl backdrop-blur-md">
      {label && (
        <p className="mb-1.5 border-b border-zinc-800 pb-1 font-mono text-[11px] font-medium text-zinc-300">
          {label}
        </p>
      )}
      <div className="space-y-1">
        {payload.map((entry, idx) => {
          const val = valueFormatter
            ? valueFormatter(entry.value, entry.name, entry)
            : entry.value;
          return (
            <div key={idx} className="flex items-center justify-between gap-4">
              <span className="flex items-center gap-1.5 text-zinc-400">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: entry.color || '#10b981' }}
                />
                {entry.name}
              </span>
              <span className="font-mono font-semibold text-zinc-100 tabular-nums">
                {val}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
