import React from 'react';
import { ChevronDown } from 'lucide-react';
import { cn } from '@/utils/cn';

export function FilterDropdown({
  label,
  value,
  onChange,
  options = [],
  className,
}) {
  return (
    <div className={cn('relative inline-flex items-center', className)}>
      {label && (
        <span className="mr-2 text-xs font-medium text-zinc-500 whitespace-nowrap">
          {label}
        </span>
      )}
      <div className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="h-9 appearance-none rounded-md border border-zinc-800 bg-zinc-950/80 pl-3 pr-8 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-700 focus:border-emerald-500/60 focus:outline-none focus:ring-1 focus:ring-emerald-500/60"
        >
          {options.map((opt) => {
            const optionValue = typeof opt === 'string' ? opt : opt.value;
            const optionLabel = typeof opt === 'string' ? opt : opt.label;
            return (
              <option key={optionValue} value={optionValue} className="bg-zinc-900 text-zinc-100">
                {optionLabel}
              </option>
            );
          })}
        </select>
        <ChevronDown className="pointer-events-none absolute right-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-500" />
      </div>
    </div>
  );
}
