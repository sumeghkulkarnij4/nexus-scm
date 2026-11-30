"""Inventory optimization calculations: EOQ, Safety Stock, Reorder Point, and Health Status."""
import math
from dataclasses import dataclass


@dataclass
class InventoryMetrics:
    eoq: int
    safety_stock: int
    reorder_point: int
    max_stock_level: int
    recommended_order_qty: int
    status: str
    stockout_risk_pct: float
    days_of_supply: float


def compute_inventory_metrics(
    available_stock: int,
    reserved_stock: int,
    avg_daily_demand: float,
    demand_std_dev: float,
    lead_time_days: int,
    ordering_cost_inr: float,
    holding_cost_per_unit_inr: float,
    service_level_z: float = 1.65,  # 95% service level
    lead_time_std_days: float = 1.0,
) -> InventoryMetrics:
    """
    Compute mathematical inventory policies:
      EOQ = sqrt((2 * Annual Demand * Ordering Cost) / Holding Cost per Unit)
      Safety Stock = Z * sqrt(L * sigma_d^2 + d_avg^2 * sigma_L^2)
      ROP = (Average Daily Demand * Lead Time) + Safety Stock
    """
    daily_demand = max(0.1, float(avg_daily_demand))
    annual_demand = daily_demand * 365.0
    ordering_cost = max(100.0, float(ordering_cost_inr))
    holding_cost = max(1.0, float(holding_cost_per_unit_inr))
    lead_time = max(1, int(lead_time_days))

    eoq = max(10, int(round(math.sqrt((2.0 * annual_demand * ordering_cost) / holding_cost))))

    # Combined demand + lead-time uncertainty safety stock
    variance = (lead_time * (max(0.1, demand_std_dev) ** 2)) + ((daily_demand ** 2) * (max(0.0, lead_time_std_days) ** 2))
    safety_stock = max(5, int(round(service_level_z * math.sqrt(variance))))

    reorder_point = max(safety_stock + 5, int(round((daily_demand * lead_time) + safety_stock)))
    max_stock_level = max(reorder_point + eoq, int(round(reorder_point * 2.2)))

    effective_stock = max(0, available_stock - reserved_stock)
    days_of_supply = round(effective_stock / daily_demand, 1)

    if effective_stock <= safety_stock or effective_stock == 0:
        status = "Critical"
        stockout_risk_pct = min(98.0, round(65.0 + max(0.0, (safety_stock - effective_stock) / max(1, safety_stock)) * 33.0, 1))
    elif effective_stock <= reorder_point:
        status = "Low Stock"
        ratio = (reorder_point - effective_stock) / max(1, reorder_point - safety_stock)
        stockout_risk_pct = round(25.0 + ratio * 38.0, 1)
    elif available_stock > max_stock_level:
        status = "Overstocked"
        stockout_risk_pct = 2.0
    else:
        status = "In Stock"
        buffer_ratio = min(1.0, (effective_stock - reorder_point) / max(1, max_stock_level - reorder_point))
        stockout_risk_pct = round(max(1.5, 22.0 - buffer_ratio * 18.0), 1)

    if status in ("Critical", "Low Stock"):
        deficit = max(0, reorder_point + eoq - effective_stock)
        recommended_order_qty = max(eoq, deficit)
    else:
        recommended_order_qty = 0

    return InventoryMetrics(
        eoq=eoq,
        safety_stock=safety_stock,
        reorder_point=reorder_point,
        max_stock_level=max_stock_level,
        recommended_order_qty=recommended_order_qty,
        status=status,
        stockout_risk_pct=stockout_risk_pct,
        days_of_supply=days_of_supply,
    )
