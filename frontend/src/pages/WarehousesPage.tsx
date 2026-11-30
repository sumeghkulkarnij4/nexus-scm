import React, { useEffect, useState } from 'react';
import { Warehouse as WarehouseIcon, MapPin, Phone, UserCheck, ArrowDownLeft, ArrowUpRight, Plus } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { apiFetch } from '@/services/api';
import {
  Badge,
  Button,
  Card,
  Input,
  Modal,
  PageHeader,
  Skeleton,
  statusToTone,
  useToast,
} from '@/components/ui/Primitives';
import { useChartTheme } from '@/components/charts/ChartTheme';
import { formatINR, formatNumber } from '@/utils/format';

interface WarehouseItem {
  id: number;
  code: string;
  name: string;
  city: string;
  state: string;
  latitude: number;
  longitude: number;
  total_capacity_units: number;
  occupied_units: number;
  available_units: number;
  utilization_pct: number;
  sku_count: number;
  critical_skus: number;
  inventory_value_inr: number;
  incoming_shipments: number;
  outgoing_shipments: number;
  performance_score: number;
  operating_cost_per_day: number;
  manager_name: string;
  contact_phone: string;
  is_demo: boolean;
}

interface WarehouseDetail {
  warehouse: WarehouseItem;
  inventory: Array<{
    id: number;
    sku: string;
    product_name: string;
    category: string;
    available_stock: number;
    reorder_point: number;
    eoq: number;
    status: string;
    value_inr: number;
  }>;
  shipments: Array<{
    id: number;
    shipment_code: string;
    destination_city: string;
    direction: string;
    priority: string;
    units_count: number;
    status: string;
  }>;
}

