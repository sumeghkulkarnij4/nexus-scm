import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useReducedMotion } from 'framer-motion';
import {
  IndianRupee,
  TrendingUp,
  ClipboardList,
  Truck,
  AlertTriangle,
  Activity,
  ArrowUpRight,
  Sparkles,
  Clock,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  Legend,
} from 'recharts';
import { apiFetch } from '@/services/api';
import {
  AnimatedNumber,
  Badge,
  Button,
  Card,
  MetricStrip,
  PageHeader,
  Skeleton,
  statusToTone,
} from '@/components/ui/Primitives';
import { useChartTheme } from '@/components/charts/ChartTheme';
import { FadeInSection } from '@/components/ui/Motion';
import { formatINR, formatNumber } from '@/utils/format';

interface DashboardSummary {
  is_demo_data: boolean;
  kpis: {
    total_inventory_value_inr: number;
    predicted_monthly_demand_units: number;
    active_purchase_orders: number;
    total_purchase_orders: number;
    on_time_delivery_rate: number;
    stockout_risk_pct: number;
    supply_chain_health_score: number;
    total_skus: number;
    critical_sku_count: number;
  };
  demand_vs_sales: Array<{ period: string; actual_sales: number; predicted_demand: number }>;
  category_distribution: Array<{ name: string; value: number; units: number; skus: number; share_pct: number; color: string }>;
  warehouse_performance: Array<{ code: string; name: string; utilization_pct: number; performance_score: number; fulfillment_rate: number }>;
  recent_activities: Array<{ id: string; type: string; title: string; description: string; timestamp: string; severity: string }>;
  critical_alerts: Array<{ id: string; category: string; title: string; detail: string; severity: string; route: string }>;
  ai_recommendations: Array<{ id: number; code: string; module: string; priority: string; title: string; expected_impact: string; status: string }>;
}

