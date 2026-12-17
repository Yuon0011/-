"""人工小实例，穷举所有非空集合，对比两种路线启发式与 ALNS。"""
from itertools import combinations, permutations
from time import perf_counter

from shixing_algorithms import Place
from shixing_algorithms.alns import Problem, evaluate_order, search
from shixing_algorithms.joint_selection import JointCandidate
from shixing_algorithms.route_optimization import RoutePlace, optimize_route


def make_problem():
    candidates = [JointCandidate(Place("museum", "attraction", {}), (1000, 500)),
                  JointCandidate(Place("park", "attraction", {}), (200, 200)),
                  JointCandidate(Place("food", "restaurant", {}), meal_price=700, diners=2),
                  JointCandidate(Place("cafe", "restaurant", {}), meal_price=400, diners=2)]
    places = [RoutePlace("museum", "attraction", 30, 0, 200), RoutePlace("park", "attraction", 20, 0, 200),
              RoutePlace("food", "restaurant", 30, 50, 150), RoutePlace("cafe", "restaurant", 20, 0, 200)]
    nodes = ["hotel"] + [p.id for p in places]
    times = {(a, b): 10 + abs(nodes.index(a) - nodes.index(b)) * 3 for a in nodes for b in nodes if a != b}
    costs = {(a, b): 100 + abs(nodes.index(a) - nodes.index(b)) * 50 for a in nodes for b in nodes if a != b}
    return Problem(candidates, places, [[.9, .6, .3, .5], [.3, .7, .9, .6]], "hotel", "hotel",
                   times, costs, budget=4000, end_by=200, min_attractions=1, min_restaurants=1)


def scalar(e):
    return (e.mean_satisfaction + e.min_satisfaction - e.travel_time / 110 - e.waiting_time / 50 - e.total_cost / 4000) / 5


def run():
    p = make_problem()
    ids = [c.place.id for c in p.candidates]
    for method in ("exhaustive", "greedy", "2opt"):
        begin = perf_counter()
        attempts = []
        for size in range(1, len(ids) + 1):
            for subset in combinations(ids, size):
                if method == "exhaustive":
                    attempts.extend(evaluate_order(p, order) for order in permutations(subset))
                else:
                    selected = [q for q in p.places if q.id in subset]
                    route = optimize_route(selected, p.start_id, p.end_id, p.travel_times, p.travel_costs,
                                           start_time=p.start_time, end_by=p.end_by, method=method)
                    attempts.append(None if route.route is None else evaluate_order(p, route.route.order))
        good = [s for s in attempts if s is not None]
        best = max(good, key=lambda s: scalar(s.evaluation)) if good else None
        print(method, "seconds", round(perf_counter() - begin, 4), "feasible", len(good), "/", len(attempts), "best", best)
    result = search(p, seed=7, max_iterations=200, time_limit=10)
    best = max(result.archive, key=lambda s: scalar(s.evaluation)) if result.archive else None
    print("alns", "seconds", round(result.elapsed_seconds, 4), "feasible proposals", result.feasible_proposals,
          "/", result.iterations, "archive", len(result.archive), "best", best, "operators", result.operators)


if __name__ == "__main__":
    run()
