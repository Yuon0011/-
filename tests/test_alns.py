import unittest
from dataclasses import replace

from alns_example import make_problem
from shixing_algorithms.alns import Solution, evaluate_order, search, update_archive
from shixing_algorithms.evaluator import Evaluation
from shixing_algorithms.joint_selection import joint_select


class AlnsTests(unittest.TestCase):
    def setUp(self):
        self.p = make_problem()

    def test_constraints_and_actual_budget(self):
        p = replace(self.p, required=("museum",), excluded=("cafe",), budget=4000)
        result = search(p, seed=12, max_iterations=60, time_limit=10)
        self.assertTrue(result.archive)
        for s in result.archive:
            self.assertIn("museum", s.order)
            self.assertNotIn("cafe", s.order)
            self.assertLessEqual(s.evaluation.total_cost, p.budget)
            self.assertEqual(s.evaluation.total_cost, s.evaluation.attraction_cost + s.evaluation.dining_cost + s.evaluation.transport_cost)
        self.assertEqual(joint_select(p.utility_matrix, p.candidates, min_attractions=1, min_restaurants=1,
                                     required=p.required, excluded=p.excluded, budget=p.budget, transport_cost=10000), ())
        self.assertIsNotNone(evaluate_order(p, ("museum", "food")))

    def test_no_initial_solution_and_conflict(self):
        self.assertIsNone(search(replace(self.p, budget=0), time_limit=10).archive or None)
        result = search(replace(self.p, required=("museum",), excluded=("museum",)))
        self.assertIn("冲突", result.failure_reason)
        invalid = search(self.p, initial_order=("museum",), time_limit=10)
        self.assertIn("初始", invalid.failure_reason)

    def test_time_window_and_budget(self):
        closed = [replace(q, closes=0) if q.id == "museum" else q for q in self.p.places]
        p = replace(self.p, places=closed, required=("museum",))
        self.assertIsNone(evaluate_order(p, ("museum", "food")))
        self.assertFalse(search(p, time_limit=10).archive)
        self.assertIsNone(evaluate_order(replace(self.p, budget=10), ("museum", "food")))

    def test_seed_reproducible(self):
        a = search(self.p, seed=42, max_iterations=40, time_limit=10)
        b = search(self.p, seed=42, max_iterations=40, time_limit=10)
        self.assertEqual(a.archive, b.archive)
        self.assertEqual(a.operators, b.operators)
        self.assertEqual(a.iterations, 40)
        self.assertEqual(sum(v.uses for v in a.operators.values()), 80)

    def test_archive_dominance_similarity_and_capacity(self):
        def s(name, mean, minimum, travel, wait, cost):
            return Solution((name,), Evaluation(mean, minimum, travel, wait, 0, 0, cost, cost), (mean,))
        a = s("a", .8, .6, 10, 10, 100)
        worse = s("b", .7, .5, 11, 11, 101)
        tradeoff = s("c", .9, .5, 10, 10, 100)
        scales = (100, 100, 1000)
        archive = update_archive((), a, capacity=2, scales=scales)
        self.assertEqual(update_archive(archive, worse, capacity=2, scales=scales), archive)
        archive = update_archive(archive, tradeoff, capacity=2, scales=scales)
        self.assertEqual(len(archive), 2)
        self.assertEqual(update_archive(archive, s("dup", .8, .6, 10, 10, 100), capacity=2, scales=scales), archive)
        archive = update_archive(archive, s("d", .7, .7, 10, 10, 100), capacity=2, scales=scales)
        self.assertEqual(len(archive), 2)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            search(replace(self.p, budget=-1))


if __name__ == "__main__":
    unittest.main()
