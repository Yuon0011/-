"""独立的 mean/min 目标语义 ALNS 适配层。

原始 ``alns.search`` 保持冻结。本模块复用其 ``Problem``、评价器和 Pareto
档案，只替换候选比较、接受、奖励和最终选择使用的目标策略。
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite
from random import Random
from time import monotonic
from typing import Sequence

from .alns import (
    Problem, SearchResult, Solution, OperatorStats, _validate,
    evaluate_order, update_archive,
)


OBJECTIVES = frozenset({"mean", "min"})


@dataclass(frozen=True)
class ObjectivePolicy:
    """严格字典序目标，不使用未经验证的加权系数。"""

    objective: str

    def __post_init__(self):
        if self.objective not in OBJECTIVES:
            raise ValueError("objective 必须是 mean 或 min")

    def key(self, solution: Solution) -> tuple:
        evaluation = solution.evaluation
        primary = evaluation.mean_satisfaction if self.objective == "mean" else evaluation.min_satisfaction
        secondary = evaluation.min_satisfaction if self.objective == "mean" else evaluation.mean_satisfaction
        return (
            primary,
            secondary,
            -evaluation.total_cost,
            -evaluation.travel_time,
            -evaluation.waiting_time,
            tuple(reversed(solution.order)),
        )

    def compare(self, candidate: Solution, incumbent: Solution) -> int:
        """返回候选相对当前解的字典序关系：1、0 或 -1。"""
        left, right = self.key(candidate), self.key(incumbent)
        return 1 if left > right else (-1 if left < right else 0)

    def annealing_delta(self, candidate: Solution, incumbent: Solution) -> float:
        """退火标量差值。

        为避免任意加权破坏主目标优先级，差值是字典序关系的 `{-1,0,1}`：
        主目标不同先决定方向；主目标相等时依次使用公平性、费用、交通和等待
        平局规则。相等解的 delta 为 0，按原接受逻辑必然接受。
        """
        return float(self.compare(candidate, incumbent))

    def reward_delta(self, candidate: Solution, incumbent: Solution) -> int:
        return self.compare(candidate, incumbent)


def choose_solution(archive: Sequence[Solution], objective: str) -> Solution:
    """从 Pareto 档案中按 mean/min 字典序选择展示代表。"""
    if not archive:
        raise ValueError("archive 不能为空")
    policy = ObjectivePolicy(objective)
    return max(archive, key=policy.key)


def _initial(problem: Problem, deadline: float, initial_order: Sequence[str] | None):
    if initial_order is not None:
        return evaluate_order(problem, initial_order)
    ids = [candidate.place.id for candidate in problem.candidates if candidate.place.id not in problem.excluded]
    for size in range(max(1, len(problem.required), problem.min_attractions + problem.min_restaurants), len(ids) + 1):
        for order in __import__("itertools").permutations(ids, size):
            if monotonic() >= deadline:
                return None
            current = evaluate_order(problem, order)
            if current is not None:
                return current
    return None


def search_with_objective(
    problem: Problem,
    *,
    objective: str,
    seed: int = 0,
    max_iterations: int = 200,
    time_limit: float = 5.0,
    archive_capacity: int = 30,
    similarity: float = 0.0,
    regret_k: int = 2,
    initial_order: Sequence[str] | None = None,
) -> SearchResult:
    """使用严格 mean/min 语义运行独立 ALNS 适配层。"""
    policy = ObjectivePolicy(objective)
    _validate(problem)
    if type(max_iterations) is not int or max_iterations < 0:
        raise ValueError("max_iterations 必须是非负整数")
    if type(regret_k) is not int or regret_k < 2:
        raise ValueError("regret_k 至少为2")
    if isinstance(time_limit, bool) or not isinstance(time_limit, (int, float)) or not isfinite(time_limit) or time_limit <= 0:
        raise ValueError("time_limit 必须是正有限数")
    if type(archive_capacity) is not int or archive_capacity < 1 or not isfinite(similarity) or similarity < 0:
        raise ValueError("档案参数无效")
    started = monotonic()
    deadline = started + time_limit
    rng = Random(seed)
    ids = [c.place.id for c in problem.candidates if c.place.id not in problem.excluded]
    candidates = {c.place.id: c for c in problem.candidates}
    max_t = max(problem.travel_times.values(), default=0)
    max_open = max((p.opens for p in problem.places), default=0)
    scales = (max(1, (len(ids) + 1) * max_t), max(1, max_open), max(1, problem.budget))
    stats = {name: [0, 0.0, 1.0] for name in (
        "random_removal", "worst_removal", "greedy_insertion", "regret_insertion")}

    def finish(archive, iterations, feasible, reason=None):
        return SearchResult(tuple(archive), iterations, feasible, monotonic() - started,
                            {k: OperatorStats(*v) for k, v in stats.items()}, reason)

    if set(problem.required) & set(problem.excluded):
        return finish((), 0, 0, "必去和排斥地点冲突")
    current = _initial(problem, deadline, initial_order)
    if current is None:
        return finish((), 0, 0, "初始解搜索达到时间上限或没有可行路线")
    archive = update_archive((), current, capacity=archive_capacity, scales=scales, similarity=similarity)
    iterations, feasible = 0, 0
    temperature = 0.1
    for _iteration in range(max_iterations):
        if monotonic() >= deadline:
            break
        destroy = rng.choices(("random_removal", "worst_removal"),
                              weights=[stats[x][2] for x in ("random_removal", "worst_removal")])[0]
        repair = rng.choices(("greedy_insertion", "regret_insertion"),
                             weights=[stats[x][2] for x in ("greedy_insertion", "regret_insertion")])[0]
        for op in (destroy, repair):
            stats[op][0] += 1
        order = list(current.order)
        removable = [item for item in order if item not in problem.required and len(order) > 1 and
                     sum(candidates[x].place.kind == candidates[item].place.kind for x in order) >
                     (problem.min_attractions if candidates[item].place.kind == "attraction" else problem.min_restaurants)]
        if removable:
            if destroy == "random_removal":
                order.remove(rng.choice(removable))
            else:
                index = {c.place.id: j for j, c in enumerate(problem.candidates)}
                removed = min(removable, key=lambda x: (sum(row[index[x]] for row in problem.utility_matrix), x))
                order.remove(removed)

        options: list[tuple[float, Solution]] = []
        for item in ids:
            if monotonic() >= deadline:
                break
            if item in order:
                continue
            choices = []
            for position in range(len(order) + 1):
                if monotonic() >= deadline:
                    break
                solution = evaluate_order(problem, order[:position] + [item] + order[position:])
                if solution is not None:
                    choices.append(solution)
            choices.sort(key=policy.key, reverse=True)
            if choices:
                # Regret 的大小只表示“是否存在第二个不同的可行层级”，
                # 具体候选仍完全由同一字典序 policy 决定，避免加权破坏主目标。
                regret = 1.0 if len(choices) > 1 and policy.key(choices[0]) != policy.key(choices[1]) else 0.0
                options.append((regret, choices[0]))
        candidate = None
        if options:
            if repair == "greedy_insertion":
                candidate = max((item[1] for item in options), key=policy.key)
            else:
                candidate = max(options, key=lambda item: (item[0], policy.key(item[1])))[1]
        reduced = evaluate_order(problem, order) if order else None
        if reduced is not None and (candidate is None or policy.compare(reduced, candidate) > 0):
            candidate = reduced
        if (candidate is None or (not removable and candidate.order == current.order)) and len(order) > 1:
            i, j = rng.sample(range(len(order)), 2)
            moved = order.copy()
            moved.insert(j, moved.pop(i))
            candidate = evaluate_order(problem, moved)
        iterations += 1
        reward = 0.0
        if candidate is not None:
            feasible += 1
            old_archive = archive
            archive = update_archive(archive, candidate, capacity=archive_capacity,
                                     scales=scales, similarity=similarity)
            improvement = policy.reward_delta(candidate, current)
            delta = policy.annealing_delta(candidate, current)
            accepted = delta >= 0 or rng.random() < exp(delta / temperature)
            if accepted:
                current = candidate
            reward = 3.0 if archive != old_archive and candidate in archive else (
                2.0 if improvement > 0 else (1.0 if accepted else 0.0))
        for op in (destroy, repair):
            stats[op][1] += reward
            stats[op][2] = 0.8 * stats[op][2] + 0.2 * max(0.1, reward)
        temperature = max(1e-6, temperature * 0.995)
    return finish(archive, iterations, feasible)


__all__ = ["OBJECTIVES", "ObjectivePolicy", "choose_solution", "search_with_objective"]
