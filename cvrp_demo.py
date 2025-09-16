import os
import folium
import numpy as np
import networkx as nx
import osmnx as ox
from ortools.constraint_solver import pywrapcp, routing_enums_pb2
import pandas as pd

# -----------------------------
# CONFIGURATION
# -----------------------------
LOCATIONS = [
    ("Depot (Yeshwanthpur Metro Station)", 13.0185, 77.5560, 0),
    ("Goraguntepalya",                     13.0280, 77.5439, 150),
    ("HMT Layout",                          13.0223, 77.5515, 120),
    ("ISKCON Temple",                       13.0095, 77.5510, 80),
    ("Yeswanthpur Railway Station",         13.0180, 77.5500, 60),
    ("Mahalakshmi Layout",                  13.0158, 77.5450, 100),
    ("Orion Mall",                          13.0110, 77.5546, 90),
    ("Peenya 2nd Stage",                    13.0315, 77.5305, 180),
    ("Ramaiah College",                     13.0234, 77.5672, 130),
    ("Malleswaram 18th Cross",              13.0075, 77.5690, 110),
]

NUM_VEHICLES = 3
VEHICLE_CAPACITY_KG = 400
TILE_LAYER = "CartoDB positron"

# -----------------------------
# BUILD ROAD GRAPH
# -----------------------------
center_point = (LOCATIONS[0][1], LOCATIONS[0][2])
G = ox.graph_from_point(center_point, dist=4500, network_type="drive")

names = [x[0] for x in LOCATIONS]
lats = [x[1] for x in LOCATIONS]
lons = [x[2] for x in LOCATIONS]
demands = [x[3] for x in LOCATIONS]
depot_index = 0

nodes = {}
for i, name in enumerate(names):
    lat, lon = lats[i], lons[i]
    nodes[name] = ox.distance.nearest_nodes(G, lon, lat)

n = len(names)

# -----------------------------
# DISTANCE MATRIX
# -----------------------------
print("Computing road-constrained distance matrix...")
dist_matrix = [[0]*n for _ in range(n)]
for i in range(n):
    for j in range(n):
        if i == j:
            dist_matrix[i][j] = 0
        else:
            try:
                d = nx.shortest_path_length(G, nodes[names[i]], nodes[names[j]], weight="length")
                dist_matrix[i][j] = int(d)
            except nx.NetworkXNoPath:
                dist_matrix[i][j] = 10_000_000

# -----------------------------
# CVRP MODEL
# -----------------------------
print("Solving CVRP with OR-Tools...")
manager = pywrapcp.RoutingIndexManager(n, NUM_VEHICLES, depot_index)
routing = pywrapcp.RoutingModel(manager)

def distance_callback(from_index, to_index):
    i = manager.IndexToNode(from_index)
    j = manager.IndexToNode(to_index)
    return dist_matrix[i][j]

transit_cb_idx = routing.RegisterTransitCallback(distance_callback)
routing.SetArcCostEvaluatorOfAllVehicles(transit_cb_idx)

def demand_callback(from_index):
    i = manager.IndexToNode(from_index)
    return int(demands[i])

demand_cb_idx = routing.RegisterUnaryTransitCallback(demand_callback)
routing.AddDimensionWithVehicleCapacity(
    demand_cb_idx, 0,
    [VEHICLE_CAPACITY_KG] * NUM_VEHICLES,
    True, "Capacity"
)

search_parameters = pywrapcp.DefaultRoutingSearchParameters()
search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
search_parameters.time_limit.seconds = 20

solution = routing.SolveWithParameters(search_parameters)

def get_routes(solution, routing, manager):
    routes = []
    for vehicle_id in range(NUM_VEHICLES):
        index = routing.Start(vehicle_id)
        route = []
        while not routing.IsEnd(index):
            node_idx = manager.IndexToNode(index)
            route.append(node_idx)
            index = solution.Value(routing.NextVar(index))
        route.append(manager.IndexToNode(index))
        if len(route) > 2:
            routes.append((vehicle_id, route))
    return routes

