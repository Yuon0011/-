import unittest

from shixing_algorithms import Place
from shixing_algorithms.joint_selection import JointCandidate, joint_select


class JointTests(unittest.TestCase):
    def setUp(self):
        self.candidates = [JointCandidate(Place("a", "attraction", {}), (100, 50)),
                           JointCandidate(Place("b", "attraction", {}), (100, 50)),
                           JointCandidate(Place("r", "restaurant", {}), meal_price=80, diners=2)]
        self.matrix = [[1, 1, 0.2], [0.2, 0.2, 1]]

    def select(self, **kwargs):
        return joint_select(self.matrix, self.candidates, **kwargs)

    def test_normal_costs_and_required(self):
        result = self.select(min_attractions=1, min_restaurants=1, required=["a"],
                             excluded=["b"], budget=340, transport_cost=30, objective="min")
        self.assertEqual(len(result), 1)
        r = result[0]
        self.assertEqual((r.attractions, r.restaurants), (("a",), ("r",)))
        self.assertEqual(r.member_satisfaction, (0.6, 0.6))
        self.assertEqual((r.mean_satisfaction, r.min_satisfaction), (0.6, 0.6))
        self.assertEqual((r.attraction_cost, r.dining_cost, r.transport_cost, r.total_cost), (150, 160, 30, 340))
        self.assertTrue(r.constraints_satisfied)

    def test_budget_insufficient(self):
        self.assertEqual(self.select(min_attractions=1, min_restaurants=1, budget=339, transport_cost=30), ())

    def test_not_enough_attractions(self):
        self.assertEqual(self.select(min_attractions=3), ())

    def test_not_enough_restaurants(self):
        self.assertEqual(self.select(min_restaurants=2), ())

    def test_required_excluded_conflict(self):
        self.assertEqual(self.select(required=["a"], excluded=["a"]), ())

    def test_ties_and_objectives(self):
        for objective in ("mean", "min"):
            results = self.select(min_attractions=1, min_restaurants=1, budget=310, objective=objective)
            self.assertEqual({r.attractions for r in results}, {("a",), ("b",)})
            self.assertTrue(all(r.restaurants == ("r",) for r in results))

    def test_no_feasible_excluded(self):
        self.assertEqual(self.select(min_restaurants=1, excluded=["r"]), ())

    def test_actual_diners_and_ticket_validation(self):
        c = [JointCandidate(Place("r", "restaurant", {}), meal_price=80, diners=1)]
        self.assertEqual(joint_select([[1], [1]], c)[0].dining_cost, 80)
        with self.assertRaises(ValueError):
            joint_select([[1], [1]], [JointCandidate(Place("a", "attraction", {}), (100,))])
        with self.assertRaises(ValueError):
            joint_select([[1], [1]], [JointCandidate(Place("r", "restaurant", {}), meal_price=80, diners=3)])

    def test_matrix_and_constraint_validation(self):
        with self.assertRaises(ValueError):
            joint_select([[1]], self.candidates)
        with self.assertRaises(ValueError):
            self.select(required=["unknown"])


if __name__ == "__main__":
    unittest.main()
