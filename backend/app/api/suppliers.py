from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import Product, PurchaseOrder, Supplier, User, Warehouse
from backend.app.schemas.schemas import SupplierCreateRequest, SupplierUpdateRequest
from backend.app.services.audit import log_audit

router = APIRouter(prefix="/suppliers", tags=["Supplier Management"])


def _compute_supplier_risk(otd: float, fulfill: float, std_days: float) -> float:
    return round(min(98.0, max(5.0, (100.0 - otd) * 2.1 + (100.0 - fulfill) * 1.4 + std_days * 5.0)), 1)


def _compute_composite_score(sup: Supplier) -> float:
    return round(
        0.40 * sup.on_time_delivery_rate
        + 0.30 * sup.order_fulfillment_rate
        + 0.20 * (sup.quality_rating * 20.0)
        + 0.10 * max(0.0, 100.0 - sup.risk_score),
        1,
    )


def _serialize_supplier(sup: Supplier, product_count: int = 0) -> dict:
    return {
        "id": sup.id,
        "code": sup.code,
        "name": sup.name,
        "city": sup.city,
        "state": sup.state,
        "location": f"{sup.city}, {sup.state}",
        "contact_name": sup.contact_name,
        "contact_email": sup.contact_email,
        "contact_phone": sup.contact_phone,
        "categories_supplied": sup.categories_supplied,
        "products_supplied_count": product_count,
        "avg_delivery_days": sup.avg_delivery_days,
        "lead_time_std_days": sup.lead_time_std_days,
        "on_time_delivery_rate": sup.on_time_delivery_rate,
        "order_fulfillment_rate": sup.order_fulfillment_rate,
        "quality_rating": sup.quality_rating,
        "risk_score": sup.risk_score,
        "performance_score": _compute_composite_score(sup),
        "status": sup.status,
        "is_demo": sup.is_demo,
    }


@router.get("")
def list_suppliers(
    search: Optional[str] = None,
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Supplier)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter((Supplier.name.ilike(term)) | (Supplier.code.ilike(term)) | (Supplier.city.ilike(term)))
    if category and category != "All":
        q = q.filter(Supplier.categories_supplied.ilike(f"%{category}%"))
    if status_filter and status_filter != "All":
        q = q.filter(Supplier.status == status_filter)

    suppliers = q.order_by(Supplier.code.asc()).all()
    prod_counts = {}
    for p in db.query(Product.primary_supplier_id).all():
        if p[0]:
            prod_counts[p[0]] = prod_counts.get(p[0], 0) + 1

    return [_serialize_supplier(s, prod_counts.get(s.id, 0)) for s in suppliers]


@router.get("/{supplier_id}")
def get_supplier_detail(supplier_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sup = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found")

    products = db.query(Product).filter(Product.primary_supplier_id == sup.id).all()
    pos = (
        db.query(PurchaseOrder, Warehouse.code)
        .join(Warehouse, PurchaseOrder.warehouse_id == Warehouse.id)
        .filter(PurchaseOrder.supplier_id == sup.id)
        .order_by(PurchaseOrder.order_date.desc())
        .limit(12)
        .all()
    )

    # Derive realistic 6-month historical performance trend anchored on current supplier metrics
    months = ["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    trend = []
    for idx, m in enumerate(months):
        drift = (idx - 5) * (0.8 if sup.on_time_delivery_rate < 86 else -0.2)
        trend.append(
            {
                "month": m,
                "on_time_rate": round(min(99.5, max(65.0, sup.on_time_delivery_rate - drift)), 1),
                "fulfillment_rate": round(min(99.5, max(70.0, sup.order_fulfillment_rate - drift * 0.6)), 1),
            }
        )

    return {
        "supplier": _serialize_supplier(sup, len(products)),
        "products": [{"id": p.id, "sku": p.sku, "name": p.name, "unit_cost_inr": p.unit_cost_inr} for p in products],
        "purchase_orders": [
            {
                "id": po.id,
                "po_number": po.po_number,
                "warehouse_code": wh_code,
                "status": po.status,
                "order_date": po.order_date.strftime("%d %b %Y"),
                "expected_delivery_date": po.expected_delivery_date.strftime("%d %b %Y"),
                "total_amount_inr": po.total_amount_inr,
            }
            for po, wh_code in pos
        ],
        "performance_trend": trend,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if db.query(Supplier).filter(Supplier.code == payload.code.upper()).first():
        raise HTTPException(status_code=400, detail="Supplier code already exists")

    risk = _compute_supplier_risk(payload.on_time_delivery_rate, payload.order_fulfillment_rate, payload.lead_time_std_days)
    sup = Supplier(
        organization_id=1,
        code=payload.code.upper(),
        name=payload.name,
        city=payload.city,
        state=payload.state,
        contact_name=payload.contact_name,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        categories_supplied=payload.categories_supplied,
        avg_delivery_days=payload.avg_delivery_days,
        lead_time_std_days=payload.lead_time_std_days,
        on_time_delivery_rate=payload.on_time_delivery_rate,
        order_fulfillment_rate=payload.order_fulfillment_rate,
        quality_rating=payload.quality_rating,
        risk_score=risk,
        status=payload.status,
        is_demo=False,
    )
    db.add(sup)
    db.flush()
    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "SUPPLIER_CREATED", "Supplier", sup.code)
    db.commit()
    db.refresh(sup)
    return _serialize_supplier(sup, 0)


@router.put("/{supplier_id}")
def update_supplier(
    supplier_id: int,
    payload: SupplierUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sup = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found")

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(sup, field, val)
    sup.risk_score = _compute_supplier_risk(sup.on_time_delivery_rate, sup.order_fulfillment_rate, sup.lead_time_std_days)

    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "SUPPLIER_UPDATED", "Supplier", sup.code)
    db.commit()
    db.refresh(sup)
    prod_count = db.query(Product).filter(Product.primary_supplier_id == sup.id).count()
    return _serialize_supplier(sup, prod_count)


@router.delete("/{supplier_id}")
def delete_supplier(
    supplier_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sup = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found")

    po_count = db.query(PurchaseOrder).filter(PurchaseOrder.supplier_id == sup.id).count()
    if po_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete supplier {sup.code} because {po_count} purchase orders reference it. Mark status as inactive/watch instead.",
        )

    code = sup.code
    db.delete(sup)
    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "SUPPLIER_DELETED", "Supplier", code)
    db.commit()
    return {"message": f"Supplier {code} deleted successfully"}
