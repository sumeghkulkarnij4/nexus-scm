from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import Inventory, Product, RiskEvent, Shipment, Supplier, User, Warehouse
from backend.app.schemas.schemas import RiskStatusUpdateRequest
from backend.app.services.audit import log_audit
from ml.risk_prediction.risk_engine import SCORING_METHOD_LABEL, evaluate_supply_chain_risks

router = APIRouter(prefix="/risks", tags=["Supply Chain Risk Monitoring"])


def _serialize_risk(r: RiskEvent) -> dict:
    return {
        "id": r.id,
        "code": r.code,
        "title": r.title,
        "category": r.category,
        "severity": r.severity,
        "risk_score": r.risk_score,
        "affected_entity_type": r.affected_entity_type,
        "affected_entity_name": r.affected_entity_name,
        "predicted_impact": r.predicted_impact,
        "suggested_mitigation": r.suggested_mitigation,
        "scoring_method": r.scoring_method,
        "status": r.status,
        "detected_at": r.detected_at.strftime("%d %b %Y, %H:%M"),
        "detected_iso": r.detected_at.isoformat(),
    }


@router.get("")
def list_risks(
    severity: Optional[str] = None,
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(RiskEvent)
    if severity and severity != "All":
        q = q.filter(RiskEvent.severity == severity)
    if category and category != "All":
        q = q.filter(RiskEvent.category == category)
    if status_filter and status_filter != "All":
        q = q.filter(RiskEvent.status == status_filter)

    events = q.order_by(RiskEvent.risk_score.desc(), RiskEvent.detected_at.desc()).all()
    all_events = db.query(RiskEvent).all()

    by_severity = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    by_category = {}
    for e in all_events:
        if e.status != "Resolved":
            by_severity[e.severity] = by_severity.get(e.severity, 0) + 1
            by_category[e.category] = by_category.get(e.category, 0) + 1

    avg_score = round(sum(e.risk_score for e in all_events if e.status != "Resolved") / max(1, sum(1 for e in all_events if e.status != "Resolved")), 1)

    return {
        "scoring_method": SCORING_METHOD_LABEL,
        "summary": {
            "overall_risk_index": avg_score,
            "open_events": sum(1 for e in all_events if e.status in ("Open", "Monitoring")),
            "by_severity": by_severity,
            "by_category": [{"category": k, "count": v} for k, v in by_category.items()],
        },
        "items": [_serialize_risk(e) for e in events],
    }


@router.post("/recalculate")
def recalculate_risks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    suppliers = db.query(Supplier).all()
    warehouses = db.query(Warehouse).all()
    inv_rows = (
        db.query(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .all()
    )
    shipments = db.query(Shipment).all()

    sup_dicts = [
        {
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "on_time_delivery_rate": s.on_time_delivery_rate,
            "order_fulfillment_rate": s.order_fulfillment_rate,
            "lead_time_std_days": s.lead_time_std_days,
        }
        for s in suppliers
    ]
    wh_dicts = []
    for w in warehouses:
        used = sum(i.available_stock + i.reserved_stock for i, _, wh in inv_rows if wh.id == w.id)
        wh_dicts.append({"id": w.id, "code": w.code, "name": w.name, "utilization_pct": round((used / max(1, w.total_capacity_units)) * 100.0, 1)})

    inv_dicts = [
        {
            "warehouse_id": w.id,
            "warehouse_code": w.code,
            "warehouse_name": w.name,
            "product_sku": p.sku,
            "product_name": p.name,
            "available_stock": i.available_stock,
            "safety_stock": i.safety_stock,
            "status": i.status,
            "days_of_supply": round(max(0, i.available_stock - i.reserved_stock) / max(0.1, i.avg_daily_demand), 1),
        }
        for i, p, w in inv_rows
    ]
    ship_dicts = [
        {"shipment_code": s.shipment_code, "destination_city": s.destination_city, "origin_warehouse_id": s.origin_warehouse_id, "status": s.status}
        for s in shipments
    ]

    evaluated = evaluate_supply_chain_risks(sup_dicts, wh_dicts, inv_dicts, ship_dicts)
    created_or_updated = 0
    for item in evaluated:
        existing = db.query(RiskEvent).filter(RiskEvent.code == item["code"]).first()
        if existing:
            existing.risk_score = item["risk_score"]
            existing.severity = item["severity"]
            existing.predicted_impact = item["predicted_impact"]
            existing.suggested_mitigation = item["suggested_mitigation"]
        else:
            db.add(RiskEvent(organization_id=1, status="Open", **item))
        created_or_updated += 1

    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "RISK_ENGINE_RUN", "RiskEvent", None, f"Evaluated {created_or_updated} risk signals")
    db.commit()
    return {"message": f"Risk engine evaluated live telemetry ({created_or_updated} active risk signals).", "count": created_or_updated}


@router.patch("/{risk_id}/status")
def update_risk_status(
    risk_id: int,
    payload: RiskStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rk = db.query(RiskEvent).filter(RiskEvent.id == risk_id).first()
    if not rk:
        raise HTTPException(status_code=404, detail="Risk event not found")
    rk.status = payload.status
    if payload.status == "Resolved":
        rk.resolved_at = datetime.now(timezone.utc)
    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "RISK_STATUS_UPDATED", "RiskEvent", rk.code, f"Status -> {payload.status}")
    db.commit()
    return _serialize_risk(rk)
