import unittest

from shixing_algorithms import Member, Place, evaluate_preferences


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        self.members = [Member("A", {"culture": 0.8, "food": 0.2}),
                        Member("B", {"culture": 0.2, "food": 0.8})]
        self.places = [Place("p", "attraction", {"culture": 1, "food": 0}),
                       Place("q", "restaurant", {"culture": 0, "food": 1})]

    def test_hand_calculated_matrix_and_fairness(self):
        result = evaluate_preferences(self.members, self.places, ["p"])
        self.assertEqual(result.member_ids, ("A", "B"))
        self.assertEqual(result.place_ids, ("p", "q"))
        self.assertEqual(result.utility_matrix, ((0.8, 0.2), (0.2, 0.8)))
        self.assertEqual(result.member_satisfaction, (0.8, 0.2))
        self.assertAlmostEqual(result.mean_satisfaction, 0.5)
        self.assertAlmostEqual(result.min_satisfaction, 0.2)

    def test_balanced_selection(self):
        result = evaluate_preferences(self.members, self.places, ["p", "q"])
        self.assertEqual(result.member_satisfaction, (0.5, 0.5))
        self.assertEqual(result.min_satisfaction, 0.5)

    def test_normalizes_weights(self):
        result = evaluate_preferences([Member("A", {"culture": 1, "food": 1})],
                                      self.places, ["q"])
        self.assertEqual(result.utility_matrix, ((0.5, 0.5),))

    def test_empty_inputs(self):
        for args in (([], self.places, ["p"]), (self.members, [], ["p"]),
                     (self.members, self.places, [])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                evaluate_preferences(*args)

    def test_invalid_weights(self):
        for weights in ({"culture": 0, "food": 0}, {"culture": -1, "food": 1},
                        {"culture": float("nan"), "food": 1},
                        {"culture": float("inf"), "food": 1},
                        {"culture": True, "food": 1}, {"culture": 2, "food": 1}, {}):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                evaluate_preferences([Member("A", weights)], self.places, ["p"])

    def test_dimension_mismatch(self):
        with self.assertRaises(ValueError):
            evaluate_preferences([Member("A", {"other": 1})], self.places, ["p"])
        with self.assertRaises(ValueError):
            evaluate_preferences(self.members + [Member("C", {"other": 1})],
                                 self.places, ["p"])

    def test_invalid_selection_and_ids(self):
        for selection in (["missing"], ["p", "p"], [""]):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                evaluate_preferences(self.members, self.places, selection)
        for members in (self.members * 2, [Member("", {"culture": 1, "food": 0})]):
            with self.assertRaises(ValueError):
                evaluate_preferences(members, self.places, ["p"])
        with self.assertRaises(ValueError):
            evaluate_preferences(self.members, self.places * 2, ["p"])

    def test_invalid_place(self):
        for place in (Place("p", "hotel", {"culture": 1, "food": 0}),
                      Place("p", "attraction", {"culture": 1.1, "food": 0})):
            with self.subTest(place=place), self.assertRaises(ValueError):
                evaluate_preferences(self.members, [place], ["p"])


if __name__ == "__main__":
    unittest.main()
