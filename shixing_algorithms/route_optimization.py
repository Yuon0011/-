"""固定地点集合的路线排序；时间为整数分钟，费用为整数最小货币单位。"""
from dataclasses import dataclass
from itertools import permutations
from typing import Mapping, Sequence


@dataclass(frozen=True)
class RoutePlace:
    id: str
    kind: str
    duration: int
    opens: int
    closes: int


@dataclass(frozen=True)
class Visit:
    place_id: str
    arrival: int
    start: int
    departure: int


@dataclass(frozen=True)
class Route:
    start_id: str
    end_id: str
    visits: tuple[Visit, ...]
    travel_time: int
    stay_time: int
    travel_cost: int
    end_arrival: int

    @property
    def order(self) -> tuple[str, ...]:
        return tuple(visit.place_id for visit in self.visits)


@dataclass(frozen=True)
class RouteResult:
    route: Route | None
    failure_reason: str | None = None


def _validate(places, start_id, end_id, times, costs, start_time, max_cost, end_by):
    if any(not isinstance(i, str) or not i.strip() for i in (start_id, end_id)):
        raise ValueError("起终点ID必须是非空字符串")
    for value in (start_time, max_cost, end_by):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("时间和费用上限须为非负整数")
    if start_time is None:
        raise ValueError("出发时间不能为空")
    ids = [p.id for p in places]
    if any(not isinstance(i, str) or not i.strip() for i in ids) or len(ids) != len(set(ids)):
        raise ValueError("地点ID须非空且唯一")
    if start_id in ids or end_id in ids:
        raise ValueError("已选地点不能与起点或终点重复")
    for p in places:
        if p.kind not in ("attraction", "restaurant"):
            raise ValueError("地点类型必须为 attraction 或 restaurant")
        if any(type(v) is not int or v < 0 for v in (p.duration, p.opens, p.closes)) or p.opens > p.closes:
            raise ValueError("停留时间与开放时间须为有效非负整数")
    nodes = set(ids) | {start_id, end_id}
    for matrix in (times, costs):
        for a in nodes:
            for b in nodes:
                if a == b:
                    continue
                value = matrix.get((a, b))
                if type(value) is not int or value < 0:
                    raise ValueError(f"交通矩阵缺少或包含无效边: {a} -> {b}")


def _edge(matrix, a, b):
    return 0 if a == b else matrix[a, b]


def _evaluate(order, start_id, end_id, times, costs, start_time, max_cost, end_by):
    now, current, travel, cost = start_time, start_id, 0, 0
    visits = []
    for p in order:
        leg = _edge(times, current, p.id)
        travel += leg
        cost += _edge(costs, current, p.id)
        arrival = now + leg
        begin = max(arrival, p.opens)
        now = begin + p.duration
        if now > p.closes:
            return None
        visits.append(Visit(p.id, arrival, begin, now))
        current = p.id
    leg = _edge(times, current, end_id)
    travel += leg
    cost += _edge(costs, current, end_id)
    now += leg
    if (max_cost is not None and cost > max_cost) or (end_by is not None and now > end_by):
        return None
    return Route(start_id, end_id, tuple(visits), travel, sum(p.duration for p in order), cost, now)


def optimize_route(places: Sequence[RoutePlace], start_id: str, end_id: str,
                   travel_times: Mapping[tuple[str, str], int],
                   travel_costs: Mapping[tuple[str, str], int], *, start_time: int = 0,
                   max_transport_cost: int | None = None, end_by: int | None = None,
                   method: str = "exhaustive") -> RouteResult:
    """按交通时间最小化；贪心按最近可及时完成地点构造，2-opt 从贪心解出发。"""
    if method not in ("exhaustive", "greedy", "2opt"):
        raise ValueError("method 必须是 exhaustive、greedy 或 2opt")
    places = tuple(places)
    _validate(places, start_id, end_id, travel_times, travel_costs, start_time, max_transport_cost, end_by)

    def evaluate(order):
        return _evaluate(order, start_id, end_id, travel_times, travel_costs, start_time, max_transport_cost, end_by)

    if method == "exhaustive":
        best = None
        for order in permutations(places):
            route = evaluate(order)
            if route is not None and (best is None or route.travel_time < best.travel_time):
                best = route
        if best is None:
            return RouteResult(None, "穷举所有访问顺序后，没有同时满足营业时间、交通费用上限和终点截止时间的路线")
        return RouteResult(best)

    remaining = list(places)
    order = []
    now, current = start_time, start_id
    while remaining:
        available = [p for p in remaining if max(now + _edge(travel_times, current, p.id), p.opens) + p.duration <= p.closes]
        if not available:
            return RouteResult(None, "贪心构造无法继续：剩余地点均无法在关闭前完成；其他顺序可能可行")
        p = min(available, key=lambda item: (_edge(travel_times, current, item.id), item.id))
        now = max(now + _edge(travel_times, current, p.id), p.opens) + p.duration
        current = p.id
        order.append(p)
        remaining.remove(p)
    route = evaluate(order)
    if route is None:
        return RouteResult(None, "贪心路线未满足交通费用上限或终点截止时间；其他顺序可能可行")
    if method == "greedy":
        return RouteResult(route)

    while True:
        best, best_order = route, None
        for i in range(len(order)):
            for j in range(i + 1, len(order)):
                candidate = order[:i] + list(reversed(order[i:j + 1])) + order[j + 1:]
                result = evaluate(candidate)
                if result is not None and result.travel_time < best.travel_time:
                    best, best_order = result, candidate
        if best_order is None:
            return RouteResult(route)
        order, route = best_order, best
