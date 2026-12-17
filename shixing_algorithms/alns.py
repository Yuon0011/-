"""小规模多人行程 ALNS；所有候选路线通过统一评价器复核。"""
from dataclasses import dataclass
from itertools import permutations
from math import exp, isfinite
from random import Random
from time import monotonic
from typing import Mapping, Sequence

from .evaluator import Evaluation, evaluate_plan, dominates
from .joint_selection import JointCandidate, JointSelection
from .route_optimization import Route, RoutePlace, RouteResult, Visit


@dataclass(frozen=True)
class Problem:
    candidates: Sequence[JointCandidate]
    places: Sequence[RoutePlace]
    utility_matrix: Sequence[Sequence[float]]
    start_id: str
    end_id: str
    travel_times: Mapping[tuple[str, str], int]
    travel_costs: Mapping[tuple[str, str], int]
    budget: int
    start_time: int = 0
    end_by: int | None = None
    min_attractions: int = 1
    min_restaurants: int = 1
    required: tuple[str, ...] = ()
    excluded: tuple[str, ...] = ()


@dataclass(frozen=True)
class Solution:
    order: tuple[str, ...]
    evaluation: Evaluation
    member_satisfaction: tuple[float, ...]


@dataclass(frozen=True)
class OperatorStats:
    uses: int
    score: float
    weight: float


@dataclass(frozen=True)
class SearchResult:
    archive: tuple[Solution, ...]
    iterations: int
    feasible_proposals: int
    elapsed_seconds: float
    operators: dict[str, OperatorStats]
    failure_reason: str | None


def _validate(p: Problem):
    ids = [c.place.id for c in p.candidates]
    if not ids or any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("候选地点ID须非空且唯一")
    if not p.utility_matrix or any(len(row) != len(ids) for row in p.utility_matrix):
        raise ValueError("效用矩阵尺寸错误")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) or not 0 <= v <= 1 for row in p.utility_matrix for v in row):
        raise ValueError("效用须为[0,1]内有限数")
    if len(p.places) != len(ids) or {x.id for x in p.places} != set(ids):
        raise ValueError("路线地点须与候选地点一一对应")
    pm = {x.id: x for x in p.places}
    for c in p.candidates:
        q = pm[c.place.id]
        if c.place.kind not in ("attraction", "restaurant") or c.place.kind != q.kind:
            raise ValueError("地点类型不一致")
        if any(type(v) is not int or v < 0 for v in (q.duration, q.opens, q.closes, *c.ticket_prices, c.meal_price, c.diners)) or q.opens > q.closes:
            raise ValueError("地点时间、费用或人数无效")
        if c.place.kind == "attraction" and (len(c.ticket_prices) != len(p.utility_matrix) or c.meal_price or c.diners):
            raise ValueError("景点票价须对应每位成员")
        if c.place.kind == "restaurant" and (c.ticket_prices or c.diners > len(p.utility_matrix)):
            raise ValueError("餐厅费用或用餐人数无效")
    if any(type(v) is not int or v < 0 for v in (p.budget, p.start_time, p.min_attractions, p.min_restaurants)) or (p.end_by is not None and (type(p.end_by) is not int or p.end_by < 0)):
        raise ValueError("预算、时间及数量须为非负整数")
    if any(not isinstance(v, str) or not v.strip() for v in (p.start_id, p.end_id)) or p.start_id in ids or p.end_id in ids:
        raise ValueError("起终点ID无效或与候选地点重复")
    for group in (p.required, p.excluded):
        if len(set(group)) != len(group) or not set(group) <= set(ids):
            raise ValueError("必去和排斥地点须存在且不重复")
    nodes = set(ids) | {p.start_id, p.end_id}
    for matrix in (p.travel_times, p.travel_costs):
        for a in nodes:
            for b in nodes:
                if a != b and (type(matrix.get((a, b))) is not int or matrix[a, b] < 0):
                    raise ValueError(f"交通矩阵缺失或无效: {a} -> {b}")


