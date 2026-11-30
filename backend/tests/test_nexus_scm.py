import math
from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.optimization.routing import optimize_delivery_route
from ml.evaluation.metrics import compute_regression_metrics
from ml.forecasting.forecaster import run_demand_forecast
from ml.inventory.optimizer import compute_inventory_metrics


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def auth_headers(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "admin@nexus-scm.in", "password": "NexusDemo@2026"},
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_eoq_and_rop_mathematics():
    metrics = compute_inventory_metrics(
        available_stock=50,
        reserved_stock=10,
        avg_daily_demand=10.0,
        demand_std_dev=2.0,
        lead_time_days=5,
        ordering_cost_inr=1200.0,
        holding_cost_per_unit_inr=120.0,
        service_level_z=1.65,
        lead_time_std_days=0.0,
    )
    expected_eoq = int(round(math.sqrt((2 * 3650 * 1200) / 120)))
    assert metrics.eoq == expected_eoq
    expected_ss = int(round(1.65 * math.sqrt(5 * 4)))
    assert metrics.safety_stock == expected_ss
    assert metrics.reorder_point == int(round(10.0 * 5 + expected_ss))
    assert metrics.status == "Low Stock"
    assert metrics.recommended_order_qty >= metrics.eoq


def test_mape_handles_zero_actuals():
    res = compute_regression_metrics([0.0, 0.0, 10.0], [1.0, 0.0, 12.0])
    assert res["mae"] == 1.0
    assert res["mape"] == 20.0
    all_zero = compute_regression_metrics([0.0, 0.0], [0.0, 0.0])
    assert all_zero["mape"] == 0.0


def test_ml_forecasting_pipeline_chronological():
    start = date(2026, 1, 1)
    history = [
        {"date": start + timedelta(days=i), "demand": 20.0 + (i % 7) * 2.0}
        for i in range(90)
    ]
    rf = run_demand_forecast(history, horizon_days=14, preferred_model="random_forest")
    base = run_demand_forecast(history, horizon_days=14, preferred_model="baseline")
    assert rf["horizon_days"] == 14
    assert len(rf["forecast_series"]) == 14
    assert len(rf["validation_series"]) >= 14
    assert rf["model_used"] == "Random Forest Regressor"
    assert base["model_used"] == "Seasonal Moving-Average Baseline"
    assert rf["total_predicted_units"] != base["total_predicted_units"]


def test_route_optimization_engine():
    origin = {"code": "HYD-01", "city": "Hyderabad", "latitude": 17.385, "longitude": 78.4867}
    dests = [
        {"city": "Vijayawada", "lat": 16.5062, "lng": 80.648, "demand_kg": 1500, "priority": "High"},
        {"city": "Pune", "lat": 18.5204, "lng": 73.8567, "demand_kg": 1800, "priority": "Standard"},
        {"city": "Coimbatore", "lat": 11.0168, "lng": 76.9558, "demand_kg": 1200, "priority": "Critical"},
    ]
    res = optimize_delivery_route(origin, dests, vehicle_capacity_kg=12000.0)
    assert res["optimized_distance_km"] <= res["initial_distance_km"]
    assert res["estimated_cost_inr"] > 0
    assert res["capacity_exceeded"] is False


def test_dashboard_derives_from_database(client, auth_headers):
    before = client.get("/api/dashboard/summary?granularity=daily&days=30", headers=auth_headers)
    assert before.status_code == 200
    before_val = before.json()["kpis"]["total_inventory_value_inr"]

    inv_list = client.get("/api/inventory?page=1&page_size=5", headers=auth_headers).json()["items"]
    first_inv = inv_list[0]
    orig_stock = first_inv["available_stock"]
    unit_cost = first_inv["unit_cost_inr"]

    # Increase stock by 100 units and verify dashboard total value increases by 100 * unit_cost
    upd = client.put(
        f"/api/inventory/{first_inv['id']}",
        json={"available_stock": orig_stock + 100},
        headers=auth_headers,
    )
    assert upd.status_code == 200

    after = client.get("/api/dashboard/summary?granularity=daily&days=30", headers=auth_headers)
    assert after.status_code == 200
    after_val = after.json()["kpis"]["total_inventory_value_inr"]
    assert abs((after_val - before_val) - (100 * unit_cost)) < 5.0

    # Restore original stock
    client.put(f"/api/inventory/{first_inv['id']}", json={"available_stock": orig_stock}, headers=auth_headers)


