"""小规模非空地点组合穷举基线。"""

from dataclasses import dataclass
from itertools import combinations
from math import isfinite
from typing import Sequence


@dataclass(frozen=True)
class Candidate:
    id: str
    cost: int  # 最小货币单位，例如分


@dataclass(frozen=True)
class Selection:
    place_ids: tuple[str, ...]
    total_cost: int
    member_satisfaction: tuple[float, ...]
    mean_satisfaction: float
    min_satisfaction: float


def exhaustive_select(
    utility_matrix: Sequence[Sequence[float]],
    candidates: Sequence[Candidate],
    *,
    objective: str = "mean",
    budget: int | None = None,
    required: Sequence[str] = (),
    excluded: Sequence[str] = (),
    tie_tolerance: float = 1e-12,
) -> tuple[Selection, ...]:
    """返回所有与最优目标值相差不超过绝对容差的可行方案；无解返回空元组。"""
    if objective not in ("mean", "min"):
        raise ValueError("objective 必须为 mean 或 min")
    if (isinstance(tie_tolerance, bool) or not isinstance(tie_tolerance, (int, float))
            or not isfinite(tie_tolerance) or tie_tolerance < 0):
        raise ValueError("tie_tolerance 必须为非负有限数值")
    if budget is not None and (type(budget) is not int or budget < 0):
        raise ValueError("budget 必须是非负整数或 None")
    ids = tuple(c.id for c in candidates)
    if not ids or any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("候选地点ID必须非空且唯一")
    if any(type(c.cost) is not int or c.cost < 0 for c in candidates):
        raise ValueError("地点费用必须是非负整数")
    if not utility_matrix:
        raise ValueError("效用矩阵至少需要一位成员")
    for row in utility_matrix:
        if len(row) != len(ids) or any(
            isinstance(v, bool) or not isinstance(v, (int, float))
            or not isfinite(v) or not 0 <= v <= 1 for v in row
        ):
            raise ValueError("矩阵每行须与地点数一致，效用须为[0,1]内有限数值")
    required, excluded = tuple(required), tuple(excluded)
    for values in (required, excluded):
        if any(not isinstance(v, str) for v in values) or len(set(values)) != len(values) or not set(values) <= set(ids):
            raise ValueError("约束地点ID必须存在且不能重复")
    required_set, excluded_set = set(required), set(excluded)
    if required_set & excluded_set:
        return ()

    feasible = []
    for size in range(1, len(ids) + 1):
        for indices in combinations(range(len(ids)), size):
            selected = tuple(ids[i] for i in indices)
            selected_set = set(selected)
            if not required_set <= selected_set or selected_set & excluded_set:
                continue
            cost = sum(candidates[i].cost for i in indices)
            if budget is not None and cost > budget:
                continue
            scores = tuple(sum(row[i] for i in indices) / size for row in utility_matrix)
            feasible.append(Selection(selected, cost, scores, sum(scores) / len(scores), min(scores)))
    if not feasible:
        return ()
    metric = lambda result: result.mean_satisfaction if objective == "mean" else result.min_satisfaction
    best = max(map(metric, feasible))
    return tuple(result for result in feasible if best - metric(result) <= tie_tolerance)
