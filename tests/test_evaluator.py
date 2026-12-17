import unittest
from dataclasses import replace

from shixing_algorithms.evaluator import Evaluation, dominates, evaluate_plan, pareto_front
from shixing_algorithms.joint_selection import JointSelection
from shixing_algorithms.route_optimization import RoutePlace, RouteResult, optimize_route


class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.selection = JointSelection(("a",), ("r",), (0.8, 0.4), 0.6, 0.4,
                                        1000, 2000, 9000, 12000, True)
        self.places = [RoutePlace("a", "attraction", 10, 20, 50),
                       RoutePlace("r", "restaurant", 10, 0, 100)]
        nodes = ["s", "a", "r"]
        self.times = {(a, b): 5 for a in nodes for b in nodes if a != b}
        self.costs = {(a, b): 100 for a in nodes for b in nodes if a != b}
        self.route = optimize_route(self.places, "s", "s", self.times, self.costs, start_time=0)

    def evaluate(self, **kwargs):
        return evaluate_plan(self.selection, self.route, self.places, self.times, self.costs, **kwargs)

    def test_actual_cost_replaces_estimate_and_waiting(self):
        result = self.evaluate(budget=3300, min_attractions=1, min_restaurants=1, required=["a"])
        self.assertEqual(result.failure_reasons, ())
        e = result.evaluation
        self.assertEqual((e.attraction_cost, e.dining_cost, e.transport_cost, e.total_cost), (1000, 2000, 300, 3300))
        self.assertEqual((e.travel_time, e.waiting_time), (15, 15))
        self.assertAlmostEqual(e.mean_satisfaction, 0.6)
        self.assertEqual(e.min_satisfaction, 0.4)

    def test_budget_and_other_constraints_reported(self):
        result = self.evaluate(budget=3299, max_transport_cost=299, end_by=1,
                               min_attractions=2, min_restaurants=2, required=["missing"], excluded=["r"])
        self.assertIsNone(result.evaluation)
        for phrase in ("预算", "交通费用", "截止", "景点数量", "餐厅数量", "必去", "排斥"):
            self.assertTrue(any(phrase in reason for reason in result.failure_reasons), phrase)

    def test_unavailable_and_mismatched_route(self):
        result = evaluate_plan(self.selection, RouteResult(None, "时间窗冲突"), self.places, self.times, self.costs)
        self.assertIn("时间窗冲突", result.failure_reasons[0])
        altered = replace(self.route.route, visits=self.route.route.visits[:1])
        result = evaluate_plan(self.selection, RouteResult(altered), self.places, self.times, self.costs)
        self.assertIn("路线访问地点与选点不一致", result.failure_reasons)

    def test_route_window_and_changed_matrix_rechecked(self):
        closed = [replace(self.places[0], closes=25), self.places[1]]
        result = evaluate_plan(self.selection, self.route, closed, self.times, self.costs)
        self.assertTrue(any("关闭" in r for r in result.failure_reasons))
        costs = dict(self.costs)
        costs["s", "a"] = 200
        result = evaluate_plan(self.selection, self.route, self.places, self.times, costs)
        self.assertTrue(any("汇总" in r for r in result.failure_reasons))

    def test_invalid_amount(self):
        with self.assertRaises(ValueError):
            evaluate_plan(replace(self.selection, attraction_cost=1.5), self.route, self.places, self.times, self.costs)

    def test_pareto(self):
        a = Evaluation(.8, .6, 10, 5, 100, 200, 30, 330)
        worse = Evaluation(.7, .5, 11, 5, 100, 200, 30, 330)
        tradeoff = Evaluation(.9, .4, 10, 5, 100, 200, 30, 330)
        self.assertTrue(dominates(a, worse))
        self.assertFalse(dominates(worse, a))
        self.assertFalse(dominates(a, a))
        self.assertFalse(dominates(a, tradeoff))
        self.assertFalse(dominates(tradeoff, a))
        self.assertEqual(pareto_front([a, worse, tradeoff, a]), (a, tradeoff, a))


if __name__ == "__main__":
    unittest.main()
