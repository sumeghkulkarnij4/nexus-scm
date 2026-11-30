from datetime import date, datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import (
    Category,
    Inventory,
    InventoryMovement,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Supplier,
    User,
    Warehouse,
)
from backend.app.schemas.schemas import (
    InventoryCreateRequest,
    InventoryUpdateRequest,
    MovementCreateRequest,
)
from backend.app.services.audit import create_notification, log_audit
from ml.inventory.optimizer import compute_inventory_metrics

router = APIRouter(prefix="/inventory", tags=["Inventory Optimization"])


def _serialize_inventory(inv: Inventory, prod: Product, cat: Category, wh: Warehouse, sup: Optional[Supplier]):
    metrics = compute_inventory_metrics(
        available_stock=inv.available_stock,
        reserved_stock=inv.reserved_stock,
        avg_daily_demand=inv.avg_daily_demand,
        demand_std_dev=inv.demand_std_dev,
        lead_time_days=prod.lead_time_days,
        ordering_cost_inr=prod.ordering_cost_inr,
        holding_cost_per_unit_inr=prod.holding_cost_per_unit_inr,
        lead_time_std_days=sup.lead_time_std_days if sup else 1.0,
    )
    return {
        "id": inv.id,
        "product_id": prod.id,
        "product_sku": prod.sku,
        "product_name": prod.name,
        "category_id": cat.id,
        "category_name": cat.name,
        "warehouse_id": wh.id,
        "warehouse_code": wh.code,
        "warehouse_name": wh.name,
        "supplier_id": sup.id if sup else None,
        "supplier_code": sup.code if sup else "N/A",
        "supplier_name": sup.name if sup else "Unassigned",
        "unit_cost_inr": prod.unit_cost_inr,
        "selling_price_inr": prod.selling_price_inr,
        "ordering_cost_inr": prod.ordering_cost_inr,
        "holding_cost_per_unit_inr": prod.holding_cost_per_unit_inr,
        "lead_time_days": prod.lead_time_days,
        "abc_class": prod.abc_class,
        "available_stock": inv.available_stock,
        "reserved_stock": inv.reserved_stock,
        "effective_stock": max(0, inv.available_stock - inv.reserved_stock),
        "inventory_value_inr": round(inv.available_stock * prod.unit_cost_inr, 2),
        "avg_daily_demand": inv.avg_daily_demand,
        "demand_std_dev": inv.demand_std_dev,
        "safety_stock": metrics.safety_stock,
        "reorder_point": metrics.reorder_point,
        "eoq": metrics.eoq,
        "max_stock_level": metrics.max_stock_level,
        "recommended_order_qty": metrics.recommended_order_qty,
        "status": metrics.status,
        "stockout_risk_pct": metrics.stockout_risk_pct,
        "days_of_supply": metrics.days_of_supply,
        "updated_at": inv.updated_at.isoformat(),
    }


@router.get("")
def list_inventory(
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    warehouse_id: Optional[int] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    sort_by: str = Query(default="status"),
    sort_dir: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=5, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Inventory, Product, Category, Warehouse, Supplier)
        .join(Product, Inventory.product_id == Product.id)
        .join(Category, Product.category_id == Category.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .outerjoin(Supplier, Product.primary_supplier_id == Supplier.id)
    )

    if search:
        term = f"%{search.strip()}%"
        q = q.filter((Product.name.ilike(term)) | (Product.sku.ilike(term)) | (Warehouse.code.ilike(term)))
    if category_id:
        q = q.filter(Product.category_id == category_id)
    if warehouse_id:
        q = q.filter(Inventory.warehouse_id == warehouse_id)
    if status_filter and status_filter != "All":
        q = q.filter(Inventory.status == status_filter)

    rows = [_serialize_inventory(inv, prod, cat, wh, sup) for inv, prod, cat, wh, sup in q.all()]

    status_rank = {"Critical": 0, "Low Stock": 1, "Overstocked": 2, "In Stock": 3}
    reverse = sort_dir == "desc"
    if sort_by == "status":
        rows.sort(key=lambda r: (status_rank.get(r["status"], 4), -r["stockout_risk_pct"]), reverse=reverse)
    elif sort_by in ("available_stock", "reorder_point", "eoq", "inventory_value_inr", "stockout_risk_pct", "avg_daily_demand", "product_sku", "product_name"):
        rows.sort(key=lambda r: r[sort_by], reverse=reverse)

    total = len(rows)
    start = (page - 1) * page_size
    paged = rows[start : start + page_size]

    # Summary stats across full org inventory
    all_inv = db.query(Inventory, Product).join(Product, Inventory.product_id == Product.id).all()
    total_val = sum(i.available_stock * p.unit_cost_inr for i, p in all_inv)
    counts = {"In Stock": 0, "Low Stock": 0, "Critical": 0, "Overstocked": 0}
    for i, _ in all_inv:
        counts[i.status] = counts.get(i.status, 0) + 1
    healthy_ratio = (counts["In Stock"]) / max(1, len(all_inv))
    health_score = round(max(35.0, min(99.0, healthy_ratio * 100.0 - counts["Critical"] * 0.4 + 22.0)), 1)

    return {
        "items": paged,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "summary": {
            "total_records": len(all_inv),
            "total_value_inr": round(total_val, 0),
            "health_score": health_score,
            "in_stock": counts["In Stock"],
            "low_stock": counts["Low Stock"],
            "critical": counts["Critical"],
            "overstocked": counts["Overstocked"],
            "reorder_alerts": counts["Critical"] + counts["Low Stock"],
        },
    }


