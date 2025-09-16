# backend/vrp/local_search.py
def two_opt(route, dist_matrix):
    """
    route: list of node indices including depot at start and end
    dist_matrix: numpy array
    returns improved route (or same if no improvement)
    """
    best = route
    improved = True
    while improved:
        improved = False
        n = len(best)
        for i in range(1, n-2):
            for j in range(i+1, n-1):
                if j - i == 1:
                    continue
                new_route = best[:i] + best[i:j+1][::-1] + best[j+1:]
                if route_distance(new_route, dist_matrix) < route_distance(best, dist_matrix):
                    best = new_route
                    improved = True
                    break
            if improved:
                break
    return best

def route_distance(route, dist_matrix):
    d = 0.0
    for i in range(len(route)-1):
        d += dist_matrix[route[i], route[i+1]]
    return d

def improve_all(routes, dist_matrix):
    improved = []
    for r in routes:
        r2 = two_opt(r, dist_matrix)
        improved.append(r2)
    return improved
