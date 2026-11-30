import React, { useEffect, useState } from 'react';
import { RefreshCw, ShieldAlert } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { apiFetch } from '@/services/api';
import {
  Badge,
  Button,
  Card,
  MetricStrip,
  PageHeader,
  Select,
  Skeleton,
  statusToTone,
  useToast,
} from '@/components/ui/Primitives';
import { useChartTheme } from '@/components/charts/ChartTheme';

interface RiskItem {
  id: number;
  code: string;
  title: string;
  category: string;
  severity: string;
  risk_score: number;
  affected_entity_type: string;
  affected_entity_name: string;
  predicted_impact: string;
  suggested_mitigation: string;
  scoring_method: string;
  status: string;
  detected_at: string;
}

interface RiskResponse {
  scoring_method: string;
  summary: {
    overall_risk_index: number;
    open_events: number;
    by_severity: Record<string, number>;
    by_category: Array<{ category: string; count: number }>;
  };
  items: RiskItem[];
}

export const RiskMonitoringPage: React.FC = () => {
  const { toast } = useToast();
  const chart = useChartTheme();
  const [data, setData] = useState<RiskResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [recalculating, setRecalculating] = useState(false);
  const [severityFilter, setSeverityFilter] = useState('All');
  const [categoryFilter, setCategoryFilter] = useState('All');

  const loadRisks = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (severityFilter !== 'All') params.set('severity', severityFilter);
      if (categoryFilter !== 'All') params.set('category', categoryFilter);
      const res = await apiFetch<RiskResponse>(`/risks?${params.toString()}`);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRisks();
  }, [severityFilter, categoryFilter]);

  const handleRecalculate = async () => {
    setRecalculating(true);
    try {
      const res = await apiFetch<{ message: string }>('/risks/recalculate', { method: 'POST' });
      toast(res.message, 'success');
      loadRisks();
    } finally {
      setRecalculating(false);
    }
  };

  const updateStatus = async (id: number, statusVal: string) => {
    await apiFetch(`/risks/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status: statusVal }),
    });
    toast(`Risk status updated to ${statusVal}`, 'info');
    loadRisks();
  };

  if (loading && !data) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Supply Chain Risk Intelligence"
        description="Explicitly weighted multi-signal scoring across supplier delays, stockout exposure, hub congestion, and transit SLAs"
        badge={<Badge tone="blue">{data?.scoring_method || 'Transparent Rule-Weighted Risk Engine'}</Badge>}
        actions={
          <Button size="sm" onClick={handleRecalculate} disabled={recalculating}>
            <RefreshCw className={`h-3.5 w-3.5 ${recalculating ? 'animate-spin' : ''}`} />
            {recalculating ? 'Evaluating...' : 'Run Risk Engine'}
          </Button>
        }
      />

      {data && (
        <>
          <MetricStrip
            items={[
              {
                label: 'Network Risk Index',
                value: `${data.summary.overall_risk_index}/100`,
                sub: `${data.summary.open_events} active alerts`,
                toneClass: 'text-amber-400',
              },
              {
                label: 'Critical Severity',
                value: data.summary.by_severity.Critical || 0,
                sub: 'Immediate mitigation required',
                toneClass: 'text-rose-400',
              },
              {
                label: 'High Severity',
                value: data.summary.by_severity.High || 0,
                sub: 'Elevated operational exposure',
                toneClass: 'text-amber-400',
              },
              {
                label: 'Medium Severity',
                value: data.summary.by_severity.Medium || 0,
                sub: 'Under scheduled monitoring',
              },
              {
                label: 'Low Severity',
                value: data.summary.by_severity.Low || 0,
                sub: 'Within tolerance bounds',
                toneClass: 'text-emerald-400',
              },
            ]}
          />

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <Card className="p-4">
              <h2 className="mb-3 text-sm font-semibold">Active Risks by Category</h2>
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.summary.by_category} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke={chart.gridStroke} horizontal={false} />
                    <XAxis type="number" tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <YAxis type="category" dataKey="category" width={130} tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={chart.tooltipStyle} />
                    <Bar dataKey="count" name="Events" fill="#3B82F6" radius={[0, 3, 3, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-4 lg:col-span-2">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold">Risk History & Mitigation Timeline</h2>
                <div className="flex items-center gap-2">
                  <Select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="w-36">
                    {['All', 'Critical', 'High', 'Medium', 'Low'].map((s) => (
                      <option key={s} value={s}>Severity: {s}</option>
                    ))}
                  </Select>
                  <Select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="w-48">
                    {['All', 'Supplier Delay', 'Inventory Shortage', 'Warehouse Capacity', 'Transportation Disruption'].map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </Select>
                </div>
              </div>

              <div className="divide-y divide-nexus-border rounded-md border border-nexus-border max-h-[460px] overflow-y-auto">
                {data.items.map((item) => (
                  <div key={item.id} className="p-3.5 hover:bg-nexus-elevated/30 transition-colors">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0" />
                        <span className="font-mono text-[11px] font-medium text-blue-500 dark:text-blue-400">{item.code}</span>
                        <Badge tone={statusToTone(item.severity)}>
                          {item.severity} ({item.risk_score})
                        </Badge>
                        <Badge tone="neutral">{item.category}</Badge>
                      </div>
                      <select
                        value={item.status}
                        onChange={(e) => updateStatus(item.id, e.target.value)}
                        className="h-7 rounded border border-nexus-border bg-nexus-bg px-2 text-[11px] text-nexus-text focus:outline-none"
                      >
                        {['Open', 'Monitoring', 'Mitigated', 'Resolved'].map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>
                    </div>
                    <h3 className="mt-2 text-xs font-semibold text-nexus-text">{item.title}</h3>
                    <p className="mt-1 text-[11px] text-nexus-muted">
                      <span className="font-medium text-nexus-text">Impact: </span>{item.predicted_impact}
                    </p>
                    <p className="mt-1 text-[11px] text-teal-500 dark:text-teal-400">
                      <span className="font-medium">Suggested Mitigation: </span>{item.suggested_mitigation}
                    </p>
                    <div className="mt-2 flex items-center justify-between text-[10px] text-nexus-muted">
                      <span>Affected: {item.affected_entity_name}</span>
                      <span className="font-mono">{item.detected_at}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
};
