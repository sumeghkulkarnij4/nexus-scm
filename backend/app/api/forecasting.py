import csv
import io
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from fpdf import FPDF, XPos, YPos
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import (
    Category,
    DemandForecast,
    InventoryMovement,
    Product,
    User,
    Warehouse,
)
from backend.app.schemas.schemas import ForecastRunRequest
from backend.app.services.audit import create_notification, log_audit
from ml.forecasting.forecaster import run_demand_forecast

router = APIRouter(prefix="/forecasting", tags=["Demand Forecasting"])


@router.get("/options")
def get_forecast_options(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    categories = db.query(Category).order_by(Category.name.asc()).all()
    warehouses = db.query(Warehouse).order_by(Warehouse.code.asc()).all()
    products = (
        db.query(Product, Category.name)
        .join(Category, Product.category_id == Category.id)
        .order_by(Product.sku.asc())
        .all()
    )
    return {
        "categories": [{"id": c.id, "name": c.name, "code": c.code} for c in categories],
        "warehouses": [{"id": w.id, "code": w.code, "name": w.name, "city": w.city} for w in warehouses],
        "products": [
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category_id": p.category_id,
                "category_name": cat_name,
            }
            for p, cat_name in products
        ],
    }


@router.post("/run")
def execute_forecast(
    payload: ForecastRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    warehouse = None
    if payload.warehouse_id is not None:
        warehouse = db.query(Warehouse).filter(Warehouse.id == payload.warehouse_id).first()
        if not warehouse:
            raise HTTPException(status_code=404, detail="Warehouse not found")

    query = db.query(InventoryMovement).filter(
        InventoryMovement.product_id == product.id,
        InventoryMovement.movement_type == "OUTBOUND",
    )
    if warehouse:
        query = query.filter(InventoryMovement.warehouse_id == warehouse.id)

    movs = query.order_by(InventoryMovement.movement_date.asc()).all()
    if len(movs) < 28:
        # Fall back to product-wide outbound history across warehouses if single warehouse has sparse rows
        movs = (
            db.query(InventoryMovement)
            .filter(
                InventoryMovement.product_id == product.id,
                InventoryMovement.movement_type == "OUTBOUND",
            )
            .order_by(InventoryMovement.movement_date.asc())
            .all()
        )

    historical_records = [{"date": m.movement_date, "demand": m.quantity} for m in movs]
    try:
        result = run_demand_forecast(
            historical_records=historical_records,
            horizon_days=payload.horizon_days,
            preferred_model=payload.model_preference,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    forecast_row = DemandForecast(
        organization_id=1,
        product_id=product.id,
        warehouse_id=warehouse.id if warehouse else None,
        horizon_days=payload.horizon_days,
        model_used=result["model_used"],
        mae=result["metrics"]["mae"],
        rmse=result["metrics"]["rmse"],
        mape=result["metrics"]["mape"],
        total_predicted_units=result["total_predicted_units"],
        forecast_series_json=result["forecast_series"],
        validation_series_json=result["validation_series"],
        model_comparison_json=result["model_comparison"],
        forecast_date=date.today(),
        created_by_user_id=current_user.id,
    )
    db.add(forecast_row)
    db.flush()

    log_audit(
        db,
        current_user.organization_id,
        current_user.id,
        current_user.email,
        "FORECAST_EXECUTED",
        "DemandForecast",
        str(forecast_row.id),
        f"{product.sku} ({payload.horizon_days}d) via {result['model_used']}",
    )
    create_notification(
        db,
        organization_id=1,
        title=f"Forecast Generated: {product.sku}",
        message=f"{payload.horizon_days}-day ML demand forecast ({result['total_predicted_units']:,.0f} units) completed using {result['model_used']}.",
        severity="success",
        module="Forecasting",
    )
    db.commit()
    db.refresh(forecast_row)

    return {
        "forecast_id": forecast_row.id,
        "product": {"id": product.id, "sku": product.sku, "name": product.name},
        "warehouse": {"id": warehouse.id, "code": warehouse.code, "name": warehouse.name} if warehouse else None,
        "forecast_date": forecast_row.forecast_date.isoformat(),
        **result,
    }


@router.get("/history")
def get_forecast_history(
    product_id: Optional[int] = None,
    limit: int = Query(default=15, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(DemandForecast, Product, Warehouse)
        .join(Product, DemandForecast.product_id == Product.id)
        .outerjoin(Warehouse, DemandForecast.warehouse_id == Warehouse.id)
    )
    if product_id:
        q = q.filter(DemandForecast.product_id == product_id)
    rows = q.order_by(DemandForecast.id.desc()).limit(limit).all()

    return [
        {
            "id": df.id,
            "product_id": p.id,
            "product_sku": p.sku,
            "product_name": p.name,
            "warehouse_code": w.code if w else "ALL",
            "warehouse_name": w.name if w else "All Warehouses",
            "horizon_days": df.horizon_days,
            "model_used": df.model_used,
            "mae": df.mae,
            "rmse": df.rmse,
            "mape": df.mape,
            "total_predicted_units": df.total_predicted_units,
            "forecast_date": df.forecast_date.isoformat(),
            "forecast_series": df.forecast_series_json,
            "validation_series": df.validation_series_json,
            "model_comparison": df.model_comparison_json,
        }
        for df, p, w in rows
    ]


@router.get("/{forecast_id}/export")
def export_forecast(
    forecast_id: int,
    format: str = Query(default="csv", pattern="^(csv|pdf)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(DemandForecast, Product, Warehouse)
        .join(Product, DemandForecast.product_id == Product.id)
        .outerjoin(Warehouse, DemandForecast.warehouse_id == Warehouse.id)
        .filter(DemandForecast.id == forecast_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Forecast not found")

    df, prod, wh = row
    wh_label = f"{wh.code} - {wh.name}" if wh else "All Warehouses"

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["NEXUS SCM Demand Forecast Report (DEMO DATA)"])
        writer.writerow(["Product", f"{prod.sku} - {prod.name}", "Warehouse", wh_label])
        writer.writerow(["Model Used", df.model_used, "Forecast Date", df.forecast_date.isoformat()])
        writer.writerow(["Horizon Days", df.horizon_days, "MAE", df.mae, "RMSE", df.rmse, "MAPE (%)", df.mape])
        writer.writerow([])
        writer.writerow(["Date", "Predicted Units", "Lower Bound (90% CI)", "Upper Bound (90% CI)"])
        for pt in df.forecast_series_json:
            writer.writerow([pt["date"], pt["predicted"], pt.get("lower_bound", ""), pt.get("upper_bound", "")])
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="forecast_{prod.sku}_{df.horizon_days}d.csv"'},
        )

    def _safe(val: object) -> str:
        return str(val).replace("₹", "INR ").replace("—", "-").encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 10, _safe("NEXUS SCM - AI Demand Forecast Report"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _safe(f"Product: {prod.sku} - {prod.name} | Warehouse: {wh_label}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 6, _safe(f"Model: {df.model_used} | Forecast Date: {df.forecast_date.strftime('%d %b %Y')} | Horizon: {df.horizon_days} days"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 6, _safe(f"Accuracy -> MAE: {df.mae} | RMSE: {df.rmse} | MAPE: {df.mape}% | Total Predicted: {df.total_predicted_units:,.1f} units"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(40, 7, "Date", border=1)
    pdf.cell(45, 7, "Predicted Units", border=1)
    pdf.cell(45, 7, "Lower Bound", border=1)
    pdf.cell(45, 7, "Upper Bound", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "", 9)
    for pt in df.forecast_series_json[:45]:
        pdf.cell(40, 6, _safe(pt["date"]), border=1)
        pdf.cell(45, 6, _safe(pt["predicted"]), border=1)
        pdf.cell(45, 6, _safe(pt.get("lower_bound", "-")), border=1)
        pdf.cell(45, 6, _safe(pt.get("upper_bound", "-")), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf_bytes = bytes(pdf.output())
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="forecast_{prod.sku}_{df.horizon_days}d.pdf"'},
    )
