import itertools
import unittest
from dataclasses import replace

from shixing_algorithms.alns import Problem, Solution, evaluate_order, search
from shixing_algorithms.evaluator import Evaluation
from shixing_algorithms.joint_selection import JointCandidate
from shixing_algorithms.objective_search import ObjectivePolicy, choose_solution, search_with_objective
from shixing_algorithms.preferences import Place
from shixing_algorithms.route_optimization import RoutePlace


def build_problem():
    candidates = (
        JointCandidate(Place("museum", "attraction", {"culture": 1.0, "food": 0.0}), (100, 100)),
        JointCandidate(Place("park", "attraction", {"culture": 0.5, "food": 0.5}), (50, 50)),
        JointCandidate(Place("meal", "restaurant", {"culture": 0.0, "food": 1.0}), meal_price=100, diners=2),
    )
    places = tuple(RoutePlace(c.place.id, c.place.kind, 20, 0, 200) for c in candidates)
    nodes = ["hotel", *(c.place.id for c in candidates)]
    times = {(a, b): (0 if a == b else 5) for a in nodes for b in nodes}
    costs = {(a, b): (0 if a == b else 1) for a in nodes for b in nodes}
    return Problem(
        candidates=candidates, places=places,
        utility_matrix=((1.0, 0.5, 0.0), (0.0, 0.5, 1.0)),
        start_id="hotel", end_id="hotel", travel_times=times, travel_costs=costs,
        budget=1000, start_time=0, end_by=200, min_attractions=1, min_restaurants=1,
    )


def solution(mean, minimum, *, cost=100, travel=10, waiting=0, order=("x",)):
    return Solution(
        tuple(order),
        Evaluation(mean, minimum, travel, waiting, 0, 0, 0, cost),
        (mean, minimum),
    )


class ObjectiveSemanticTests(unittest.TestCase):
    def test_mean_and_min_have_different_primary_order(self):
        high_mean = solution(0.9, 0.1, order=("mean",))
        high_min = solution(0.7, 0.6, order=("min",))
        self.assertEqual(choose_solution((high_mean, high_min), "mean").order, ("mean",))
        self.assertEqual(choose_solution((high_mean, high_min), "min").order, ("min",))

    def test_mean_tie_prefers_min_and_min_tie_prefers_mean(self):
        a = solution(0.8, 0.3, order=("a",))
        b = solution(0.8, 0.5, order=("b",))
        self.assertEqual(choose_solution((a, b), "mean").order, ("b",))
        c = solution(0.4, 0.6, order=("c",))
        d = solution(0.7, 0.6, order=("d",))
        self.assertEqual(choose_solution((c, d), "min").order, ("d",))

    def test_equal_satisfaction_prefers_cost_then_time(self):
        cheap = solution(0.8, 0.6, cost=90, travel=20, order=("cheap",))
        expensive = solution(0.8, 0.6, cost=100, travel=1, order=("expensive",))
        self.assertEqual(choose_solution((cheap, expensive), "mean").order, ("cheap",))

    def test_infeasible_candidate_never_enters_archive(self):
        problem = replace(build_problem(), budget=0)
        result = search_with_objective(problem, objective="mean", seed=3,
                                       max_iterations=10, time_limit=0.05)
        self.assertEqual(result.archive, ())

    def test_fixed_seed_reproducibility(self):
        problem = build_problem()
        initial = ("museum", "meal")
        first = search_with_objective(problem, objective="min", seed=17,
                                      max_iterations=20, time_limit=0.05,
                                      initial_order=initial)
        second = search_with_objective(problem, objective="min", seed=17,
                                       max_iterations=20, time_limit=0.05,
                                       initial_order=initial)
        self.assertEqual([s.order for s in first.archive], [s.order for s in second.archive])
        self.assertEqual(first.iterations, second.iterations)

    def test_original_baseline_is_unchanged_and_repeatable(self):
        problem = build_problem()
        initial = ("museum", "meal")
        first = search(problem, seed=29, max_iterations=20, time_limit=0.05, initial_order=initial)
        second = search(problem, seed=29, max_iterations=20, time_limit=0.05, initial_order=initial)
        self.assertEqual([s.order for s in first.archive], [s.order for s in second.archive])
        self.assertEqual(first.operators, second.operators)

    def test_exact_optimum_uses_same_evaluation_definition(self):
        problem = build_problem()
        ids = [c.place.id for c in problem.candidates]
        feasible = []
        for size in range(1, len(ids) + 1):
            for subset in itertools.combinations(ids, size):
                for order in itertools.permutations(subset):
                    candidate = evaluate_order(problem, order)
                    if candidate is not None:
                        feasible.append(candidate)
        self.assertTrue(feasible)
        exact_mean = choose_solution(tuple(feasible), "mean")
        exact_min = choose_solution(tuple(feasible), "min")
        self.assertEqual(exact_mean.evaluation.mean_satisfaction,
                         max(s.evaluation.mean_satisfaction for s in feasible))
        self.assertEqual(exact_min.evaluation.min_satisfaction,
                         max(s.evaluation.min_satisfaction for s in feasible))

    def test_annealing_delta_respects_lexicographic_relation(self):
        policy = ObjectivePolicy("min")
        better = solution(0.4, 0.7)
        worse = solution(0.9, 0.2)
        tied = solution(0.4, 0.7, cost=200)
        self.assertEqual(policy.annealing_delta(better, worse), 1.0)
        self.assertEqual(policy.annealing_delta(worse, better), -1.0)
        self.assertEqual(policy.annealing_delta(better, tied), 1.0)


if __name__ == "__main__":
    unittest.main()
