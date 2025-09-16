# backend/demo.py
import osmnx as ox
import networkx as nx
import folium
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

# ---------------------------
# 1. Define depot and bins
# ---------------------------
locations = {
    "Depot (Yeshwanthpur Metro Station)": (13.0185, 77.5560),
    "Ramaiah College": (13.0234, 77.5672),
    "Malleswaram 18th Cross": (13.0075, 77.5690),
    "Orion Mall": (13.0110, 77.5546),
    "ISKCON Temple": (13.0095, 77.5510),
    "Mahalakshmi Layout": (13.0158, 77.5450),
    "Yeswanthpur Railway Station": (13.0180, 77.5500),
    "HMT Layout": (13.0223, 77.5515),
    "Peenya 2nd Stage": (13.0315, 77.5305),
    "Goraguntepalya": (13.0280, 77.5439)
}

# ---------------------------
# 2. Download road network
# ---------------------------
center_point = (13.0185, 77.5560)
print("Downloading graph from OSM (this may take a few seconds)...")
G = ox.graph_from_point(center_point, dist=4000, network_type="drive")
print("Graph downloaded: nodes =", len(G.nodes), "edges =", len(G.edges))

# ---------------------------
# 3. Map locations to nearest graph nodes
# ---------------------------
nodes = {}
for name, (lat, lon) in locations.items():
    nodes[name] = ox.distance.nearest_nodes(G, lon, lat)

names = list(nodes.keys())
n = len(names)

# ---------------------------
# 4. Distance matrix
# ---------------------------
dist_matrix = [[0] * n for _ in range(n)]
for i in range(n):
    for j in range(n):
        if i != j:
            try:
                dist_matrix[i][j] = nx.shortest_path_length(G, nodes[names[i]], nodes[names[j]], weight="length")
            except nx.NetworkXNoPath:
                dist_matrix[i][j] = 10**6

# ---------------------------
# 5. OR-Tools VRP Solver
# ---------------------------
manager = pywrapcp.RoutingIndexManager(n, 1, 0)  # 1 vehicle, depot=0
routing = pywrapcp.RoutingModel(manager)

def distance_callback(from_index, to_index):
    return int(dist_matrix[manager.IndexToNode(from_index)][manager.IndexToNode(to_index)])

transit_callback_index = routing.RegisterTransitCallback(distance_callback)
routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

search_parameters = pywrapcp.DefaultRoutingSearchParameters()
search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC

solution = routing.SolveWithParameters(search_parameters)

# ---------------------------
# 6. Draw Folium Map
# ---------------------------
m = folium.Map(location=center_point, zoom_start=14)

if solution:
    index = routing.Start(0)
    route = []
    while not routing.IsEnd(index):
        node_index = manager.IndexToNode(index)
        route.append(node_index)
        index = solution.Value(routing.NextVar(index))
    route.append(manager.IndexToNode(index))

    # Print optimized order
    print("\n✅ Optimized Visiting Order:")
    for idx, i in enumerate(route):
        print(f"{idx}. {names[i]}")

    # Add markers with numbers
    for idx, node in enumerate(route):
        lat, lon = locations[names[node]]
        if node == 0:  # depot
            folium.Marker(
                location=(lat, lon),
                icon=folium.DivIcon(html=f"""
                    <div style="font-size:14px;color:white;background:red;border-radius:50%;width:25px;height:25px;
                                text-align:center;line-height:25px;">{idx}</div>
                """),
                popup=names[node]
            ).add_to(m)
        else:  # bins
            folium.Marker(
                location=(lat, lon),
                icon=folium.DivIcon(html=f"""
                    <div style="font-size:14px;color:white;background:green;border-radius:50%;width:25px;height:25px;
                                text-align:center;line-height:25px;">{idx}</div>
                """),
                popup=names[node]
            ).add_to(m)

    # Draw polylines
    for i in range(len(route)-1):
        u, v = nodes[names[route[i]]], nodes[names[route[i+1]]]
        path = nx.shortest_path(G, u, v, weight="length")
        path_coords = [(G.nodes[p]["y"], G.nodes[p]["x"]) for p in path]
        folium.PolyLine(path_coords, color="blue", weight=4, opacity=0.7).add_to(m)

else:
    print("⚠ No solution found!")

# ---------------------------
# 7. Save map
# ---------------------------
m.save("yeshwanthpur_routes.html")
print("\n✅ Map saved: yeshwanthpur_routes.html")