if not solution:
    print("⚠️ Infeasible setup: Total demand exceeds fleet capacity!")
    exit(0)

routes = get_routes(solution, routing, manager)

# -----------------------------
# METRICS CALCULATION
# -----------------------------
summary_rows = []
print("\n=== ROUTES ===")
for vid, route in routes:
    seq_names = [names[i] for i in route]
    route_dist = 0
    load = 0
    for k in range(len(route)-1):
        route_dist += dist_matrix[route[k]][route[k+1]]
        load += demands[route[k+1]]  # add demand of customer
    utilization = (load / VEHICLE_CAPACITY_KG) * 100
    print(f"Vehicle {vid+1}: {' -> '.join(seq_names)} | Dist ≈ {route_dist/1000:.2f} km | Load {load}/{VEHICLE_CAPACITY_KG} ({utilization:.1f}%)")
    summary_rows.append({
        "vehicle_id": vid+1,
        "route": " -> ".join(seq_names),
        "distance_km": round(route_dist/1000, 2),
        "load_kg": load,
        "capacity_kg": VEHICLE_CAPACITY_KG,
        "utilization_percent": round(utilization, 1)
    })

pd.DataFrame(summary_rows).to_csv("reports/route_summary.csv", index=False)
print("✅ Summary saved: reports/route_summary.csv")

# -----------------------------
# DRAW MAP
# -----------------------------
PALETTE = ["#1565C0", "#2E7D32", "#6A1B9A", "#E65100", "#00838F", "#C62828"]
m = folium.Map(location=[lats[0], lons[0]], zoom_start=14, tiles=TILE_LAYER)

folium.Marker([lats[0], lons[0]], popup=names[0], icon=folium.Icon(color="red", icon="home")).add_to(m)
for i in range(1, n):
    folium.CircleMarker([lats[i], lons[i]], radius=6, color="green", fill=True, fill_opacity=0.9).add_to(m)

def add_number_label(lat, lon, number, color="black"):
    folium.Marker(location=[lat, lon], icon=folium.DivIcon(
        html=f"""<div style="font-size:16px;color:{color};font-weight:bold;
        text-shadow:-1px -1px 0 #fff,1px -1px 0 #fff,-1px 1px 0 #fff,1px 1px 0 #fff;">{number}</div>"""
    )).add_to(m)

all_rows = []
for r_index, (vid, route) in enumerate(routes, start=1):
    color = PALETTE[(vid) % len(PALETTE)]
    stop_number = 1
    for node_idx in route[1:-1]:
        add_number_label(lats[node_idx], lons[node_idx], str(stop_number))
        stop_number += 1
    for i in range(len(route)-1):
        u_idx, v_idx = route[i], route[i+1]
        u_node, v_node = nodes[names[u_idx]], nodes[names[v_idx]]
        path = nx.shortest_path(G, u_node, v_node, weight="length")
        path_coords = [(G.nodes[p]["y"], G.nodes[p]["x"]) for p in path]
        folium.PolyLine(path_coords, color=color, weight=6, opacity=0.9).add_to(m)

# Enhanced legend with vehicle metrics
legend_html = "<div style='position: fixed; bottom: 20px; left: 20px; z-index:9999; background:white; padding:10px; border:2px solid #444;'>"
legend_html += "<b>Legend & Metrics</b><br>"
legend_html += "<span style='color:red;'>&#9679;</span> Depot<br>"
legend_html += "<span style='color:green;'>&#9679;</span> Bin<br><hr>"
for row in summary_rows:
    legend_html += f"<b>Vehicle {row['vehicle_id']}</b>: {row['distance_km']} km, {row['load_kg']}kg ({row['utilization_percent']}%)<br>"
legend_html += "</div>"
m.get_root().html.add_child(folium.Element(legend_html))

os.makedirs("reports", exist_ok=True)
m.save("reports/cvrp_routes.html")
print("✅ Map saved: reports/cvrp_routes.html")
