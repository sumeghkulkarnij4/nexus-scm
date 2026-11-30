"""Transparent Rule-Weighted Supply Chain Risk Scoring Engine."""
from typing import Dict, List, Any


SCORING_METHOD_LABEL = "Transparent Rule-Weighted Risk Engine"


def classify_severity(score: float) -> str:
    if score >= 75.0:
        return "Critical"
    if score >= 55.0:
        return "High"
    if score >= 35.0:
        return "Medium"
    return "Low"


def evaluate_supply_chain_risks(
    suppliers: List[Dict[str, Any]],
    warehouses: List[Dict[str, Any]],
    inventory_rows: List[Dict[str, Any]],
    shipments: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Evaluate risk factors across suppliers, inventory, warehouses, and transit shipments
    using explicit, auditable weighted scoring formulas.
    """
    detected: List[Dict[str, Any]] = []

    # 1. Supplier delivery & fulfillment risks
    for sup in suppliers:
        otd = float(sup.get("on_time_delivery_rate", 95.0))
        fulfillment = float(sup.get("order_fulfillment_rate", 95.0))
        lead_std = float(sup.get("lead_time_std_days", 1.0))
        score = round(
            min(
                98.0,
                max(5.0, (100.0 - otd) * 2.2 + (100.0 - fulfillment) * 1.5 + lead_std * 6.5),
            ),
            1,
        )
        if score >= 40.0:
            severity = classify_severity(score)
            detected.append(
                {
                    "code": f"RSK-SUP-{sup['code']}",
                    "title": f"Supplier Delivery & Reliability Risk: {sup['name']}",
                    "category": "Supplier Delay",
                    "severity": severity,
                    "risk_score": score,
                    "affected_entity_type": "supplier",
                    "affected_entity_name": f"{sup['code']} — {sup['name']}",
                    "warehouse_id": None,
                    "supplier_id": sup["id"],
                    "predicted_impact": f"OTD at {otd:.1f}% with ±{lead_std:.1f}d variance threatens replenishment SLAs.",
                    "suggested_mitigation": "Shift 25% of PO volume to secondary qualified vendor and increase safety stock buffer by 15%.",
                    "scoring_method": SCORING_METHOD_LABEL,
                }
            )

    # 2. Inventory shortage & volatility risks (grouped by worst SKU per warehouse)
    wh_critical: Dict[int, List[Dict[str, Any]]] = {}
    for inv in inventory_rows:
        if inv.get("status") in ("Critical", "Low Stock"):
            wh_critical.setdefault(inv["warehouse_id"], []).append(inv)

    for wh_id, items in wh_critical.items():
        crit_count = sum(1 for i in items if i["status"] == "Critical")
        low_count = len(items) - crit_count
        if crit_count == 0 and low_count < 3:
            continue
        top_item = sorted(items, key=lambda x: x["available_stock"] - x["safety_stock"])[0]
        score = round(min(96.0, 38.0 + crit_count * 12.0 + low_count * 4.5), 1)
        severity = classify_severity(score)
        detected.append(
            {
                "code": f"RSK-INV-{top_item['warehouse_code']}",
                "title": f"Stockout Exposure at {top_item['warehouse_name']} ({crit_count} Critical SKUs)",
                "category": "Inventory Shortage",
                "severity": severity,
                "risk_score": score,
                "affected_entity_type": "warehouse",
                "affected_entity_name": f"{top_item['warehouse_code']} — {top_item['warehouse_name']}",
                "warehouse_id": wh_id,
                "supplier_id": None,
                "predicted_impact": f"{crit_count} critical and {low_count} low-stock SKUs including {top_item['product_name']} risk stockout within {top_item['days_of_supply']}d.",
                "suggested_mitigation": f"Trigger expedited EOQ replenishment for {top_item['product_sku']} and rebalance surplus stock from nearby hubs.",
                "scoring_method": SCORING_METHOD_LABEL,
            }
        )

    # 3. Warehouse capacity pressure
    for wh in warehouses:
        util = float(wh.get("utilization_pct", 0.0))
        if util >= 82.0:
            score = round(min(95.0, 42.0 + (util - 80.0) * 2.6), 1)
            severity = classify_severity(score)
            detected.append(
                {
                    "code": f"RSK-CAP-{wh['code']}",
                    "title": f"Warehouse Capacity Congestion: {wh['name']}",
                    "category": "Warehouse Capacity",
                    "severity": severity,
                    "risk_score": score,
                    "affected_entity_type": "warehouse",
                    "affected_entity_name": f"{wh['code']} — {wh['name']}",
                    "warehouse_id": wh["id"],
                    "supplier_id": None,
                    "predicted_impact": f"Utilization at {util:.1f}% increases put-away cycle times and outbound dock bottlenecks.",
                    "suggested_mitigation": "Divert incoming POs for slow-moving C-class items and liquidate overstocked inventory.",
                    "scoring_method": SCORING_METHOD_LABEL,
                }
            )

    # 4. Transportation disruptions
    delayed_shipments = [s for s in shipments if s.get("status") == "Delayed"]
    if delayed_shipments:
        delay_ratio = len(delayed_shipments) / max(1, len(shipments))
        score = round(min(92.0, 40.0 + delay_ratio * 110.0), 1)
        severity = classify_severity(score)
        sample = delayed_shipments[0]
        detected.append(
            {
                "code": "RSK-TRN-DELAY",
                "title": f"Active Freight Corridor Delays ({len(delayed_shipments)} Shipments)",
                "category": "Transportation Disruption",
                "severity": severity,
                "risk_score": score,
                "affected_entity_type": "shipment",
                "affected_entity_name": f"{sample['shipment_code']} -> {sample['destination_city']}",
                "warehouse_id": sample.get("origin_warehouse_id"),
                "supplier_id": None,
                "predicted_impact": f"{len(delayed_shipments)} active shipments running behind schedule, impacting regional fulfillment SLAs.",
                "suggested_mitigation": "Consolidate multi-drop dispatches via OR-Tools routing and reassign priority corridors to Express carriers.",
                "scoring_method": SCORING_METHOD_LABEL,
            }
        )

    detected.sort(key=lambda r: r["risk_score"], reverse=True)
    return detected
