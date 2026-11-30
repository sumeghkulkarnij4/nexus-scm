from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import Category, Inventory, Product, Shipment, User, Warehouse
from backend.app.schemas.schemas import WarehouseCreateRequest
from backend.app.services.audit import log_audit

router = APIRouter(prefix="/warehouses", tags=["Warehouse Management"])


def _warehouse_summary(wh: Warehouse, db: Session) -> dict:
    inv_rows = (
        db.query(Inventory, Product)
        .join(Product, Inventory.product_id == Product.id)
        .filter(Inventory.warehouse_id == wh.id)
        .all()
    )
    occupied_units = sum(i.available_stock + i.reserved_stock for i, _ in inv_rows)
    available_units = sum(i.available_stock for i, _ in inv_rows)
    inventory_value = sum(i.available_stock * p.unit_cost_inr for i, p in inv_rows)
    critical_skus = sum(1 for i, _ in inv_rows if i.status in ("Critical", "Low Stock"))
    utilization_pct = round((occupied_units / max(1, wh.total_capacity_units)) * 100.0, 1)

    incoming = (
        db.query(Shipment)
        .filter(Shipment.origin_warehouse_id == wh.id, Shipment.direction == "INBOUND", Shipment.status != "Delivered")
        .count()
    )
    outgoing = (
        db.query(Shipment)
        .filter(Shipment.origin_warehouse_id == wh.id, Shipment.direction == "OUTBOUND", Shipment.status != "Delivered")
        .count()
    )

    return {
        "id": wh.id,
        "code": wh.code,
        "name": wh.name,
        "city": wh.city,
        "state": wh.state,
        "latitude": wh.latitude,
        "longitude": wh.longitude,
        "total_capacity_units": wh.total_capacity_units,
        "occupied_units": occupied_units,
        "available_units": available_units,
        "utilization_pct": utilization_pct,
        "sku_count": len(inv_rows),
        "critical_skus": critical_skus,
        "inventory_value_inr": round(inventory_value, 0),
        "incoming_shipments": incoming,
        "outgoing_shipments": outgoing,
        "performance_score": wh.performance_score,
        "operating_cost_per_day": wh.operating_cost_per_day,
        "manager_name": wh.manager_name,
        "contact_phone": wh.contact_phone,
        "is_demo": wh.is_demo,
    }


@router.get("")
def list_warehouses(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    warehouses = db.query(Warehouse).order_by(Warehouse.id.asc()).all()
    return [_warehouse_summary(wh, db) for wh in warehouses]


@router.get("/{warehouse_id}")
def get_warehouse_detail(warehouse_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wh = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    summary = _warehouse_summary(wh, db)
    inv_rows = (
        db.query(Inventory, Product, Category)
        .join(Product, Inventory.product_id == Product.id)
        .join(Category, Product.category_id == Category.id)
        .filter(Inventory.warehouse_id == wh.id)
        .order_by(Inventory.available_stock.asc())
        .all()
    )
    shipments = (
        db.query(Shipment)
        .filter(Shipment.origin_warehouse_id == wh.id)
        .order_by(Shipment.id.desc())
        .limit(12)
        .all()
    )

    return {
        "warehouse": summary,
        "inventory": [
            {
                "id": inv.id,
                "sku": prod.sku,
                "product_name": prod.name,
                "category": cat.name,
                "available_stock": inv.available_stock,
                "reserved_stock": inv.reserved_stock,
                "reorder_point": inv.reorder_point,
                "eoq": inv.eoq,
                "status": inv.status,
                "value_inr": round(inv.available_stock * prod.unit_cost_inr, 0),
            }
            for inv, prod, cat in inv_rows
        ],
        "shipments": [
            {
                "id": s.id,
                "shipment_code": s.shipment_code,
                "destination_city": s.destination_city,
                "direction": s.direction,
                "priority": s.priority,
                "units_count": s.units_count,
                "status": s.status,
            }
            for s in shipments
        ],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_warehouse(
    payload: WarehouseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if db.query(Warehouse).filter(Warehouse.code == payload.code.upper()).first():
        raise HTTPException(status_code=400, detail="Warehouse code already exists")
    wh = Warehouse(
        organization_id=1,
        code=payload.code.upper(),
        name=payload.name,
        city=payload.city,
        state=payload.state,
        latitude=payload.latitude,
        longitude=payload.longitude,
        total_capacity_units=payload.total_capacity_units,
        manager_name=payload.manager_name,
        contact_phone=payload.contact_phone,
        operating_cost_per_day=payload.operating_cost_per_day,
        performance_score=90.0,
        is_demo=False,
    )
    db.add(wh)
    db.flush()
    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "WAREHOUSE_CREATED", "Warehouse", wh.code)
    db.commit()
    db.refresh(wh)
    return _warehouse_summary(wh, db)
