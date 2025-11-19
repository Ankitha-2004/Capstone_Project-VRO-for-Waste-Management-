# backend/vrp/solver_interface.py
from .ga_vrp import solve_ga_vrp
from .aco_vrp import solve_aco_vrp
import numpy as np

# keep OR-Tools wrapper inline to avoid import cycles
def solve_ortools_vrp(dist_matrix, num_vehicles=1, depot_index=0, time_limit=10):
    # Keep OR-Tools usage minimal and compatible with your previous demo.py
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2
    n = len(dist_matrix)
    manager = pywrapcp.RoutingIndexManager(n, num_vehicles, depot_index)
    routing = pywrapcp.RoutingModel(manager)
    def distance_callback(from_index, to_index):
        return int(dist_matrix[manager.IndexToNode(from_index)][manager.IndexToNode(to_index)])
    transit_callback_index = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_parameters.time_limit.seconds = time_limit
    solution = routing.SolveWithParameters(search_parameters)
    results = []
    if solution:
        for vehicle_id in range(num_vehicles):
            index = routing.Start(vehicle_id)
            route = []
            while not routing.IsEnd(index):
                node_index = manager.IndexToNode(index)
                route.append(node_index)
                index = solution.Value(routing.NextVar(index))
            route.append(manager.IndexToNode(index))
            results.append(route)
    return results, None  # return cost None here (caller can compute)

def solve(dist_matrix, demands, vehicle_capacity, num_vehicles=1, method="ortools", **kwargs):
    """
    method: 'ortools', 'ga', 'aco', 'greedy'
    returns: routes (list of routes), cost (float or None)
    """
    if method == "ga":
        routes, cost = solve_ga_vrp(dist_matrix, demands, vehicle_capacity, num_vehicles=num_vehicles, **kwargs)
        return routes, cost
    elif method == "aco":
        routes, cost = solve_aco_vrp(dist_matrix, demands, vehicle_capacity, num_vehicles=num_vehicles, **kwargs)
        return routes, cost
    elif method == "ortools":
        return solve_ortools_vrp(dist_matrix, num_vehicles=num_vehicles, depot_index=0, **kwargs)
    elif method == "greedy":
        # call existing greedy constructor if available
        try:
            from .greedy_vrp import greedy_construct, route_distance
            import numpy as np
            dm = np.array(dist_matrix)
            # greedy_construct expects numpy and returns routes (with depot 0)
            routes = greedy_construct(dm, demands, vehicle_capacity)
            cost = sum(route_distance(r, dm) for r in routes)
            return routes, cost
        except Exception as e:
            raise RuntimeError("Greedy method not available: " + str(e))
    else:
        raise ValueError("Unknown method: " + str(method))
