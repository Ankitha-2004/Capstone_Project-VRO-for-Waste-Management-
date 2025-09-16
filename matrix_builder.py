import networkx as nx
import pandas as pd
import numpy as np
import pickle
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
MATRIX_DIR = DATA_DIR / "matrices"
MATRIX_DIR.mkdir(parents=True, exist_ok=True)


def build_graph():
    G = nx.DiGraph()
    G.add_edge(1, 2, length=100, travel_time=10)
    G.add_edge(2, 3, length=50, travel_time=5)
    G.add_edge(3, 1, length=80, travel_time=8)
    return G


def nearest_node_for_points(G, points):
    return [p for p in points]


def build_distance_matrix(G, points, depot_point=None, cache_name="matrix.pkl", force=False):
    cache_path = MATRIX_DIR / cache_name
    if cache_path.exists() and not force:
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    all_points = list(points)
    if depot_point is not None:
        all_points = [depot_point] + all_points

    nodes = nearest_node_for_points(G, all_points)
    n = len(nodes)
    dist_m = np.zeros((n, n))
    time_s = np.zeros((n, n))

    for i, ni in enumerate(nodes):
        lengths = nx.single_source_dijkstra_path_length(G, ni, weight="length")
        times = nx.single_source_dijkstra_path_length(G, ni, weight="travel_time")
        for j, nj in enumerate(nodes):
            dist_m[i, j] = lengths.get(nj, np.inf)
            time_s[i, j] = times.get(nj, np.inf)

    df = pd.DataFrame(dist_m, index=all_points, columns=all_points)
    df_time = pd.DataFrame(time_s, index=all_points, columns=all_points)
    result = {"dist_m": df, "time_s": df_time, "nodes": nodes, "points": all_points}
    with open(cache_path, "wb") as f:
        pickle.dump(result, f)
    return result


if __name__ == "__main__":
    G = build_graph()
    print("Graph nodes:", len(G.nodes))
    print("Graph edges:", len(G.edges))

    points = [1, 2, 3]
    matrix = build_distance_matrix(G, points)
    print("Distance matrix (meters):")
    print(matrix["dist_m"])
    print("Travel time matrix (seconds):")
    print(matrix["time_s"])
