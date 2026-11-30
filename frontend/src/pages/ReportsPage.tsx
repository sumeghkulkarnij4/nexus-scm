import React, { useEffect, useState } from 'react';
import { Download, FileText, FileSpreadsheet } from 'lucide-react';
import { apiFetch, downloadFile } from '@/services/api';
import { Badge, Button, Card, Input, PageHeader, Select, Skeleton, useToast } from '@/components/ui/Primitives';

interface ReportPreview {
  report_type: string;
  title: string;
  generated_on: string;
  row_count: number;
  columns: string[];
  rows: Array<Array<string | number>>;
}

interface MetaOptions {
  warehouses: Array<{ id: number; code: string; name: string }>;
  products: Array<{ id: number; sku: string; name: string }>;
}

const REPORT_TYPES = [
  { id: 'inventory_health', label: 'Inventory Health Report' },
  { id: 'demand_forecast', label: 'Demand Forecast Report' },
  { id: 'supplier_performance', label: 'Supplier Performance Report' },
  { id: 'transportation_cost', label: 'Transportation Cost Report' },
  { id: 'supply_chain_risk', label: 'Supply Chain Risk Report' },
];

export const ReportsPage: React.FC = () => {
  const { toast } = useToast();
  const [reportType, setReportType] = useState('inventory_health');
  const [warehouseId, setWarehouseId] = useState('');
  const [productId, setProductId] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const [meta, setMeta] = useState<MetaOptions | null>(null);
  const [preview, setPreview] = useState<ReportPreview | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<MetaOptions>('/inventory/meta').then((m) => setMeta({ warehouses: m.warehouses, products: m.products }));
  }, []);

  const buildQueryString = () => {
    const p = new URLSearchParams({ report_type: reportType });
    if (warehouseId) p.set('warehouse_id', warehouseId);
    if (productId) p.set('product_id', productId);
    if (startDate) p.set('start_date', startDate);
    if (endDate) p.set('end_date', endDate);
    return p.toString();
  };

  useEffect(() => {
    setLoading(true);
    apiFetch<ReportPreview>(`/reports/preview?${buildQueryString()}`)
      .then(setPreview)
      .finally(() => setLoading(false));
  }, [reportType, warehouseId, productId, startDate, endDate]);

  const handleExport = async (fmt: 'csv' | 'pdf') => {
    try {
      await downloadFile(`/reports/export?format=${fmt}&${buildQueryString()}`, `nexus_${reportType}.${fmt}`);
      toast(`Exported ${fmt.toUpperCase()} report`, 'success');
    } catch (err: any) {
      toast(err?.message || 'Export failed', 'error');
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Reports & Export Center"
        description="Generate filtered CSV spreadsheets and formatted PDF executive reports directly from persisted operational tables"
        badge={<Badge tone="teal">Live DB Query</Badge>}
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => handleExport('csv')}>
              <FileSpreadsheet className="h-3.5 w-3.5 text-teal-400" /> Export CSV
            </Button>
            <Button size="sm" onClick={() => handleExport('pdf')}>
              <Download className="h-3.5 w-3.5" /> Export PDF
            </Button>
          </>
        }
      />

      <Card className="p-4 space-y-3">
        <div className="flex flex-wrap gap-1.5">
          {REPORT_TYPES.map((rt) => (
            <button
              key={rt.id}
              onClick={() => setReportType(rt.id)}
              className={`rounded-md border px-3 py-1.5 text-xs font-medium transition-colors ${
                reportType === rt.id
                  ? 'border-blue-500/50 bg-blue-600/15 text-blue-500 dark:text-blue-300'
                  : 'border-nexus-border bg-nexus-bg text-nexus-muted hover:text-nexus-text'
              }`}
            >
              {rt.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 pt-1">
          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Warehouse Filter</label>
            <Select value={warehouseId} onChange={(e) => setWarehouseId(e.target.value)}>
              <option value="">All Warehouses</option>
              {meta?.warehouses.map((w) => <option key={w.id} value={w.id}>{w.code} — {w.name}</option>)}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Product Filter</label>
            <Select value={productId} onChange={(e) => setProductId(e.target.value)}>
              <option value="">All Products</option>
              {meta?.products.map((p) => <option key={p.id} value={p.id}>{p.sku} — {p.name}</option>)}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">From Date</label>
            <Input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">To Date</label>
            <Input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </div>
        </div>
      </Card>

      <Card className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-nexus-border px-4 py-3">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-blue-400" />
            <span className="text-xs font-semibold">{preview?.title || 'Report Preview'}</span>
          </div>
          {preview && (
            <span className="text-[11px] text-nexus-muted tabular-nums">
              {preview.row_count} rows • Generated {preview.generated_on}
            </span>
          )}
        </div>
        {loading && !preview ? (
          <div className="p-4"><Skeleton className="h-64" /></div>
        ) : (
          <div className="max-h-[480px] overflow-auto">
            <table className="w-full text-left text-xs tabular-nums">
              <thead className="sticky top-0 border-b border-nexus-border bg-nexus-card text-[11px] uppercase tracking-wider text-nexus-muted">
                <tr>
                  {preview?.columns.map((c) => (
                    <th key={c} className="px-3.5 py-2.5 font-medium whitespace-nowrap">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-nexus-border">
                {preview?.rows.slice(0, 60).map((row, rIdx) => (
                  <tr key={rIdx} className="hover:bg-nexus-elevated/35 transition-colors">
                    {row.map((cell, cIdx) => (
                      <td key={cIdx} className="px-3.5 py-2 whitespace-nowrap text-xs">
                        {String(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
                {preview && preview.rows.length === 0 && (
                  <tr>
                    <td colSpan={preview.columns.length} className="px-4 py-8 text-center text-xs text-nexus-muted">
                      No matching rows for the selected filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
