import React, { useEffect, useState } from 'react';
import { Plus, Search, Pencil, Trash2, Eye, Star, Mail, Phone } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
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
import { useChartTheme } from '@/components/charts/ChartTheme';
import { formatINR } from '@/utils/format';

interface SupplierRow {
  id: number;
  code: string;
  name: string;
  city: string;
  state: string;
  location: string;
  contact_name: string;
  contact_email: string;
  contact_phone: string;
  categories_supplied: string;
  products_supplied_count: number;
  avg_delivery_days: number;
  lead_time_std_days: number;
  on_time_delivery_rate: number;
  order_fulfillment_rate: number;
  quality_rating: number;
  risk_score: number;
  performance_score: number;
  status: string;
}

interface SupplierDetail {
  supplier: SupplierRow;
  products: Array<{ id: number; sku: string; name: string; unit_cost_inr: number }>;
  purchase_orders: Array<{
    id: number;
    po_number: string;
    warehouse_code: string;
    status: string;
    order_date: string;
    total_amount_inr: number;
  }>;
  performance_trend: Array<{ month: string; on_time_rate: number; fulfillment_rate: number }>;
}

const EMPTY_FORM = {
  code: '',
  name: '',
  city: '',
  state: '',
  contact_name: '',
  contact_email: '',
  contact_phone: '+91-98000-12345',
  categories_supplied: 'Electronics',
  avg_delivery_days: '4.5',
  lead_time_std_days: '1.0',
  on_time_delivery_rate: '93.0',
  order_fulfillment_rate: '95.0',
  quality_rating: '4.5',
  status: 'active',
};

