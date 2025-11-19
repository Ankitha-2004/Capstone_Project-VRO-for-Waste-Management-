# backend/vrp/ga_vrp.py
import random
import numpy as np
from copy import deepcopy

def split_permutation_to_routes(perm, demands, vehicle_capacity, num_vehicles=None):
    """
    Turn a permutation of customer indices (1..n-1) into a list of routes.
    Each route begins/ends at 0 (depot). Greedy split by capacity.
    If num_vehicles given and we exceed it, we still return the routes but caller will penalize.
    """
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
        # compute load and penalize overload
        load = sum(demands[i] for i in r if i != 0)
        if load > vehicle_capacity:
            overload_penalty += (load - vehicle_capacity) * 1000.0
    # penalize using more vehicles than allowed
    if num_vehicles is not None and len(routes) > num_vehicles:
        cost += (len(routes) - num_vehicles) * 10000.0
    return cost + overload_penalty

def ordered_crossover(p1, p2):
    # OX crossover
    n = len(p1)
    a, b = sorted(random.sample(range(n), 2))
    child = [-1]*n
    child[a:b+1] = p1[a:b+1]
    fill = [x for x in p2 if x not in child]
    idx = 0
    for i in range(n):
        if child[i] == -1:
            child[i] = fill[idx]
            idx += 1
    return child

def swap_mutation(ind):
    i, j = random.sample(range(len(ind)), 2)
    ind[i], ind[j] = ind[j], ind[i]

def solve_ga_vrp(dist_matrix, demands, vehicle_capacity, num_vehicles=None,
                 pop_size=60, generations=250, crossover_rate=0.8, mutation_rate=0.2, seed=42):
    """
    dist_matrix: 2D list or numpy array (n x n) with index 0 = depot
    demands: list length n
    vehicle_capacity: int or float
    num_vehicles: optional int limit
    returns: best_routes (list of routes), best_cost
    """
    random.seed(seed)
    np.random.seed(seed)

    dist_matrix = np.array(dist_matrix)
    n = dist_matrix.shape[0]
    customers = list(range(1, n))

    # initialize population: random permutations + heuristics
    population = []
    for _ in range(pop_size):
        perm = customers[:]
        random.shuffle(perm)
        population.append(perm)

    # optionally add a nearest-neighbor permutation as seed
    try:
        # simple greedy seed
        seed_perm = []
        unvisited = set(customers)
        cur = 0
        while unvisited:
            nxt = min(unvisited, key=lambda x: dist_matrix[cur][x])
            seed_perm.append(nxt)
            unvisited.remove(nxt)
            cur = nxt
        population[0] = seed_perm
    except Exception:
        pass

    best = None
    best_cost = float('inf')

    for gen in range(generations):
        scored = []
        for ind in population:
            routes = split_permutation_to_routes(ind, demands, vehicle_capacity, num_vehicles)
            cost = total_cost(routes, dist_matrix, demands, vehicle_capacity, num_vehicles)
            scored.append((cost, ind, routes))
            if cost < best_cost:
                best_cost = cost
                best = (deepcopy(ind), deepcopy(routes))
        # selection: tournament
        new_pop = []
        while len(new_pop) < pop_size:
            i1, i2 = random.randrange(len(scored)), random.randrange(len(scored))
            parent1 = scored[i1][1] if scored[i1][0] < scored[i2][0] else scored[i2][1]
            i3, i4 = random.randrange(len(scored)), random.randrange(len(scored))
            parent2 = scored[i3][1] if scored[i3][0] < scored[i4][0] else scored[i4][1]

            child1, child2 = deepcopy(parent1), deepcopy(parent2)
            if random.random() < crossover_rate:
                child1 = ordered_crossover(parent1, parent2)
                child2 = ordered_crossover(parent2, parent1)
            # mutation
            if random.random() < mutation_rate:
                swap_mutation(child1)
            if random.random() < mutation_rate:
                swap_mutation(child2)
            new_pop.append(child1)
            if len(new_pop) < pop_size:
                new_pop.append(child2)
        population = new_pop

    # final best routes
    best_perm, best_routes = best
    best_cost = total_cost(best_routes, dist_matrix, demands, vehicle_capacity, num_vehicles)
    return best_routes, best_cost