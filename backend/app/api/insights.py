from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import (
    DemandForecast,
    Inventory,
    Product,
    Recommendation,
    Route,
    Supplier,
    User,
    Warehouse,
)
from backend.app.schemas.schemas import RecommendationStatusUpdateRequest
from backend.app.services.audit import log_audit

router = APIRouter(prefix="/insights", tags=["AI Insights & Recommendations"])


def _serialize_rec(r: Recommendation) -> dict:
    return {
        "id": r.id,
        "code": r.code,
        "module": r.module,
        "priority": r.priority,
        "title": r.title,
        "explanation": r.explanation,
        "supporting_data": r.supporting_data_json,
        "recommended_action": r.recommended_action,
        "expected_impact": r.expected_impact,
        "status": r.status,
        "timestamp": r.created_at.strftime("%d %b %Y, %H:%M"),
        "updated_at": r.updated_at.strftime("%d %b %Y, %H:%M"),
    }


@router.get("")
def list_insights(
    module: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Recommendation)
    if module and module != "All":
        q = q.filter(Recommendation.module == module)
    if status_filter and status_filter != "All":
        q = q.filter(Recommendation.status == status_filter)

    items = q.order_by(Recommendation.id.asc()).all()
    all_recs = db.query(Recommendation).all()

    return {
        "engine_mode": "Deterministic Cross-Module Intelligence Engine (no external LLM configured)",
        "counts": {
            "total": len(all_recs),
            "pending": sum(1 for r in all_recs if r.status == "Pending"),
            "in_progress": sum(1 for r in all_recs if r.status == "In Progress"),
            "completed": sum(1 for r in all_recs if r.status == "Completed"),
            "dismissed": sum(1 for r in all_recs if r.status == "Dismissed"),
        },
        "items": [_serialize_rec(r) for r in items],
    }


@router.post("/refresh")
def refresh_insights(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Synthesize live cross-module recommendations from Inventory, Demand Forecasts, Suppliers, and Routes."""
    new_count = 0

    # 1. Check most critical inventory item not already covered
    crit = (
        db.query(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .filter(Inventory.status == "Critical")
        .order_by(Inventory.available_stock.asc())
        .first()
    )
    if crit:
        inv, prod, wh = crit
        code = f"REC-INV-{prod.sku}-{wh.code}"
        if not db.query(Recommendation).filter(Recommendation.code == code).first():
            db.add(
                Recommendation(
                    organization_id=1,
                    code=code,
                    module="Inventory",
                    priority="Critical",
                    title=f"{wh.name} ({wh.code}) should replenish {inv.eoq} units of {prod.sku} ({prod.name})",
                    explanation=f"Available stock ({inv.available_stock}) is below safety stock ({inv.safety_stock}) with {inv.avg_daily_demand:.1f}/day burn rate.",
                    supporting_data_json={"warehouse": wh.code, "sku": prod.sku, "available": inv.available_stock, "eoq": inv.eoq},
                    recommended_action=f"Issue EOQ Purchase Order for {inv.eoq} units (Est. ₹{inv.eoq * prod.unit_cost_inr:,.0f}).",
                    expected_impact="Restores 95% service level and averts imminent stockout",
                    status="Pending",
                )
            )
            new_count += 1

    # 2. Check latest demand forecast surge
    latest_df = db.query(DemandForecast, Product).join(Product, DemandForecast.product_id == Product.id).order_by(DemandForecast.id.desc()).first()
    if latest_df:
        df, prod = latest_df
        code = f"REC-DEM-{prod.sku}-{df.id}"
        if not db.query(Recommendation).filter(Recommendation.code == code).first():
            db.add(
                Recommendation(
                    organization_id=1,
                    code=code,
                    module="Demand",
                    priority="High",
                    title=f"Align procurement for {prod.name} ({prod.sku}) to {df.total_predicted_units:,.0f} predicted units",
                    explanation=f"{df.model_used} projects {df.total_predicted_units:,.0f} units over {df.horizon_days} days (MAPE {df.mape}%).",
                    supporting_data_json={"sku": prod.sku, "horizon_days": df.horizon_days, "mape": df.mape, "model": df.model_used},
                    recommended_action="Synchronize safety stock and inbound PO schedules with ML demand curve.",
                    expected_impact="Reduces forecast-driven stockouts and excess buffer holding cost",
                    status="Pending",
                )
            )
            new_count += 1

    # 3. Check lowest OTD supplier
    weak_sup = db.query(Supplier).order_by(Supplier.on_time_delivery_rate.asc()).first()
    if weak_sup and weak_sup.on_time_delivery_rate < 86.0:
        code = f"REC-SUP-{weak_sup.code}"
        if not db.query(Recommendation).filter(Recommendation.code == code).first():
            db.add(
                Recommendation(
                    organization_id=1,
                    code=code,
                    module="Supplier",
                    priority="High",
                    title=f"Mitigate delivery slippage risk on {weak_sup.name} ({weak_sup.code})",
                    explanation=f"OTD rate is {weak_sup.on_time_delivery_rate:.1f}% with ±{weak_sup.lead_time_std_days:.1f}d variance.",
                    supporting_data_json={"supplier": weak_sup.code, "otd_rate": weak_sup.on_time_delivery_rate},
                    recommended_action="Dual-source 25% of order volume and enforce vendor SLA review.",
                    expected_impact="Improves inbound lead-time predictability by ~18%",
                    status="Pending",
                )
            )
            new_count += 1

    # 4. Check highest savings route
    top_route = db.query(Route).order_by(Route.estimated_savings_inr.desc()).first()
    if top_route and top_route.estimated_savings_inr > 0:
        code = f"REC-TRN-{top_route.route_code}"
        if not db.query(Recommendation).filter(Recommendation.code == code).first():
            db.add(
                Recommendation(
                    organization_id=1,
                    code=code,
                    module="Transportation",
                    priority="Medium",
                    title=f"Execute consolidated route {top_route.route_code} ({top_route.name})",
                    explanation=f"{top_route.solver_used} reduces travel from {top_route.initial_distance_km} km to {top_route.optimized_distance_km} km.",
                    supporting_data_json={"route_code": top_route.route_code, "savings_inr": top_route.estimated_savings_inr},
                    recommended_action="Lock optimized stop manifest for next scheduled dispatch.",
                    expected_impact=f"Saves est. ₹{top_route.estimated_savings_inr:,.0f} per trip",
                    status="Pending",
                )
            )
            new_count += 1

    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "INSIGHTS_REFRESHED", "Recommendation", None, f"Generated {new_count} new cross-module insights")
    db.commit()
    return {"message": f"Cross-module intelligence refresh complete ({new_count} new insights added).", "added": new_count}


@router.patch("/{rec_id}/status")
def update_insight_status(
    rec_id: int,
    payload: RecommendationStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(Recommendation).filter(Recommendation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    rec.status = payload.status
    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "INSIGHT_STATUS_UPDATED", "Recommendation", rec.code, f"Status -> {payload.status}")
    db.commit()
    db.refresh(rec)
    return _serialize_rec(rec)
