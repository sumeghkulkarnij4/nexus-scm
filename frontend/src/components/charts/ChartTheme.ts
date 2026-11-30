import { useTheme } from '@/hooks/useTheme';

export function useChartTheme() {
  const { theme } = useTheme();
  const isDark = theme === 'dark';

  return {
    gridStroke: isDark ? '#1E293B' : '#E2E8F0',
    axisTick: { fill: isDark ? '#94A3B8' : '#64748B', fontSize: 11 },
    tooltipStyle: {
      backgroundColor: isDark ? '#151F30' : '#FFFFFF',
      borderColor: isDark ? '#263449' : '#CBD5E1',
      borderRadius: '6px',
      fontSize: '12px',
      color: isDark ? '#F1F5F9' : '#0F172A',
      boxShadow: isDark ? '0 8px 24px rgba(0,0,0,0.4)' : '0 8px 24px rgba(15,23,42,0.08)',
    },
    legendStyle: { fontSize: '11px', color: isDark ? '#94A3B8' : '#475569' },
  };
}
