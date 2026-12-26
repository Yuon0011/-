"""可行性必要条件预检与结构化无解诊断。

本模块只使用 ``Problem`` 的公开数据属性，不调用搜索算子。预检通过时返回
``UNKNOWN``，表示没有被必要条件证明为无解；它不会把“尚未证明无解”误报成
``FEASIBLE``。所有金额使用分，时间使用分钟。
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from math import inf, isfinite
from typing import Any, Mapping, Sequence


FEASIBLE = "FEASIBLE"
PROVEN_INFEASIBLE = "PROVEN_INFEASIBLE"
SEARCH_TIMEOUT = "SEARCH_TIMEOUT"
UNKNOWN = "UNKNOWN"
INVALID_INPUT = "INVALID_INPUT"


@dataclass(frozen=True)
class FeasibilityDiagnostic:
    """可序列化的预检结果。``lower_bound``/``available``可为空。"""

    status: str
    reason_code: str
    message: str
    constraint: str | None = None
    lower_bound: int | None = None
    available: int | None = None
    deficit: int | None = None
    affected_places: tuple[str, ...] = ()
    suggestions: tuple[str, ...] = ()
    search_skipped: bool = False

    def as_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["affected_places"] = list(self.affected_places)
        value["suggestions"] = list(self.suggestions)
        return value


def _diagnostic(**kwargs: Any) -> FeasibilityDiagnostic:
    return FeasibilityDiagnostic(**kwargs)


def _invalid(message: str, reason: str = "INVALID_INPUT") -> FeasibilityDiagnostic:
    return _diagnostic(
        status=INVALID_INPUT,
        reason_code=reason,
        message=message,
        suggestions=("请检查地点、约束、营业时间和交通矩阵字段。",),
    )


def _problem_data(problem: Any):
    """提取并做不改变问题语义的基本结构检查。"""
    try:
        candidates = tuple(problem.candidates)
        places = tuple(problem.places)
        members = len(problem.utility_matrix)
        required = tuple(problem.required)
        excluded = tuple(problem.excluded)
        budget = problem.budget
        start_time = problem.start_time
        end_by = problem.end_by
        min_attractions = problem.min_attractions
        min_restaurants = problem.min_restaurants
        start_id = problem.start_id
        end_id = problem.end_id
        times = problem.travel_times
        costs = problem.travel_costs
    except (AttributeError, TypeError) as exc:
        raise ValueError(f"问题结构不完整: {exc}") from exc
    ids = [c.place.id for c in candidates]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("候选地点ID须非空且唯一")
    if len(places) != len(ids) or {p.id for p in places} != set(ids):
        raise ValueError("路线地点与候选地点不一致")
    if members < 1 or any(len(row) != len(ids) for row in problem.utility_matrix):
        raise ValueError("效用矩阵尺寸错误")
    if type(budget) is not int or budget < 0:
        raise ValueError("预算必须是非负整数分")
    if type(start_time) is not int or start_time < 0:
        raise ValueError("出发时间必须是非负整数分钟")
    if end_by is not None and (type(end_by) is not int or end_by < start_time):
        raise ValueError("结束时间必须不早于出发时间")
    if any(type(x) is not int or x < 0 for x in (min_attractions, min_restaurants)):
        raise ValueError("最低地点数量必须是非负整数")
    if not isinstance(times, Mapping) or not isinstance(costs, Mapping):
        raise ValueError("交通时间和费用矩阵必须是映射")
    node_ids = set(ids) | {start_id, end_id}
    for matrix, label in ((times, "交通时间"), (costs, "交通费用")):
        for a in node_ids:
            for b in node_ids:
                if a == b:
                    continue
                value = matrix.get((a, b))
                if type(value) is not int or value < 0:
                    raise ValueError(f"{label}矩阵缺少有效边 {a}->{b}")
    return (candidates, places, ids, required, excluded, budget, start_time, end_by,
            min_attractions, min_restaurants, start_id, end_id, times, costs, members)


def _candidate_cost(candidate: Any) -> int:
    if candidate.place.kind == "attraction":
        return sum(candidate.ticket_prices)
    return candidate.meal_price * candidate.diners


def _shortest_edge_time(start: str, nodes: Sequence[str], times: Mapping[tuple[str, str], int]) -> int | None:
    """返回完整有向矩阵上的最短到达时间下界（Floyd-Warshall）。"""
    distance = {node: inf for node in nodes}
    distance[start] = 0
    # 只需要从 start 出发的最短路；使用 Bellman-Ford 形式避免假设对称矩阵。
    for _ in range(max(0, len(nodes) - 1)):
        changed = False
        for a in nodes:
            if distance[a] == inf:
                continue
            for b in nodes:
                if a == b:
                    continue
                candidate = distance[a] + times[(a, b)]
                if candidate < distance[b]:
                    distance[b] = candidate
                    changed = True
        if not changed:
            break
    return None if distance[start] == inf else int(distance[start])


def _shortest_to(start: str, target: str, nodes: Sequence[str], times: Mapping[tuple[str, str], int]) -> int | None:
    if start == target:
        return 0
    distance = {node: inf for node in nodes}
    distance[start] = 0
    for _ in range(max(0, len(nodes) - 1)):
        changed = False
        for a in nodes:
            if distance[a] == inf:
                continue
            for b in nodes:
                if a == b:
                    continue
                value = distance[a] + times[(a, b)]
                if value < distance[b]:
                    distance[b] = value
                    changed = True
        if not changed:
            break
    return None if distance[target] == inf else int(distance[target])


def precheck(problem: Any) -> FeasibilityDiagnostic:
    """执行安全必要条件检查，返回结构化诊断。

    每个 ``PROVEN_INFEASIBLE`` 分支都使用必要条件或不可满足的计数条件，
    因而不会因为启发式高估成本/时间而错误拒绝可行方案。
    """
    try:
        (candidates, places, ids, required, excluded, budget, start_time, end_by,
         min_attractions, min_restaurants, start_id, end_id, times, _costs, _members) = _problem_data(problem)
    except ValueError as exc:
        return _invalid(str(exc))

    id_set = set(ids)
    required_set = set(required)
    excluded_set = set(excluded)
    conflict = sorted(required_set & excluded_set)
    if conflict:
        return _diagnostic(
            status=PROVEN_INFEASIBLE,
            reason_code="REQUIRED_EXCLUDED_CONFLICT",
            message="地点同时被设置为必去和排斥，约束不可满足。",
            constraint="required ∩ excluded = ∅",
            affected_places=tuple(conflict),
            suggestions=("从必去或排斥列表中移除冲突地点。",),
            search_skipped=True,
        )
    missing = sorted(required_set - id_set)
    if missing:
        return _invalid(
            "必去地点不在候选清单中：" + ", ".join(missing),
            "REQUIRED_PLACE_NOT_FOUND",
        )

    candidate_by_id = {candidate.place.id: candidate for candidate in candidates}
    place_by_id = {place.id: place for place in places}
    for candidate in candidates:
        if candidate.place.kind not in ("attraction", "restaurant"):
            return _invalid(f"地点 {candidate.place.id} 类型无效", "INVALID_PLACE_KIND")

    required_attractions = sum(candidate_by_id[x].place.kind == "attraction" for x in required_set)
    required_restaurants = sum(candidate_by_id[x].place.kind == "restaurant" for x in required_set)
    usable = [c for c in candidates if c.place.id not in excluded_set]
    available_attractions = [c for c in usable if c.place.kind == "attraction"]
    available_restaurants = [c for c in usable if c.place.kind == "restaurant"]
    if len(available_attractions) < min_attractions or len(available_restaurants) < min_restaurants:
        attraction_deficit = max(0, min_attractions - len(available_attractions))
        restaurant_deficit = max(0, min_restaurants - len(available_restaurants))
        relevant_available = (len(available_attractions) if attraction_deficit
                              else len(available_restaurants))
        return _diagnostic(
            status=PROVEN_INFEASIBLE,
            reason_code="INSUFFICIENT_CANDIDATES",
            message="排除约束后可用的景点或餐厅数量不足。",
            constraint="available_count ≥ minimum_count",
            lower_bound=max(min_attractions, min_restaurants),
            available=relevant_available,
            deficit=max(attraction_deficit, restaurant_deficit),
            affected_places=tuple(sorted(excluded_set)),
            suggestions=("减少最低景点/餐厅数量，或取消部分排斥地点。",),
            search_skipped=True,
        )

    extra_attractions = max(0, min_attractions - required_attractions)
    extra_restaurants = max(0, min_restaurants - required_restaurants)
    extras = [c for c in usable if c.place.id not in required_set]
    extra_a = sorted((c for c in extras if c.place.kind == "attraction"), key=_candidate_cost)
    extra_r = sorted((c for c in extras if c.place.kind == "restaurant"), key=_candidate_cost)
    if len(extra_a) < extra_attractions or len(extra_r) < extra_restaurants:
        attraction_deficit = max(0, extra_attractions - len(extra_a))
        restaurant_deficit = max(0, extra_restaurants - len(extra_r))
        relevant_available = len(extra_a) if attraction_deficit else len(extra_r)
        return _diagnostic(
            status=PROVEN_INFEASIBLE,
            reason_code="INSUFFICIENT_CANDIDATES",
            message="扣除已经满足最低数量的必去地点后，额外地点数量不足。",
            constraint="extra_available_count ≥ extra_required_count",
            lower_bound=max(extra_attractions, extra_restaurants),
            available=relevant_available,
            deficit=max(attraction_deficit, restaurant_deficit),
            affected_places=tuple(sorted(required_set)),
            suggestions=("补充候选地点，或降低对应类型的最低数量。",),
            search_skipped=True,
        )

    required_candidates = [candidate_by_id[x] for x in required_set]
    chosen_extras = extra_a[:extra_attractions] + extra_r[:extra_restaurants]
    cost_lower_bound = sum(_candidate_cost(c) for c in required_candidates + chosen_extras)
    if cost_lower_bound > budget:
        return _diagnostic(
            status=PROVEN_INFEASIBLE,
            reason_code="BUDGET_LOWER_BOUND_EXCEEDED",
            message=f"必要地点和最低数量要求的最低费用为 {cost_lower_bound} 分，超过预算 {budget} 分。",
            constraint="mandatory_cost_lower_bound ≤ budget",
            lower_bound=cost_lower_bound,
            available=budget,
            deficit=cost_lower_bound - budget,
            affected_places=tuple(sorted(required_set | {c.place.id for c in chosen_extras})),
            suggestions=(f"至少增加 {cost_lower_bound - budget} 分预算；该差额不保证一定存在可行路线。",),
            search_skipped=True,
        )

    # 时间下界必须独立于费用下界取最小值；费用最便宜的地点可能停留更久，
    # 复用 ``chosen_extras`` 会把两个不同优化问题错误地绑定在一起并高估时间。
    duration_extras = sorted(extras, key=lambda c: place_by_id[c.place.id].duration)
    duration_a = sorted(
        (c for c in duration_extras if c.place.kind == "attraction"),
        key=lambda c: place_by_id[c.place.id].duration,
    )[:extra_attractions]
    duration_r = sorted(
        (c for c in duration_extras if c.place.kind == "restaurant"),
        key=lambda c: place_by_id[c.place.id].duration,
    )[:extra_restaurants]
    duration_places = duration_a + duration_r
    duration_lower_bound = sum(place_by_id[x].duration for x in required_set)
    duration_lower_bound += sum(place_by_id[c.place.id].duration for c in duration_places)
    visit_count = len(required_set) + len(duration_places)
    nodes = tuple(dict.fromkeys([start_id, end_id, *ids]))
    edge_values = [times[(a, b)] for a in nodes for b in nodes if a != b]
    if not edge_values:
        return _invalid("交通时间矩阵没有可用的非自环边", "INVALID_TRAVEL_MATRIX")
    traffic_lower_bound = min(edge_values) * (visit_count + 1)
    total_time_lower_bound = duration_lower_bound + traffic_lower_bound
    if end_by is not None:
        available_window = end_by - start_time
        if total_time_lower_bound > available_window:
            return _diagnostic(
                status=PROVEN_INFEASIBLE,
                reason_code="TIME_LOWER_BOUND_EXCEEDED",
                message=f"必要停留和交通时间下界为 {total_time_lower_bound} 分钟，超过可用窗口 {available_window} 分钟。",
                constraint="duration_lower_bound + traffic_lower_bound ≤ end_by - start_time",
                lower_bound=total_time_lower_bound,
                available=available_window,
                deficit=total_time_lower_bound - available_window,
                affected_places=tuple(sorted(required_set | {c.place.id for c in duration_places})),
                suggestions=(f"至少增加 {total_time_lower_bound - available_window} 分钟时间；该差额不保证一定存在可行路线。",),
                search_skipped=True,
            )

    # 用忽略停留时间的最短路作为单个必去地点的最早可能到达时刻，
    # 比直接边更安全（允许非对称矩阵中的中转捷径）。
    for place_id in required_set:
        shortest = _shortest_to(start_id, place_id, nodes, times)
        place = place_by_id[place_id]
        if shortest is None or start_time + shortest + place.duration > place.closes:
            return _diagnostic(
                status=PROVEN_INFEASIBLE,
                reason_code="UNREACHABLE_TIME_WINDOW",
                message=f"必去地点 {place_id} 即使按最早到达下界也无法在营业时间内完成。",
                constraint="earliest_arrival + duration ≤ closes",
                lower_bound=(start_time + shortest + place.duration) if shortest is not None else None,
                available=place.closes,
                deficit=((start_time + shortest + place.duration) - place.closes) if shortest is not None else None,
                affected_places=(place_id,),
                suggestions=(f"调整 {place_id} 的营业时间或取消其必去约束。",),
                search_skipped=True,
            )
        if end_by is not None and start_time + shortest > end_by:
            return _diagnostic(
                status=PROVEN_INFEASIBLE,
                reason_code="UNREACHABLE_TIME_WINDOW",
                message=f"必去地点 {place_id} 的最早到达时间已经超过行程截止时间。",
                constraint="earliest_arrival ≤ end_by",
                lower_bound=start_time + shortest,
                available=end_by,
                deficit=start_time + shortest - end_by,
                affected_places=(place_id,),
                suggestions=("延后截止时间或取消该必去地点。",),
                search_skipped=True,
            )

    return _diagnostic(
        status=UNKNOWN,
        reason_code="PRECHECK_PASSED",
        message="必要条件预检未证明无解，将交由选点和路线搜索继续判断。",
        constraint="necessary_conditions",
        suggestions=(),
        search_skipped=False,
    )


__all__ = [
    "FEASIBLE", "PROVEN_INFEASIBLE", "SEARCH_TIMEOUT", "UNKNOWN", "INVALID_INPUT",
    "FeasibilityDiagnostic", "precheck",
]