def evaluate_order(p: Problem, order: Sequence[str]) -> Solution | None:
    """评价指定访问顺序；调用者须先保证 Problem 已通过验证。"""
    order = tuple(order)
    ids = [c.place.id for c in p.candidates]
    if not order or len(set(order)) != len(order) or not set(order) <= set(ids):
        return None
    selected = set(order)
    if not set(p.required) <= selected or selected & set(p.excluded):
        return None
    cm = {c.place.id: c for c in p.candidates}
    pm = {x.id: x for x in p.places}
    attractions = tuple(i for i in order if cm[i].place.kind == "attraction")
    restaurants = tuple(i for i in order if cm[i].place.kind == "restaurant")
    if len(attractions) < p.min_attractions or len(restaurants) < p.min_restaurants:
        return None
    indices = [ids.index(i) for i in order]
    scores = tuple(sum(row[i] for i in indices) / len(order) for row in p.utility_matrix)
    ac = sum(sum(cm[i].ticket_prices) for i in attractions)
    dc = sum(cm[i].meal_price * cm[i].diners for i in restaurants)
    selection = JointSelection(attractions, restaurants, scores, sum(scores) / len(scores), min(scores), ac, dc, 0, ac + dc, True)
    now, prev, tt, tc = p.start_time, p.start_id, 0, 0
    visits = []
    for i in order:
        t, c = p.travel_times[prev, i], p.travel_costs[prev, i]
        arrive = now + t
        begin = max(arrive, pm[i].opens)
        now = begin + pm[i].duration
        visits.append(Visit(i, arrive, begin, now))
        tt += t
        tc += c
        prev = i
    if prev != p.end_id:
        tt += p.travel_times[prev, p.end_id]
        tc += p.travel_costs[prev, p.end_id]
        now += p.travel_times[prev, p.end_id]
    route = Route(p.start_id, p.end_id, tuple(visits), tt, sum(pm[i].duration for i in order), tc, now)
    result = evaluate_plan(selection, RouteResult(route), [pm[i] for i in order], p.travel_times, p.travel_costs,
                           start_time=p.start_time, budget=p.budget, end_by=p.end_by,
                           min_attractions=p.min_attractions, min_restaurants=p.min_restaurants,
                           required=p.required, excluded=p.excluded)
    return None if result.evaluation is None else Solution(order, result.evaluation, scores)


def _projection(e):
    # evaluator 的八维比较投影到本阶段的五项指标。
    return Evaluation(e.mean_satisfaction, e.min_satisfaction, e.travel_time, e.waiting_time, 0, 0, 0, e.total_cost)


def _vector(e, scales):
    return (e.mean_satisfaction, e.min_satisfaction, e.travel_time / scales[0],
            e.waiting_time / scales[1], e.total_cost / scales[2])


def _score(e, scales):
    v = _vector(e, scales)
    return (v[0] + v[1] - v[2] - v[3] - v[4]) / 5


def update_archive(archive: Sequence[Solution], candidate: Solution, *, capacity: int,
                   scales: tuple[float, float, float], similarity: float = 0.0) -> tuple[Solution, ...]:
    """保留五目标非支配解；近似相同时先保留已有解，容量超限删除最拥挤解。"""
    if type(capacity) is not int or capacity < 1 or len(scales) != 3 or any(not isfinite(s) or s <= 0 for s in scales) or not isfinite(similarity) or similarity < 0:
        raise ValueError("档案容量、尺度或相似阈值无效")
    proj = _projection(candidate.evaluation)
    if any(dominates(_projection(s.evaluation), proj) for s in archive):
        return tuple(archive)
    kept = [s for s in archive if not dominates(proj, _projection(s.evaluation))]
    cv = _vector(candidate.evaluation, scales)
    if any(max(abs(a - b) for a, b in zip(cv, _vector(s.evaluation, scales))) <= similarity for s in kept):
        return tuple(kept)
    kept.append(candidate)
    if len(kept) > capacity:
        vectors = [_vector(s.evaluation, scales) for s in kept]
        distances = [min(sum((a-b)**2 for a, b in zip(v, w)) for j, w in enumerate(vectors) if i != j)
                     for i, v in enumerate(vectors)]
        kept.pop(min(range(len(kept)), key=lambda i: (distances[i], i)))
    return tuple(kept)


