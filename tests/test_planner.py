import json
import unittest

from shixing_algorithms import Member, Place
from shixing_algorithms.joint_selection import JointCandidate
from shixing_algorithms.planner import TripRequest, plan_trip
from shixing_algorithms.route_optimization import RoutePlace


def make_request(budget=5000):
    members = (
        Member("m1", {"culture": 0.9, "food": 0.2}),
        Member("m2", {"culture": 0.2, "food": 0.9}),
    )
    candidates = (
        JointCandidate(Place("museum", "attraction", {"culture": 0.9, "food": 0.2}),
                       ticket_prices=(1000, 500)),
        JointCandidate(Place("park", "attraction", {"culture": 0.6, "food": 0.3}),
                       ticket_prices=(200, 200)),
        JointCandidate(Place("food", "restaurant", {"culture": 0.2, "food": 0.95}),
                       meal_price=700, diners=2),
        JointCandidate(Place("cafe", "restaurant", {"culture": 0.3, "food": 0.7}),
                       meal_price=400, diners=2),
    )
    places = (
        RoutePlace("museum", "attraction", 30, 0, 300),
        RoutePlace("park", "attraction", 20, 0, 300),
        RoutePlace("food", "restaurant", 30, 40, 260),
        RoutePlace("cafe", "restaurant", 20, 0, 300),
    )
    nodes = ("hotel", "museum", "park", "food", "cafe")
    times = {(a, b): 8 + abs(nodes.index(a) - nodes.index(b)) * 3
             for a in nodes for b in nodes if a != b}
    costs = {(a, b): 80 + abs(nodes.index(a) - nodes.index(b)) * 40
             for a in nodes for b in nodes if a != b}
    return TripRequest(
        members, candidates, places, times, costs, "hotel", "hotel", budget,
        start_time=30, end_by=300, min_attractions=1, min_restaurants=1,
    )


class PlannerTests(unittest.TestCase):
    def test_exhaustive_returns_complete_plan(self):
        plan = plan_trip(make_request(), method="exhaustive", objective="min")
        self.assertTrue(plan.success)
        self.assertTrue(plan.selected_attractions)
        self.assertTrue(plan.selected_restaurants)
        self.assertEqual(len(plan.member_satisfaction), 2)
        self.assertLessEqual(plan.total_cost, 5000)
        self.assertEqual(len(plan.visits), len(plan.selected_attractions) + len(plan.selected_restaurants))
        self.assertTrue(plan.recommendation_reasons)

    def test_route_baselines_run(self):
        for method in ("greedy", "2opt"):
            with self.subTest(method=method):
                plan = plan_trip(make_request(), method=method, objective="mean")
                self.assertTrue(plan.success)
                self.assertEqual(plan.method, method)
                self.assertIsNotNone(plan.travel_time)

    def test_original_a_group_is_default_alns(self):
        plan = plan_trip(make_request(), method="alns", seed=7, max_iterations=10, time_limit=1.0)
        self.assertTrue(plan.success)
        self.assertEqual(plan.method, "alns")
        self.assertGreaterEqual(plan.archive_size, 1)

    def test_budget_failure_is_reported(self):
        plan = plan_trip(make_request(budget=1), method="greedy")
        self.assertFalse(plan.success)
        self.assertIsNotNone(plan.failure_reason)

    def test_json_friendly_output_and_validation(self):
        plan = plan_trip(make_request(), method="exhaustive")
        json.dumps(plan.as_dict(), ensure_ascii=False)
        with self.assertRaises(ValueError):
            plan_trip(make_request(), method="unknown")
        with self.assertRaises(ValueError):
            plan_trip(make_request(), objective="unknown")


if __name__ == "__main__":
    unittest.main()

