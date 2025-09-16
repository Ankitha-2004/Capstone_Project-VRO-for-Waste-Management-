# backend/vrp/greedy_vrp.py
import numpy as np

def greedy_construct(dist_matrix, demands, vehicle_capacity):
    """
    Greedy VRP Constructor:
    - dist_matrix: numpy 2D array (n x n) where node 0 = depot
    - demands: length n list, demands[0] = 0 (depot demand)
    - vehicle_capacity: max load per vehicle
    Returns: list of routes (each route is a list of node indices including depot 0 start/end)
    """

    n = dist_matrix.shape[0]

    # ✅ check demand length
    if len(demands) != n:
        raise ValueError(f"Mismatch: distance matrix has {n} nodes but demands has {len(demands)} values. "
                         f"Ensure demands includes depot (0).")

    unserved = set(range(1, n))   # all customers except depot
    routes = []

    while unserved:
        route = [0]   # start at depot
        load = 0
        current = 0

        while True:
            # choose nearest feasible node
            candidates = [(dist_matrix[current, j], j)
                          for j in unserved if load + demands[j] <= vehicle_capacity]

            if not candidates:
                break

            # pick nearest
            dist, chosen = min(candidates, key=lambda x: x[0])
            route.append(chosen)
            load += demands[chosen]
            unserved.remove(chosen)
            current = chosen

        route.append(0)  # return to depot
        routes.append(route)

    return routes

def route_distance(route, dist_matrix):
    """Compute total distance of a route"""
    d = 0.0
    for i in range(len(route) - 1):
        d += dist_matrix[route[i], route[i + 1]]
    return d

# ----------------- TEST -----------------
if __name__ == "__main__":
    dist = np.array([
        [0, 10, 20, 15],
        [10, 0, 8, 12],
        [20, 8, 0, 6],
        [15, 12, 6, 0]
    ])
    demands = [0, 200, 300, 150]  # depot=0 + bins
    cap = 500
    routes = greedy_construct(dist, demands, cap)
    print("Routes:", routes)
    for r in routes:
        print("Route distance:", route_distance(r, dist))