export const DashboardPage: React.FC<{ dateRangeDays: number }> = ({ dateRangeDays }) => {
  const navigate = useNavigate();
  const chart = useChartTheme();
  const reduced = useReducedMotion();
  const [granularity, setGranularity] = useState<'daily' | 'weekly' | 'monthly'>('weekly');
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiFetch<DashboardSummary>(`/dashboard/summary?granularity=${granularity}&days=${dateRangeDays}`)
      .then((res) => setData(res))
      .finally(() => setLoading(false));
  }, [granularity, dateRangeDays]);

  if (loading && !data) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-24" />
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Skeleton className="h-80 lg:col-span-2" />
          <Skeleton className="h-80" />
        </div>
      </div>
    );
  }

  if (!data) return null;

  const metricItems = [
    {
      label: 'Total Inventory Value',
      value: <AnimatedNumber value={data.kpis.total_inventory_value_inr} formatter={(v) => formatINR(v, true)} />,
      sub: `${data.kpis.total_skus} stocked records`,
      icon: <IndianRupee className="h-3.5 w-3.5 text-blue-400" />,
    },
    {
      label: 'Predicted Monthly Demand',
      value: <AnimatedNumber value={data.kpis.predicted_monthly_demand_units} formatter={(v) => `${formatNumber(v)} u`} />,
      sub: '30-day rolling run-rate',
      icon: <TrendingUp className="h-3.5 w-3.5 text-teal-400" />,
    },
    {
      label: 'Active Purchase Orders',
      value: <AnimatedNumber value={data.kpis.active_purchase_orders} formatter={(v) => `${Math.round(v)}`} />,
      sub: `${data.kpis.total_purchase_orders} total POs`,
      icon: <ClipboardList className="h-3.5 w-3.5 text-blue-400" />,
    },
    {
      label: 'On-Time Delivery',
      value: <AnimatedNumber value={data.kpis.on_time_delivery_rate} formatter={(v) => `${v.toFixed(1)}%`} />,
      sub: 'Delivered SLA adherence',
      icon: <Truck className="h-3.5 w-3.5 text-emerald-400" />,
    },
    {
      label: 'Stockout Risk',
      value: <AnimatedNumber value={data.kpis.stockout_risk_pct} formatter={(v) => `${v.toFixed(1)}%`} />,
      sub: `${data.kpis.critical_sku_count} critical SKUs`,
      icon: <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />,
      toneClass: data.kpis.stockout_risk_pct > 15 ? 'text-amber-400' : undefined,
    },
    {
      label: 'Supply Chain Health',
      value: <AnimatedNumber value={data.kpis.supply_chain_health_score} formatter={(v) => `${Math.round(v)}/100`} />,
      sub: 'Composite network score',
      icon: <Activity className="h-3.5 w-3.5 text-teal-400" />,
      toneClass: 'text-teal-400',
    },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Executive Supply Chain Overview"
        description={`Live telemetry computed from ${data.kpis.total_skus} inventory records, fleet shipments, and supplier SLAs`}
        badge={<Badge tone="teal">DEMO DATA</Badge>}
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => navigate('/forecasting')}>
              Run ML Forecast
            </Button>
            <Button size="sm" onClick={() => navigate('/reports')}>
              Export Reports
            </Button>
          </>
        }
      />

      {/* Unified Segmented KPI Strip */}
      <MetricStrip items={metricItems} />

      {/* Charts Row 1 */}
      <FadeInSection delay={0.04} className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="p-4 lg:col-span-2">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-nexus-text">Demand vs Actual Sales</h2>
              <p className="text-[11px] text-nexus-muted">Historical outbound unit fulfillment vs model expectation</p>
            </div>
            <div className="inline-flex rounded-md border border-nexus-border bg-nexus-bg p-0.5">
              {(['daily', 'weekly', 'monthly'] as const).map((g) => (
                <button
                  key={g}
                  onClick={() => setGranularity(g)}
                  className={`rounded px-2.5 py-1 text-[11px] font-medium capitalize transition-colors ${
                    granularity === g ? 'bg-blue-600 text-white' : 'text-nexus-muted hover:text-nexus-text'
                  }`}
                >
                  {g}
                </button>
              ))}
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.demand_vs_sales}>
                <defs>
                  <linearGradient id="actualFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={chart.gridStroke} vertical={false} />
                <XAxis dataKey="period" tick={chart.axisTick} axisLine={false} tickLine={false} />
                <YAxis tick={chart.axisTick} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={chart.tooltipStyle} />
                <Legend wrapperStyle={chart.legendStyle} />
                <Area
                  type="monotone"
                  dataKey="actual_sales"
                  name="Actual Sales (Units)"
                  stroke="#3B82F6"
                  strokeWidth={2}
                  fill="url(#actualFill)"
                  isAnimationActive={!reduced}
                  animationDuration={420}
                />
                <Area
                  type="monotone"
                  dataKey="predicted_demand"
                  name="Predicted Demand"
                  stroke="#14B8A6"
                  strokeWidth={2}
                  strokeDasharray="4 4"
                  fill="none"
                  isAnimationActive={!reduced}
                  animationDuration={420}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div>
            <h2 className="text-sm font-semibold text-nexus-text">Inventory Distribution</h2>
            <p className="text-[11px] text-nexus-muted">Share of stock valuation by product category</p>
          </div>
          <div className="h-44 w-full my-1">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.category_distribution}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={48}
                  outerRadius={72}
                  paddingAngle={2}
                  stroke="none"
                >
                  {data.category_distribution.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(value: number) => formatINR(value)} contentStyle={chart.tooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1.5 border-t border-nexus-border pt-2.5">
            {data.category_distribution.map((cat) => (
              <div key={cat.name} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="h-2 w-2 rounded-sm shrink-0" style={{ backgroundColor: cat.color }} />
                  <span className="truncate text-nexus-text">{cat.name}</span>
                </div>
                <span className="text-nexus-muted font-mono tabular-nums text-[11px]">
                  {cat.share_pct}% • {formatINR(cat.value, true)}
                </span>
              </div>
            ))}
          </div>
        </Card>
      </FadeInSection>

      {/* Supply Chain Performance & Critical Alerts */}
      <FadeInSection delay={0.08} className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="p-4 lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-nexus-text">Supply Chain Performance by Hub</h2>
              <p className="text-[11px] text-nexus-muted">Warehouse capacity utilization, fulfillment rate, and SLA score</p>
            </div>
            <button
              onClick={() => navigate('/warehouses')}
              className="inline-flex items-center gap-1 text-xs font-medium text-blue-500 hover:text-blue-400"
            >
              Compare Hubs <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.warehouse_performance} barGap={6}>
                <CartesianGrid strokeDasharray="3 3" stroke={chart.gridStroke} vertical={false} />
                <XAxis dataKey="code" tick={chart.axisTick} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={chart.axisTick} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={chart.tooltipStyle} />
                <Legend wrapperStyle={chart.legendStyle} />
                <Bar dataKey="utilization_pct" name="Utilization (%)" fill="#3B82F6" radius={[3, 3, 0, 0]} isAnimationActive={!reduced} animationDuration={420} />
                <Bar dataKey="fulfillment_rate" name="Fulfillment (%)" fill="#14B8A6" radius={[3, 3, 0, 0]} isAnimationActive={!reduced} animationDuration={420} />
                <Bar dataKey="performance_score" name="SLA Score" fill="#6366F1" radius={[3, 3, 0, 0]} isAnimationActive={!reduced} animationDuration={420} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-4 flex flex-col">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-nexus-text">Critical Alerts</h2>
            <Badge tone="red">{data.critical_alerts.length} Active</Badge>
          </div>
          <div className="flex-1 divide-y divide-nexus-border">
            {data.critical_alerts.map((alert) => (
              <div
                key={alert.id}
                onClick={() => navigate(alert.route)}
                className="group cursor-pointer py-2.5 first:pt-0 last:pb-0"
              >
                <div className="flex items-center justify-between gap-2">
                  <Badge tone={statusToTone(alert.severity)}>{alert.category}</Badge>
                  <ArrowUpRight className="h-3.5 w-3.5 text-nexus-muted transition-transform group-hover:translate-x-0.5 group-hover:text-blue-400" />
                </div>
                <div className="mt-1 truncate text-xs font-medium text-nexus-text group-hover:text-blue-400">
                  {alert.title}
                </div>
                <div className="mt-0.5 text-[11px] text-nexus-muted">{alert.detail}</div>
              </div>
            ))}
          </div>
        </Card>
      </FadeInSection>

      {/* Recent Activities & AI Recommendations */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-nexus-text">Recent Operations Activity</h2>
            <Clock className="h-3.5 w-3.5 text-nexus-muted" />
          </div>
          <div className="divide-y divide-nexus-border">
            {data.recent_activities.map((act) => (
              <div key={act.id} className="flex items-start justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <Badge
                      tone={statusToTone(
                        act.severity === 'critical'
                          ? 'Critical'
                          : act.severity === 'warning'
                            ? 'Low Stock'
                            : act.severity === 'success'
                              ? 'In Stock'
                              : 'Ordered'
                      )}
                    >
                      {act.type}
                    </Badge>
                    <span className="truncate text-xs font-medium text-nexus-text">{act.title}</span>
                  </div>
                  <p className="mt-0.5 truncate text-[11px] text-nexus-muted">{act.description}</p>
                </div>
                <span className="shrink-0 font-mono text-[11px] text-nexus-muted">{act.timestamp}</span>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-teal-400" />
              <h2 className="text-sm font-semibold text-nexus-text">AI Recommendations</h2>
            </div>
            <button
              onClick={() => navigate('/insights')}
              className="inline-flex items-center gap-1 text-xs font-medium text-blue-500 hover:text-blue-400"
            >
              View All <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="divide-y divide-nexus-border">
            {data.ai_recommendations.map((rec) => (
              <div
                key={rec.id}
                onClick={() => navigate('/insights')}
                className="group cursor-pointer py-2.5 first:pt-0 last:pb-0"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <Badge tone="blue">{rec.module}</Badge>
                    <Badge tone={statusToTone(rec.priority)}>{rec.priority}</Badge>
                  </div>
                  <Badge tone={statusToTone(rec.status)}>{rec.status}</Badge>
                </div>
                <p className="mt-1.5 text-xs font-medium text-nexus-text group-hover:text-blue-400">{rec.title}</p>
                <p className="mt-0.5 text-[11px] text-teal-500 dark:text-teal-400">{rec.expected_impact}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};
