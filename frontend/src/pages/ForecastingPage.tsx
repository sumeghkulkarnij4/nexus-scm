import React, { useEffect, useMemo, useState } from 'react';
import { Play, Download, Cpu, CheckCircle2, Calendar, BarChart3, FileText } from 'lucide-react';
import {
  ResponsiveContainer,
  ComposedChart,
  Area,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { apiFetch, downloadFile } from '@/services/api';
import {
  Badge,
  Button,
  Card,
  MetricStrip,
  PageHeader,
  Select,
  Skeleton,
  useToast,
} from '@/components/ui/Primitives';
import { useChartTheme } from '@/components/charts/ChartTheme';
import { formatDateDDMMMYYYY, formatNumber } from '@/utils/format';

interface ForecastOptionData {
  categories: Array<{ id: number; name: string; code: string }>;
  warehouses: Array<{ id: number; code: string; name: string; city: string }>;
  products: Array<{ id: number; sku: string; name: string; category_id: number; category_name: string }>;
}

interface ForecastPoint {
  date: string;
  actual?: number;
  predicted?: number;
  lower_bound?: number;
  upper_bound?: number;
}

interface ModelRow {
  key: string;
  model: string;
  mae: number;
  rmse: number;
  mape: number;
  selected: boolean;
}

interface ActiveForecast {
  forecast_id: number;
  product: { id: number; sku: string; name: string };
  warehouse: { id: number; code: string; name: string } | null;
  forecast_date: string;
  model_used: string;
  horizon_days: number;
  metrics: { mae: number; rmse: number; mape: number };
  total_predicted_units: number;
  historical_series?: ForecastPoint[];
  validation_series: ForecastPoint[];
  forecast_series: ForecastPoint[];
  model_comparison: ModelRow[];
}

interface ForecastHistoryItem {
  id: number;
  product_id: number;
  product_sku: string;
  product_name: string;
  warehouse_code: string;
  warehouse_name: string;
  horizon_days: number;
  model_used: string;
  mae: number;
  rmse: number;
  mape: number;
  total_predicted_units: number;
  forecast_date: string;
  forecast_series: ForecastPoint[];
  validation_series: ForecastPoint[];
  model_comparison: ModelRow[];
}

export const ForecastingPage: React.FC = () => {
  const { toast } = useToast();
  const chart = useChartTheme();
  const [options, setOptions] = useState<ForecastOptionData | null>(null);
  const [history, setHistory] = useState<ForecastHistoryItem[]>([]);
  const [active, setActive] = useState<ActiveForecast | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const [selectedCategoryId, setSelectedCategoryId] = useState<number | ''>('');
  const [productId, setProductId] = useState<number | ''>('');
  const [warehouseId, setWarehouseId] = useState<number | ''>('');
  const [horizonDays, setHorizonDays] = useState<number>(30);
  const [modelPref, setModelPref] = useState<'auto' | 'random_forest' | 'xgboost' | 'baseline'>('auto');

  useEffect(() => {
    setLoading(true);
    Promise.all([
      apiFetch<ForecastOptionData>('/forecasting/options'),
      apiFetch<ForecastHistoryItem[]>('/forecasting/history?limit=12'),
    ])
      .then(([opts, hist]) => {
        setOptions(opts);
        setHistory(hist);
        if (opts.products.length > 0) setProductId(opts.products[0].id);
        if (hist.length > 0) {
          const h = hist[0];
          setActive({
            forecast_id: h.id,
            product: { id: h.product_id, sku: h.product_sku, name: h.product_name },
            warehouse: h.warehouse_code === 'ALL' ? null : { id: 0, code: h.warehouse_code, name: h.warehouse_name },
            forecast_date: h.forecast_date,
            model_used: h.model_used,
            horizon_days: h.horizon_days,
            metrics: { mae: h.mae, rmse: h.rmse, mape: h.mape },
            total_predicted_units: h.total_predicted_units,
            validation_series: h.validation_series,
            forecast_series: h.forecast_series,
            model_comparison: h.model_comparison,
          });
        }
      })
      .finally(() => setLoading(false));
  }, []);

  const filteredProducts = useMemo(() => {
    if (!options) return [];
    if (!selectedCategoryId) return options.products;
    return options.products.filter((p) => p.category_id === selectedCategoryId);
  }, [options, selectedCategoryId]);

  useEffect(() => {
    if (filteredProducts.length > 0 && !filteredProducts.some((p) => p.id === productId)) {
      setProductId(filteredProducts[0].id);
    }
  }, [filteredProducts, productId]);

  const handleRunForecast = async () => {
    if (!productId) return;
    setRunning(true);
    try {
      const res = await apiFetch<ActiveForecast>('/forecasting/run', {
        method: 'POST',
        body: JSON.stringify({
          product_id: Number(productId),
          warehouse_id: warehouseId ? Number(warehouseId) : null,
          horizon_days: horizonDays,
          model_preference: modelPref,
        }),
      });
      setActive(res);
      const hist = await apiFetch<ForecastHistoryItem[]>('/forecasting/history?limit=12');
      setHistory(hist);
      toast(`Forecast generated with ${res.model_used} (MAPE ${res.metrics.mape}%)`, 'success');
    } catch (err: any) {
      toast(err?.message || 'Forecast generation failed', 'error');
    } finally {
      setRunning(false);
    }
  };

  const combinedChartData = useMemo(() => {
    if (!active) return [];
    const past = (active.historical_series || []).map((pt) => ({
      date: pt.date.slice(5),
      actual: pt.actual,
      predicted: null as number | null,
      ciRange: null as [number, number] | null,
    }));

    const basePast =
      past.length > 0
        ? past
        : active.validation_series.map((v) => ({
            date: v.date.slice(5),
            actual: v.actual ?? null,
            predicted: v.predicted ?? null,
            ciRange: null as [number, number] | null,
          }));

    const future = active.forecast_series.map((f) => ({
      date: f.date.slice(5),
      actual: null as number | null,
      predicted: f.predicted ?? null,
      ciRange:
        f.lower_bound !== undefined && f.upper_bound !== undefined
          ? ([f.lower_bound, f.upper_bound] as [number, number])
          : null,
    }));

    return [...basePast, ...future];
  }, [active]);

  const selectFromHistory = (h: ForecastHistoryItem) => {
    setActive({
      forecast_id: h.id,
      product: { id: h.product_id, sku: h.product_sku, name: h.product_name },
      warehouse: h.warehouse_code === 'ALL' ? null : { id: 0, code: h.warehouse_code, name: h.warehouse_name },
      forecast_date: h.forecast_date,
      model_used: h.model_used,
      horizon_days: h.horizon_days,
      metrics: { mae: h.mae, rmse: h.rmse, mape: h.mape },
      total_predicted_units: h.total_predicted_units,
      validation_series: h.validation_series,
      forecast_series: h.forecast_series,
      model_comparison: h.model_comparison,
    });
  };

  if (loading && !options) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-24" />
        <Skeleton className="h-96" />
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="AI Demand Forecasting Pipeline"
        description="Chronological lag-feature training with time-based holdout split (zero data leakage) and 90% prediction intervals"
        badge={<Badge tone="blue">Scikit-Learn + XGBoost</Badge>}
        actions={
          active && (
            <>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => downloadFile(`/forecasting/${active.forecast_id}/export?format=csv`, `forecast_${active.product.sku}.csv`)}
              >
                <Download className="h-3.5 w-3.5" /> CSV Report
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => downloadFile(`/forecasting/${active.forecast_id}/export?format=pdf`, `forecast_${active.product.sku}.pdf`)}
              >
                <FileText className="h-3.5 w-3.5" /> PDF Report
              </Button>
            </>
          )
        }
      />

      {/* Parameter Control Bar */}
      <Card className="p-3.5">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Category Filter</label>
            <Select
              value={selectedCategoryId}
              onChange={(e) => setSelectedCategoryId(e.target.value ? Number(e.target.value) : '')}
            >
              <option value="">All Categories</option>
              {options?.categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </Select>
          </div>

          <div className="lg:col-span-2">
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Product SKU</label>
            <Select value={productId} onChange={(e) => setProductId(Number(e.target.value))}>
              {filteredProducts.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.sku} — {p.name}
                </option>
              ))}
            </Select>
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Warehouse</label>
            <Select value={warehouseId} onChange={(e) => setWarehouseId(e.target.value ? Number(e.target.value) : '')}>
              <option value="">Network Total (All)</option>
              {options?.warehouses.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.code} — {w.city}
                </option>
              ))}
            </Select>
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Horizon & Model</label>
            <div className="grid grid-cols-2 gap-1.5">
              <Select value={horizonDays} onChange={(e) => setHorizonDays(Number(e.target.value))}>
                {[7, 14, 30, 60, 90].map((d) => (
                  <option key={d} value={d}>{d} Days</option>
                ))}
              </Select>
              <Select value={modelPref} onChange={(e) => setModelPref(e.target.value as any)}>
                <option value="auto">Auto Best</option>
                <option value="random_forest">Random Forest</option>
                <option value="xgboost">XGBoost</option>
                <option value="baseline">Baseline</option>
              </Select>
            </div>
          </div>

          <div className="flex items-end">
            <Button onClick={handleRunForecast} disabled={running || !productId} size="sm" className="w-full">
              <Play className="h-3.5 w-3.5" />
              {running ? 'Training ML...' : 'Generate Forecast'}
            </Button>
          </div>
        </div>
      </Card>

      {active && (
        <>
          <MetricStrip
            items={[
              {
                label: `Predicted ${active.horizon_days}d Demand`,
                value: `${formatNumber(active.total_predicted_units)} Units`,
                sub: `${active.product.sku} • ${active.warehouse ? active.warehouse.code : 'All Hubs'}`,
                toneClass: 'text-teal-400',
              },
              {
                label: 'Selected Model',
                value: <span className="text-xs font-semibold leading-tight block">{active.model_used}</span>,
                sub: formatDateDDMMMYYYY(active.forecast_date),
                icon: <Cpu className="h-3.5 w-3.5 text-blue-400" />,
              },
              {
                label: 'Holdout MAE',
                value: <span className="font-mono">{active.metrics.mae}</span>,
                sub: 'Mean Absolute Error',
              },
              {
                label: 'Holdout RMSE',
                value: <span className="font-mono">{active.metrics.rmse}</span>,
                sub: 'Root Mean Squared Error',
              },
              {
                label: 'Holdout MAPE',
                value: <span className="font-mono text-teal-400">{active.metrics.mape}%</span>,
                sub: 'Zero-safe percentage error',
                icon: <Calendar className="h-3.5 w-3.5 text-nexus-muted" />,
              },
            ]}
          />

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <Card className="p-4 lg:col-span-2">
              <div className="mb-3 flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold text-nexus-text">
                    Historical Sales & {active.horizon_days}-Day Forecast
                  </h2>
                  <p className="text-[11px] text-nexus-muted">
                    Includes 90% confidence interval band derived from out-of-sample residuals / tree quantiles
                  </p>
                </div>
                <Badge tone="teal">Time-Ordered Split</Badge>
              </div>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={combinedChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke={chart.gridStroke} vertical={false} />
                    <XAxis dataKey="date" tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <YAxis tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={chart.tooltipStyle} />
                    <Legend wrapperStyle={chart.legendStyle} />
                    <Area
                      type="monotone"
                      dataKey="ciRange"
                      name="90% Confidence Band"
                      stroke="none"
                      fill="#14B8A6"
                      fillOpacity={0.16}
                    />
                    <Line type="monotone" dataKey="actual" name="Historical Actual" stroke="#3B82F6" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="predicted" name="Forecasted Demand" stroke="#14B8A6" strokeWidth={2} dot={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-4">
              <div className="mb-3 flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold text-nexus-text">Validation: Predicted vs Actual</h2>
                  <p className="text-[11px] text-nexus-muted">Out-of-sample chronological test window</p>
                </div>
                <BarChart3 className="h-4 w-4 text-blue-400" />
              </div>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={active.validation_series.map((v) => ({ ...v, date: v.date.slice(5) }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke={chart.gridStroke} vertical={false} />
                    <XAxis dataKey="date" tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <YAxis tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={chart.tooltipStyle} />
                    <Legend wrapperStyle={chart.legendStyle} />
                    <Line type="monotone" dataKey="actual" name="Actual" stroke="#3B82F6" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="predicted" name="Predicted" stroke="#F59E0B" strokeWidth={2} strokeDasharray="3 3" dot={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card className="p-4">
              <h2 className="mb-3 text-sm font-semibold text-nexus-text">Model Benchmark Comparison (Holdout Split)</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs tabular-nums">
                  <thead>
                    <tr className="border-b border-nexus-border text-[11px] uppercase tracking-wider text-nexus-muted">
                      <th className="py-2 pr-3 font-medium">Model</th>
                      <th className="py-2 px-3 font-medium text-right">MAE</th>
                      <th className="py-2 px-3 font-medium text-right">RMSE</th>
                      <th className="py-2 px-3 font-medium text-right">MAPE</th>
                      <th className="py-2 pl-3 font-medium text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-nexus-border">
                    {active.model_comparison.map((m) => (
                      <tr key={m.key}>
                        <td className="py-2.5 pr-3 font-medium text-nexus-text">{m.model}</td>
                        <td className="py-2.5 px-3 font-mono text-right">{m.mae}</td>
                        <td className="py-2.5 px-3 font-mono text-right">{m.rmse}</td>
                        <td className="py-2.5 px-3 font-mono text-right">{m.mape}%</td>
                        <td className="py-2.5 pl-3 text-right">
                          {m.selected ? (
                            <Badge tone="teal">
                              <CheckCircle2 className="h-3 w-3" /> Selected
                            </Badge>
                          ) : (
                            <span className="text-[11px] text-nexus-muted">Evaluated</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card className="p-4">
              <h2 className="mb-3 text-sm font-semibold text-nexus-text">Recent Persisted Forecasts</h2>
              <div className="max-h-60 divide-y divide-nexus-border overflow-y-auto">
                {history.map((h) => (
                  <button
                    key={h.id}
                    onClick={() => selectFromHistory(h)}
                    className={`flex w-full items-center justify-between gap-3 px-2.5 py-2.5 text-left transition-colors hover:bg-nexus-elevated/50 ${
                      active.forecast_id === h.id ? 'bg-blue-600/10' : ''
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="truncate text-xs font-medium text-nexus-text">
                        <span className="font-mono text-blue-400 mr-1.5">{h.product_sku}</span>
                        {h.product_name}
                      </div>
                      <div className="text-[11px] text-nexus-muted">
                        {h.model_used} • {h.horizon_days}d • {h.warehouse_code}
                      </div>
                    </div>
                    <div className="shrink-0 text-right tabular-nums">
                      <div className="text-xs font-mono font-medium text-teal-400">
                        {formatNumber(h.total_predicted_units)} u
                      </div>
                      <div className="text-[10px] text-nexus-muted">MAPE {h.mape}%</div>
                    </div>
                  </button>
                ))}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
};
