import React, { useEffect, useState } from 'react';
import {
  Plus,
  Search,
  ArrowUpDown,
  ShoppingCart,
  PackageCheck,
  AlertOctagon,
  History,
  SlidersHorizontal,
} from 'lucide-react';
import { apiFetch } from '@/services/api';
import {
  Badge,
  Button,
  Card,
  Input,
  MetricStrip,
  Modal,
  PageHeader,
  Select,
  Skeleton,
  statusToTone,
  useToast,
} from '@/components/ui/Primitives';
import { formatINR, formatNumber } from '@/utils/format';

interface InventoryRow {
  id: number;
  product_id: number;
  product_sku: string;
  product_name: string;
  category_name: string;
  warehouse_id: number;
  warehouse_code: string;
  warehouse_name: string;
  supplier_name: string;
  unit_cost_inr: number;
  ordering_cost_inr: number;
  holding_cost_per_unit_inr: number;
  lead_time_days: number;
  abc_class: string;
  available_stock: number;
  reserved_stock: number;
  effective_stock: number;
  inventory_value_inr: number;
  avg_daily_demand: number;
  demand_std_dev: number;
  safety_stock: number;
  reorder_point: number;
  eoq: number;
  max_stock_level: number;
  recommended_order_qty: number;
  status: string;
  stockout_risk_pct: number;
  days_of_supply: number;
}

interface InventoryResponse {
  items: InventoryRow[];
  total: number;
  page: number;
  total_pages: number;
  summary: {
    total_records: number;
    total_value_inr: number;
    health_score: number;
    in_stock: number;
    low_stock: number;
    critical: number;
    overstocked: number;
    reorder_alerts: number;
  };
}

interface InventoryMeta {
  categories: Array<{ id: number; name: string }>;
  warehouses: Array<{ id: number; code: string; name: string }>;
  suppliers: Array<{ id: number; code: string; name: string }>;
  products: Array<{ id: number; sku: string; name: string }>;
}

interface MovementRow {
  id: number;
  movement_type: string;
  quantity: number;
  reference_code: string;
  notes: string;
  movement_date: string;
}

