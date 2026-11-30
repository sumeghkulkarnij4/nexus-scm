from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.models.models import Route, Shipment, User, Vehicle, Warehouse
from backend.app.optimization.routing import haversine_km, optimize_delivery_route
from backend.app.schemas.schemas import RouteOptimizeRequest, ShipmentCreateRequest
from backend.app.services.audit import create_notification, log_audit

router = APIRouter(prefix="/transportation", tags=["Transportation Optimization"])

CITY_COORDINATES = [
    {"city": "Pune", "lat": 18.5204, "lng": 73.8567},
    {"city": "Vijayawada", "lat": 16.5062, "lng": 80.6480},
    {"city": "Visakhapatnam", "lat": 17.6868, "lng": 83.2185},
    {"city": "Nagpur", "lat": 21.1458, "lng": 79.0882},
    {"city": "Ahmedabad", "lat": 23.0225, "lng": 72.5714},
    {"city": "Coimbatore", "lat": 11.0168, "lng": 76.9558},
    {"city": "Mysuru", "lat": 12.2958, "lng": 76.6394},
    {"city": "Jaipur", "lat": 26.9124, "lng": 75.7873},
    {"city": "Lucknow", "lat": 26.8467, "lng": 80.9462},
    {"city": "Kochi", "lat": 9.9312, "lng": 76.2673},
    {"city": "Surat", "lat": 21.1702, "lng": 72.8311},
    {"city": "Indore", "lat": 22.7196, "lng": 75.8577},
]


