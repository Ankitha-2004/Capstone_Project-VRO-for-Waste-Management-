import os
import time
import random
import folium
import pandas as pd
import networkx as nx
import osmnx as ox
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

# --------------------------------
# CONFIGURATION
# --------------------------------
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
THRESHOLD = 80  # % fill level to trigger re-optimization

# Map style
TILE_LAYER = "CartoDB positron"
PALETTE = ["#1565C0", "#2E7D32", "#6A1B9A", "#E65100", "#00838F", "#C62828"]

# --------------------------------
# ROAD NETWORK
# --------------------------------
center_point = (LOCATIONS[0][1], LOCATIONS[0][2])
print("Downloading road network (this may take a few seconds)...")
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

# Precompute distance matrix
print("Building distance matrix (road-constrained)...")
dist_matrix = [[0]*n for _ in range(n)]
for i in range(n):
    for j in range(n):
        if i != j:
            try:
                dist_matrix[i][j] = int(nx.shortest_path_length(G, nodes[names[i]], nodes[names[j]], weight="length"))
            except nx.NetworkXNoPath:
                dist_matrix[i][j] = 10_000_000

# Ensure reports dir exists
os.makedirs("reports", exist_ok=True)

# --------------------------------
# CVRP SOLVER FUNCTION
# --------------------------------
def solve_cvrp(demands_param, round_id):
    """
    demands_param: list of length n containing demand per node (kg)
    round_id: integer used to name saved files
    """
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
        return int(demands_param[i])

    demand_cb_idx = routing.RegisterUnaryTransitCallback(demand_callback)
    routing.AddDimensionWithVehicleCapacity(
        demand_cb_idx, 0, [VEHICLE_CAPACITY_KG]*NUM_VEHICLES, True, "Capacity"
    )

    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_parameters.time_limit.seconds = 10

    print("Solving CVRP...")
    solution = routing.SolveWithParameters(search_parameters)
    if not solution:
        print("⚠ No solution found (capacity too low or infeasible).")
        return None

    # Extract routes
    routes = []
    for vehicle_id in range(NUM_VEHICLES):
        index = routing.Start(vehicle_id)
        route = []
        while not routing.IsEnd(index):
            node_idx = manager.IndexToNode(index)
            route.append(node_idx)
            index = solution.Value(routing.NextVar(index))
        route.append(manager.IndexToNode(index))  # add final depot
        # Only keep routes that actually visit customers
        if len(route) > 2:
            routes.append((vehicle_id, route))

    # Build route summary and segment points (for CSVs)
    summary_rows = []
    segment_rows = []
    for (vid, route) in routes:
        route_dist = 0
        load = 0
        # compute route distance and load
        for k in range(len(route)-1):
            u = route[k]
            v = route[k+1]
            route_dist += dist_matrix[u][v]
            # add demand of arrival node if it's not depot (skip u if depot)
            # We'll accumulate load from nodes excluding depot at index 0
            if v != depot_index:
                load += int(demands_param[v])
        # route string of names
        seq_names = [names[i] for i in route]
        summary_rows.append({
            "vehicle_id": vid+1,
            "route": " -> ".join(seq_names),
            "distance_km": round(route_dist/1000, 3),
            "load_kg": int(load),
            "capacity_kg": VEHICLE_CAPACITY_KG,
            "utilization_percent": round((load/VEHICLE_CAPACITY_KG)*100, 2)
        })

        # Save detailed path coords for each leg
        for i_leg in range(len(route)-1):
            u_idx = route[i_leg]
            v_idx = route[i_leg+1]
            u_node = nodes[names[u_idx]]
            v_node = nodes[names[v_idx]]
            try:
                path = nx.shortest_path(G, u_node, v_node, weight="length")
            except nx.NetworkXNoPath:
                path = [u_node, v_node]
            path_coords = [(G.nodes[p]["y"], G.nodes[p]["x"]) for p in path]
            # Record each coordinate with context
            for pos, (lat, lon) in enumerate(path_coords):
                segment_rows.append({
                    "vehicle_id": vid+1,
                    "leg": f"{names[u_idx]} -> {names[v_idx]}",
                    "leg_index": i_leg,
                    "seq_in_leg": pos,
                    "lat": lat,
                    "lon": lon
                })

    # Save CSVs
    summary_df = pd.DataFrame(summary_rows)
    segments_df = pd.DataFrame(segment_rows)
    summary_csv = os.path.join("reports", f"route_summary_round{round_id}.csv")
    segments_csv = os.path.join("reports", f"cvrp_route_segments_round{round_id}.csv")
    # Also save a latest copy with stable names for dashboard to read
    latest_summary = os.path.join("reports", "route_summary.csv")
    latest_segments = os.path.join("reports", "cvrp_route_segments.csv")

    summary_df.to_csv(summary_csv, index=False)
    segments_df.to_csv(segments_csv, index=False)
    summary_df.to_csv(latest_summary, index=False)
    segments_df.to_csv(latest_segments, index=False)

    print(f"✅ route_summary saved: {summary_csv}")
    print(f"✅ segments saved: {segments_csv}")

    # Save map (visual)
    m = folium.Map(location=[lats[0], lons[0]], zoom_start=14, tiles=TILE_LAYER)

    # Depot marker
    folium.Marker([lats[0], lons[0]], popup=names[0], icon=folium.Icon(color="red", icon="home")).add_to(m)

    # Bins markers
    for i in range(1, n):
        folium.CircleMarker([lats[i], lons[i]], radius=6, color="green", fill=True).add_to(m)

    # Draw routes and numbered stops
    for r_index, (vid, route) in enumerate(routes, start=1):
        color = PALETTE[vid % len(PALETTE)]
        stop_number = 1
        for node_idx in route[1:-1]:
            folium.Marker(
                [lats[node_idx], lons[node_idx]],
                icon=folium.DivIcon(html=f"<b style='color:black;'>{stop_number}</b>")
            ).add_to(m)
            stop_number += 1
        for i_leg in range(len(route)-1):
            u_idx = route[i_leg]
            v_idx = route[i_leg+1]
            u_node = nodes[names[u_idx]]
            v_node = nodes[names[v_idx]]
            try:
                path = nx.shortest_path(G, u_node, v_node, weight="length")
            except nx.NetworkXNoPath:
                path = [u_node, v_node]
            path_coords = [(G.nodes[p]["y"], G.nodes[p]["x"]) for p in path]
            folium.PolyLine(path_coords, color=color, weight=6, opacity=1.0).add_to(m)

    map_path = os.path.join("reports", f"dynamic_routes_round{round_id}.html")
    m.save(map_path)
    # Also save the latest map
    latest_map = os.path.join("reports", "dynamic_routes_latest.html")
    m.save(latest_map)

    print(f"✅ Updated routes map saved to {map_path} and latest copy {latest_map}")
    return {
        "summary_csv": summary_csv,
        "segments_csv": segments_csv,
        "map_path": map_path,
        "latest_summary": latest_summary,
        "latest_segments": latest_segments,
        "latest_map": latest_map
    }

# --------------------------------
# SIMULATE REAL-TIME BIN FILLING
# --------------------------------
fill_levels = [random.randint(10, 50) for _ in range(n)]  # random initial %
print("Starting bin monitoring (simulation)...")

round_id = 1
while round_id <= 5:  # simulate 5 updates
    time.sleep(5)  # wait 5 seconds between updates

    # Randomly increase bin fill levels
    for i in range(1, n):
        fill_levels[i] = min(100, fill_levels[i] + random.randint(5, 20))

    print(f"\n[Update {round_id}] Bin levels: {fill_levels}")

    # If any bin > THRESHOLD, trigger route recalculation
    if any(lvl >= THRESHOLD for lvl in fill_levels[1:]):
        print("⚡ Threshold reached! Re-optimizing routes...")
        current_demands = [int(demands[i] * (fill_levels[i]/100)) for i in range(n)]
        res = solve_cvrp(current_demands, round_id)
        round_id += 1

print("Simulation finished.")