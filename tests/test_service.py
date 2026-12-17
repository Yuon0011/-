import json
import unittest

from shixing_algorithms.service import plan_trip_json, plan_trip_json_text


def make_request():
    nodes = ["hotel", "museum", "lunch"]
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
             "ticket_prices": [100, 100], "duration": 20, "opens": 0, "closes": 100},
            {"id": "lunch", "kind": "restaurant",
             "features": {"culture": 0.1, "food": 0.9},
             "meal_price": 200, "diners": 2, "duration": 20, "opens": 0, "closes": 100},
        ],
        "route": {"start_id": "hotel", "end_id": "hotel", "start_time": 0, "end_by": 100},
        "travel": {"times": times, "costs": costs},
        "constraints": {
            "budget": 1000, "min_attractions": 1, "min_restaurants": 1,
            "required": ["museum"], "excluded": [],
        },
        "algorithm": {"method": "exhaustive", "objective": "min", "max_exhaustive_places": 4},
    }


class ServiceApiTests(unittest.TestCase):
    def test_end_to_end_response_contains_product_fields(self):
        response = plan_trip_json(make_request())
        self.assertTrue(response["success"])
        self.assertEqual(response["recommendations"]["attractions"], ["museum"])
        self.assertEqual(response["recommendations"]["restaurants"], ["lunch"])
        self.assertTrue(response["constraints"]["satisfied"])
        self.assertEqual(response["route"]["visits"][0]["waiting"], 0)
        self.assertEqual(response["costs"]["total"],
                         response["costs"]["attraction"] + response["costs"]["dining"]
                         + response["costs"]["transport"])
        self.assertEqual({row["member_id"] for row in response["satisfaction"]["members"]}, {"m1", "m2"})

    def test_text_round_trip(self):
        response = json.loads(plan_trip_json_text(json.dumps(make_request())))
        self.assertTrue(response["success"])
        self.assertEqual(response["method"], "exhaustive")

    def test_invalid_json_has_stable_error(self):
        response = json.loads(plan_trip_json_text("{"))
        self.assertFalse(response["success"])
        self.assertEqual(response["error"]["code"], "INVALID_JSON")

    def test_invalid_request_does_not_call_algorithm(self):
        request = make_request()
        del request["travel"]
        response = plan_trip_json(request)
        self.assertFalse(response["success"])
        self.assertEqual(response["error"]["code"], "INVALID_REQUEST")

    def test_infeasible_request_returns_constraint_aware_failure(self):
        request = make_request()
        request["constraints"]["budget"] = 100
        response = plan_trip_json(request)
        self.assertFalse(response["success"])
        self.assertIn("diagnostics", response)
        self.assertFalse(response["constraints"]["satisfied"])
        self.assertIsNotNone(response["diagnostics"]["failure_reason"])

    def test_alns_parameter_is_forwarded(self):
        request = make_request()
        request["algorithm"] = {
            "method": "alns", "objective": "mean", "seed": 3,
            "max_iterations": 2, "time_limit": 0.5,
        }
        response = plan_trip_json(request)
        self.assertTrue(response["success"])
        self.assertEqual(response["method"], "alns")
        self.assertEqual(response["objective"], "mean")


if __name__ == "__main__":
    unittest.main()
