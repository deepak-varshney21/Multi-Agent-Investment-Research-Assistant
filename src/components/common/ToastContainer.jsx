import React from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { CheckCircle2, AlertTriangle, Info, XCircle, X } from 'lucide-react';
import { useApp } from '@/context/AppContext';
import { cn } from '@/utils/cn';

const VARIANT_STYLES = {
  success: {
    border: 'border-emerald-500/30',
    icon: CheckCircle2,
    iconColor: 'text-emerald-400',
  },
  warning: {
    border: 'border-amber-500/30',
    icon: AlertTriangle,
    iconColor: 'text-amber-400',
  },
  error: {
    border: 'border-rose-500/30',
    icon: XCircle,
    iconColor: 'text-rose-400',
  },
  info: {
    border: 'border-sky-500/30',
    icon: Info,
    iconColor: 'text-sky-400',
  },
  default: {
    border: 'border-zinc-700',
    icon: Info,
    iconColor: 'text-zinc-300',
  },
};

export function ToastContainer() {
  const { toasts, dismissToast } = useApp();

  return (
    <div className="pointer-events-none fixed bottom-4 right-4 z-[60] flex w-full max-w-sm flex-col gap-2 px-4 sm:px-0">
      <AnimatePresence>
        {toasts.map((toast) => {
          const style = VARIANT_STYLES[toast.variant] || VARIANT_STYLES.default;
          const Icon = style.icon;

          return (
            <motion.div
              key={toast.id}
              initial={{ opacity: 0, y: 16, scale: 0.97 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 10, scale: 0.97 }}
              transition={{ duration: 0.18 }}
              className={cn(
                'pointer-events-auto flex items-start gap-3 rounded-lg border bg-[#141419]/95 p-3.5 shadow-xl backdrop-blur-md',
                style.border
              )}
            >
              <Icon className={cn('mt-0.5 h-4 w-4 shrink-0', style.iconColor)} />
              <div className="flex-1 space-y-0.5">
                <p className="text-xs font-semibold text-zinc-100">{toast.title}</p>
                {toast.description && (
                  <p className="text-[11px] leading-relaxed text-zinc-400">
                    {toast.description}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => dismissToast(toast.id)}
                className="rounded p-0.5 text-zinc-500 hover:bg-zinc-800 hover:text-zinc-200"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}