def search(p: Problem, *, seed: int = 0, max_iterations: int = 200, time_limit: float = 5.0,
           archive_capacity: int = 30, similarity: float = 0.0, regret_k: int = 2,
           initial_order: Sequence[str] | None = None) -> SearchResult:
    _validate(p)
    if type(max_iterations) is not int or max_iterations < 0 or type(regret_k) is not int or regret_k < 2:
        raise ValueError("迭代次数须非负，regret_k 至少为2")
    if isinstance(time_limit, bool) or not isinstance(time_limit, (int, float)) or not isfinite(time_limit) or time_limit <= 0:
        raise ValueError("时间上限须为正有限数")
    if type(archive_capacity) is not int or archive_capacity < 1 or not isfinite(similarity) or similarity < 0:
        raise ValueError("档案参数无效")
    start = monotonic()
    deadline = start + time_limit
    rng = Random(seed)
    ids = [c.place.id for c in p.candidates if c.place.id not in p.excluded]
    cm = {c.place.id: c for c in p.candidates}
    max_t = max(p.travel_times.values(), default=0)
    max_open = max((q.opens for q in p.places), default=0)
    scales = (max(1, (len(ids) + 1) * max_t), max(1, max_open), max(1, p.budget))
    stats = {name: [0, 0.0, 1.0] for name in ("random_removal", "worst_removal", "greedy_insertion", "regret_insertion")}
    def finish(archive, iterations, feasible, reason=None):
        return SearchResult(tuple(archive), iterations, feasible, monotonic() - start,
                            {k: OperatorStats(*v) for k, v in stats.items()}, reason)
    if set(p.required) & set(p.excluded):
        return finish((), 0, 0, "必去和排斥地点冲突")
    current = None
    if initial_order is not None:
        current = evaluate_order(p, initial_order)
        if current is None:
            return finish((), 0, 0, "指定初始路线不可行")
    else:
        for size in range(max(1, len(p.required), p.min_attractions + p.min_restaurants), len(ids) + 1):
            for order in permutations(ids, size):
                if monotonic() >= deadline:
                    return finish((), 0, 0, "初始解搜索达到时间上限，不能断言无解")
                current = evaluate_order(p, order)
                if current is not None:
                    break
            if current is not None:
                break
        if current is None:
            return finish((), 0, 0, "穷举初始路线后无可行解")
    archive = update_archive((), current, capacity=archive_capacity, scales=scales, similarity=similarity)
    iterations, feasible = 0, 0
    temperature = 0.1
    for iteration in range(max_iterations):
        if monotonic() >= deadline:
            break
        destroy = rng.choices(("random_removal", "worst_removal"), weights=[stats[x][2] for x in ("random_removal", "worst_removal")])[0]
        repair = rng.choices(("greedy_insertion", "regret_insertion"), weights=[stats[x][2] for x in ("greedy_insertion", "regret_insertion")])[0]
        for op in (destroy, repair):
            stats[op][0] += 1
        order = list(current.order)
        removable = [i for i in order if i not in p.required and len(order) > 1 and
                     sum(cm[x].place.kind == cm[i].place.kind for x in order) >
                     (p.min_attractions if cm[i].place.kind == "attraction" else p.min_restaurants)]
        if removable:
            if destroy == "random_removal":
                removed = rng.choice(removable)
            else:
                # 单点效用均值越低，贡献越低；不以估算交通费衡量。
                index = {c.place.id: j for j, c in enumerate(p.candidates)}
                removed = min(removable, key=lambda x: (sum(row[index[x]] for row in p.utility_matrix), x))
            order.remove(removed)
        # 枚举每个未选地点的全部插入位置，逐项用 evaluator 检查。
        options = []
        for item in ids:
            if monotonic() >= deadline:
                break
            if item in order:
                continue
            choices = []
            for pos in range(len(order) + 1):
                if monotonic() >= deadline:
                    break
                solution = evaluate_order(p, order[:pos] + [item] + order[pos:])
                if solution is not None:
                    choices.append(solution)
            choices.sort(key=lambda s: _score(s.evaluation, scales), reverse=True)
            if choices:
                values = [_score(s.evaluation, scales) for s in choices]
                regret = values[0] - values[min(regret_k, len(values)) - 1] if len(values) > 1 else float("inf")
                options.append((regret, choices[0]))
        candidate = None
        if options:
            if repair == "greedy_insertion":
                candidate = max((x[1] for x in options), key=lambda s: _score(s.evaluation, scales))
            else:
                candidate = max(options, key=lambda x: (x[0], _score(x[1].evaluation, scales)))[1]
        # 删除后可直接接受较小集合；同时提供移动以改变不可删除地点的顺序。
        reduced = evaluate_order(p, order) if order else None
        if reduced is not None and (candidate is None or _score(reduced.evaluation, scales) > _score(candidate.evaluation, scales)):
            candidate = reduced
        if (candidate is None or (not removable and candidate.order == current.order)) and len(order) > 1:
            i, j = rng.sample(range(len(order)), 2)
            moved = order.copy()
            moved.insert(j, moved.pop(i))
            candidate = evaluate_order(p, moved)
        iterations += 1
        reward = 0.0
        if candidate is not None:
            feasible += 1
            old_archive = archive
            archive = update_archive(archive, candidate, capacity=archive_capacity, scales=scales, similarity=similarity)
            delta = _score(candidate.evaluation, scales) - _score(current.evaluation, scales)
            accepted = delta >= 0 or rng.random() < exp(delta / temperature)
            if accepted:
                current = candidate
            reward = 3.0 if archive != old_archive and candidate in archive else (2.0 if delta > 0 else (1.0 if accepted else 0.0))
        for op in (destroy, repair):
            stats[op][1] += reward
            stats[op][2] = 0.8 * stats[op][2] + 0.2 * max(0.1, reward)
        temperature = max(1e-6, temperature * 0.995)
    return finish(archive, iterations, feasible)