def test_full_crud_and_exports(client, auth_headers):
    # Unauthenticated blocked
    assert client.get("/api/dashboard/summary").status_code == 401

    # Global search & auth meta
    assert client.get("/api/dashboard/search?q=HYD", headers=auth_headers).status_code == 200
    assert client.get("/api/auth/me", headers=auth_headers).status_code == 200
    assert client.get("/api/auth/organizations", headers=auth_headers).status_code == 200
    assert client.get("/api/auth/users", headers=auth_headers).status_code == 200
    assert client.get("/api/auth/audit-logs", headers=auth_headers).status_code == 200

    # Supplier CRUD (Create -> Detail -> Update -> Delete)
    sup_create = client.post(
        "/api/suppliers",
        json={
            "code": "SUP-QA-99",
            "name": "QA Test Logistics Vendor",
            "city": "Pune",
            "state": "Maharashtra",
            "contact_name": "QA Tester",
            "contact_email": "qa@vendor.in",
            "contact_phone": "+91-99999-00000",
            "categories_supplied": "Electronics",
        },
        headers=auth_headers,
    )
    assert sup_create.status_code == 201
    sup_id = sup_create.json()["id"]
    assert client.get(f"/api/suppliers/{sup_id}", headers=auth_headers).status_code == 200
    assert client.put(f"/api/suppliers/{sup_id}", json={"on_time_delivery_rate": 97.0}, headers=auth_headers).status_code == 200
    assert client.delete(f"/api/suppliers/{sup_id}", headers=auth_headers).status_code == 200

    # Warehouses detail
    whs = client.get("/api/warehouses", headers=auth_headers).json()
    assert len(whs) >= 5
    assert client.get(f"/api/warehouses/{whs[0]['id']}", headers=auth_headers).status_code == 200

    # Inventory movement & EOQ PO reorder
    inv_items = client.get("/api/inventory?page=1&page_size=5", headers=auth_headers).json()["items"]
    inv_id = inv_items[0]["id"]
    assert client.get(f"/api/inventory/{inv_id}/movements", headers=auth_headers).status_code == 200
    assert client.post(f"/api/inventory/{inv_id}/reorder", headers=auth_headers).status_code == 200

    # Transportation optimize + save + delete
    tr_ov = client.get("/api/transportation/overview", headers=auth_headers).json()
    opt = client.post(
        "/api/transportation/optimize",
        json={
            "name": "QA Route Test",
            "source_warehouse_id": tr_ov["warehouses"][0]["id"],
            "vehicle_id": tr_ov["vehicles"][0]["id"],
            "destinations": [
                {"city": "Pune", "lat": 18.5204, "lng": 73.8567, "demand_kg": 1200, "priority": "High"},
                {"city": "Vijayawada", "lat": 16.5062, "lng": 80.648, "demand_kg": 1100, "priority": "Standard"},
            ],
            "save_route": True,
        },
        headers=auth_headers,
    )
    assert opt.status_code == 200
    rt_id = opt.json()["saved_route_id"]
    assert client.delete(f"/api/transportation/routes/{rt_id}", headers=auth_headers).status_code == 200

    # Forecasting run + CSV/PDF export
    opts = client.get("/api/forecasting/options", headers=auth_headers).json()
    fc = client.post(
        "/api/forecasting/run",
        json={"product_id": opts["products"][0]["id"], "horizon_days": 7, "model_preference": "auto"},
        headers=auth_headers,
    )
    assert fc.status_code == 200
    fc_id = fc.json()["forecast_id"]
    assert client.get(f"/api/forecasting/{fc_id}/export?format=csv", headers=auth_headers).status_code == 200
    assert client.get(f"/api/forecasting/{fc_id}/export?format=pdf", headers=auth_headers).status_code == 200

    # Risks & Insights status updates
    assert client.post("/api/risks/recalculate", headers=auth_headers).status_code == 200
    risks = client.get("/api/risks", headers=auth_headers).json()["items"]
    assert client.patch(f"/api/risks/{risks[0]['id']}/status", json={"status": "Monitoring"}, headers=auth_headers).status_code == 200

    assert client.post("/api/insights/refresh", headers=auth_headers).status_code == 200
    insights = client.get("/api/insights", headers=auth_headers).json()["items"]
    assert client.patch(f"/api/insights/{insights[0]['id']}/status", json={"status": "In Progress"}, headers=auth_headers).status_code == 200

    # Notifications
    notifs = client.get("/api/notifications", headers=auth_headers).json()["items"]
    if notifs:
        assert client.patch(f"/api/notifications/{notifs[0]['id']}/read", headers=auth_headers).status_code == 200

    # Reports preview & CSV/PDF exports for all 5 types
    for rtype in ("inventory_health", "demand_forecast", "supplier_performance", "transportation_cost", "supply_chain_risk"):
        assert client.get(f"/api/reports/preview?report_type={rtype}", headers=auth_headers).status_code == 200
        assert client.get(f"/api/reports/export?report_type={rtype}&format=csv", headers=auth_headers).status_code == 200
        assert client.get(f"/api/reports/export?report_type={rtype}&format=pdf", headers=auth_headers).status_code == 200
