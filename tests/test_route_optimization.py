import unittest

from shixing_algorithms.route_optimization import RoutePlace, optimize_route


def matrix(nodes, default=20, edges=None):
    result = {(a, b): default for a in nodes for b in nodes if a != b}
    result.update(edges or {})
    return result


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.places = [RoutePlace("a", "attraction", 10, 20, 50),
                       RoutePlace("b", "restaurant", 5, 0, 100)]
        nodes = ["s", "a", "b", "e"]
        self.times = matrix(nodes, edges={("s", "a"): 5, ("a", "b"): 7, ("b", "e"): 8,
                                          ("s", "b"): 20, ("b", "a"): 20, ("a", "e"): 20})
        self.costs = matrix(nodes, default=100, edges={("s", "a"): 2, ("a", "b"): 3, ("b", "e"): 4})

    def run_route(self, **kwargs):
        return optimize_route(self.places, "s", "e", self.times, self.costs, **kwargs)

    def test_normal_order_times_cost_and_wait(self):
        route = self.run_route(start_time=10, max_transport_cost=9, end_by=50).route
        self.assertEqual((route.start_id, route.end_id, route.order), ("s", "e", ("a", "b")))
        self.assertEqual((route.visits[0].arrival, route.visits[0].start, route.visits[0].departure), (15, 20, 30))
        self.assertEqual((route.visits[1].arrival, route.visits[1].departure), (37, 42))
        self.assertEqual((route.travel_time, route.stay_time, route.travel_cost, route.end_arrival), (20, 15, 9, 50))

    def test_greedy_and_two_opt(self):
        for method in ("greedy", "2opt"):
            with self.subTest(method=method):
                self.assertEqual(self.run_route(method=method).route.order, ("a", "b"))

    def test_two_opt_improves_directed_route(self):
        nodes = ["s", "a", "b", "c", "e"]
        times = matrix(nodes, default=30, edges={("s", "a"): 1, ("s", "b"): 3,
             ("a", "b"): 1, ("a", "c"): 2, ("b", "c"): 1, ("c", "b"): 2,
             ("c", "e"): 30, ("b", "e"): 1})
        costs = matrix(nodes, default=1)
        places = [RoutePlace(x, "attraction", 0, 0, 200) for x in "abc"]
        greedy = optimize_route(places, "s", "e", times, costs, method="greedy").route
        improved = optimize_route(places, "s", "e", times, costs, method="2opt").route
        self.assertEqual(greedy.order, ("a", "b", "c"))
        self.assertEqual(improved.order, ("a", "c", "b"))
        self.assertLess(improved.travel_time, greedy.travel_time)

    def test_time_window_conflict_and_failure_reason(self):
        bad = [RoutePlace("a", "attraction", 10, 0, 3)]
        result = optimize_route(bad, "s", "e", self.times, self.costs)
        self.assertIsNone(result.route)
        self.assertIn("穷举", result.failure_reason)

    def test_cost_and_deadline_infeasible(self):
        self.assertIsNone(self.run_route(max_transport_cost=8).route)
        self.assertIsNone(self.run_route(start_time=10, end_by=49).route)

    def test_greedy_failure_does_not_claim_no_solution(self):
        nodes = ["s", "a", "b", "e"]
        times = matrix(nodes, default=1, edges={("s", "b"): 2, ("a", "b"): 10})
        places = [RoutePlace("a", "attraction", 0, 0, 50), RoutePlace("b", "restaurant", 0, 0, 3)]
        result = optimize_route(places, "s", "e", times, matrix(nodes, 0), method="greedy")
        self.assertIsNone(result.route)
        self.assertIn("其他顺序可能可行", result.failure_reason)
        self.assertEqual(optimize_route(places, "s", "e", times, matrix(nodes, 0)).route.order, ("b", "a"))

    def test_same_start_end_and_empty_selection(self):
        result = optimize_route([], "s", "s", {}, {}, start_time=10)
        self.assertEqual((result.route.order, result.route.end_arrival, result.route.travel_time), ((), 10, 0))

    def test_invalid_matrix_and_duplicate_endpoint(self):
        with self.assertRaises(ValueError):
            optimize_route(self.places, "s", "e", {}, self.costs)
        with self.assertRaises(ValueError):
            optimize_route(self.places, "a", "e", self.times, self.costs)


if __name__ == "__main__":
    unittest.main()
