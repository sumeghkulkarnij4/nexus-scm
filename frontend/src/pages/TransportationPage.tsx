import React, { useEffect, useMemo, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MapContainer, TileLayer, Marker, Polyline, Popup, useMap } from 'react-leaflet';
import { Route as RouteIcon, Navigation, Fuel, IndianRupee, Clock, Trash2, Plus, CheckCircle2 } from 'lucide-react';
import { apiFetch } from '@/services/api';
import {
  Badge,
  Button,
  Card,
  Input,
  MetricStrip,
  PageHeader,
  Select,
  Skeleton,
  statusToTone,
  useToast,
} from '@/components/ui/Primitives';
import { formatINR } from '@/utils/format';

interface WarehouseNode {
  id: number;
  code: string;
  name: string;
  city: string;
  latitude: number;
  longitude: number;
}

interface VehicleItem {
  id: number;
  registration_no: string;
  vehicle_type: string;
  capacity_kg: number;
  fuel_efficiency_kmpl: number;
  cost_per_km_inr: number;
  status: string;
}

interface CityCoord {
  city: string;
  lat: number;
  lng: number;
}

interface RouteNode {
  city: string;
  label: string;
  lat: number;
  lng: number;
  demand_kg: number;
  priority: string;
}

interface SavedRoute {
  id: number;
  route_code: string;
  name: string;
  source_warehouse_code: string;
  source_city: string;
  vehicle_reg: string;
  initial_order: RouteNode[];
  optimized_order: RouteNode[];
  initial_distance_km: number;
  optimized_distance_km: number;
  distance_saved_km: number;
  estimated_time_hours: number;
  estimated_fuel_liters: number;
  estimated_cost_inr: number;
  estimated_savings_inr: number;
  solver_used: string;
  status: string;
  created_at: string;
}

interface ShipmentItem {
  id: number;
  shipment_code: string;
  origin_code: string;
  origin_city: string;
  destination_city: string;
  priority: string;
  weight_kg: number;
  units_count: number;
  distance_km: number;
  estimated_cost_inr: number;
  status: string;
}

interface TransportOverview {
  warehouses: WarehouseNode[];
  vehicles: VehicleItem[];
  cities: CityCoord[];
  routes: SavedRoute[];
  shipments: ShipmentItem[];
}

interface OptimizeResult {
  saved_route_id: number | null;
  saved_route_code: string | null;
  solver_used: string;
  distance_basis_note: string;
  capacity_exceeded: boolean;
  total_load_kg: number;
  vehicle_capacity_kg: number;
  capacity_utilization_pct: number;
  initial_order: RouteNode[];
  optimized_order: RouteNode[];
  initial_distance_km: number;
  optimized_distance_km: number;
  distance_saved_km: number;
  estimated_time_hours: number;
  estimated_fuel_liters: number;
  estimated_cost_inr: number;
  estimated_savings_inr: number;
}

const originDivIcon = L.divIcon({
  className: '',
  html: '<div style="width:14px;height:14px;border-radius:9999px;background:#3B82F6;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,0.6)"></div>',
  iconSize: [14, 14],
  iconAnchor: [7, 7],
});

const stopDivIcon = L.divIcon({
  className: '',
  html: '<div style="width:11px;height:11px;border-radius:9999px;background:#14B8A6;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,0.6)"></div>',
  iconSize: [11, 11],
  iconAnchor: [5, 5],
});

const FitBounds: React.FC<{ points: Array<[number, number]> }> = ({ points }) => {
  const map = useMap();
  useEffect(() => {
    if (points.length >= 2) {
      map.fitBounds(L.latLngBounds(points), { padding: [36, 36] });
    }
  }, [points, map]);
  return null;
};

