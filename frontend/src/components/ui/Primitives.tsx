import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { CheckCircle2, AlertTriangle, Info, X } from 'lucide-react';
import { cn } from '@/utils/format';
import { EASE_ENTERPRISE } from '@/components/ui/Motion';

export const Card: React.FC<{
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
}> = ({ children, className, onClick }) => (
  <div
    onClick={onClick}
    className={cn(
      'rounded-lg border border-nexus-border bg-nexus-card text-nexus-text shadow-subtle transition-colors',
      onClick && 'cursor-pointer hover:border-blue-500/40',
      className
    )}
  >
    {children}
  </div>
);

export const PageHeader: React.FC<{
  title: string;
  description: string;
  badge?: React.ReactNode;
  actions?: React.ReactNode;
}> = ({ title, description, badge, actions }) => (
  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-nexus-border pb-4">
    <div className="min-w-0">
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="text-[15px] font-semibold tracking-tight text-nexus-text">{title}</h1>
        {badge}
      </div>
      <p className="mt-0.5 text-xs text-nexus-muted">{description}</p>
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export interface MetricItem {
  label: string;
  value: React.ReactNode;
  sub?: string;
  icon?: React.ReactNode;
  toneClass?: string;
}

export const MetricStrip: React.FC<{
  items: MetricItem[];
  columnsClass?: string;
}> = ({ items, columnsClass }) => {
  const reduced = useReducedMotion();
  return (
    <Card className="overflow-hidden">
      <div
        className={cn(
          'grid grid-cols-1 divide-y divide-nexus-border sm:grid-cols-2 sm:divide-y-0 sm:divide-x',
          columnsClass ||
            (items.length === 5
              ? 'lg:grid-cols-5'
              : items.length === 4
                ? 'lg:grid-cols-4'
                : 'lg:grid-cols-3 xl:grid-cols-6')
        )}
      >
        {items.map((item, idx) => (
          <motion.div
            key={item.label}
            initial={reduced ? false : { opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.16, delay: reduced ? 0 : idx * 0.025, ease: EASE_ENTERPRISE }}
            className="flex flex-col justify-between px-4 py-3.5"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] font-medium text-nexus-muted">{item.label}</span>
              {item.icon}
            </div>
            <div className={cn('mt-2 text-lg font-semibold tracking-tight tabular-nums text-nexus-text', item.toneClass)}>
              {item.value}
            </div>
            {item.sub && <div className="mt-1 text-[11px] text-nexus-muted truncate">{item.sub}</div>}
          </motion.div>
        ))}
      </div>
    </Card>
  );
};

export const Input: React.FC<React.InputHTMLAttributes<HTMLInputElement>> = ({ className, ...rest }) => (
  <input
    {...rest}
    className={cn(
      'h-8 w-full rounded-md border border-nexus-border bg-nexus-bg px-2.5 text-xs text-nexus-text placeholder:text-nexus-muted transition-colors focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30 disabled:opacity-55',
      className
    )}
  />
);

export const Select: React.FC<React.SelectHTMLAttributes<HTMLSelectElement>> = ({ className, children, ...rest }) => (
  <select
    {...rest}
    className={cn(
      'h-8 w-full rounded-md border border-nexus-border bg-nexus-bg px-2.5 text-xs text-nexus-text transition-colors focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30 disabled:opacity-55',
      className
    )}
  >
    {children}
  </select>
);

type BadgeTone = 'neutral' | 'blue' | 'teal' | 'amber' | 'red' | 'emerald';

const TONE_CLASSES: Record<BadgeTone, string> = {
  neutral: 'bg-slate-500/10 text-slate-600 dark:text-slate-300 border-slate-500/20',
  blue: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/25',
  teal: 'bg-teal-500/10 text-teal-600 dark:text-teal-400 border-teal-500/25',
  amber: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/25',
  red: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/25',
  emerald: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/25',
};

export const Badge: React.FC<{
  children: React.ReactNode;
  tone?: BadgeTone;
  className?: string;
}> = ({ children, tone = 'neutral', className }) => (
  <span
    className={cn(
      'inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[11px] font-medium leading-none tracking-tight whitespace-nowrap',
      TONE_CLASSES[tone],
      className
    )}
  >
    {children}
  </span>
);

export function statusToTone(status: string): BadgeTone {
  const s = status.toLowerCase();
  if (s.includes('critical') || s.includes('delayed')) return 'red';
  if (s.includes('low') || s.includes('high') || s.includes('watch') || s.includes('pending')) return 'amber';
  if (s.includes('overstock') || s.includes('progress') || s.includes('transit') || s.includes('ordered')) return 'blue';
  if (
    s.includes('in stock') ||
    s.includes('delivered') ||
    s.includes('completed') ||
    s.includes('active') ||
    s.includes('resolved') ||
    s.includes('received')
  )
    return 'emerald';
  return 'neutral';
}

export const Button: React.FC<
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
    size?: 'sm' | 'md';
  }