export const SuppliersPage: React.FC = () => {
  const { toast } = useToast();
  const chart = useChartTheme();
  const [suppliers, setSuppliers] = useState<SupplierRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('All');

  const [detail, setDetail] = useState<SupplierDetail | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [deleteTarget, setDeleteTarget] = useState<SupplierRow | null>(null);

  const loadSuppliers = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set('search', search.trim());
      if (categoryFilter !== 'All') params.set('category', categoryFilter);
      const list = await apiFetch<SupplierRow[]>(`/suppliers?${params.toString()}`);
      setSuppliers(list);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const t = setTimeout(loadSuppliers, 180);
    return () => clearTimeout(t);
  }, [search, categoryFilter]);

  const openDetail = async (id: number) => {
    const d = await apiFetch<SupplierDetail>(`/suppliers/${id}`);
    setDetail(d);
  };

  const openAdd = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFormOpen(true);
  };

  const openEdit = (s: SupplierRow) => {
    setEditingId(s.id);
    setForm({
      code: s.code,
      name: s.name,
      city: s.city,
      state: s.state,
      contact_name: s.contact_name,
      contact_email: s.contact_email,
      contact_phone: s.contact_phone,
      categories_supplied: s.categories_supplied,
      avg_delivery_days: String(s.avg_delivery_days),
      lead_time_std_days: String(s.lead_time_std_days),
      on_time_delivery_rate: String(s.on_time_delivery_rate),
      order_fulfillment_rate: String(s.order_fulfillment_rate),
      quality_rating: String(s.quality_rating),
      status: s.status,
    });
    setFormOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      ...form,
      avg_delivery_days: Number(form.avg_delivery_days),
      lead_time_std_days: Number(form.lead_time_std_days),
      on_time_delivery_rate: Number(form.on_time_delivery_rate),
      order_fulfillment_rate: Number(form.order_fulfillment_rate),
      quality_rating: Number(form.quality_rating),
    };
    try {
      if (editingId) {
        await apiFetch(`/suppliers/${editingId}`, { method: 'PUT', body: JSON.stringify(payload) });
        toast('Supplier updated & performance score recalculated', 'success');
      } else {
        await apiFetch('/suppliers', { method: 'POST', body: JSON.stringify(payload) });
        toast('Supplier added to vendor registry', 'success');
      }
      setFormOpen(false);
      loadSuppliers();
    } catch (err: any) {
      toast(err?.message || 'Could not save supplier', 'error');
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    try {
      await apiFetch(`/suppliers/${deleteTarget.id}`, { method: 'DELETE' });
      toast(`Supplier ${deleteTarget.code} deleted`, 'success');
      setDeleteTarget(null);
      loadSuppliers();
    } catch (err: any) {
      toast(err?.message || 'Delete failed', 'error');
      setDeleteTarget(null);
    }
  };

  if (loading && suppliers.length === 0) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Supplier Performance & Risk Registry"
        description="Lead-time adherence, fulfillment SLAs, quality ratings, and automated vendor risk scoring"
        badge={<Badge tone="teal">{suppliers.length} Vendors</Badge>}
        actions={
          <Button size="sm" onClick={openAdd}>
            <Plus className="h-3.5 w-3.5" /> Add Supplier
          </Button>
        }
      />

      <Card className="p-3.5">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="relative sm:col-span-2">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-nexus-muted" />
            <Input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search supplier ID, name, or city..."
              className="pl-8"
            />
          </div>
          <Select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
            {['All', 'Electronics', 'Clothing', 'Home Appliances', 'Grocery', 'Industrial Supplies'].map((c) => (
              <option key={c} value={c}>Category: {c}</option>
            ))}
          </Select>
        </div>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead>
              <tr className="border-b border-nexus-border bg-nexus-elevated/45 text-[11px] uppercase tracking-wider text-nexus-muted">
                <th className="px-3.5 py-2.5 font-medium">ID</th>
                <th className="px-3.5 py-2.5 font-medium">Supplier & Location</th>
                <th className="px-3.5 py-2.5 font-medium">Category</th>
                <th className="px-3.5 py-2.5 font-medium text-right">Lead</th>
                <th className="px-3.5 py-2.5 font-medium text-right">OTD %</th>
                <th className="px-3.5 py-2.5 font-medium text-right">Fulfill %</th>
                <th className="px-3.5 py-2.5 font-medium text-right">Quality</th>
                <th className="px-3.5 py-2.5 font-medium text-right">Risk</th>
                <th className="px-3.5 py-2.5 font-medium text-right">Score</th>
                <th className="px-3.5 py-2.5 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-nexus-border">
              {suppliers.map((s) => (
                <tr key={s.id} className="hover:bg-nexus-elevated/40 transition-colors">
                  <td className="px-3.5 py-2.5 font-mono font-medium text-blue-500 dark:text-blue-400">{s.code}</td>
                  <td className="px-3.5 py-2.5">
                    <button onClick={() => openDetail(s.id)} className="text-left font-medium text-nexus-text hover:text-blue-400">
                      {s.name}
                    </button>
                    <div className="text-[11px] text-nexus-muted">{s.location} • {s.products_supplied_count} SKUs</div>
                  </td>
                  <td className="px-3.5 py-2.5 text-nexus-muted">{s.categories_supplied}</td>
                  <td className="px-3.5 py-2.5 font-mono text-right">{s.avg_delivery_days}d</td>
                  <td className="px-3.5 py-2.5 font-mono text-right">{s.on_time_delivery_rate}%</td>
                  <td className="px-3.5 py-2.5 font-mono text-right">{s.order_fulfillment_rate}%</td>
                  <td className="px-3.5 py-2.5 font-mono text-right">
                    <span className="inline-flex items-center gap-1">
                      <Star className="h-3 w-3 text-amber-400" /> {s.quality_rating}
                    </span>
                  </td>
                  <td className="px-3.5 py-2.5 text-right">
                    <Badge tone={s.risk_score >= 45 ? 'red' : s.risk_score >= 30 ? 'amber' : 'emerald'}>
                      {s.risk_score}
                    </Badge>
                  </td>
                  <td className="px-3.5 py-2.5 font-mono font-semibold text-right text-teal-500 dark:text-teal-400">
                    {s.performance_score}
                  </td>
                  <td className="px-3.5 py-2.5 text-right">
                    <div className="inline-flex items-center gap-1">
                      <button onClick={() => openDetail(s.id)} className="rounded p-1 text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text" title="View Details">
                        <Eye className="h-3.5 w-3.5" />
                      </button>
                      <button onClick={() => openEdit(s)} className="rounded p-1 text-nexus-muted hover:bg-nexus-elevated hover:text-blue-400" title="Edit">
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                      <button onClick={() => setDeleteTarget(s)} className="rounded p-1 text-nexus-muted hover:bg-nexus-elevated hover:text-rose-400" title="Delete">
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Supplier Detail Modal */}
      <Modal
        open={Boolean(detail)}
        onClose={() => setDetail(null)}
        title={detail ? `${detail.supplier.code} — ${detail.supplier.name}` : ''}
        subtitle={detail ? `${detail.supplier.location} • Composite Score ${detail.supplier.performance_score}/100` : ''}
        maxWidth="max-w-3xl"
      >
        {detail && (
          <div className="space-y-4">
            <MetricStrip
              columnsClass="grid-cols-1 sm:grid-cols-3"
              items={[
                {
                  label: 'Primary Contact',
                  value: <span className="text-xs font-semibold">{detail.supplier.contact_name}</span>,
                  sub: detail.supplier.contact_email,
                  icon: <Mail className="h-3.5 w-3.5 text-nexus-muted" />,
                },
                {
                  label: 'SLA Reliability',
                  value: `${detail.supplier.on_time_delivery_rate}% OTD`,
                  sub: `Fulfillment ${detail.supplier.order_fulfillment_rate}% • Lead ${detail.supplier.avg_delivery_days}d`,
                  icon: <Phone className="h-3.5 w-3.5 text-nexus-muted" />,
                },
                {
                  label: 'Risk Indicator',
                  value: `${detail.supplier.risk_score}/100`,
                  sub: `Status: ${detail.supplier.status.toUpperCase()}`,
                  toneClass: detail.supplier.risk_score >= 45 ? 'text-rose-400' : 'text-amber-400',
                },
              ]}
            />

            <div>
              <h4 className="mb-2 text-xs font-semibold">6-Month Delivery Performance Trend</h4>
              <div className="h-48 w-full rounded-md border border-nexus-border p-2.5">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={detail.performance_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke={chart.gridStroke} vertical={false} />
                    <XAxis dataKey="month" tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <YAxis domain={[60, 100]} tick={chart.axisTick} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={chart.tooltipStyle} />
                    <Legend wrapperStyle={chart.legendStyle} />
                    <Line type="monotone" dataKey="on_time_rate" name="On-Time (%)" stroke="#3B82F6" strokeWidth={2} />
                    <Line type="monotone" dataKey="fulfillment_rate" name="Fulfillment (%)" stroke="#14B8A6" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div>
              <h4 className="mb-2 text-xs font-semibold">Purchase Order History</h4>
              <div className="max-h-44 overflow-y-auto rounded-md border border-nexus-border">
                <table className="w-full text-left text-xs tabular-nums">
                  <thead className="border-b border-nexus-border bg-nexus-bg text-[11px] uppercase tracking-wider text-nexus-muted">
                    <tr>
                      <th className="px-3 py-2 font-medium">PO #</th>
                      <th className="px-3 py-2 font-medium">Hub</th>
                      <th className="px-3 py-2 font-medium">Order Date</th>
                      <th className="px-3 py-2 font-medium text-right">Amount</th>
                      <th className="px-3 py-2 font-medium text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-nexus-border">
                    {detail.purchase_orders.map((po) => (
                      <tr key={po.id}>
                        <td className="px-3 py-2 font-mono text-blue-500 dark:text-blue-400">{po.po_number}</td>
                        <td className="px-3 py-2 font-mono">{po.warehouse_code}</td>
                        <td className="px-3 py-2">{po.order_date}</td>
                        <td className="px-3 py-2 font-mono text-right">{formatINR(po.total_amount_inr)}</td>
                        <td className="px-3 py-2 text-right">
                          <Badge tone={statusToTone(po.status)}>{po.status}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Add / Edit Supplier Modal */}
      <Modal open={formOpen} onClose={() => setFormOpen(false)} title={editingId ? 'Edit Supplier' : 'Add New Supplier'}>
        <form onSubmit={handleSave} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Supplier ID</label>
              <Input required disabled={Boolean(editingId)} value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="SUP-021" />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Category</label>
              <Select value={form.categories_supplied} onChange={(e) => setForm({ ...form, categories_supplied: e.target.value })}>
                {['Electronics', 'Clothing', 'Home Appliances', 'Grocery', 'Industrial Supplies'].map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </Select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs text-nexus-muted">Company Name</label>
            <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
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
              <label className="mb-1 block text-xs text-nexus-muted">Contact Name</label>
              <Input required value={form.contact_name} onChange={(e) => setForm({ ...form, contact_name: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Contact Email</label>
              <Input type="email" required value={form.contact_email} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-4 gap-2">
            <div>
              <label className="mb-1 block text-[11px] text-nexus-muted">Lead (d)</label>
              <Input type="number" step="0.1" min={1} value={form.avg_delivery_days} onChange={(e) => setForm({ ...form, avg_delivery_days: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] text-nexus-muted">OTD %</label>
              <Input type="number" step="0.1" min={0} max={100} value={form.on_time_delivery_rate} onChange={(e) => setForm({ ...form, on_time_delivery_rate: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] text-nexus-muted">Fulfill %</label>
              <Input type="number" step="0.1" min={0} max={100} value={form.order_fulfillment_rate} onChange={(e) => setForm({ ...form, order_fulfillment_rate: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] text-nexus-muted">Quality /5</label>
              <Input type="number" step="0.1" min={1} max={5} value={form.quality_rating} onChange={(e) => setForm({ ...form, quality_rating: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setFormOpen(false)}>Cancel</Button>
            <Button type="submit">{editingId ? 'Save Changes' : 'Create Supplier'}</Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Confirm Supplier Removal"
        subtitle={deleteTarget ? `Are you sure you want to delete ${deleteTarget.code} — ${deleteTarget.name}?` : ''}
      >
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setDeleteTarget(null)}>Cancel</Button>
          <Button variant="danger" onClick={confirmDelete}>Delete Supplier</Button>
        </div>
      </Modal>
    </div>
  );
};