export const InventoryPage: React.FC = () => {
  const { toast } = useToast();
  const [data, setData] = useState<InventoryResponse | null>(null);
  const [meta, setMeta] = useState<InventoryMeta | null>(null);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [warehouseFilter, setWarehouseFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [sortBy, setSortBy] = useState('status');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [page, setPage] = useState(1);

  const [selectedItem, setSelectedItem] = useState<InventoryRow | null>(null);
  const [movements, setMovements] = useState<MovementRow[]>([]);
  const [editStock, setEditStock] = useState('');
  const [editDemand, setEditDemand] = useState('');
  const [editLeadTime, setEditLeadTime] = useState('');
  const [moveType, setMoveType] = useState<'INBOUND' | 'OUTBOUND'>('INBOUND');
  const [moveQty, setMoveQty] = useState('50');

  const [createOpen, setCreateOpen] = useState(false);
  const [newSku, setNewSku] = useState('');
  const [newName, setNewName] = useState('');
  const [newCatId, setNewCatId] = useState<number>(1);
  const [newWhId, setNewWhId] = useState<number>(1);
  const [newSupId, setNewSupId] = useState<number>(1);
  const [newCost, setNewCost] = useState('2500');
  const [newAvail, setNewAvail] = useState('180');
  const [newDemand, setNewDemand] = useState('12');

  const fetchInventory = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: '15',
        sort_by: sortBy,
        sort_dir: sortDir,
      });
      if (search.trim()) params.set('search', search.trim());
      if (categoryFilter) params.set('category_id', categoryFilter);
      if (warehouseFilter) params.set('warehouse_id', warehouseFilter);
      if (statusFilter !== 'All') params.set('status', statusFilter);

      const res = await apiFetch<InventoryResponse>(`/inventory?${params.toString()}`);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    apiFetch<InventoryMeta>('/inventory/meta').then((m) => {
      setMeta(m);
      if (m.categories[0]) setNewCatId(m.categories[0].id);
      if (m.warehouses[0]) setNewWhId(m.warehouses[0].id);
      if (m.suppliers[0]) setNewSupId(m.suppliers[0].id);
    });
  }, []);

  useEffect(() => {
    const t = setTimeout(fetchInventory, 180);
    return () => clearTimeout(t);
  }, [search, categoryFilter, warehouseFilter, statusFilter, sortBy, sortDir, page]);

  const openDetail = async (row: InventoryRow) => {
    setSelectedItem(row);
    setEditStock(String(row.available_stock));
    setEditDemand(String(row.avg_daily_demand));
    setEditLeadTime(String(row.lead_time_days));
    const movs = await apiFetch<MovementRow[]>(`/inventory/${row.id}/movements`);
    setMovements(movs);
  };

  const handleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(col);
      setSortDir('asc');
    }
  };

  const handleUpdateRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedItem) return;
    try {
      const updated = await apiFetch<InventoryRow>(`/inventory/${selectedItem.id}`, {
        method: 'PUT',
        body: JSON.stringify({
          available_stock: Number(editStock),
          avg_daily_demand: Number(editDemand),
          lead_time_days: Number(editLeadTime),
        }),
      });
      setSelectedItem(updated);
      toast('Inventory policy & stock recalculated', 'success');
      fetchInventory();
    } catch (err: any) {
      toast(err?.message || 'Update failed', 'error');
    }
  };

  const handleRecordMovement = async () => {
    if (!selectedItem) return;
    try {
      const updated = await apiFetch<InventoryRow>(`/inventory/${selectedItem.id}/movements`, {
        method: 'POST',
        body: JSON.stringify({
          movement_type: moveType,
          quantity: Number(moveQty),
          notes: `${moveType} recorded via Inventory Console`,
        }),
      });
      setSelectedItem(updated);
      setEditStock(String(updated.available_stock));
      const movs = await apiFetch<MovementRow[]>(`/inventory/${selectedItem.id}/movements`);
      setMovements(movs);
      toast(`${moveType} movement logged`, 'success');
      fetchInventory();
    } catch (err: any) {
      toast(err?.message || 'Movement failed', 'error');
    }
  };

  const handleReorderPO = async (row: InventoryRow) => {
    try {
      const res = await apiFetch<{ po_number: string; quantity: number; total_amount_inr: number }>(
        `/inventory/${row.id}/reorder`,
        { method: 'POST' }
      );
      toast(`Raised ${res.po_number} for ${res.quantity} units (${formatINR(res.total_amount_inr)})`, 'success');
    } catch (err: any) {
      toast(err?.message || 'Could not raise PO', 'error');
    }
  };

  const handleCreateRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/inventory', {
        method: 'POST',
        body: JSON.stringify({
          sku: newSku,
          product_name: newName,
          category_id: newCatId,
          warehouse_id: newWhId,
          primary_supplier_id: newSupId,
          unit_cost_inr: Number(newCost),
          selling_price_inr: Math.round(Number(newCost) * 1.35),
          available_stock: Number(newAvail),
          avg_daily_demand: Number(newDemand),
        }),
      });
      toast('New inventory SKU created with EOQ/ROP calculation', 'success');
      setCreateOpen(false);
      setNewSku('');
      setNewName('');
      fetchInventory();
    } catch (err: any) {
      toast(err?.message || 'Failed to create inventory record', 'error');
    }
  };

  if (loading && !data) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Inventory Optimization & EOQ Control"
        description="Automated reorder triggers using Economic Order Quantity and lead-time demand variance"
        badge={<Badge tone="teal">EOQ + ROP + Safety Stock</Badge>}
        actions={
          <Button size="sm" onClick={() => setCreateOpen(true)}>
            <Plus className="h-3.5 w-3.5" /> Add Inventory SKU
          </Button>
        }
      />

      {data && (
        <MetricStrip
          items={[
            {
              label: 'Inventory Health Score',
              value: `${data.summary.health_score}/100`,
              sub: `${data.summary.total_records} SKU-Hub records`,
              toneClass: 'text-teal-400',
            },
            {
              label: 'Total Valuation',
              value: formatINR(data.summary.total_value_inr, true),
              sub: 'At unit cost basis',
            },
            {
              label: 'Reorder Alerts',
              value: data.summary.reorder_alerts,
              sub: `${data.summary.critical} Critical • ${data.summary.low_stock} Low`,
              icon: <AlertOctagon className="h-3.5 w-3.5 text-rose-400" />,
              toneClass: 'text-rose-400',
            },
            {
              label: 'Healthy In Stock',
              value: data.summary.in_stock,
              sub: 'Optimal buffer levels',
              icon: <PackageCheck className="h-3.5 w-3.5 text-emerald-400" />,
              toneClass: 'text-emerald-400',
            },
            {
              label: 'Overstocked SKUs',
              value: data.summary.overstocked,
              sub: 'Transfer / rebalance candidates',
              toneClass: 'text-blue-400',
            },
          ]}
        />
      )}

      {/* Filters */}
      <Card className="p-3.5">
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-nexus-muted" />
            <Input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search Product SKU, name, or warehouse..."
              className="pl-8"
            />
          </div>
          <Select
            value={categoryFilter}
            onChange={(e) => {
              setCategoryFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Categories</option>
            {meta?.categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </Select>
          <Select
            value={warehouseFilter}
            onChange={(e) => {
              setWarehouseFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Warehouses</option>
            {meta?.warehouses.map((w) => (
              <option key={w.id} value={w.id}>
                {w.code} — {w.name}
              </option>
            ))}
          </Select>
          <Select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
          >
            {['All', 'Critical', 'Low Stock', 'In Stock', 'Overstocked'].map((s) => (
              <option key={s} value={s}>Status: {s}</option>
            ))}
          </Select>
        </div>
      </Card>

      {/* Inventory Table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead>
              <tr className="border-b border-nexus-border bg-nexus-elevated/45 text-[11px] uppercase tracking-wider text-nexus-muted">
                <th className="px-3.5 py-2.5 font-medium cursor-pointer" onClick={() => handleSort('product_sku')}>
                  <span className="inline-flex items-center gap-1">SKU <ArrowUpDown className="h-3 w-3" /></span>
                </th>
                <th className="px-3.5 py-2.5 font-medium cursor-pointer" onClick={() => handleSort('product_name')}>
                  Product & Category
                </th>
                <th className="px-3.5 py-2.5 font-medium">Hub</th>
                <th className="px-3.5 py-2.5 font-medium text-right cursor-pointer" onClick={() => handleSort('available_stock')}>
                  <span className="inline-flex items-center gap-1">Avail / Res <ArrowUpDown className="h-3 w-3" /></span>
                </th>
                <th className="px-3.5 py-2.5 font-medium text-right cursor-pointer" onClick={() => handleSort('reorder_point')}>
                  ROP / Safety
                </th>
                <th className="px-3.5 py-2.5 font-medium text-right cursor-pointer" onClick={() => handleSort('avg_daily_demand')}>
                  Demand
                </th>
                <th className="px-3.5 py-2.5 font-medium text-right cursor-pointer" onClick={() => handleSort('eoq')}>
                  EOQ
                </th>
                <th className="px-3.5 py-2.5 font-medium">Supplier</th>
                <th className="px-3.5 py-2.5 font-medium cursor-pointer" onClick={() => handleSort('status')}>
                  Status
                </th>
                <th className="px-3.5 py-2.5 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-nexus-border">
              {data?.items.map((row) => (
                <tr key={row.id} className="hover:bg-nexus-elevated/40 transition-colors">
                  <td className="px-3.5 py-2.5 font-mono font-medium text-blue-500 dark:text-blue-400">{row.product_sku}</td>
                  <td className="px-3.5 py-2.5">
                    <button onClick={() => openDetail(row)} className="text-left font-medium text-nexus-text hover:text-blue-400">
                      {row.product_name}
                    </button>
                    <div className="text-[11px] text-nexus-muted">{row.category_name} • Class {row.abc_class}</div>
                  </td>
                  <td className="px-3.5 py-2.5 font-mono text-[11px]">{row.warehouse_code}</td>
                  <td className="px-3.5 py-2.5 font-mono text-right">
                    <span className="font-medium text-nexus-text">{formatNumber(row.available_stock)}</span>
                    <span className="text-nexus-muted"> / {row.reserved_stock}</span>
                  </td>
                  <td className="px-3.5 py-2.5 font-mono text-[11px] text-right">
                    {row.reorder_point} <span className="text-nexus-muted">/ {row.safety_stock}</span>
                  </td>
                  <td className="px-3.5 py-2.5 font-mono text-right">{row.avg_daily_demand}/d</td>
                  <td className="px-3.5 py-2.5 font-mono text-right text-teal-500 dark:text-teal-400">{row.eoq}</td>
                  <td className="px-3.5 py-2.5 max-w-[140px] truncate text-nexus-muted">{row.supplier_name}</td>
                  <td className="px-3.5 py-2.5">
                    <Badge tone={statusToTone(row.status)}>{row.status}</Badge>
                  </td>
                  <td className="px-3.5 py-2.5 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <Button variant="ghost" size="sm" onClick={() => openDetail(row)}>
                        <SlidersHorizontal className="h-3.5 w-3.5" /> Inspect
                      </Button>
                      {(row.status === 'Critical' || row.status === 'Low Stock') && (
                        <Button size="sm" onClick={() => handleReorderPO(row)}>
                          <ShoppingCart className="h-3 w-3" /> Order {row.recommended_order_qty}
                        </Button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {data && (
          <div className="flex items-center justify-between border-t border-nexus-border px-4 py-2.5 text-xs text-nexus-muted">
            <span className="tabular-nums">
              Showing page {data.page} of {data.total_pages} ({data.total} records)
            </span>
            <div className="flex items-center gap-1.5">
              <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <Button variant="secondary" size="sm" disabled={page >= data.total_pages} onClick={() => setPage((p) => p + 1)}>
                Next
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Product Inventory Detail & Edit Modal */}
      <Modal
        open={Boolean(selectedItem)}
        onClose={() => setSelectedItem(null)}
        title={selectedItem ? `${selectedItem.product_sku} — ${selectedItem.product_name}` : ''}
        subtitle={selectedItem ? `${selectedItem.warehouse_code} (${selectedItem.warehouse_name}) • Supplier: ${selectedItem.supplier_name}` : ''}
        maxWidth="max-w-2xl"
      >
        {selectedItem && (
          <div className="space-y-5">
            <MetricStrip
              columnsClass="grid-cols-2 sm:grid-cols-4"
              items={[
                { label: 'EOQ Formula Qty', value: `${selectedItem.eoq} u`, toneClass: 'text-teal-400 text-sm' },
                { label: 'Reorder Point', value: `${selectedItem.reorder_point} u`, toneClass: 'text-sm' },
                { label: 'Safety Stock (95%)', value: `${selectedItem.safety_stock} u`, toneClass: 'text-sm' },
                {
                  label: 'Stockout Risk / Cover',
                  value: `${selectedItem.stockout_risk_pct}% (${selectedItem.days_of_supply}d)`,
                  toneClass: 'text-amber-400 text-sm',
                },
              ]}
            />

            <form onSubmit={handleUpdateRecord} className="rounded-md border border-nexus-border bg-nexus-bg/60 p-3.5">
              <h4 className="mb-2.5 text-xs font-semibold">Adjust Stock & Policy Parameters</h4>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-[11px] text-nexus-muted">Available Stock</label>
                  <Input type="number" min={0} value={editStock} onChange={(e) => setEditStock(e.target.value)} />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-nexus-muted">Avg Daily Demand</label>
                  <Input type="number" step="0.1" min={0.5} value={editDemand} onChange={(e) => setEditDemand(e.target.value)} />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-nexus-muted">Lead Time (Days)</label>
                  <Input type="number" min={1} value={editLeadTime} onChange={(e) => setEditLeadTime(e.target.value)} />
                </div>
              </div>
              <div className="mt-3 flex justify-end">
                <Button type="submit" size="sm">Recalculate & Save</Button>
              </div>
            </form>

            <div className="rounded-md border border-nexus-border bg-nexus-bg/60 p-3.5">
              <h4 className="mb-2.5 text-xs font-semibold">Record Stock Movement</h4>
              <div className="flex flex-wrap items-center gap-2">
                <Select value={moveType} onChange={(e) => setMoveType(e.target.value as any)} className="w-48">
                  <option value="INBOUND">INBOUND (Restock)</option>
                  <option value="OUTBOUND">OUTBOUND (Dispatch)</option>
                </Select>
                <Input type="number" min={1} value={moveQty} onChange={(e) => setMoveQty(e.target.value)} className="w-28" />
                <Button variant="secondary" size="sm" onClick={handleRecordMovement}>
                  Log Movement
                </Button>
              </div>
            </div>

            <div>
              <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold">
                <History className="h-3.5 w-3.5 text-blue-400" /> Recent Inventory Movements
              </div>
              <div className="max-h-40 divide-y divide-nexus-border overflow-y-auto rounded-md border border-nexus-border">
                {movements.map((m) => (
                  <div key={m.id} className="flex items-center justify-between px-3 py-2 text-xs">
                    <div>
                      <Badge tone={m.movement_type === 'INBOUND' ? 'emerald' : 'blue'}>{m.movement_type}</Badge>
                      <span className="ml-2 font-mono text-[11px] text-nexus-muted">{m.reference_code}</span>
                    </div>
                    <div className="font-mono tabular-nums">
                      {m.movement_type === 'INBOUND' ? '+' : '-'}{m.quantity} u •{' '}
                      <span className="text-nexus-muted">{m.movement_date}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Create New Inventory Record Modal */}
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Add New Product Inventory Record"
        subtitle="Automatically calculates EOQ, Reorder Point, and Safety Stock"
      >
        <form onSubmit={handleCreateRecord} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">SKU Code</label>
              <Input required value={newSku} onChange={(e) => setNewSku(e.target.value)} placeholder="EL-901" />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Unit Cost (₹)</label>
              <Input type="number" min={50} required value={newCost} onChange={(e) => setNewCost(e.target.value)} />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs text-nexus-muted">Product Name</label>
            <Input required value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Enterprise Barcode Terminal" />
          </div>
          <div className="grid grid-cols-3 gap-2.5">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Category</label>
              <Select value={newCatId} onChange={(e) => setNewCatId(Number(e.target.value))}>
                {meta?.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Warehouse</label>
              <Select value={newWhId} onChange={(e) => setNewWhId(Number(e.target.value))}>
                {meta?.warehouses.map((w) => <option key={w.id} value={w.id}>{w.code}</option>)}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Supplier</label>
              <Select value={newSupId} onChange={(e) => setNewSupId(Number(e.target.value))}>
                {meta?.suppliers.map((s) => <option key={s.id} value={s.id}>{s.code}</option>)}
              </Select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Initial Stock (Units)</label>
              <Input type="number" min={0} required value={newAvail} onChange={(e) => setNewAvail(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Avg Daily Demand</label>
              <Input type="number" step="0.5" min={1} required value={newDemand} onChange={(e) => setNewDemand(e.target.value)} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>Cancel</Button>
            <Button type="submit">Create Inventory Record</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