> = ({ variant = 'primary', size = 'md', className, children, disabled, ...rest }) => {
  const reduced = useReducedMotion();
  const variants = {
    primary: 'bg-blue-600 text-white hover:bg-blue-500 border border-blue-500/60',
    secondary: 'bg-nexus-elevated text-nexus-text hover:border-slate-500/40 border border-nexus-border',
    ghost: 'bg-transparent text-nexus-muted hover:text-nexus-text hover:bg-nexus-elevated border border-transparent',
    danger: 'bg-rose-600 text-white hover:bg-rose-500 border border-rose-500/50',
  };
  const sizes = {
    sm: 'h-8 px-2.5 text-xs',
    md: 'h-9 px-3.5 text-xs font-medium',
  };
  return (
    <motion.button
      whileTap={disabled || reduced ? undefined : { scale: 0.985 }}
      transition={{ duration: 0.08 }}
      disabled={disabled}
      {...(rest as any)}
      className={cn(
        'inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap',
        variants[variant],
        sizes[size],
        className
      )}
    >
      {children}
    </motion.button>
  );
};

export const Modal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  maxWidth?: string;
  children: React.ReactNode;
}> = ({ open, onClose, title, subtitle, maxWidth = 'max-w-lg', children }) => {
  const reduced = useReducedMotion();
  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.14 }}
            onClick={onClose}
            className="fixed inset-0 bg-slate-950/70 backdrop-blur-[2px]"
          />
          <motion.div
            initial={reduced ? { opacity: 0 } : { opacity: 0, y: 8, scale: 0.985 }}
            animate={reduced ? { opacity: 1 } : { opacity: 1, y: 0, scale: 1 }}
            exit={reduced ? { opacity: 0 } : { opacity: 0, y: 6, scale: 0.985 }}
            transition={{ duration: 0.16, ease: EASE_ENTERPRISE }}
            className={cn(
              'relative z-10 w-full rounded-lg border border-nexus-border bg-nexus-card shadow-xl max-h-[90vh] flex flex-col',
              maxWidth
            )}
          >
            <div className="flex items-start justify-between border-b border-nexus-border px-5 py-3.5">
              <div>
                <h3 className="text-sm font-semibold text-nexus-text">{title}</h3>
                {subtitle && <p className="mt-0.5 text-xs text-nexus-muted">{subtitle}</p>}
              </div>
              <button
                onClick={onClose}
                className="rounded p-1 text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="overflow-y-auto px-5 py-4">{children}</div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};

export const Skeleton: React.FC<{ className?: string }> = ({ className }) => (
  <div className={cn('animate-pulse rounded-md bg-nexus-elevated/80', className)} />
);

export const AnimatedNumber: React.FC<{
  value: number;
  formatter?: (val: number) => string;
}> = ({ value, formatter = (v) => Math.round(v).toString() }) => {
  const reduced = useReducedMotion();
  const [display, setDisplay] = useState(value);

  useEffect(() => {
    if (reduced) {
      setDisplay(value);
      return;
    }
    const start = display;
    const diff = value - start;
    if (Math.abs(diff) < 0.01) {
      setDisplay(value);
      return;
    }
    const duration = 340;
    const startTime = performance.now();
    let rafId = 0;
    const tick = (now: number) => {
      const progress = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(start + diff * eased);
      if (progress < 1) {
        rafId = requestAnimationFrame(tick);
      }
    };
    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [value, reduced]);

  return <span>{formatter(display)}</span>;
};

interface ToastItem {
  id: number;
  title: string;
  tone: 'success' | 'error' | 'info';
}

const ToastContext = createContext<{
  toast: (title: string, tone?: 'success' | 'error' | 'info') => void;
}>({ toast: () => {} });

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const reduced = useReducedMotion();
  const [items, setItems] = useState<ToastItem[]>([]);

  const toast = useCallback((title: string, tone: 'success' | 'error' | 'info' = 'info') => {
    const id = Date.now() + Math.random();
    setItems((prev) => [...prev, { id, title, tone }]);
    setTimeout(() => {
      setItems((prev) => prev.filter((i) => i.id !== id));
    }, 3600);
  }, []);

  return (
    <ToastContext.Provider value={{ toast }}>
      {children}
      <div className="fixed bottom-4 right-4 z-[60] flex flex-col gap-2 max-w-sm">
        <AnimatePresence>
          {items.map((item) => (
            <motion.div
              key={item.id}
              initial={reduced ? { opacity: 0 } : { opacity: 0, x: 16 }}
              animate={reduced ? { opacity: 1 } : { opacity: 1, x: 0 }}
              exit={reduced ? { opacity: 0 } : { opacity: 0, x: 12 }}
              transition={{ duration: 0.16, ease: EASE_ENTERPRISE }}
              className="flex items-center gap-2.5 rounded-md border border-nexus-border bg-nexus-card px-3.5 py-2.5 text-xs text-nexus-text shadow-lg"
            >
              {item.tone === 'success' && <CheckCircle2 className="h-4 w-4 text-teal-400 shrink-0" />}
              {item.tone === 'error' && <AlertTriangle className="h-4 w-4 text-rose-400 shrink-0" />}
              {item.tone === 'info' && <Info className="h-4 w-4 text-blue-400 shrink-0" />}
              <span className="flex-1">{item.title}</span>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => useContext(ToastContext);
