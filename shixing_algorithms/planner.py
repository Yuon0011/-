"""旅游AI项目 V1.0 统一入口。

本模块只编排已有的偏好、联合选点、路线评价和 ALNS A 组模块；
不修改原始算法，也不引入外部 API 或新的搜索策略。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import combinations, permutations
from math import isfinite
from typing import Mapping, Sequence

from .alns import (
    Problem,
    Solution,
    _validate as validate_problem,
    evaluate_order,
    search as alns_search,
)
from .joint_selection import JointCandidate
from .preferences import Member, evaluate_preferences
from .route_optimization import Route, RoutePlace, Visit, optimize_route


_METHODS = frozenset({"exhaustive", "greedy", "2opt", "alns"})
_OBJECTIVES = frozenset({"mean", "min"})


@dataclass(frozen=True)
class TripRequest:
    """统一旅行输入；金额为整数分，时间为当天起点的整数分钟。"""

    members: Sequence[Member]
    candidates: Sequence[JointCandidate]
    places: Sequence[RoutePlace]
    travel_times: Mapping[tuple[str, str], int]
    travel_costs: Mapping[tuple[str, str], int]
    start_id: str
    end_id: str
    budget: int
    start_time: int = 0
    end_by: int | None = None
    min_attractions: int = 1
    min_restaurants: int = 1
    required: tuple[str, ...] = ()
    excluded: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.members:
            raise ValueError("members 不能为空")
        if not self.candidates:
            raise ValueError("candidates 不能为空")
        if type(self.budget) is not int or self.budget < 0:
            raise ValueError("budget 必须是非负整数分")
        if type(self.start_time) is not int or self.start_time < 0:
            raise ValueError("start_time 必须是非负整数分钟")
        if self.end_by is not None and (type(self.end_by) is not int or self.end_by < 0):
            raise ValueError("end_by 必须是非负整数分钟或 None")
        for name, value in (("min_attractions", self.min_attractions),
                            ("min_restaurants", self.min_restaurants)):
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} 必须是非负整数")


@dataclass(frozen=True)
class TripPlan:
    """统一入口返回的完整方案；失败时 success=False 且提供 failure_reason。"""

    success: bool
    method: str
    objective: str
    selected_attractions: tuple[str, ...] = ()
    selected_restaurants: tuple[str, ...] = ()
    member_satisfaction: tuple[float, ...] = ()
    average_satisfaction: float | None = None
    minimum_satisfaction: float | None = None
    attraction_cost: int | None = None
    dining_cost: int | None = None
    transport_cost: int | None = None
    total_cost: int | None = None
    travel_time: int | None = None
    waiting_time: int | None = None
    stay_time: int | None = None
    route_end_arrival: int | None = None
    visits: tuple[Visit, ...] = ()
    alternatives: tuple[tuple[str, ...], ...] = ()
    recommendation_reasons: tuple[str, ...] = ()
    iterations: int = 0
    archive_size: int = 0
    failure_reason: str | None = None

    def as_dict(self) -> dict:
        """返回适合 JSON 展示的普通字典。"""
        data = asdict(self)
        data["visits"] = [asdict(visit) for visit in self.visits]
        return data


def _build_problem(request: TripRequest) -> tuple[Problem, tuple[tuple[float, ...], ...]]:
    """从统一输入构造原始 A 组 Problem 和成员—地点效用矩阵。"""
    candidate_places = tuple(candidate.place for candidate in request.candidates)
    candidate_ids = tuple(place.id for place in candidate_places)
    preference = evaluate_preferences(request.members, candidate_places, candidate_ids)
    place_by_id = {place.id: place for place in request.places}
    if set(place_by_id) != set(candidate_ids) or len(place_by_id) != len(request.places):
        raise ValueError("places 必须与 candidates 的地点 ID 一一对应")
    ordered_places = tuple(place_by_id[place_id] for place_id in candidate_ids)
    problem = Problem(
        candidates=tuple(request.candidates),
        places=ordered_places,
        utility_matrix=preference.utility_matrix,
        start_id=request.start_id,
        end_id=request.end_id,
        travel_times=request.travel_times,
        travel_costs=request.travel_costs,
        budget=request.budget,
        start_time=request.start_time,
        end_by=request.end_by,
        min_attractions=request.min_attractions,
        min_restaurants=request.min_restaurants,
        required=tuple(request.required),
        excluded=tuple(request.excluded),
    )
    validate_problem(problem)
    return problem, preference.utility_matrix


def _static_cost(problem: Problem, order: Sequence[str]) -> tuple[int, int]:
    candidates = {candidate.place.id: candidate for candidate in problem.candidates}
    attraction_cost = sum(
        sum(candidates[place_id].ticket_prices)
        for place_id in order
        if candidates[place_id].place.kind == "attraction"
    )
    dining_cost = sum(
        candidates[place_id].meal_price * candidates[place_id].diners
        for place_id in order
        if candidates[place_id].place.kind == "restaurant"
    )
    return attraction_cost, dining_cost


def _valid_subsets(problem: Problem):
    """按约束枚举地点集合；路线顺序由调用方决定。"""
    ids = tuple(candidate.place.id for candidate in problem.candidates)
    kind = {candidate.place.id: candidate.place.kind for candidate in problem.candidates}
    required = set(problem.required)
    excluded = set(problem.excluded)
    for size in range(1, len(ids) + 1):
        for chosen in combinations(ids, size):
            selected = set(chosen)
            if required - selected or selected & excluded:
                continue
            if sum(kind[place_id] == "attraction" for place_id in chosen) < problem.min_attractions:
                continue
            if sum(kind[place_id] == "restaurant" for place_id in chosen) < problem.min_restaurants:
                continue
            attraction_cost, dining_cost = _static_cost(problem, chosen)
            if attraction_cost + dining_cost > problem.budget:
                continue
            yield chosen


def _route_for_order(problem: Problem, order: Sequence[str]) -> Route:
    """根据已通过评价的访问顺序重建可展示的时间表。"""
    place_by_id = {place.id: place for place in problem.places}
    now = problem.start_time
    current = problem.start_id
    travel_time = 0
    travel_cost = 0
    visits: list[Visit] = []
    for place_id in order:
        place = place_by_id[place_id]
        leg_time = 0 if current == place_id else problem.travel_times[current, place_id]
        leg_cost = 0 if current == place_id else problem.travel_costs[current, place_id]
        arrival = now + leg_time
        start = max(arrival, place.opens)
        departure = start + place.duration
        visits.append(Visit(place_id, arrival, start, departure))
        now = departure
        current = place_id
        travel_time += leg_time
        travel_cost += leg_cost
    if current != problem.end_id:
        leg_time = problem.travel_times[current, problem.end_id]
        leg_cost = problem.travel_costs[current, problem.end_id]
        travel_time += leg_time
        travel_cost += leg_cost
        now += leg_time
    return Route(
        problem.start_id,
        problem.end_id,
        tuple(visits),
        travel_time,
        sum(place_by_id[place_id].duration for place_id in order),
        travel_cost,
        now,
    )


def _objective_value(solution: Solution, objective: str) -> float:
    return (solution.evaluation.mean_satisfaction if objective == "mean"
            else solution.evaluation.min_satisfaction)


def _secondary_key(solution: Solution, objective: str):
    evaluation = solution.evaluation
    fairness = evaluation.min_satisfaction if objective == "mean" else evaluation.mean_satisfaction
    return (
        _objective_value(solution, objective),
        fairness,
        -evaluation.total_cost,
        -evaluation.travel_time,
        tuple(reversed(solution.order)),
    )


def _choose_solutions(
    solutions: Sequence[Solution],
    objective: str,
    tie_tolerance: float,
) -> tuple[Solution, tuple[Solution, ...]]:
    if not solutions:
        raise ValueError("solutions 不能为空")
    best_value = max(_objective_value(solution, objective) for solution in solutions)
    tied = tuple(
        solution for solution in solutions
        if best_value - _objective_value(solution, objective) <= tie_tolerance
    )
    representative = max(tied, key=lambda solution: _secondary_key(solution, objective))
    ordered_ties = tuple(sorted(tied, key=lambda solution: solution.order))
    return representative, ordered_ties


def _search_exhaustive(
    problem: Problem,
    *,
    objective: str,
    tie_tolerance: float,
    max_places: int,
) -> tuple[tuple[Solution, ...], int]:
    if len(problem.candidates) > max_places:
        raise ValueError(
            f"穷举入口默认最多处理 {max_places} 个候选地点，"
            "请缩小实例或显式提高 max_exhaustive_places"
        )
    solutions: list[Solution] = []
    for subset in _valid_subsets(problem):
        for order in permutations(subset):
            solution = evaluate_order(problem, order)
            if solution is not None:
                solutions.append(solution)
    return tuple(solutions), len(solutions)


def _search_route_baseline(problem: Problem, method: str) -> tuple[tuple[Solution, ...], int]:
    solutions: list[Solution] = []
    attempts = 0
    place_by_id = {place.id: place for place in problem.places}
    for subset in _valid_subsets(problem):
        attempts += 1
        selected_places = tuple(place_by_id[place_id] for place_id in subset)
        attraction_cost, dining_cost = _static_cost(problem, subset)
        transport_budget = problem.budget - attraction_cost - dining_cost
        if transport_budget < 0:
            continue
        route_result = optimize_route(
            selected_places,
            problem.start_id,
            problem.end_id,
            problem.travel_times,
            problem.travel_costs,
            start_time=problem.start_time,
            max_transport_cost=transport_budget,
            end_by=problem.end_by,
            method=method,
        )
        if route_result.route is None:
            continue
        solution = evaluate_order(problem, route_result.route.order)
        if solution is not None:
            solutions.append(solution)
    return tuple(solutions), attempts


def _recommendation_reasons(
    solution: Solution,
    route: Route,
    problem: Problem,
    objective: str,
    method: str,
) -> tuple[str, ...]:
    attraction_ids = tuple(
        place_id for place_id in solution.order
        if next(candidate.place.kind for candidate in problem.candidates
                if candidate.place.id == place_id) == "attraction"
    )
    restaurant_ids = tuple(
        place_id for place_id in solution.order
        if next(candidate.place.kind for candidate in problem.candidates
                if candidate.place.id == place_id) == "restaurant"
    )
    criterion = "平均成员满意度" if objective == "mean" else "最低成员满意度"
    return (
        f"采用 {method} 方法，按 {criterion} 优先并用统一评价器复核硬约束。",
        f"选择 {len(attraction_ids)} 个景点和 {len(restaurant_ids)} 个餐厅，满足最低数量、必去、排斥和预算约束。",
        f"平均满意度为 {solution.evaluation.mean_satisfaction:.4f}，最低成员满意度为 {solution.evaluation.min_satisfaction:.4f}。",
        f"总费用为 {solution.evaluation.total_cost} 分，其中景点 {solution.evaluation.attraction_cost} 分、餐饮 {solution.evaluation.dining_cost} 分、交通 {solution.evaluation.transport_cost} 分。",
        f"路线交通 {route.travel_time} 分钟、等待 {solution.evaluation.waiting_time} 分钟，访问顺序为 {' → '.join(solution.order)}。",
    )


def _plan_from_solution(
    solution: Solution,
    tied: Sequence[Solution],
    problem: Problem,
    *,
    method: str,
    objective: str,
    iterations: int = 0,
    archive_size: int = 0,
) -> TripPlan:
    route = _route_for_order(problem, solution.order)
    kind = {candidate.place.id: candidate.place.kind for candidate in problem.candidates}
    attractions = tuple(place_id for place_id in solution.order if kind[place_id] == "attraction")
    restaurants = tuple(place_id for place_id in solution.order if kind[place_id] == "restaurant")
    return TripPlan(
        success=True,
        method=method,
        objective=objective,
        selected_attractions=attractions,
        selected_restaurants=restaurants,
        member_satisfaction=tuple(solution.member_satisfaction),
        average_satisfaction=solution.evaluation.mean_satisfaction,
        minimum_satisfaction=solution.evaluation.min_satisfaction,
        attraction_cost=solution.evaluation.attraction_cost,
        dining_cost=solution.evaluation.dining_cost,
        transport_cost=solution.evaluation.transport_cost,
        total_cost=solution.evaluation.total_cost,
        travel_time=solution.evaluation.travel_time,
        waiting_time=solution.evaluation.waiting_time,
        stay_time=route.stay_time,
        route_end_arrival=route.end_arrival,
        visits=route.visits,
        alternatives=tuple(other.order for other in tied if other.order != solution.order),
        recommendation_reasons=_recommendation_reasons(solution, route, problem, objective, method),
        iterations=iterations,
        archive_size=archive_size,
    )


def plan_trip(
    request: TripRequest,
    *,
    method: str = "alns",
    objective: str = "mean",
    seed: int = 0,
    max_iterations: int = 200,
    time_limit: float = 5.0,
    tie_tolerance: float = 1e-12,
    max_exhaustive_places: int = 8,
) -> TripPlan:
    """统一入口：选点、路线、评价和展示输出。

    exhaustive 对小规模实例枚举地点组合及全部访问排列；greedy/2opt
    对每个可行地点组合调用既有路线算法；alns 使用冻结的原始 A 组。
    """
    if method not in _METHODS:
        raise ValueError(f"method 必须是 {sorted(_METHODS)}")
    if objective not in _OBJECTIVES:
        raise ValueError("objective 必须是 mean 或 min")
    if (isinstance(tie_tolerance, bool) or not isinstance(tie_tolerance, (int, float))
            or not isfinite(tie_tolerance) or tie_tolerance < 0):
        raise ValueError("tie_tolerance 必须是非负有限数值")
    if type(max_exhaustive_places) is not int or max_exhaustive_places < 1:
        raise ValueError("max_exhaustive_places 必须是正整数")
    problem, _ = _build_problem(request)

    if method == "alns":
        result = alns_search(
            problem,
            seed=seed,
            max_iterations=max_iterations,
            time_limit=time_limit,
        )
        if not result.archive:
            return TripPlan(False, method, objective, failure_reason=result.failure_reason or "ALNS 未找到可行方案")
        solutions = tuple(result.archive)
        representative, tied = _choose_solutions(solutions, objective, tie_tolerance)
        return _plan_from_solution(
            representative,
            tied,
            problem,
            method=method,
            objective=objective,
            iterations=result.iterations,
            archive_size=len(result.archive),
        )

    if method == "exhaustive":
        solutions, attempts = _search_exhaustive(
            problem,
            objective=objective,
            tie_tolerance=tie_tolerance,
            max_places=max_exhaustive_places,
        )
    else:
        solutions, attempts = _search_route_baseline(problem, method)

    if not solutions:
        return TripPlan(False, method, objective, failure_reason="没有找到同时满足选点、路线、时间窗和预算约束的方案")
    representative, tied = _choose_solutions(solutions, objective, tie_tolerance)
    return _plan_from_solution(
        representative,
        tied,
        problem,
        method=method,
        objective=objective,
        iterations=attempts,
        archive_size=len(tied),
    )


__all__ = ["TripRequest", "TripPlan", "plan_trip"]

