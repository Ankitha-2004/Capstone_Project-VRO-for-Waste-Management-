# backend/vrp/aco_vrp.py
import random
import numpy as np
from copy import deepcopy

def split_permutation_to_routes(perm, demands, vehicle_capacity, num_vehicles=None):
    routes = []
    route = [0]
    load = 0
    for cust in perm:
        d = demands[cust]
        if load + d <= vehicle_capacity:
            route.append(cust)
            load += d
        else:
            route.append(0)
            routes.append(route)
            route = [0, cust]
            load = d
    route.append(0)
    routes.append(route)
    return routes

def route_distance(route, dist_matrix):
    d = 0
    for i in range(len(route)-1):
        d += dist_matrix[route[i]][route[i+1]]
    return d

def total_cost(routes, dist_matrix, demands, vehicle_capacity, num_vehicles=None):
    cost = 0.0
    overload_penalty = 0.0
    for r in routes:
        cost += route_distance(r, dist_matrix)
        load = sum(demands[i] for i in r if i != 0)
        if load > vehicle_capacity:
            overload_penalty += (load - vehicle_capacity) * 1000.0
    if num_vehicles is not None and len(routes) > num_vehicles:
        cost += (len(routes) - num_vehicles) * 10000.0
    return cost + overload_penalty

def solve_aco_vrp(dist_matrix, demands, vehicle_capacity, num_vehicles=None,
                  n_ants=None, iterations=150, alpha=1.0, beta=2.0, rho=0.1, q=1.0, seed=42):
    """
    Basic ACO creating permutations then splitting to routes
    """
    random.seed(seed)
    np.random.seed(seed)

    dist_matrix = np.array(dist_matrix)
    n = dist_matrix.shape[0]
    customers = list(range(1, n))
    Ncust = len(customers)
    if n_ants is None:
        n_ants = max(10, Ncust)

    # initialize pheromone
    tau0 = 1.0
    pheromone = np.ones((n, n)) * tau0
    heuristic = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                heuristic[i][j] = 1.0 / (dist_matrix[i][j] + 1e-6)
            else:
                heuristic[i][j] = 0.0

    best_routes = None
    best_cost = float('inf')

    for it in range(iterations):
        all_solutions = []
        for ant in range(n_ants):
            # build a permutation starting from depot with probabilistic selection excluding visited
            visited = set()
            perm = []
            current = 0
            # choose next customer repeatedly until all visited
            # but we will select customers without return to depot during construction
            while len(visited) < Ncust:
                # compute probabilities for all unvisited customers
                candidates = [c for c in customers if c not in visited]
                probs = []
                denom = 0.0
                for c in candidates:
                    val = (pheromone[current][c] ** alpha) * (heuristic[current][c] ** beta)
                    probs.append(val)
                    denom += val
                if denom == 0:
                    # random choice
                    choice = random.choice(candidates)
                else:
                    probs = [p/denom for p in probs]
                    choice = random.choices(candidates, weights=probs, k=1)[0]
                perm.append(choice)
                visited.add(choice)
                current = choice
            routes = split_permutation_to_routes(perm, demands, vehicle_capacity, num_vehicles)
            cost = total_cost(routes, dist_matrix, demands, vehicle_capacity, num_vehicles)
            all_solutions.append((perm, routes, cost))
            if cost < best_cost:
                best_cost = cost
                best_routes = deepcopy(routes)
        # pheromone evaporation
        pheromone *= (1.0 - rho)
        # deposit pheromone from solutions (elitist: best only)
        for perm, routes, cost in all_solutions:
            deposit = q / (cost + 1e-6)
            # deposit along edges in perm (including start)
            prev = 0
            for c in perm:
                pheromone[prev][c] += deposit
                prev = c
            # last to depot
            pheromone[prev][0] += deposit
        # optional: reinforce best so far
        # (no extra code needed; its solutions already reinforced)
    return best_routes, best_cost