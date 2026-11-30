import React, { useEffect, useState } from 'react';
import { Sparkles, RefreshCw, CheckCircle2, Clock, PlayCircle, XCircle } from 'lucide-react';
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

interface InsightItem {
  id: number;
  code: string;
  module: string;
  priority: string;
  title: string;
  explanation: string;
  supporting_data: Record<string, any>;
  recommended_action: string;
  expected_impact: string;
  status: string;
  timestamp: string;
}

interface InsightsResponse {
  engine_mode: string;
  counts: {
    total: number;
    pending: number;
    in_progress: number;
    completed: number;
    dismissed: number;
  };
  items: InsightItem[];
}

function formatEvidenceKey(key: string): string {
  return key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

export const InsightsPage: React.FC = () => {
  const { toast } = useToast();
  const [data, setData] = useState<InsightsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [moduleFilter, setModuleFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');

  const loadInsights = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (moduleFilter !== 'All') params.set('module', moduleFilter);
      if (statusFilter !== 'All') params.set('status', statusFilter);
      const res = await apiFetch<InsightsResponse>(`/insights?${params.toString()}`);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInsights();
  }, [moduleFilter, statusFilter]);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const res = await apiFetch<{ message: string }>('/insights/refresh', { method: 'POST' });
      toast(res.message, 'success');
      loadInsights();
    } finally {
      setRefreshing(false);
    }
  };

  const updateStatus = async (id: number, statusVal: string) => {
    await apiFetch(`/insights/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status: statusVal }),
    });
    toast(`Recommendation marked as ${statusVal}`, 'success');
    loadInsights();
  };

  if (loading && !data) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="AI Insights & Action Center"
        description={data?.engine_mode || 'Synthesizes signals from demand forecasting, inventory EOQ, suppliers, and routing'}
        badge={<Badge tone="teal">Cross-Module Intelligence</Badge>}
        actions={
          <Button size="sm" onClick={handleRefresh} disabled={refreshing}>
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
            {refreshing ? 'Analyzing DB...' : 'Synthesize New Insights'}
          </Button>
        }
      />

      {data && (
        <>
          <MetricStrip
            items={[
              {
                label: 'Pending Review',
                value: data.counts.pending,
                sub: 'Awaiting planner action',
                icon: <Clock className="h-3.5 w-3.5 text-amber-400" />,
              },
              {
                label: 'In Progress',
                value: data.counts.in_progress,
                sub: 'Active execution',
                icon: <PlayCircle className="h-3.5 w-3.5 text-blue-400" />,
              },
              {
                label: 'Completed',
                value: data.counts.completed,
                sub: 'Implemented into ops',
                icon: <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />,
                toneClass: 'text-emerald-400',
              },
              {
                label: 'Dismissed',
                value: data.counts.dismissed,
                sub: 'Archived signals',
                icon: <XCircle className="h-3.5 w-3.5 text-nexus-muted" />,
              },
            ]}
          />

          <Card className="p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-1.5">
                {['All', 'Demand', 'Inventory', 'Supplier', 'Transportation', 'Risk'].map((m) => (
                  <button
                    key={m}
                    onClick={() => setModuleFilter(m)}
                    className={`rounded-md border px-2.5 py-1 text-xs font-medium transition-colors ${
                      moduleFilter === m
                        ? 'border-blue-500/50 bg-blue-600/15 text-blue-500 dark:text-blue-300'
                        : 'border-nexus-border bg-nexus-bg text-nexus-muted hover:text-nexus-text'
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
              <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="w-44">
                {['All', 'Pending', 'In Progress', 'Completed', 'Dismissed'].map((s) => (
                  <option key={s} value={s}>Status: {s}</option>
                ))}
              </Select>
            </div>
          </Card>

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            {data.items.map((rec) => (
              <Card key={rec.id} className="p-4 flex flex-col justify-between">
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Sparkles className="h-3.5 w-3.5 text-teal-400" />
                      <span className="font-mono text-[11px] font-medium text-blue-500 dark:text-blue-400">{rec.code}</span>
                      <Badge tone="blue">{rec.module}</Badge>
                      <Badge tone={statusToTone(rec.priority)}>{rec.priority}</Badge>
                    </div>
                    <Badge tone={statusToTone(rec.status)}>{rec.status}</Badge>
                  </div>

                  <h3 className="mt-2.5 text-xs font-semibold text-nexus-text leading-snug">{rec.title}</h3>
                  <p className="mt-1.5 text-xs text-nexus-muted">{rec.explanation}</p>

                  <div className="mt-3 rounded-md border border-nexus-border bg-nexus-bg/70 p-3 text-[11px] space-y-1.5">
                    <div>
                      <span className="font-medium text-nexus-text">Recommended Action: </span>
                      <span className="text-nexus-muted">{rec.recommended_action}</span>
                    </div>
                    <div>
                      <span className="font-medium text-teal-500 dark:text-teal-400">Expected Impact: </span>
                      <span className="text-teal-600 dark:text-teal-300">{rec.expected_impact}</span>
                    </div>
                    {rec.supporting_data && Object.keys(rec.supporting_data).length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {Object.entries(rec.supporting_data).map(([k, v]) => (
                          <span
                            key={k}
                            className="inline-flex items-center gap-1 rounded border border-nexus-border bg-nexus-card px-1.5 py-0.5 text-[10px] font-mono text-nexus-muted"
                          >
                            <span className="text-nexus-text/80">{formatEvidenceKey(k)}:</span>
                            <span className="text-blue-500 dark:text-blue-400">{String(v)}</span>
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-nexus-border pt-2.5">
                  <span className="font-mono text-[10px] text-nexus-muted">{rec.timestamp}</span>
                  <div className="flex items-center gap-1.5">
                    {(['Pending', 'In Progress', 'Completed', 'Dismissed'] as const).map((st) => (
                      <button
                        key={st}
                        onClick={() => updateStatus(rec.id, st)}
                        disabled={rec.status === st}
                        className={`rounded border px-2 py-0.5 text-[11px] transition-colors ${
                          rec.status === st
                            ? 'border-blue-500/40 bg-blue-600/15 text-blue-500 dark:text-blue-300'
                            : 'border-nexus-border text-nexus-muted hover:text-nexus-text'
                        }`}
                      >
                        {st}
                      </button>
                    ))}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </>
      )}
    </div>
  );
};
