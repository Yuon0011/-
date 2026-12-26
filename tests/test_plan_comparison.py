import json
import unittest
from unittest.mock import patch

from shixing_algorithms.plan_comparison import compare_plans_json


def make_request():
    nodes = ["hotel", "museum", "park", "lunch", "cafe"]
    times = {
        source: {target: 5 + abs(nodes.index(source) - nodes.index(target))
                 for target in nodes if target != source}
        for source in nodes
    }
    costs = {
        source: {target: 10 + abs(nodes.index(source) - nodes.index(target)) * 5
                 for target in nodes if target != source}
        for source in nodes
    }
    return {
        "members": [
            {"id": "m1", "weights": {"culture": 0.9, "food": 0.4}},
            {"id": "m2", "weights": {"culture": 0.4, "food": 0.9}},
        ],
        "places": [
            {"id": "museum", "kind": "attraction",
             "features": {"culture": 0.9, "food": 0.1},
             "ticket_prices": [100, 100], "duration": 20, "opens": 0, "closes": 180},
            {"id": "park", "kind": "attraction",
             "features": {"culture": 0.6, "food": 0.3},
             "ticket_prices": [50, 50], "duration": 15, "opens": 0, "closes": 180},
            {"id": "lunch", "kind": "restaurant",
             "features": {"culture": 0.1, "food": 0.9},
             "meal_price": 200, "diners": 2, "duration": 20, "opens": 0, "closes": 180},
            {"id": "cafe", "kind": "restaurant",
             "features": {"culture": 0.2, "food": 0.7},
             "meal_price": 100, "diners": 2, "duration": 15, "opens": 0, "closes": 180},
        ],
        "route": {"start_id": "hotel", "end_id": "hotel", "start_time": 0, "end_by": 180},
        "travel": {"times": times, "costs": costs},
        "constraints": {
            "budget": 2000, "min_attractions": 1, "min_restaurants": 1,
            "required": [], "excluded": [],
        },
        "algorithm": {"seed": 3, "max_iterations": 3, "time_limit": 0.5},
        "comparison": {"strategy_time_limit": 0.5, "total_time_limit": 2.0},
    }


class PlanComparisonTests(unittest.TestCase):
    def test_three_strategies_return_real_plans_and_metrics(self):
        response = compare_plans_json(make_request())
        self.assertEqual(response["status"], "SUCCESS")
        self.assertEqual([row["strategy"] for row in response["strategyRuns"]],
                         ["balanced", "mean", "min"])
        self.assertTrue(response["plans"])
        for plan in response["plans"]:
            self.assertTrue(plan["constraints"]["satisfied"])
            self.assertIn("breakdown", plan["costs"])
            self.assertIsInstance(plan["interestCoverage"], float)
            self.assertIn("route", plan)

    def test_strategy_selection_and_seed_are_reported(self):
        request = make_request()
        request["comparison"] = {"strategies": ["min"], "seed": 17,
                                  "strategy_time_limit": 0.5, "total_time_limit": 0.5}
        response = compare_plans_json(request)
        self.assertEqual(response["status"], "SUCCESS")
        self.assertEqual(response["diagnostics"]["strategies"], ["min"])
        self.assertEqual(response["diagnostics"]["seed"], 17)
        self.assertEqual(response["plans"][0]["strategy"], "min")

    def test_identical_route_is_deduplicated_with_strategy_list(self):
        request = make_request()
        request["places"] = [request["places"][0], request["places"][2]]
        request["constraints"]["min_restaurants"] = 1
        # Only one attraction and one restaurant remain, so all strategies have
        # the same feasible route and should be grouped rather than fabricated.
        response = compare_plans_json(request)
        self.assertEqual(response["status"], "SUCCESS")
        self.assertEqual(len(response["plans"]), 1)
        self.assertEqual(response["plans"][0]["strategies"], ["balanced", "mean", "min"])

    def test_proven_infeasible_is_returned_without_strategy_runs(self):
        request = make_request()
        request["constraints"]["budget"] = 100
        response = compare_plans_json(request)
        self.assertEqual(response["status"], "PROVEN_INFEASIBLE")
        self.assertEqual(response["strategyRuns"], [])
        self.assertEqual(response["diagnostics"]["feasibility"]["reason_code"],
                         "BUDGET_LOWER_BOUND_EXCEEDED")

    def test_invalid_input_has_product_status(self):
        request = make_request()
        request["members"] = []
        response = compare_plans_json(request)
        self.assertEqual(response["status"], "INVALID_INPUT")
        self.assertEqual(response["error"]["code"], "INVALID_INPUT")

    def test_partial_success_keeps_failed_strategy_state(self):
        original = __import__("shixing_algorithms.plan_comparison", fromlist=["_run_strategy"])
        original_run = original._run_strategy

        def run(problem, strategy, **kwargs):
            if strategy == "min":
                from shixing_algorithms.planner import TripPlan
                return TripPlan(False, "alns", "min", failure_reason="测试超时")
            return original_run(problem, strategy, **kwargs)

        with patch.object(original, "_run_strategy", side_effect=run):
            response = compare_plans_json(make_request())
        self.assertEqual(response["status"], "PARTIAL_SUCCESS")
        self.assertEqual(response["strategyRuns"][-1]["solverStatus"], "SEARCH_TIMEOUT")
        self.assertTrue(response["plans"])

    def test_explanation_uses_actual_metric_deltas(self):
        response = compare_plans_json(make_request())
        baseline = next(item for item in response["plans"] if "balanced" in item["strategies"])
        for item in response["plans"]:
            if item["strategy"] == "balanced":
                continue
            if "comparisonToBalanced" not in item:
                continue
            delta = item["comparisonToBalanced"]["meanSatisfactionDelta"]
            self.assertAlmostEqual(delta, item["meanSatisfaction"] - baseline["meanSatisfaction"])
            self.assertIn("相对 balanced", " ".join(item["recommendationReasons"]))

    def test_response_is_json_serializable(self):
        response = compare_plans_json(make_request())
        json.dumps(response, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()
