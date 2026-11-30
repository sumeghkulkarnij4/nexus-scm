import csv
import io
from datetime import date
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from fpdf import FPDF, XPos, YPos
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import (
    Category,
    DemandForecast,
    Inventory,
    Product,
    RiskEvent,
    Route,
    Shipment,
    Supplier,
    User,
    Warehouse,
)

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])


def _build_report_rows(
    report_type: str,
    db: Session,
    warehouse_id: Optional[int] = None,
    product_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Dict[str, Any]:
    if report_type == "demand_forecast":
        q = (
            db.query(DemandForecast, Product, Warehouse)
            .join(Product, DemandForecast.product_id == Product.id)
            .outerjoin(Warehouse, DemandForecast.warehouse_id == Warehouse.id)
        )
        if warehouse_id:
            q = q.filter(DemandForecast.warehouse_id == warehouse_id)
        if product_id:
            q = q.filter(DemandForecast.product_id == product_id)
        if start_date:
            q = q.filter(DemandForecast.forecast_date >= start_date)
        if end_date:
            q = q.filter(DemandForecast.forecast_date <= end_date)
        rows = q.order_by(DemandForecast.id.desc()).all()
        return {
            "title": "Demand Forecast Report",
            "columns": ["Forecast Date", "SKU", "Product", "Warehouse", "Model", "Horizon (Days)", "Predicted Units", "MAE", "RMSE", "MAPE (%)"],
            "rows": [
                [
                    df.forecast_date.strftime("%d %b %Y"),
                    p.sku,
                    p.name,
                    w.code if w else "ALL",
                    df.model_used,
                    df.horizon_days,
                    round(df.total_predicted_units, 1),
                    df.mae,
                    df.rmse,
                    df.mape,
                ]
                for df, p, w in rows
            ],
        }

    if report_type == "inventory_health":
        q = (
            db.query(Inventory, Product, Category, Warehouse)
            .join(Product, Inventory.product_id == Product.id)
            .join(Category, Product.category_id == Category.id)
            .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        )
        if warehouse_id:
            q = q.filter(Inventory.warehouse_id == warehouse_id)
        if product_id:
            q = q.filter(Inventory.product_id == product_id)
        rows = q.order_by(Inventory.status.asc(), Product.sku.asc()).all()
        return {
            "title": "Inventory Health & EOQ Report",
            "columns": ["SKU", "Product", "Category", "Warehouse", "Available", "Reserved", "Safety Stock", "ROP", "EOQ", "Value (INR)", "Status"],
            "rows": [
                [
                    p.sku,
                    p.name,
                    c.name,
                    w.code,
                    i.available_stock,
                    i.reserved_stock,
                    i.safety_stock,
                    i.reorder_point,
                    i.eoq,
                    round(i.available_stock * p.unit_cost_inr, 0),
                    i.status,
                ]
                for i, p, c, w in rows
            ],
        }

    if report_type == "supplier_performance":
        suppliers = db.query(Supplier).order_by(Supplier.on_time_delivery_rate.desc()).all()
        return {
            "title": "Supplier Performance & Risk Scorecard",
            "columns": ["Code", "Supplier Name", "City", "Category", "Avg Lead (d)", "OTD (%)", "Fulfillment (%)", "Quality (/5)", "Risk Score", "Status"],
            "rows": [
                [
                    s.code,
                    s.name,
                    s.city,
                    s.categories_supplied,
                    s.avg_delivery_days,
                    s.on_time_delivery_rate,
                    s.order_fulfillment_rate,
                    s.quality_rating,
                    s.risk_score,
                    s.status.upper(),
                ]
                for s in suppliers
            ],
        }

    if report_type == "transportation_cost":
        q = db.query(Route, Warehouse).join(Warehouse, Route.source_warehouse_id == Warehouse.id)
        if warehouse_id:
            q = q.filter(Route.source_warehouse_id == warehouse_id)
        routes = q.order_by(Route.id.desc()).all()
        return {
            "title": "Transportation Cost & Route Savings Report",
            "columns": ["Route Code", "Route Name", "Origin", "Initial Dist (km)", "Optimized Dist (km)", "Fuel (L)", "Est. Cost (INR)", "Est. Savings (INR)", "Solver"],
            "rows": [
                [
                    r.route_code,
                    r.name,
                    w.code,
                    r.initial_distance_km,
                    r.optimized_distance_km,
                    r.estimated_fuel_liters,
                    r.estimated_cost_inr,
                    r.estimated_savings_inr,
                    r.solver_used,
                ]
                for r, w in routes
            ],
        }

    # supply_chain_risk
    q = db.query(RiskEvent)
    if warehouse_id:
        q = q.filter(RiskEvent.warehouse_id == warehouse_id)
    risks = q.order_by(RiskEvent.risk_score.desc()).all()
    return {
        "title": "Supply Chain Risk Assessment Report",
        "columns": ["Code", "Risk Title", "Category", "Severity", "Score", "Affected Entity", "Status", "Detected"],
        "rows": [
            [
                rk.code,
                rk.title,
                rk.category,
                rk.severity,
                rk.risk_score,
                rk.affected_entity_name,
                rk.status,
                rk.detected_at.strftime("%d %b %Y"),
            ]
            for rk in risks
        ],
    }


@router.get("/preview")
def preview_report(
    report_type: str = Query(
        default="inventory_health",
        pattern="^(demand_forecast|inventory_health|supplier_performance|transportation_cost|supply_chain_risk)$",
    ),
    warehouse_id: Optional[int] = None,
    product_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = _build_report_rows(report_type, db, warehouse_id, product_id, start_date, end_date)
    return {
        "report_type": report_type,
        "generated_on": date.today().strftime("%d %b %Y"),
        "row_count": len(data["rows"]),
        **data,
    }


@router.get("/export")
def export_report(
    report_type: str = Query(
        default="inventory_health",
        pattern="^(demand_forecast|inventory_health|supplier_performance|transportation_cost|supply_chain_risk)$",
    ),
    format: str = Query(default="csv", pattern="^(csv|pdf)$"),
    warehouse_id: Optional[int] = None,
    product_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = _build_report_rows(report_type, db, warehouse_id, product_id, start_date, end_date)

    if format == "csv":
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow([f"NEXUS SCM - {data['title']} (Generated {date.today().strftime('%d %b %Y')})"])
        writer.writerow(data["columns"])
        for row in data["rows"]:
            writer.writerow(row)
        out.seek(0)
        return StreamingResponse(
            iter([out.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="nexus_{report_type}.csv"'},
        )

    def _safe(val: object) -> str:
        return str(val).replace("₹", "INR ").replace("—", "-").encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 9, _safe(f"NEXUS SCM - {data['title']}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, _safe(f"Generated: {date.today().strftime('%d %b %Y')} | Records: {len(data['rows'])} | Source: Live Application DB (DEMO DATA)"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

    cols: List[str] = data["columns"]
    usable_w = 277.0
    col_w = usable_w / max(1, len(cols))

    pdf.set_font("Helvetica", "B", 7.5)
    for col in cols:
        pdf.cell(col_w, 7, _safe(col)[:20], border=1)
    pdf.ln()

    pdf.set_font("Helvetica", "", 7)
    for row in data["rows"][:45]:
        for val in row:
            pdf.cell(col_w, 6, _safe(val)[:22], border=1)
        pdf.ln()

    pdf_bytes = bytes(pdf.output())
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="nexus_{report_type}.pdf"'},
    )