@router.get("/overview")
def transportation_overview(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    warehouses = db.query(Warehouse).order_by(Warehouse.code.asc()).all()
    vehicles = db.query(Vehicle).order_by(Vehicle.id.asc()).all()
    routes = db.query(Route).order_by(Route.id.desc()).all()
    shipments = (
        db.query(Shipment, Warehouse.code, Warehouse.city, Warehouse.latitude, Warehouse.longitude)
        .join(Warehouse, Shipment.origin_warehouse_id == Warehouse.id)
        .order_by(Shipment.id.desc())
        .limit(25)
        .all()
    )

    wh_map = {w.id: w for w in warehouses}
    veh_map = {v.id: v for v in vehicles}

    return {
        "warehouses": [
            {"id": w.id, "code": w.code, "name": w.name, "city": w.city, "latitude": w.latitude, "longitude": w.longitude}
            for w in warehouses
        ],
        "vehicles": [
            {
                "id": v.id,
                "registration_no": v.registration_no,
                "vehicle_type": v.vehicle_type,
                "capacity_kg": v.capacity_kg,
                "capacity_units": v.capacity_units,
                "fuel_efficiency_kmpl": v.fuel_efficiency_kmpl,
                "cost_per_km_inr": v.cost_per_km_inr,
                "status": v.status,
            }
            for v in vehicles
        ],
        "cities": CITY_COORDINATES,
        "routes": [
            {
                "id": r.id,
                "route_code": r.route_code,
                "name": r.name,
                "source_warehouse_code": wh_map[r.source_warehouse_id].code if r.source_warehouse_id in wh_map else "N/A",
                "source_city": wh_map[r.source_warehouse_id].city if r.source_warehouse_id in wh_map else "N/A",
                "vehicle_reg": veh_map[r.vehicle_id].registration_no if r.vehicle_id in veh_map else "Assigned Fleet",
                "stops": r.stops_json,
                "initial_order": r.initial_order_json,
                "optimized_order": r.optimized_order_json,
                "initial_distance_km": r.initial_distance_km,
                "optimized_distance_km": r.optimized_distance_km,
                "distance_saved_km": round(max(0.0, r.initial_distance_km - r.optimized_distance_km), 1),
                "estimated_time_hours": r.estimated_time_hours,
                "estimated_fuel_liters": r.estimated_fuel_liters,
                "estimated_cost_inr": r.estimated_cost_inr,
                "estimated_savings_inr": r.estimated_savings_inr,
                "solver_used": r.solver_used,
                "status": r.status,
                "created_at": r.created_at.strftime("%d %b %Y"),
            }
            for r in routes
        ],
        "shipments": [
            {
                "id": s.id,
                "shipment_code": s.shipment_code,
                "origin_code": wh_code,
                "origin_city": wh_city,
                "origin_lat": wh_lat,
                "origin_lng": wh_lng,
                "destination_city": s.destination_city,
                "destination_lat": s.destination_lat,
                "destination_lng": s.destination_lng,
                "direction": s.direction,
                "priority": s.priority,
                "weight_kg": s.weight_kg,
                "units_count": s.units_count,
                "distance_km": s.distance_km,
                "estimated_cost_inr": s.estimated_cost_inr,
                "status": s.status,
                "on_time": s.on_time,
            }
            for s, wh_code, wh_city, wh_lat, wh_lng in shipments
        ],
    }


@router.post("/optimize")
def optimize_route(
    payload: RouteOptimizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wh = db.query(Warehouse).filter(Warehouse.id == payload.source_warehouse_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Source warehouse not found")

    vehicle = None
    if payload.vehicle_id:
        vehicle = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()

    cap_kg = payload.vehicle_capacity_kg or (vehicle.capacity_kg if vehicle else 16000.0)
    fuel_kmpl = vehicle.fuel_efficiency_kmpl if vehicle else 4.5
    cost_km = vehicle.cost_per_km_inr if vehicle else 32.0

    dest_list = [d.model_dump() for d in payload.destinations]
    result = optimize_delivery_route(
        origin={"code": wh.code, "city": wh.city, "latitude": wh.latitude, "longitude": wh.longitude},
        destinations=dest_list,
        vehicle_capacity_kg=cap_kg,
        fuel_efficiency_kmpl=fuel_kmpl,
        cost_per_km_inr=cost_km,
    )

    saved_route_id = None
    saved_route_code = None
    if payload.save_route:
        route_count = db.query(Route).count() + 1
        saved_route_code = f"RT-OPT-{100 + route_count}"
        rt = Route(
            organization_id=1,
            route_code=saved_route_code,
            name=payload.name,
            source_warehouse_id=wh.id,
            vehicle_id=vehicle.id if vehicle else None,
            stops_json=dest_list,
            initial_order_json=result["initial_order"],
            optimized_order_json=result["optimized_order"],
            initial_distance_km=result["initial_distance_km"],
            optimized_distance_km=result["optimized_distance_km"],
            estimated_time_hours=result["estimated_time_hours"],
            estimated_fuel_liters=result["estimated_fuel_liters"],
            estimated_cost_inr=result["estimated_cost_inr"],
            estimated_savings_inr=result["estimated_savings_inr"],
            solver_used=result["solver_used"],
            status="Planned",
        )
        db.add(rt)
        db.flush()
        saved_route_id = rt.id
        log_audit(db, current_user.organization_id, current_user.id, current_user.email, "ROUTE_OPTIMIZED", "Route", saved_route_code, f"Saved {result['distance_saved_km']} km")
        db.commit()

    return {
        "saved_route_id": saved_route_id,
        "saved_route_code": saved_route_code,
        "source_warehouse": {"id": wh.id, "code": wh.code, "city": wh.city},
        **result,
    }


@router.delete("/routes/{route_id}")
def delete_route(route_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rt = db.query(Route).filter(Route.id == route_id).first()
    if not rt:
        raise HTTPException(status_code=404, detail="Route not found")
    code = rt.route_code
    db.delete(rt)
    db.commit()
    return {"message": f"Route {code} deleted"}


@router.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(
    payload: ShipmentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wh = db.query(Warehouse).filter(Warehouse.id == payload.origin_warehouse_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Origin warehouse not found")

    dist_km = round(haversine_km(wh.latitude, wh.longitude, payload.destination_lat, payload.destination_lng), 1)
    est_cost = round(dist_km * 32.0, 0)
    cnt = db.query(Shipment).count() + 1
    code = f"SHP-2026-{4100 + cnt}"
    now_utc = datetime.now(timezone.utc)

    shp = Shipment(
        organization_id=1,
        shipment_code=code,
        origin_warehouse_id=wh.id,
        destination_city=payload.destination_city,
        destination_lat=payload.destination_lat,
        destination_lng=payload.destination_lng,
        vehicle_id=payload.vehicle_id,
        direction=payload.direction,
        priority=payload.priority,
        weight_kg=payload.weight_kg,
        units_count=payload.units_count,
        distance_km=dist_km,
        estimated_cost_inr=est_cost,
        status="In Transit",
        dispatched_at=now_utc,
        expected_arrival_at=now_utc + timedelta(hours=max(4, int(round(dist_km / 48.0)))),
    )
    db.add(shp)
    create_notification(db, 1, f"Shipment Dispatched: {code}", f"{wh.city} -> {payload.destination_city} ({payload.units_count} units).", "info", "Transportation")
    db.commit()
    db.refresh(shp)
    return {"id": shp.id, "shipment_code": shp.shipment_code, "distance_km": dist_km, "estimated_cost_inr": est_cost}


@router.patch("/shipments/{shipment_id}/status")
def update_shipment_status(
    shipment_id: int,
    new_status: str = Query(pattern="^(Scheduled|In Transit|Delivered|Delayed)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    shp = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shp:
        raise HTTPException(status_code=404, detail="Shipment not found")
    shp.status = new_status
    if new_status == "Delivered":
        now_utc = datetime.now(timezone.utc)
        shp.delivered_at = now_utc
        exp = shp.expected_arrival_at
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        shp.on_time = True if not exp or now_utc <= exp else False
    elif new_status == "Delayed":
        shp.on_time = False
    db.commit()
    return {"id": shp.id, "status": shp.status}
