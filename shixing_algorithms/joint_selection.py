"""景点与餐厅的联合穷举选点，金额均用整数最小货币单位。"""
from dataclasses import dataclass
from itertools import combinations
from math import isfinite
from typing import Sequence

from .preferences import Place


@dataclass(frozen=True)
class JointCandidate:
    place: Place
    ticket_prices: tuple[int, ...] = ()  # 按效用矩阵成员行排列
    meal_price: int = 0
    diners: int = 0


@dataclass(frozen=True)
class JointSelection:
    attractions: tuple[str, ...]
    restaurants: tuple[str, ...]
    member_satisfaction: tuple[float, ...]
    mean_satisfaction: float
    min_satisfaction: float
    attraction_cost: int
    dining_cost: int
    transport_cost: int
    total_cost: int
    constraints_satisfied: bool


def joint_select(utility_matrix: Sequence[Sequence[float]], candidates: Sequence[JointCandidate], *,
                 min_attractions: int = 0, min_restaurants: int = 0,
                 budget: int | None = None, transport_cost: int = 0,
                 required: Sequence[str] = (), excluded: Sequence[str] = (),
                 objective: str = "mean", tie_tolerance: float = 1e-12) -> tuple[JointSelection, ...]:
    """返回所有容差内并列最优的可行非空组合，无可行解时返回空元组。"""
    for value in (min_attractions, min_restaurants, transport_cost):
        if type(value) is not int or value < 0:
            raise ValueError("数量和交通费用须为非负整数")
    if budget is not None and (type(budget) is not int or budget < 0):
        raise ValueError("预算须为非负整数或 None")
    if objective not in ("mean", "min"):
        raise ValueError("objective 必须为 mean 或 min")
    if (isinstance(tie_tolerance, bool) or not isinstance(tie_tolerance, (int, float))
            or not isfinite(tie_tolerance) or tie_tolerance < 0):
        raise ValueError("并列容差须为非负有限数值")
    if not utility_matrix:
        raise ValueError("至少需要一位成员")
    member_count = len(utility_matrix)
    ids = tuple(c.place.id for c in candidates)
    if any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("地点ID须非空且唯一")
    for row in utility_matrix:
        if len(row) != len(ids) or any(isinstance(v, bool) or not isinstance(v, (int, float))
                or not isfinite(v) or not 0 <= v <= 1 for v in row):
            raise ValueError("效用矩阵尺寸或数值无效")
    for c in candidates:
        if c.place.kind not in ("attraction", "restaurant"):
            raise ValueError("地点类型无效")
        if any(type(v) is not int or v < 0 for v in (*c.ticket_prices, c.meal_price, c.diners)):
            raise ValueError("费用和人数须为非负整数")
        if c.place.kind == "attraction":
            if len(c.ticket_prices) != member_count or c.meal_price or c.diners:
                raise ValueError("景点须提供每位成员票价，不能提供餐饮费用")
        elif c.ticket_prices or c.diners > member_count:
            raise ValueError("餐厅不能提供票价，用餐人数不能超过成员数")
    required, excluded = tuple(required), tuple(excluded)
    for values in (required, excluded):
        if any(not isinstance(v, str) for v in values) or len(set(values)) != len(values) or not set(values) <= set(ids):
            raise ValueError("约束地点ID须存在且不重复")
    must, avoid = set(required), set(excluded)
    if must & avoid:
        return ()

    feasible = []
    for size in range(1, len(ids) + 1):
        for indices in combinations(range(len(ids)), size):
            chosen = [candidates[i] for i in indices]
            chosen_ids = {c.place.id for c in chosen}
            if not must <= chosen_ids or chosen_ids & avoid:
                continue
            attractions = tuple(c.place.id for c in chosen if c.place.kind == "attraction")
            restaurants = tuple(c.place.id for c in chosen if c.place.kind == "restaurant")
            if len(attractions) < min_attractions or len(restaurants) < min_restaurants:
                continue
            attraction_cost = sum(sum(c.ticket_prices) for c in chosen if c.place.kind == "attraction")
            dining_cost = sum(c.meal_price * c.diners for c in chosen if c.place.kind == "restaurant")
            total = attraction_cost + dining_cost + transport_cost
            if budget is not None and total > budget:
                continue
            scores = tuple(sum(row[i] for i in indices) / size for row in utility_matrix)
            feasible.append(JointSelection(attractions, restaurants, scores, sum(scores) / member_count,
                                           min(scores), attraction_cost, dining_cost, transport_cost, total, True))
    if not feasible:
        return ()
    metric = lambda r: r.mean_satisfaction if objective == "mean" else r.min_satisfaction
    best = max(map(metric, feasible))
    return tuple(r for r in feasible if best - metric(r) <= tie_tolerance)
