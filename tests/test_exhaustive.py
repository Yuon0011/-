import unittest

from shixing_algorithms.exhaustive import Candidate, exhaustive_select


class ExhaustiveTests(unittest.TestCase):
    def setUp(self):
        self.candidates = [Candidate("a", 3), Candidate("b", 4), Candidate("c", 8)]
        self.matrix = [[1, 0, 0.6], [0, 1, 0.6]]

    def test_mean_and_min_objectives(self):
        for objective in ("mean", "min"):
            result = exhaustive_select(self.matrix, self.candidates, objective=objective)
            self.assertEqual([r.place_ids for r in result], [("c",)])
            self.assertEqual(result[0].member_satisfaction, (0.6, 0.6))
            self.assertAlmostEqual(result[0].mean_satisfaction, 0.6)
            self.assertAlmostEqual(result[0].min_satisfaction, 0.6)

    def test_budget_and_ties(self):
        result = exhaustive_select(self.matrix, self.candidates, budget=7, objective="mean")
        self.assertEqual({r.place_ids for r in result}, {("a",), ("b",), ("a", "b")})
        fair = exhaustive_select(self.matrix, self.candidates, budget=7, objective="min")
        self.assertEqual([r.place_ids for r in fair], [("a", "b")])
        self.assertEqual(fair[0].total_cost, 7)

    def test_required(self):
        result = exhaustive_select(self.matrix, self.candidates, required=["a"], budget=7, objective="min")
        self.assertEqual([r.place_ids for r in result], [("a", "b")])

    def test_excluded(self):
        result = exhaustive_select(self.matrix, self.candidates, excluded=["c"], objective="min")
        self.assertEqual([r.place_ids for r in result], [("a", "b")])

    def test_no_solution(self):
        self.assertEqual(exhaustive_select(self.matrix, self.candidates, budget=2), ())
        self.assertEqual(exhaustive_select(self.matrix, self.candidates, required=["a"], excluded=["a"]), ())

    def test_invalid_inputs(self):
        for kwargs in ({"objective": "other"}, {"budget": -1}, {"required": ["missing"]},
                       {"excluded": ["a", "a"]}, {"tie_tolerance": float("nan")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                exhaustive_select(self.matrix, self.candidates, **kwargs)
        for matrix in ([], [[0.5]], [[0, 1, float("nan")]]):
            with self.subTest(matrix=matrix), self.assertRaises(ValueError):
                exhaustive_select(matrix, self.candidates)


if __name__ == "__main__":
    unittest.main()
