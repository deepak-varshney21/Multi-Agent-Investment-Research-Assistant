import React from 'react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { cn } from '@/utils/cn';

export function ChartCard({
  title,
  description,
  actions,
  footer,
  children,
  className,
  contentClassName,
}) {
  return (
    <Card className={cn('flex flex-col border-zinc-800/90 bg-[#111115]', className)}>
      <CardHeader className="flex flex-row items-start justify-between gap-4 space-y-0 pb-4">
        <div className="space-y-1">
          <CardTitle className="text-sm font-semibold text-zinc-100">{title}</CardTitle>
          {description && (
            <CardDescription className="text-xs text-zinc-400">{description}</CardDescription>
          )}
        </div>
        {actions && <div className="flex items-center gap-2 shrink-0">{actions}</div>}
      </CardHeader>
      <CardContent className={cn('flex-1', contentClassName)}>{children}</CardContent>
      {footer && (
        <div className="border-t border-zinc-800/70 px-5 py-3 text-xs text-zinc-400">
          {footer}
        </div>
      )}
    </Card>
  );
}
