"""统一评价选点和路线结果；交通费用以实际路线矩阵为准。"""
from dataclasses import dataclass
from math import isfinite
from typing import Mapping, Sequence

from .joint_selection import JointSelection
from .route_optimization import RoutePlace, RouteResult


@dataclass(frozen=True)
class Evaluation:
    mean_satisfaction: float
    min_satisfaction: float
    travel_time: int
    waiting_time: int
    attraction_cost: int
    dining_cost: int
    transport_cost: int
    total_cost: int


@dataclass(frozen=True)
class EvaluationResult:
    evaluation: Evaluation | None
    failure_reasons: tuple[str, ...]


def evaluate_plan(selection: JointSelection, route_result: RouteResult,
                  places: Sequence[RoutePlace],
                  travel_times: Mapping[tuple[str, str], int],
                  travel_costs: Mapping[tuple[str, str], int], *, start_time: int = 0,
                  budget: int | None = None, max_transport_cost: int | None = None,
                  end_by: int | None = None, min_attractions: int = 0,
                  min_restaurants: int = 0, required: Sequence[str] = (),
                  excluded: Sequence[str] = ()) -> EvaluationResult:
    """重新检查路线与指定硬约束；非法参数抛出 ValueError。"""
    for value in (start_time, budget, max_transport_cost, end_by, min_attractions, min_restaurants):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("时间、费用与数量须为非负整数")
    if start_time is None or min_attractions is None or min_restaurants is None:
        raise ValueError("出发时间和最少数量不能为空")
    ids = selection.attractions + selection.restaurants
    if (not ids or any(not isinstance(i, str) or not i.strip() for i in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("选点ID必须非空且唯一")
    for values in (required, excluded):
        if any(not isinstance(i, str) or not i.strip() for i in values) or len(set(values)) != len(values):
            raise ValueError("约束ID必须非空且不重复")
    if any(type(v) is not int or v < 0 for v in (selection.attraction_cost, selection.dining_cost)):
        raise ValueError("景点和餐饮费用必须是非负整数分")
    scores = selection.member_satisfaction
    if not scores or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v)
                         or not 0 <= v <= 1 for v in scores):
        raise ValueError("成员满意度必须为[0,1]内的有限数")
    place_map = {p.id: p for p in places}
    if len(place_map) != len(places) or set(place_map) != set(ids):
        raise ValueError("地点信息必须与选点ID一一对应")
    for p in places:
        if (p.kind not in ("attraction", "restaurant") or
                any(type(v) is not int or v < 0 for v in (p.duration, p.opens, p.closes)) or p.opens > p.closes):
            raise ValueError("地点类型、停留时间或开放时间无效")
    reasons = []
    if any(place_map[i].kind != "attraction" for i in selection.attractions) or any(
            place_map[i].kind != "restaurant" for i in selection.restaurants):
        reasons.append("选点类型与地点信息不一致")
    if not selection.constraints_satisfied:
        reasons.append("选点结果报告未满足约束")
    if len(selection.attractions) < min_attractions:
        reasons.append("景点数量不足")
    if len(selection.restaurants) < min_restaurants:
        reasons.append("餐厅数量不足")
    if not set(required) <= set(ids):
        reasons.append("缺少必去地点")
    if set(excluded) & set(ids):
        reasons.append("包含排斥地点")
    route = route_result.route
    if route is None:
        reasons.append("路线不可用：" + (route_result.failure_reason or "未提供失败原因"))
        return EvaluationResult(None, tuple(reasons))
    if len(route.order) != len(ids) or set(route.order) != set(ids):
        reasons.append("路线访问地点与选点不一致")
        return EvaluationResult(None, tuple(reasons))
    if route.start_id in ids or route.end_id in ids:
        reasons.append("路线起终点与访问地点重复")
    now, current, travel, cost, waiting = start_time, route.start_id, 0, 0, 0
    for visit in route.visits:
        p = place_map[visit.place_id]
        edge = (current, p.id)
        t, c = travel_times.get(edge), travel_costs.get(edge)
        if type(t) is not int or t < 0 or type(c) is not int or c < 0:
            raise ValueError(f"交通矩阵缺少或包含无效边: {edge}")
        arrival = now + t
        begin = max(arrival, p.opens)
        departure = begin + p.duration
        if (visit.arrival, visit.start, visit.departure) != (arrival, begin, departure):
            reasons.append(f"地点 {p.id} 的路线时间与交通矩阵或开放时间不一致")
        if departure > p.closes:
            reasons.append(f"地点 {p.id} 未能在关闭前完成停留")
        travel += t
        cost += c
        waiting += begin - arrival
        now, current = departure, p.id
    if current == route.end_id:
        t, c = 0, 0
    else:
        edge = (current, route.end_id)
        t, c = travel_times.get(edge), travel_costs.get(edge)
        if type(t) is not int or t < 0 or type(c) is not int or c < 0:
            raise ValueError(f"交通矩阵缺少或包含无效边: {edge}")
    travel += t
    cost += c
    now += t
    if (route.travel_time, route.travel_cost, route.stay_time, route.end_arrival) != (
            travel, cost, sum(p.duration for p in places), now):
        reasons.append("路线汇总时间或费用与重新计算结果不一致")
    total = selection.attraction_cost + selection.dining_cost + cost
    if budget is not None and total > budget:
        reasons.append("实际总消费超过预算")
    if max_transport_cost is not None and cost > max_transport_cost:
        reasons.append("实际交通费用超过上限")
    if end_by is not None and now > end_by:
        reasons.append("抵达终点超过截止时间")
    if reasons:
        return EvaluationResult(None, tuple(reasons))
    return EvaluationResult(Evaluation(sum(scores) / len(scores), min(scores), travel, waiting,
                                       selection.attraction_cost, selection.dining_cost, cost, total), ())


def dominates(a: Evaluation, b: Evaluation) -> bool:
    """满意度越大越好，时间和费用越小越好；所有指标不差且至少一项更好。"""
    av = (a.mean_satisfaction, a.min_satisfaction, -a.travel_time, -a.waiting_time,
          -a.attraction_cost, -a.dining_cost, -a.transport_cost, -a.total_cost)
    bv = (b.mean_satisfaction, b.min_satisfaction, -b.travel_time, -b.waiting_time,
          -b.attraction_cost, -b.dining_cost, -b.transport_cost, -b.total_cost)
    return all(x >= y for x, y in zip(av, bv)) and any(x > y for x, y in zip(av, bv))


def pareto_front(evaluations: Sequence[Evaluation]) -> tuple[Evaluation, ...]:
    """保留所有未被其他方案支配的评价，包括相同指标的并列项。"""
    return tuple(item for i, item in enumerate(evaluations)
                 if not any(i != j and dominates(other, item) for j, other in enumerate(evaluations)))
