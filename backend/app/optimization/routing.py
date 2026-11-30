"""Route Optimization Engine using Google OR-Tools with Nearest-Neighbor + 2-Opt fallback."""
from __future__ import annotations

import math
from typing import Any, Dict, List

try:
    from ortools.constraint_solver import routing_enums_pb2, pywrapcp
    HAS_ORTOOLS = True
except ImportError:
    HAS_ORTOOLS = False


PRIORITY_PENALTY = {"Critical": 0, "High": 1, "Standard": 2}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance multiplied by 1.22 Indian highway circuity factor (estimate)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    great_circle = 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return great_circle * 1.22


def _route_distance(order: List[int], matrix: List[List[float]]) -> float:
    total = 0.0
    for i in range(len(order) - 1):
        total += matrix[order[i]][order[i + 1]]
    return total


def _two_opt_fallback(num_nodes: int, matrix: List[List[float]]) -> List[int]:
    # Nearest neighbor starting at depot 0 and returning to 0
    unvisited = set(range(1, num_nodes))
    route = [0]
    curr = 0
    while unvisited:
        nxt = min(unvisited, key=lambda idx: matrix[curr][idx])
        route.append(nxt)
        unvisited.remove(nxt)
        curr = nxt
    route.append(0)

    improved = True
    while improved:
        improved = False
        for i in range(1, len(route) - 2):
            for j in range(i + 1, len(route) - 1):
                new_route = route[:i] + list(reversed(route[i : j + 1])) + route[j + 1 :]
                if _route_distance(new_route, matrix) + 1e-6 < _route_distance(route, matrix):
                    route = new_route
                    improved = True
    return route


def _solve_ortools(
    num_nodes: int,
    dist_matrix_int: List[List[int]],
    demands_kg: List[int],
    vehicle_capacity_kg: int,
) -> List[int]:
    manager = pywrapcp.RoutingIndexManager(num_nodes, 1, 0)
    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_index: int, to_index: int) -> int:
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        return dist_matrix_int[from_node][to_node]

    transit_callback_index = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    def demand_callback(from_index: int) -> int:
        from_node = manager.IndexToNode(from_index)
        return demands_kg[from_node]

    demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
    routing.AddDimensionWithVehicleCapacity(
        demand_callback_index,
        0,
        [max(1, int(vehicle_capacity_kg))],
        True,
        "Capacity",
    )

    search_params = pywrapcp.DefaultRoutingSearchParameters()
    search_params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_params.time_limit.seconds = 2

    solution = routing.SolveWithParameters(search_params)
    if solution is None:
        return []

    order = []
    index = routing.Start(0)
    while not routing.IsEnd(index):
        order.append(manager.IndexToNode(index))
        index = solution.Value(routing.NextVar(index))
    order.append(manager.IndexToNode(index))
    return order


def optimize_delivery_route(
    origin: Dict[str, Any],
    destinations: List[Dict[str, Any]],
    vehicle_capacity_kg: float = 10000.0,
    fuel_efficiency_kmpl: float = 4.5,
    cost_per_km_inr: float = 32.0,
    diesel_price_inr: float = 94.0,
) -> Dict[str, Any]:
    """
    Optimize multi-stop delivery sequence starting and ending at `origin` warehouse.
    Each destination dict: {city, lat, lng, demand_kg, priority}.
    """
    if not destinations:
        raise ValueError("At least one delivery destination is required.")

    total_load_kg = sum(float(d.get("demand_kg", 500.0)) for d in destinations)
    capacity_exceeded = total_load_kg > vehicle_capacity_kg

    nodes = [
        {
            "city": origin["city"],
            "label": f"{origin['code']} ({origin['city']})",
            "lat": float(origin["latitude"]),
            "lng": float(origin["longitude"]),
            "demand_kg": 0,
            "priority": "Origin",
        }
    ]
    for d in destinations:
        nodes.append(
            {
                "city": d["city"],
                "label": d["city"],
                "lat": float(d["lat"]),
                "lng": float(d["lng"]),
                "demand_kg": int(round(float(d.get("demand_kg", 500.0)))),
                "priority": d.get("priority", "Standard"),
            }
        )

    n = len(nodes)
    dist_matrix = [
        [
            0.0 if i == j else haversine_km(nodes[i]["lat"], nodes[i]["lng"], nodes[j]["lat"], nodes[j]["lng"])
            for j in range(n)
        ]
        for i in range(n)
    ]

    # Initial unoptimized route: sequential order as entered
    initial_indices = list(range(n)) + [0]
    initial_distance_km = round(_route_distance(initial_indices, dist_matrix), 1)

    solver_used = "Nearest-Neighbor + 2-Opt Graph Heuristic"
    optimized_indices: List[int] = []

    if HAS_ORTOOLS and not capacity_exceeded:
        # Scale km to meters for integer OR-Tools cost matrix; add slight priority bias
        int_matrix = [
            [
                int(round(dist_matrix[i][j] * 100))
                for j in range(n)
            ]
            for i in range(n)
        ]
        demands = [int(node["demand_kg"]) for node in nodes]
        optimized_indices = _solve_ortools(n, int_matrix, demands, int(round(vehicle_capacity_kg)))
        if optimized_indices:
            solver_used = "Google OR-Tools CVRP (Guided Local Search)"

    if not optimized_indices:
        optimized_indices = _two_opt_fallback(n, dist_matrix)

    optimized_distance_km = round(_route_distance(optimized_indices, dist_matrix), 1)
    # Ensure optimized is never worse than initial
    if optimized_distance_km > initial_distance_km:
        optimized_indices = initial_indices
        optimized_distance_km = initial_distance_km

    avg_speed_kmph = 48.0
    estimated_time_hours = round(optimized_distance_km / avg_speed_kmph, 1)
    estimated_fuel_liters = round(optimized_distance_km / max(1.0, fuel_efficiency_kmpl), 1)
    fuel_cost = estimated_fuel_liters * diesel_price_inr
    ops_cost = optimized_distance_km * cost_per_km_inr
    estimated_cost_inr = round(max(ops_cost, fuel_cost + optimized_distance_km * 12.0), 0)

    initial_fuel = initial_distance_km / max(1.0, fuel_efficiency_kmpl)
    initial_cost = max(initial_distance_km * cost_per_km_inr, initial_fuel * diesel_price_inr + initial_distance_km * 12.0)
    estimated_savings_inr = round(max(0.0, initial_cost - estimated_cost_inr), 0)
    distance_saved_km = round(max(0.0, initial_distance_km - optimized_distance_km), 1)

    return {
        "solver_used": solver_used,
        "distance_basis_note": "Estimated road distances (Haversine x 1.22 highway factor; no live traffic API configured)",
        "capacity_exceeded": capacity_exceeded,
        "total_load_kg": round(total_load_kg, 1),
        "vehicle_capacity_kg": round(vehicle_capacity_kg, 1),
        "capacity_utilization_pct": round((total_load_kg / max(1.0, vehicle_capacity_kg)) * 100.0, 1),
        "initial_order": [nodes[i] for i in initial_indices],
        "optimized_order": [nodes[i] for i in optimized_indices],
        "initial_distance_km": initial_distance_km,
        "optimized_distance_km": optimized_distance_km,
        "distance_saved_km": distance_saved_km,
        "estimated_time_hours": estimated_time_hours,
        "estimated_fuel_liters": estimated_fuel_liters,
        "estimated_cost_inr": estimated_cost_inr,
        "estimated_savings_inr": estimated_savings_inr,
    }
