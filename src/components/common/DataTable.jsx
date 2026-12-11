import React from 'react';
import { ArrowUpDown, ArrowUp, ArrowDown } from 'lucide-react';
import { cn } from '@/utils/cn';

export function DataTable({
  columns,
  data,
  sortKey,
  sortDirection,
  onSort,
  onRowClick,
  emptyState,
  className,
}) {
  if (!data || data.length === 0) {
    return emptyState || null;
  }

  return (
    <div
      className={cn(
        'w-full overflow-x-auto rounded-lg border border-zinc-800/90 bg-[#111115]',
        className
      )}
    >
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-zinc-800/90 bg-zinc-950/60">
            {columns.map((col) => {
              const isSorted = sortKey === col.key;
              return (
                <th
                  key={col.key}
                  className={cn(
                    'px-4 py-3 text-[11px] font-semibold uppercase tracking-wider text-zinc-400 whitespace-nowrap',
                    col.align === 'right' && 'text-right',
                    col.sortable && 'cursor-pointer select-none hover:text-zinc-200',
                    col.headerClassName
                  )}
                  onClick={() => col.sortable && onSort?.(col.key)}
                >
                  <span
                    className={cn(
                      'inline-flex items-center gap-1.5',
                      col.align === 'right' && 'justify-end'
                    )}
                  >
                    {col.label}
                    {col.sortable && (
                      <span className="text-zinc-500">
                        {isSorted ? (
                          sortDirection === 'asc' ? (
                            <ArrowUp className="h-3 w-3 text-emerald-400" />
                          ) : (
                            <ArrowDown className="h-3 w-3 text-emerald-400" />
                          )
                        ) : (
                          <ArrowUpDown className="h-3 w-3 opacity-50" />
                        )}
                      </span>
                    )}
                  </span>
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody className="divide-y divide-zinc-800/60">
          {data.map((row, idx) => (
            <tr
              key={row.id || row.ticker || idx}
              onClick={() => onRowClick?.(row)}
              className={cn(
                'transition-colors hover:bg-zinc-900/60',
                onRowClick && 'cursor-pointer'
              )}
            >
              {columns.map((col) => (
                <td
                  key={col.key}
                  className={cn(
                    'px-4 py-3 text-sm text-zinc-200 whitespace-nowrap',
                    col.align === 'right' && 'text-right',
                    col.cellClassName
                  )}
                >
                  {col.render ? col.render(row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