export const WarehousesPage: React.FC = () => {
  const { toast } = useToast();
  const chart = useChartTheme();
  const [warehouses, setWarehouses] = useState<WarehouseItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<WarehouseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);

  const [form, setForm] = useState({
    code: '',
    name: '',
    city: '',
    state: '',
    latitude: '23.0225',
    longitude: '72.5714',
    total_capacity_units: '15000',
    manager_name: '',
    contact_phone: '+91-79-4000-1122',
  });

  const loadWarehouses = async () => {
    setLoading(true);
    try {
      const list = await apiFetch<WarehouseItem[]>('/warehouses');
      setWarehouses(list);
      if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadWarehouses();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    apiFetch<WarehouseDetail>(`/warehouses/${selectedId}`).then(setDetail);
  }, [selectedId]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/warehouses', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          latitude: Number(form.latitude),
          longitude: Number(form.longitude),
          total_capacity_units: Number(form.total_capacity_units),
        }),
      });
      toast('Warehouse facility created', 'success');
      setCreateOpen(false);
      loadWarehouses();
    } catch (err: any) {
      toast(err?.message || 'Failed to add warehouse', 'error');
    }
  };

  if (loading && warehouses.length === 0) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Warehouse Network Management"
        description="Capacity utilization, live inventory footprint, and shipment throughput across regional fulfillment hubs"
        badge={<Badge tone="teal">DEMO DATA</Badge>}
        actions={
          <Button size="sm" onClick={() => setCreateOpen(true)}>
            <Plus className="h-3.5 w-3.5" /> Add Facility
          </Button>
        }
      />

      {/* Segmented Hub Selector Matrix */}
      <Card className="overflow-hidden">
        <div className="grid grid-cols-1 divide-y divide-nexus-border md:grid-cols-2 md:divide-y-0 md:divide-x xl:grid-cols-5">
          {warehouses.map((wh) => {
            const active = wh.id === selectedId;
            return (
              <button
                key={wh.id}
                type="button"
                onClick={() => setSelectedId(wh.id)}
                className={`relative p-4 text-left transition-colors ${
                  active ? 'bg-blue-600/8' : 'hover:bg-nexus-elevated/40'
                }`}
              >
                {active && <span className="absolute inset-x-0 top-0 h-0.5 bg-blue-500" />}
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-semibold text-blue-500 dark:text-blue-400">{wh.code}</span>
                  <Badge tone={wh.utilization_pct > 80 ? 'amber' : 'emerald'}>{wh.utilization_pct}% Util</Badge>
                </div>
                <div className="mt-1.5 text-xs font-semibold text-nexus-text truncate">{wh.name}</div>
                <div className="mt-0.5 flex items-center gap-1 text-[11px] text-nexus-muted">
                  <MapPin className="h-3 w-3" /> {wh.city}, {wh.state}
                </div>

                <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-nexus-bg">
                  <div
                    className={`h-full rounded-full ${wh.utilization_pct > 80 ? 'bg-amber-500' : 'bg-blue-500'}`}
                    style={{ width: `${Math.min(100, wh.utilization_pct)}%` }}
                  />
                </div>

                <div className="mt-2.5 grid grid-cols-2 gap-1 text-[11px] tabular-nums">
                  <div>
                    <span className="text-nexus-muted">Stock: </span>
                    <span className="font-mono font-medium">{formatNumber(wh.occupied_units)}</span>
                  </div>
                  <div className="text-right">
                    <span className="text-nexus-muted">Cap: </span>
                    <span className="font-mono">{formatNumber(wh.total_capacity_units)}</span>
                  </div>
                  <div className="text-teal-500 dark:text-teal-400 font-medium">{formatINR(wh.inventory_value_inr, true)}</div>
                  <div className="text-right text-nexus-muted">SLA {wh.performance_score}/100</div>
                </div>
              </button>
            );
          })}
        </div>
      </Card>

      <Card className="p-4">
        <h2 className="mb-3 text-sm font-semibold text-nexus-text">Capacity vs Occupied Units Comparison</h2>
        <div className="h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={warehouses}>
              <CartesianGrid strokeDasharray="3 3" stroke={chart.gridStroke} vertical={false} />
              <XAxis dataKey="code" tick={chart.axisTick} axisLine={false} tickLine={false} />
              <YAxis tick={chart.axisTick} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={chart.tooltipStyle} />
              <Legend wrapperStyle={chart.legendStyle} />
              <Bar dataKey="total_capacity_units" name="Total Capacity (Units)" fill="#475569" radius={[3, 3, 0, 0]} />
              <Bar dataKey="occupied_units" name="Occupied Units" fill="#3B82F6" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {detail && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card className="p-4">
            <div className="flex items-center gap-2 border-b border-nexus-border pb-3">
              <WarehouseIcon className="h-4 w-4 text-blue-400" />
              <h3 className="text-sm font-semibold">{detail.warehouse.name}</h3>
            </div>
            <div className="mt-3 space-y-2.5 text-xs tabular-nums">
              <div className="flex justify-between border-b border-nexus-border pb-2">
                <span className="text-nexus-muted">Hub Manager</span>
                <span className="inline-flex items-center gap-1 font-medium">
                  <UserCheck className="h-3.5 w-3.5 text-teal-400" /> {detail.warehouse.manager_name}
                </span>
              </div>
              <div className="flex justify-between border-b border-nexus-border pb-2">
                <span className="text-nexus-muted">Contact</span>
                <span className="inline-flex items-center gap-1 font-mono">
                  <Phone className="h-3 w-3 text-nexus-muted" /> {detail.warehouse.contact_phone}
                </span>
              </div>
              <div className="flex justify-between border-b border-nexus-border pb-2">
                <span className="text-nexus-muted">Daily Operating Cost</span>
                <span className="font-mono">{formatINR(detail.warehouse.operating_cost_per_day)}</span>
              </div>
              <div className="flex justify-between border-b border-nexus-border pb-2">
                <span className="text-nexus-muted">Active Shipments</span>
                <span className="inline-flex items-center gap-2 font-mono">
                  <span className="text-teal-500 dark:text-teal-400 inline-flex items-center">
                    <ArrowDownLeft className="h-3 w-3" /> {detail.warehouse.incoming_shipments}
                  </span>
                  <span className="text-blue-500 dark:text-blue-400 inline-flex items-center">
                    <ArrowUpRight className="h-3 w-3" /> {detail.warehouse.outgoing_shipments}
                  </span>
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-nexus-muted">Data Classification</span>
                <Badge tone={detail.warehouse.is_demo ? 'teal' : 'blue'}>
                  {detail.warehouse.is_demo ? 'DEMO RECORD' : 'OPERATIONAL'}
                </Badge>
              </div>
            </div>

            <h4 className="mt-5 mb-2 text-[11px] font-semibold uppercase tracking-wider text-nexus-muted">
              Recent Hub Shipments
            </h4>
            <div className="divide-y divide-nexus-border rounded-md border border-nexus-border">
              {detail.shipments.slice(0, 5).map((s) => (
                <div key={s.id} className="flex items-center justify-between px-3 py-2 text-[11px]">
                  <div>
                    <span className="font-mono text-nexus-text">{s.shipment_code}</span>
                    <span className="ml-1.5 text-nexus-muted">→ {s.destination_city}</span>
                  </div>
                  <Badge tone={statusToTone(s.status)}>{s.status}</Badge>
                </div>
              ))}
            </div>
          </Card>

          <Card className="overflow-hidden lg:col-span-2">
            <div className="flex items-center justify-between border-b border-nexus-border px-4 py-3">
              <h3 className="text-sm font-semibold">Inventory Stored at {detail.warehouse.code}</h3>
              <span className="text-xs text-nexus-muted tabular-nums">{detail.inventory.length} SKUs</span>
            </div>
            <div className="max-h-96 overflow-y-auto">
              <table className="w-full text-left text-xs tabular-nums">
                <thead className="sticky top-0 border-b border-nexus-border bg-nexus-card text-[11px] uppercase tracking-wider text-nexus-muted">
                  <tr>
                    <th className="px-4 py-2.5 font-medium">SKU</th>
                    <th className="px-3 py-2.5 font-medium">Product</th>
                    <th className="px-3 py-2.5 font-medium text-right">Stock</th>
                    <th className="px-3 py-2.5 font-medium text-right">ROP / EOQ</th>
                    <th className="px-3 py-2.5 font-medium text-right">Value</th>
                    <th className="px-4 py-2.5 font-medium text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-nexus-border">
                  {detail.inventory.map((item) => (
                    <tr key={item.id} className="hover:bg-nexus-elevated/35">
                      <td className="px-4 py-2.5 font-mono text-blue-500 dark:text-blue-400">{item.sku}</td>
                      <td className="px-3 py-2.5">
                        <div className="font-medium text-nexus-text">{item.product_name}</div>
                        <div className="text-[10px] text-nexus-muted">{item.category}</div>
                      </td>
                      <td className="px-3 py-2.5 font-mono text-right">{item.available_stock}</td>
                      <td className="px-3 py-2.5 font-mono text-[11px] text-right">
                        {item.reorder_point} / {item.eoq}
                      </td>
                      <td className="px-3 py-2.5 font-mono text-right">{formatINR(item.value_inr, true)}</td>
                      <td className="px-4 py-2.5 text-right">
                        <Badge tone={statusToTone(item.status)}>{item.status}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Add Warehouse Facility">
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Code</label>
              <Input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="AMD-01" />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Capacity (Units)</label>
              <Input type="number" required value={form.total_capacity_units} onChange={(e) => setForm({ ...form, total_capacity_units: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs text-nexus-muted">Facility Name</label>
            <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Ahmedabad West Distribution Hub" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">City</label>
              <Input required value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">State</label>
              <Input required value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Manager Name</label>
              <Input required value={form.manager_name} onChange={(e) => setForm({ ...form, manager_name: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Phone</label>
              <Input required value={form.contact_phone} onChange={(e) => setForm({ ...form, contact_phone: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>Cancel</Button>
            <Button type="submit">Create Facility</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