export const TransportationPage: React.FC = () => {
  const { toast } = useToast();
  const [overview, setOverview] = useState<TransportOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [optimizing, setOptimizing] = useState(false);

  const [routeName, setRouteName] = useState('South-West Consolidated Dispatch');
  const [sourceWhId, setSourceWhId] = useState<number>(1);
  const [vehicleId, setVehicleId] = useState<number>(1);
  const [selectedStops, setSelectedStops] = useState<Array<{ city: string; demand_kg: number; priority: 'Critical' | 'High' | 'Standard' }>>([
    { city: 'Vijayawada', demand_kg: 1800, priority: 'High' },
    { city: 'Coimbatore', demand_kg: 2200, priority: 'Critical' },
    { city: 'Pune', demand_kg: 2100, priority: 'Standard' },
    { city: 'Visakhapatnam', demand_kg: 1600, priority: 'Standard' },
  ]);

  const [activeResult, setActiveResult] = useState<OptimizeResult | null>(null);
  const [showInitialOverlay, setShowInitialOverlay] = useState(true);

  const loadOverview = async () => {
    setLoading(true);
    try {
      const res = await apiFetch<TransportOverview>('/transportation/overview');
      setOverview(res);
      if (res.warehouses[0]) setSourceWhId(res.warehouses[0].id);
      if (res.vehicles[0]) setVehicleId(res.vehicles[0].id);
      if (res.routes.length > 0 && !activeResult) {
        const r = res.routes[0];
        setActiveResult({
          saved_route_id: r.id,
          saved_route_code: r.route_code,
          solver_used: r.solver_used,
          distance_basis_note: 'Estimated road distances (Haversine x 1.22 highway factor; no live traffic API configured)',
          capacity_exceeded: false,
          total_load_kg: r.optimized_order.reduce((acc, s) => acc + (s.demand_kg || 0), 0),
          vehicle_capacity_kg: 28000,
          capacity_utilization_pct: 32.0,
          initial_order: r.initial_order,
          optimized_order: r.optimized_order,
          initial_distance_km: r.initial_distance_km,
          optimized_distance_km: r.optimized_distance_km,
          distance_saved_km: r.distance_saved_km,
          estimated_time_hours: r.estimated_time_hours,
          estimated_fuel_liters: r.estimated_fuel_liters,
          estimated_cost_inr: r.estimated_cost_inr,
          estimated_savings_inr: r.estimated_savings_inr,
        });
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOverview();
  }, []);

  const toggleStop = (cityName: string) => {
    setSelectedStops((prev) => {
      if (prev.some((s) => s.city === cityName)) {
        if (prev.length <= 1) return prev;
        return prev.filter((s) => s.city !== cityName);
      }
      return [...prev, { city: cityName, demand_kg: 1500, priority: 'Standard' }];
    });
  };

  const updateStopField = (cityName: string, field: 'demand_kg' | 'priority', value: any) => {
    setSelectedStops((prev) => prev.map((s) => (s.city === cityName ? { ...s, [field]: value } : s)));
  };

  const handleOptimize = async (saveRoute: boolean) => {
    if (!overview) return;
    setOptimizing(true);
    try {
      const destinations = selectedStops.map((s) => {
        const coord = overview.cities.find((c) => c.city === s.city)!;
        return {
          city: s.city,
          lat: coord.lat,
          lng: coord.lng,
          demand_kg: Number(s.demand_kg),
          priority: s.priority,
        };
      });
      const res = await apiFetch<OptimizeResult>('/transportation/optimize', {
        method: 'POST',
        body: JSON.stringify({
          name: routeName,
          source_warehouse_id: sourceWhId,
          vehicle_id: vehicleId,
          destinations,
          save_route: saveRoute,
        }),
      });
      setActiveResult(res);
      toast(
        saveRoute
          ? `Route optimized & saved (${res.saved_route_code}) — saved ${res.distance_saved_km} km`
          : `Preview computed via ${res.solver_used}`,
        'success'
      );
      if (saveRoute) loadOverview();
    } catch (err: any) {
      toast(err?.message || 'Optimization failed', 'error');
    } finally {
      setOptimizing(false);
    }
  };

  const selectSavedRoute = (r: SavedRoute) => {
    setActiveResult({
      saved_route_id: r.id,
      saved_route_code: r.route_code,
      solver_used: r.solver_used,
      distance_basis_note: 'Estimated road distances (Haversine x 1.22 highway factor; no live traffic API configured)',
      capacity_exceeded: false,
      total_load_kg: r.optimized_order.reduce((acc, s) => acc + (s.demand_kg || 0), 0),
      vehicle_capacity_kg: 20000,
      capacity_utilization_pct: 40,
      initial_order: r.initial_order,
      optimized_order: r.optimized_order,
      initial_distance_km: r.initial_distance_km,
      optimized_distance_km: r.optimized_distance_km,
      distance_saved_km: r.distance_saved_km,
      estimated_time_hours: r.estimated_time_hours,
      estimated_fuel_liters: r.estimated_fuel_liters,
      estimated_cost_inr: r.estimated_cost_inr,
      estimated_savings_inr: r.estimated_savings_inr,
    });
  };

  const deleteSavedRoute = async (id: number) => {
    await apiFetch(`/transportation/routes/${id}`, { method: 'DELETE' });
    toast('Saved route removed', 'info');
    loadOverview();
  };

  const updateShipmentStatus = async (id: number, statusVal: string) => {
    await apiFetch(`/transportation/shipments/${id}/status?new_status=${encodeURIComponent(statusVal)}`, { method: 'PATCH' });
    toast(`Shipment updated to ${statusVal}`, 'success');
    loadOverview();
  };

  const optimizedCoords = useMemo<[number, number][]>(() => {
    if (!activeResult) return [[17.385, 78.4867]];
    return activeResult.optimized_order.map((n) => [n.lat, n.lng]);
  }, [activeResult]);

  const initialCoords = useMemo<[number, number][]>(() => {
    if (!activeResult) return [];
    return activeResult.initial_order.map((n) => [n.lat, n.lng]);
  }, [activeResult]);

  if (loading && !overview) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Transportation & Route Optimization"
        description={activeResult?.distance_basis_note || 'Multi-stop freight optimization with OpenStreetMap visualization'}
        badge={<Badge tone="blue">Google OR-Tools CVRP</Badge>}
      />

      {activeResult && (
        <MetricStrip
          items={[
            {
              label: 'Optimized Distance',
              value: `${activeResult.optimized_distance_km} km`,
              sub: `Initial: ${activeResult.initial_distance_km} km`,
              icon: <Navigation className="h-3.5 w-3.5 text-teal-400" />,
            },
            {
              label: 'Est. Transit Time',
              value: `${activeResult.estimated_time_hours} hrs`,
              sub: 'Est. 48 km/h freight avg',
              icon: <Clock className="h-3.5 w-3.5 text-blue-400" />,
            },
            {
              label: 'Fuel Consumption',
              value: `${activeResult.estimated_fuel_liters} L`,
              sub: `Load: ${activeResult.total_load_kg} kg`,
              icon: <Fuel className="h-3.5 w-3.5 text-amber-400" />,
            },
            {
              label: 'Estimated Expense',
              value: formatINR(activeResult.estimated_cost_inr),
              sub: activeResult.solver_used,
              icon: <IndianRupee className="h-3.5 w-3.5 text-blue-400" />,
            },
            {
              label: 'Estimated Savings',
              value: formatINR(activeResult.estimated_savings_inr),
              sub: `${activeResult.distance_saved_km} km reduced`,
              toneClass: 'text-emerald-400',
            },
          ]}
        />
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card className="p-4 lg:col-span-5 space-y-3.5">
          <div className="flex items-center justify-between border-b border-nexus-border pb-2.5">
            <h2 className="text-sm font-semibold">Multi-Stop Route Planner</h2>
            <RouteIcon className="h-4 w-4 text-blue-400" />
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Route Plan Name</label>
            <Input value={routeName} onChange={(e) => setRouteName(e.target.value)} />
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Source Warehouse</label>
              <Select value={sourceWhId} onChange={(e) => setSourceWhId(Number(e.target.value))}>
                {overview?.warehouses.map((w) => (
                  <option key={w.id} value={w.id}>{w.code} — {w.city}</option>
                ))}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-nexus-muted">Assigned Vehicle</label>
              <Select value={vehicleId} onChange={(e) => setVehicleId(Number(e.target.value))}>
                {overview?.vehicles.map((v) => (
                  <option key={v.id} value={v.id}>{v.registration_no} ({v.capacity_kg / 1000}T)</option>
                ))}
              </Select>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-[11px] font-medium text-nexus-muted">Delivery Destinations</label>
            <div className="flex flex-wrap gap-1.5">
              {overview?.cities.map((c) => {
                const active = selectedStops.some((s) => s.city === c.city);
                return (
                  <button
                    key={c.city}
                    type="button"
                    onClick={() => toggleStop(c.city)}
                    className={`rounded border px-2 py-1 text-[11px] font-medium transition-colors ${
                      active
                        ? 'border-blue-500/50 bg-blue-600/15 text-blue-500 dark:text-blue-300'
                        : 'border-nexus-border bg-nexus-bg text-nexus-muted hover:text-nexus-text'
                    }`}
                  >
                    {c.city}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="max-h-40 space-y-1.5 overflow-y-auto pr-1">
            {selectedStops.map((stop) => (
              <div key={stop.city} className="grid grid-cols-12 items-center gap-2 rounded-md border border-nexus-border bg-nexus-bg/70 px-2.5 py-1.5 text-xs">
                <span className="col-span-5 font-medium truncate">{stop.city}</span>
                <input
                  type="number"
                  min={100}
                  step={100}
                  value={stop.demand_kg}
                  onChange={(e) => updateStopField(stop.city, 'demand_kg', Number(e.target.value))}
                  className="col-span-3 h-7 rounded border border-nexus-border bg-nexus-card px-1.5 text-[11px] font-mono tabular-nums"
                />
                <select
                  value={stop.priority}
                  onChange={(e) => updateStopField(stop.city, 'priority', e.target.value)}
                  className="col-span-4 h-7 rounded border border-nexus-border bg-nexus-card px-1.5 text-[11px]"
                >
                  <option value="Critical">Critical</option>
                  <option value="High">High</option>
                  <option value="Standard">Standard</option>
                </select>
              </div>
            ))}
          </div>

          <div className="flex items-center gap-2 pt-1">
            <Button variant="secondary" size="sm" disabled={optimizing} onClick={() => handleOptimize(false)} className="flex-1">
              Preview Route
            </Button>
            <Button size="sm" disabled={optimizing} onClick={() => handleOptimize(true)} className="flex-1">
              <Plus className="h-3.5 w-3.5" /> {optimizing ? 'Solving...' : 'Optimize & Save'}
            </Button>
          </div>
        </Card>

        <Card className="overflow-hidden lg:col-span-7 flex flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-nexus-border px-4 py-2.5">
            <div className="text-xs font-semibold">OpenStreetMap Route Comparison</div>
            <div className="flex items-center gap-3 text-[11px]">
              <label className="inline-flex items-center gap-1.5 cursor-pointer text-nexus-muted">
                <input
                  type="checkbox"
                  checked={showInitialOverlay}
                  onChange={(e) => setShowInitialOverlay(e.target.checked)}
                />
                Initial (Dashed Amber)
              </label>
              <span className="inline-flex items-center gap-1 text-teal-500 dark:text-teal-400">
                <span className="h-2 w-2 rounded-full bg-teal-400" /> Optimized
              </span>
            </div>
          </div>

          <div className="h-[360px] w-full">
            <MapContainer center={[17.385, 78.4867]} zoom={5} className="h-full w-full">
              <TileLayer
                attribution='&copy; OpenStreetMap contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              <FitBounds points={optimizedCoords} />
              {showInitialOverlay && initialCoords.length >= 2 && (
                <Polyline positions={initialCoords} pathOptions={{ color: '#F59E0B', weight: 2.5, dashArray: '6 6', opacity: 0.75 }} />
              )}
              {optimizedCoords.length >= 2 && (
                <Polyline positions={optimizedCoords} pathOptions={{ color: '#14B8A6', weight: 3.5, opacity: 0.95 }} />
              )}
              {activeResult?.optimized_order.slice(0, -1).map((node, idx) => (
                <Marker key={`${node.city}-${idx}`} position={[node.lat, node.lng]} icon={idx === 0 ? originDivIcon : stopDivIcon}>
                  <Popup>
                    <div className="text-xs font-semibold text-slate-900">
                      {idx === 0 ? `Origin: ${node.label}` : `Stop #${idx}: ${node.city}`}
                    </div>
                    {idx > 0 && <div className="text-[11px] text-slate-600">Load: {node.demand_kg} kg • {node.priority}</div>}
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>

          {activeResult && (
            <div className="flex flex-wrap items-center gap-1.5 border-t border-nexus-border bg-nexus-bg/60 px-4 py-2.5 text-[11px]">
              <span className="font-medium text-nexus-muted mr-1">Sequence:</span>
              {activeResult.optimized_order.map((s, idx) => (
                <React.Fragment key={`${s.city}-${idx}`}>
                  <span className="rounded border border-nexus-border bg-nexus-card px-1.5 py-0.5 font-medium text-nexus-text">
                    {s.city}
                  </span>
                  {idx < activeResult.optimized_order.length - 1 && <span className="text-nexus-muted">→</span>}
                </React.Fragment>
              ))}
            </div>
          )}
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-4">
          <h3 className="mb-3 text-sm font-semibold">Saved Route Plans</h3>
          <div className="divide-y divide-nexus-border rounded-md border border-nexus-border">
            {overview?.routes.map((r) => (
              <div
                key={r.id}
                onClick={() => selectSavedRoute(r)}
                className="flex cursor-pointer items-center justify-between px-3.5 py-2.5 hover:bg-nexus-elevated/40 transition-colors"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-blue-500 dark:text-blue-400">{r.route_code}</span>
                    <span className="truncate text-xs font-medium text-nexus-text">{r.name}</span>
                  </div>
                  <div className="mt-0.5 text-[11px] text-nexus-muted tabular-nums">
                    {r.source_city} • {r.optimized_distance_km} km (saved {r.distance_saved_km} km) • Est. {formatINR(r.estimated_cost_inr)}
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteSavedRoute(r.id);
                  }}
                  className="rounded p-1.5 text-nexus-muted hover:bg-nexus-elevated hover:text-rose-400"
                  title="Delete Route"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="border-b border-nexus-border px-4 py-3">
            <h3 className="text-sm font-semibold">Active & Recent Shipments</h3>
          </div>
          <div className="max-h-72 overflow-y-auto">
            <table className="w-full text-left text-xs tabular-nums">
              <thead className="sticky top-0 border-b border-nexus-border bg-nexus-card text-[11px] uppercase tracking-wider text-nexus-muted">
                <tr>
                  <th className="px-4 py-2 font-medium">Shipment</th>
                  <th className="px-3 py-2 font-medium">Corridor</th>
                  <th className="px-3 py-2 font-medium text-right">Dist / Cost</th>
                  <th className="px-4 py-2 font-medium text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-nexus-border">
                {overview?.shipments.slice(0, 12).map((s) => (
                  <tr key={s.id} className="hover:bg-nexus-elevated/35">
                    <td className="px-4 py-2 font-mono text-blue-500 dark:text-blue-400">{s.shipment_code}</td>
                    <td className="px-3 py-2">{s.origin_city} → {s.destination_city}</td>
                    <td className="px-3 py-2 font-mono text-[11px] text-right">
                      {s.distance_km} km • {formatINR(s.estimated_cost_inr)}
                    </td>
                    <td className="px-4 py-2 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Badge tone={statusToTone(s.status)}>{s.status}</Badge>
                        {s.status !== 'Delivered' && (
                          <button
                            onClick={() => updateShipmentStatus(s.id, 'Delivered')}
                            className="rounded p-1 text-nexus-muted hover:text-emerald-400"
                            title="Mark Delivered"
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
};
