import math
import unittest

from shixing_algorithms.preferences import Member, Place, evaluate_preferences
from shixing_algorithms.utility_models import evaluate_utility_model


class UtilityModelTests(unittest.TestCase):
    def setUp(self):
        self.members = (
            Member("m1", {"culture": 0.8, "food": 0.2}),
            Member("m2", {"culture": 0.2, "food": 0.8}),
        )
        self.places = (
            Place("museum", "attraction", {"culture": 1.0, "food": 0.0}),
            Place("market", "restaurant", {"culture": 0.0, "food": 1.0}),
            Place("park", "attraction", {"culture": 0.4, "food": 0.4}),
        )

    def test_average_model_matches_original_preferences(self):
        original = evaluate_preferences(self.members, self.places, ("museum", "market"))
        candidate = evaluate_utility_model("average", self.members, self.places, ("museum", "market"))
        self.assertEqual(candidate.member_satisfaction, original.member_satisfaction)
        self.assertEqual(candidate.mean_satisfaction, original.mean_satisfaction)
        self.assertEqual(candidate.min_satisfaction, original.min_satisfaction)

    def test_models_are_in_range_and_invariant_to_member_and_place_order(self):
        reversed_members = tuple(reversed(self.members))
        reversed_places = tuple(reversed(self.places))
        for model in ("average", "coverage"):
            first = evaluate_utility_model(model, self.members, self.places, ("museum", "market"))
            second = evaluate_utility_model(model, reversed_members, reversed_places, ("market", "museum"))
            self.assertEqual(sorted(first.member_satisfaction), sorted(second.member_satisfaction))
            self.assertAlmostEqual(first.mean_satisfaction, second.mean_satisfaction)
            self.assertGreaterEqual(first.min_satisfaction, 0.0)
            self.assertLessEqual(first.mean_satisfaction, 1.0)
        for tau in (1, 2, 3, 5):
            result = evaluate_utility_model("saturation", self.members, self.places, ("museum", "market"), tau=tau)
            self.assertTrue(all(0 <= value < 1 for value in result.member_satisfaction))

    def test_positive_place_is_monotone_for_all_models(self):
        short_average = evaluate_utility_model("average", self.members, self.places, ("museum",))
        longer_average = evaluate_utility_model("average", self.members, self.places, ("museum", "park"))
        # 原始平均模型并不具备加入正效用地点后的单调性：分母变化可能降低分数。
        self.assertLess(longer_average.member_satisfaction[0], short_average.member_satisfaction[0])
        short = evaluate_utility_model("coverage", self.members, self.places, ("museum",))
        longer = evaluate_utility_model("coverage", self.members, self.places, ("museum", "park"))
        for before, after in zip(short.member_satisfaction, longer.member_satisfaction):
            self.assertGreaterEqual(after, before)
        for tau in (1, 2, 5):
            short = evaluate_utility_model("saturation", self.members, self.places, ("museum",), tau=tau)
            longer = evaluate_utility_model("saturation", self.members, self.places, ("museum", "market"), tau=tau)
            for before, after in zip(short.member_satisfaction, longer.member_satisfaction):
                self.assertGreaterEqual(after, before)

    def test_saturation_has_diminishing_marginal_gain(self):
        duplicate_places = self.places + (
            Place("museum2", "attraction", {"culture": 1.0, "food": 0.0}),
            Place("museum3", "attraction", {"culture": 1.0, "food": 0.0}),
        )
        one = evaluate_utility_model("saturation", self.members, duplicate_places, ("museum",), tau=2)
        two = evaluate_utility_model("saturation", self.members, duplicate_places, ("museum", "museum2"), tau=2)
        three = evaluate_utility_model("saturation", self.members, duplicate_places,
                                      ("museum", "museum2", "museum3"), tau=2)
        for i in range(len(self.members)):
            first_gain = two.member_satisfaction[i] - one.member_satisfaction[i]
            second_gain = three.member_satisfaction[i] - two.member_satisfaction[i]
            self.assertGreaterEqual(first_gain, second_gain)

    def test_coverage_duplicate_interest_has_no_extra_max_gain(self):
        one = evaluate_utility_model("coverage", self.members, self.places, ("museum",))
        both = evaluate_utility_model("coverage", self.members, self.places, ("museum", "park"))
        self.assertGreaterEqual(both.coverage_rate, one.coverage_rate)
        self.assertEqual(one.member_coverage, one.member_satisfaction)

    def test_empty_route_is_explicit_zero(self):
        for model in ("average", "coverage", "saturation"):
            result = evaluate_utility_model(model, self.members, self.places, (), tau=2)
            self.assertEqual(result.member_satisfaction, (0.0, 0.0))
            self.assertEqual(result.mean_satisfaction, 0.0)

    def test_single_member_and_zero_weight_dimension(self):
        member = (Member("m", {"culture": 1.0, "food": 0.0}),)
        result = evaluate_utility_model("coverage", member, self.places, ("museum",))
        self.assertEqual(result.member_satisfaction, (1.0,))
        self.assertEqual(result.min_satisfaction, 1.0)

    def test_invalid_tau_and_unknown_dimension_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_utility_model("saturation", self.members, self.places, ("museum",), tau=0)
        bad = (Place("bad", "attraction", {"unknown": 1.0}),)
        with self.assertRaises(ValueError):
            evaluate_utility_model("average", self.members, bad, ("bad",))

    def test_duplicate_selected_place_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_utility_model("average", self.members, self.places, ("museum", "museum"))


if __name__ == "__main__":
    unittest.main()
