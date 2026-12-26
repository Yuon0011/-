import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from shixing_algorithms.alns import Problem
from shixing_algorithms.feasibility import (
    INVALID_INPUT,
    PROVEN_INFEASIBLE,
    UNKNOWN,
    precheck,
)
from shixing_algorithms.joint_selection import JointCandidate
from shixing_algorithms.preferences import Place
from shixing_algorithms.service import plan_trip_json
from shixing_algorithms.route_optimization import RoutePlace


def make_problem(*, budget=1000, end_by=200, required=(), excluded=(),
                 candidates=None, places=None, min_attractions=1, min_restaurants=1):
    if candidates is None:
        candidates = (
            JointCandidate(Place("a", "attraction", {"x": 1}), (100, 100)),
            JointCandidate(Place("r", "restaurant", {"food": 1}), meal_price=100, diners=2),
        )
    if places is None:
        places = tuple(RoutePlace(c.place.id, c.place.kind, 20, 0, 200) for c in candidates)
    nodes = ["start", *(p.id for p in places), "end"]
    times = {(a, b): (0 if a == b else 5) for a in nodes for b in nodes}
    costs = {(a, b): (0 if a == b else 1) for a in nodes for b in nodes}
    return Problem(
        candidates=candidates, places=places,
        utility_matrix=((0.5,) * len(candidates),), start_id="start", end_id="end",
        travel_times=times, travel_costs=costs, budget=budget, start_time=0,
        end_by=end_by, min_attractions=min_attractions, min_restaurants=min_restaurants,
        required=tuple(required), excluded=tuple(excluded),
    )


def audit_requests():
    # 发布分支不依赖历史浏览器日志；使用随产品一起发布的完整成都请求，
    # 再按验收规则构造 B/C/D 约束变体。
    path = Path(__file__).parents[1] / "examples" / "chengdu_full_request.json"
    base = json.loads(path.read_text(encoding="utf-8"))
    result = {"A": copy.deepcopy(base)}
    result["B"] = copy.deepcopy(base)
    result["B"]["constraints"]["budget"] = 20000
    result["C"] = copy.deepcopy(base)
    result["C"]["constraints"]["required"] = ["renmin", "qingcheng", "wuhou", "dongjiao", "jiuyan"]
    result["D"] = copy.deepcopy(base)
    result["D"]["constraints"]["excluded"] = ["kuanzhai"]
    return result


class FeasibilityPrecheckTests(unittest.TestCase):
    def test_precheck_pass_is_unknown_not_feasible(self):
        result = precheck(make_problem())
        self.assertEqual(result.status, UNKNOWN)
        self.assertEqual(result.reason_code, "PRECHECK_PASSED")

    def test_required_excluded_conflict(self):
        result = precheck(make_problem(required=("a",), excluded=("a",)))
        self.assertEqual(result.status, PROVEN_INFEASIBLE)
        self.assertEqual(result.reason_code, "REQUIRED_EXCLUDED_CONFLICT")

    def test_insufficient_candidates(self):
        only_attraction = (JointCandidate(Place("a", "attraction", {"x": 1}), (100, 100)),)
        result = precheck(make_problem(candidates=only_attraction, min_restaurants=1))
        self.assertEqual(result.reason_code, "INSUFFICIENT_CANDIDATES")

    def test_required_missing_is_invalid(self):
        result = precheck(make_problem(required=("not-found",)))
        self.assertEqual(result.status, INVALID_INPUT)
        self.assertEqual(result.reason_code, "REQUIRED_PLACE_NOT_FOUND")

    def test_safe_budget_and_time_lower_bounds(self):
        budget = precheck(make_problem(budget=299))
        self.assertEqual(budget.reason_code, "BUDGET_LOWER_BOUND_EXCEEDED")
        self.assertEqual((budget.lower_bound, budget.available, budget.deficit), (400, 299, 101))
        time = precheck(make_problem(end_by=45))
        self.assertEqual(time.reason_code, "TIME_LOWER_BOUND_EXCEEDED")
        self.assertEqual(time.deficit, 10)

    def test_required_open_window_unreachable(self):
        places = (
            RoutePlace("a", "attraction", 20, 0, 10),
            RoutePlace("r", "restaurant", 20, 0, 200),
        )
        result = precheck(make_problem(required=("a",), places=places))
        self.assertEqual(result.reason_code, "UNREACHABLE_TIME_WINDOW")

    def test_real_a_b_c_d_requests(self):
        requests = audit_requests()
        self.assertEqual(set(requests), {"A", "B", "C", "D"})
        a = plan_trip_json(requests["A"])
        self.assertTrue(a["success"])
        self.assertEqual(a["diagnostics"]["feasibility"]["status"], UNKNOWN)

        with patch("shixing_algorithms.service.plan_trip", side_effect=AssertionError("ALNS must be skipped")):
            b = plan_trip_json(requests["B"])
            c = plan_trip_json(requests["C"])
        self.assertFalse(b["success"])
        self.assertEqual(b["diagnostics"]["feasibility"]["reason_code"], "BUDGET_LOWER_BOUND_EXCEEDED")
        self.assertEqual((b["diagnostics"]["feasibility"]["lower_bound"],
                          b["diagnostics"]["feasibility"]["available"],
                          b["diagnostics"]["feasibility"]["deficit"]), (34000, 20000, 14000))
        self.assertFalse(c["success"])
        self.assertEqual(c["diagnostics"]["feasibility"]["reason_code"], "TIME_LOWER_BOUND_EXCEEDED")
        self.assertEqual((c["diagnostics"]["feasibility"]["lower_bound"],
                          c["diagnostics"]["feasibility"]["available"],
                          c["diagnostics"]["feasibility"]["deficit"]), (894, 840, 54))

        d = plan_trip_json(requests["D"])
        self.assertTrue(d["success"])
        self.assertNotIn("kuanzhai", d["route"]["order"])

    def test_repeated_feasible_request_is_never_precheck_rejected(self):
        requests = audit_requests()
        for _ in range(10):
            result = plan_trip_json(requests["A"])
            self.assertTrue(result["success"])
            self.assertEqual(result["diagnostics"]["feasibility"]["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