@router.get("/meta")
def inventory_metadata(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "categories": [{"id": c.id, "name": c.name} for c in db.query(Category).order_by(Category.name).all()],
        "warehouses": [{"id": w.id, "code": w.code, "name": w.name} for w in db.query(Warehouse).order_by(Warehouse.code).all()],
        "suppliers": [{"id": s.id, "code": s.code, "name": s.name} for s in db.query(Supplier).order_by(Supplier.name).all()],
        "products": [{"id": p.id, "sku": p.sku, "name": p.name} for p in db.query(Product).order_by(Product.sku).all()],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_inventory_record(
    payload: InventoryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wh = db.query(Warehouse).filter(Warehouse.id == payload.warehouse_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    if payload.product_id:
        prod = db.query(Product).filter(Product.id == payload.product_id).first()
        if not prod:
            raise HTTPException(status_code=404, detail="Product not found")
    else:
        if not payload.sku or not payload.product_name or not payload.category_id:
            raise HTTPException(status_code=400, detail="Provide either product_id or sku, product_name, and category_id")
        if db.query(Product).filter(Product.sku == payload.sku.upper()).first():
            raise HTTPException(status_code=400, detail=f"SKU {payload.sku} already exists")
        prod = Product(
            organization_id=1,
            sku=payload.sku.upper(),
            name=payload.product_name,
            category_id=payload.category_id,
            primary_supplier_id=payload.primary_supplier_id,
            unit_cost_inr=payload.unit_cost_inr or 1500.0,
            selling_price_inr=payload.selling_price_inr or 2200.0,
            ordering_cost_inr=payload.ordering_cost_inr,
            holding_cost_per_unit_inr=payload.holding_cost_per_unit_inr,
            lead_time_days=payload.lead_time_days,
            is_demo=False,
        )
        db.add(prod)
        db.flush()

    existing = db.query(Inventory).filter(Inventory.product_id == prod.id, Inventory.warehouse_id == wh.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Inventory record already exists for this product and warehouse")

    sup = db.query(Supplier).filter(Supplier.id == prod.primary_supplier_id).first() if prod.primary_supplier_id else None
    metrics = compute_inventory_metrics(
        available_stock=payload.available_stock,
        reserved_stock=payload.reserved_stock,
        avg_daily_demand=payload.avg_daily_demand,
        demand_std_dev=payload.demand_std_dev,
        lead_time_days=prod.lead_time_days,
        ordering_cost_inr=prod.ordering_cost_inr,
        holding_cost_per_unit_inr=prod.holding_cost_per_unit_inr,
        lead_time_std_days=sup.lead_time_std_days if sup else 1.0,
    )

    inv = Inventory(
        organization_id=1,
        product_id=prod.id,
        warehouse_id=wh.id,
        available_stock=payload.available_stock,
        reserved_stock=payload.reserved_stock,
        avg_daily_demand=payload.avg_daily_demand,
        demand_std_dev=payload.demand_std_dev,
        safety_stock=metrics.safety_stock,
        reorder_point=metrics.reorder_point,
        eoq=metrics.eoq,
        max_stock_level=metrics.max_stock_level,
        status=metrics.status,
        last_restocked_at=datetime.now(timezone.utc),
    )
    db.add(inv)
    db.flush()
    db.add(
        InventoryMovement(
            organization_id=1,
            inventory_id=inv.id,
            product_id=prod.id,
            warehouse_id=wh.id,
            movement_type="INBOUND",
            quantity=payload.available_stock,
            unit_price_inr=prod.unit_cost_inr,
            reference_code=f"INIT-{inv.id:04d}",
            notes="Initial inventory creation",
            movement_date=date.today(),
        )
    )
    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "INVENTORY_CREATED", "Inventory", str(inv.id), f"{prod.sku} @ {wh.code}")
    db.commit()
    db.refresh(inv)
    cat = db.query(Category).filter(Category.id == prod.category_id).first()
    return _serialize_inventory(inv, prod, cat, wh, sup)


@router.put("/{inventory_id}")
def update_inventory_record(
    inventory_id: int,
    payload: InventoryUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    prod = db.query(Product).filter(Product.id == inv.product_id).first()
    cat = db.query(Category).filter(Category.id == prod.category_id).first()
    wh = db.query(Warehouse).filter(Warehouse.id == inv.warehouse_id).first()
    sup = db.query(Supplier).filter(Supplier.id == prod.primary_supplier_id).first() if prod.primary_supplier_id else None

    if payload.available_stock is not None:
        inv.available_stock = payload.available_stock
    if payload.reserved_stock is not None:
        inv.reserved_stock = payload.reserved_stock
    if payload.avg_daily_demand is not None:
        inv.avg_daily_demand = payload.avg_daily_demand
    if payload.demand_std_dev is not None:
        inv.demand_std_dev = payload.demand_std_dev
    if payload.lead_time_days is not None:
        prod.lead_time_days = payload.lead_time_days
    if payload.ordering_cost_inr is not None:
        prod.ordering_cost_inr = payload.ordering_cost_inr
    if payload.holding_cost_per_unit_inr is not None:
        prod.holding_cost_per_unit_inr = payload.holding_cost_per_unit_inr

    metrics = compute_inventory_metrics(
        available_stock=inv.available_stock,
        reserved_stock=inv.reserved_stock,
        avg_daily_demand=inv.avg_daily_demand,
        demand_std_dev=inv.demand_std_dev,
        lead_time_days=prod.lead_time_days,
        ordering_cost_inr=prod.ordering_cost_inr,
        holding_cost_per_unit_inr=prod.holding_cost_per_unit_inr,
        lead_time_std_days=sup.lead_time_std_days if sup else 1.0,
    )
    inv.safety_stock = metrics.safety_stock
    inv.reorder_point = metrics.reorder_point
    inv.eoq = metrics.eoq
    inv.max_stock_level = metrics.max_stock_level
    inv.status = metrics.status

    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "INVENTORY_UPDATED", "Inventory", str(inv.id), f"{prod.sku} @ {wh.code} -> {inv.available_stock} units")
    db.commit()
    db.refresh(inv)
    return _serialize_inventory(inv, prod, cat, wh, sup)


@router.get("/{inventory_id}/movements")
def get_inventory_movements(
    inventory_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    movs = (
        db.query(InventoryMovement)
        .filter(InventoryMovement.inventory_id == inventory_id)
        .order_by(InventoryMovement.movement_date.desc(), InventoryMovement.id.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": m.id,
            "movement_type": m.movement_type,
            "quantity": m.quantity,
            "reference_code": m.reference_code,
            "notes": m.notes,
            "movement_date": m.movement_date.strftime("%d %b %Y"),
        }
        for m in movs
    ]


@router.post("/{inventory_id}/movements")
def record_inventory_movement(
    inventory_id: int,
    payload: MovementCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    prod = db.query(Product).filter(Product.id == inv.product_id).first()
    cat = db.query(Category).filter(Category.id == prod.category_id).first()
    wh = db.query(Warehouse).filter(Warehouse.id == inv.warehouse_id).first()
    sup = db.query(Supplier).filter(Supplier.id == prod.primary_supplier_id).first() if prod.primary_supplier_id else None

    if payload.movement_type == "INBOUND":
        inv.available_stock += payload.quantity
        inv.last_restocked_at = datetime.now(timezone.utc)
    elif payload.movement_type == "OUTBOUND":
        if payload.quantity > inv.available_stock:
            raise HTTPException(status_code=400, detail="Outbound quantity exceeds available stock")
        inv.available_stock -= payload.quantity
    else:
        inv.available_stock = payload.quantity

    db.add(
        InventoryMovement(
            organization_id=1,
            inventory_id=inv.id,
            product_id=prod.id,
            warehouse_id=wh.id,
            movement_type=payload.movement_type,
            quantity=payload.quantity,
            unit_price_inr=prod.unit_cost_inr,
            reference_code=f"MAN-{date.today().strftime('%y%m%d')}-{inv.id}",
            notes=payload.notes or "Manual stock movement",
            movement_date=date.today(),
        )
    )

    metrics = compute_inventory_metrics(
        available_stock=inv.available_stock,
        reserved_stock=inv.reserved_stock,
        avg_daily_demand=inv.avg_daily_demand,
        demand_std_dev=inv.demand_std_dev,
        lead_time_days=prod.lead_time_days,
        ordering_cost_inr=prod.ordering_cost_inr,
        holding_cost_per_unit_inr=prod.holding_cost_per_unit_inr,
        lead_time_std_days=sup.lead_time_std_days if sup else 1.0,
    )
    inv.safety_stock = metrics.safety_stock
    inv.reorder_point = metrics.reorder_point
    inv.eoq = metrics.eoq
    inv.max_stock_level = metrics.max_stock_level
    inv.status = metrics.status

    db.commit()
    db.refresh(inv)
    return _serialize_inventory(inv, prod, cat, wh, sup)


@router.post("/{inventory_id}/reorder")
def create_eoq_purchase_order(
    inventory_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    prod = db.query(Product).filter(Product.id == inv.product_id).first()
    wh = db.query(Warehouse).filter(Warehouse.id == inv.warehouse_id).first()
    sup_id = prod.primary_supplier_id or db.query(Supplier.id).first()[0]
    sup = db.query(Supplier).filter(Supplier.id == sup_id).first()

    metrics = compute_inventory_metrics(
        available_stock=inv.available_stock,
        reserved_stock=inv.reserved_stock,
        avg_daily_demand=inv.avg_daily_demand,
        demand_std_dev=inv.demand_std_dev,
        lead_time_days=prod.lead_time_days,
        ordering_cost_inr=prod.ordering_cost_inr,
        holding_cost_per_unit_inr=prod.holding_cost_per_unit_inr,
        lead_time_std_days=sup.lead_time_std_days if sup else 1.0,
    )
    order_qty = max(metrics.eoq, metrics.recommended_order_qty)
    po_count = db.query(PurchaseOrder).count() + 1
    po_number = f"PO-2026-{2000 + po_count}"
    total_amt = round(order_qty * prod.unit_cost_inr, 2)

    po = PurchaseOrder(
        organization_id=1,
        po_number=po_number,
        supplier_id=sup.id,
        warehouse_id=wh.id,
        status="Ordered",
        order_date=date.today(),
        expected_delivery_date=date.today() + timedelta(days=prod.lead_time_days),
        total_amount_inr=total_amt,
        notes=f"Auto-generated EOQ replenishment for {prod.sku}",
    )
    db.add(po)
    db.flush()
    db.add(
        PurchaseOrderItem(
            purchase_order_id=po.id,
            product_id=prod.id,
            quantity=order_qty,
            unit_cost_inr=prod.unit_cost_inr,
            line_total_inr=total_amt,
        )
    )
    create_notification(
        db,
        organization_id=1,
        title=f"Purchase Order {po_number} Raised",
        message=f"Ordered {order_qty} units of {prod.sku} ({prod.name}) from {sup.name} to {wh.code} (₹{total_amt:,.0f}).",
        severity="info",
        module="Inventory",
    )
    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "PO_CREATED", "PurchaseOrder", po_number, f"{order_qty}x {prod.sku}")
    db.commit()

    return {
        "po_number": po_number,
        "quantity": order_qty,
        "total_amount_inr": total_amt,
        "supplier_name": sup.name,
        "warehouse_code": wh.code,
        "expected_delivery_date": po.expected_delivery_date.strftime("%d %b %Y"),
    }
