"""产品层的多策略规划适配器。

该模块只编排已经冻结的原始 ALNS、mean 目标适配器和 min 目标适配器，
不改变它们的搜索逻辑。输入仍使用 :mod:`service` 的 JSON 契约，输出则在
现有单方案响应的基础上增加策略状态、去重和对照解释。
"""

from __future__ import annotations

from dataclasses import replace
from time import monotonic
from typing import Any, Mapping, Sequence

from .alns import search as alns_search
from .feasibility import INVALID_INPUT, PROVEN_INFEASIBLE, SEARCH_TIMEOUT, precheck
from .objective_search import search_with_objective
from .planner import (
    TripPlan,
    TripRequest,
    _build_problem,
    _choose_solutions,
    _plan_from_solution,
)
from .service import (
    RequestFormatError,
    _constraint_output,
    _parse_request,
    _response,
)
from .utility_models import evaluate_utility_model


STRATEGIES = ("balanced", "mean", "min")
STRATEGY_LABELS = {
    "balanced": "均衡方案",
    "mean": "平均满意度优先",
    "min": "最低满意度优先",
}


def _positive_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise RequestFormatError(f"{label} 必须是正数")
    return float(value)


def _comparison_options(payload: Mapping[str, Any], parsed_options: Mapping[str, Any]) -> tuple[tuple[str, ...], dict[str, Any]]:
    comparison = payload.get("comparison", {})
    if not isinstance(comparison, Mapping):
        raise RequestFormatError("comparison 必须是对象")
    raw_strategies = comparison.get("strategies", payload.get("strategies", list(STRATEGIES)))
    if not isinstance(raw_strategies, list) or not raw_strategies:
        raise RequestFormatError("strategies 必须是非空数组")
    selected: list[str] = []
    for strategy in raw_strategies:
        if not isinstance(strategy, str) or strategy not in STRATEGIES:
            raise RequestFormatError(f"不支持的策略：{strategy}")
        if strategy not in selected:
            selected.append(strategy)

    seed_value = comparison.get("seed", parsed_options["seed"])
    if type(seed_value) is not int or seed_value < 0:
        raise RequestFormatError("comparison.seed 必须是非负整数")
    per_limit = _positive_number(
        comparison.get("strategy_time_limit", parsed_options["time_limit"]),
        "comparison.strategy_time_limit",
    )
    total_limit = _positive_number(
        comparison.get("total_time_limit", per_limit * len(selected)),
        "comparison.total_time_limit",
    )
    max_iterations = comparison.get("max_iterations", parsed_options["max_iterations"])
    if type(max_iterations) is not int or max_iterations < 0:
        raise RequestFormatError("comparison.max_iterations 必须是非负整数")
    return tuple(selected), {
        "seed": seed_value,
        "strategy_time_limit": per_limit,
        "total_time_limit": total_limit,
        "max_iterations": max_iterations,
    }


def _run_strategy(problem, strategy: str, *, seed: int, max_iterations: int, time_limit: float) -> TripPlan:
    """在统一 Problem 上运行一个冻结策略，并转换成 TripPlan。"""
    objective = "mean" if strategy in ("balanced", "mean") else "min"
    if strategy == "balanced":
        result = alns_search(
            problem,
            seed=seed,
            max_iterations=max_iterations,
            time_limit=time_limit,
        )
    else:
        result = search_with_objective(
            problem,
            objective=objective,
            seed=seed,
            max_iterations=max_iterations,
            time_limit=time_limit,
        )
    if not result.archive:
        return TripPlan(False, "alns", objective,
                        failure_reason=result.failure_reason or "搜索在时间限制内未返回有效方案",
                        iterations=result.iterations,
                        archive_size=0)
    representative, tied = _choose_solutions(result.archive, objective, 1e-12)
    return _plan_from_solution(
        representative,
        tied,
        problem,
        method="alns",
        objective=objective,
        iterations=result.iterations,
        archive_size=len(result.archive),
    )


def _status_for_plan(plan: TripPlan) -> str:
    if plan.success:
        return "SUCCESS"
    # 只有 balanced 在遍历结束时明确区分穷尽和超时。
    if plan.failure_reason == "穷举初始路线后无可行解":
        return PROVEN_INFEASIBLE
    return SEARCH_TIMEOUT


def _coverage(request: TripRequest, plan: TripPlan) -> float | None:
    if not plan.success:
        return None
    places = tuple(candidate.place for candidate in request.candidates)
    selected = tuple(visit.place_id for visit in plan.visits)
    return evaluate_utility_model(
        "coverage", request.members, places, selected
    ).coverage_rate


def _product_plan(
    plan: TripPlan,
    request: TripRequest,
    metadata: Mapping[str, Any],
    strategy: str,
    status: str,
    elapsed_ms: int,
    feasibility: Mapping[str, Any],
) -> dict[str, Any]:
    base = _response(plan, request, metadata, feasibility=feasibility)
    costs = base["costs"]
    costs["breakdown"] = {
        "attraction": costs["attraction"],
        "dining": costs["dining"],
        "transport": costs["transport"],
    }
    total = costs["total"]
    return {
        "strategy": strategy,
        "strategyLabel": STRATEGY_LABELS[strategy],
        "strategies": [strategy],
        "strategyLabels": [STRATEGY_LABELS[strategy]],
        "route": base["route"],
        "costs": costs,
        "meanSatisfaction": base["satisfaction"]["average"],
        "minimumSatisfaction": base["satisfaction"]["minimum"],
        "memberSatisfaction": base["satisfaction"]["members"],
        "interestCoverage": _coverage(request, plan),
        "attractionCount": len(plan.selected_attractions),
        "restaurantCount": len(plan.selected_restaurants),
        "travelMinutes": plan.travel_time,
        "waitingMinutes": plan.waiting_time,
        "visitMinutes": plan.stay_time,
        "budgetRemaining": request.budget - total if total is not None else None,
        "constraints": base["constraints"],
        "recommendationReasons": list(base.get("recommendation_reasons", ())),
        "solverStatus": status,
        "elapsedMs": elapsed_ms,
        "diagnostics": base["diagnostics"],
    }


def _route_key(plan: Mapping[str, Any]) -> tuple[Any, ...]:
    visits = plan.get("route", {}).get("visits", [])
    return tuple(
        (item.get("place_id"), item.get("arrival"), item.get("start"), item.get("departure"))
        for item in visits
    )


def _add_explanations(plans: list[dict[str, Any]]) -> None:
    baseline = next((item for item in plans if item["strategy"] == "balanced"), None)
    if baseline is None or baseline["solverStatus"] != "SUCCESS":
        return
    base_order = set(baseline["route"].get("order", []))
    for item in plans:
        if item["strategy"] == "balanced" or item["solverStatus"] != "SUCCESS":
            continue
        mean_delta = item["meanSatisfaction"] - baseline["meanSatisfaction"]
        min_delta = item["minimumSatisfaction"] - baseline["minimumSatisfaction"]
        cost_delta = item["costs"]["total"] - baseline["costs"]["total"]
        travel_delta = item["travelMinutes"] - baseline["travelMinutes"]
        order = set(item["route"].get("order", []))
        added = sorted(order - base_order)
        removed = sorted(base_order - order)
        item["comparisonToBalanced"] = {
            "meanSatisfactionDelta": mean_delta,
            "minimumSatisfactionDelta": min_delta,
            "totalCostDelta": cost_delta,
            "travelMinutesDelta": travel_delta,
            "addedPlaces": added,
            "removedPlaces": removed,
        }
        item["recommendationReasons"].append(
            f"相对 balanced，平均满意度变化 {mean_delta:+.4f}，最低满意度变化 {min_delta:+.4f}。"
        )
        item["recommendationReasons"].append(
            f"相对 balanced，总费用变化 {cost_delta:+d} 分，交通时间变化 {travel_delta:+d} 分钟。"
        )
        if added or removed:
            item["recommendationReasons"].append(
                f"相对 balanced，新增地点 {added or '无'}，移除地点 {removed or '无'}。"
            )


def _deduplicate(plans: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    by_route: dict[tuple[Any, ...], dict[str, Any]] = {}
    for plan in plans:
        key = _route_key(plan)
        existing = by_route.get(key)
        if existing is None:
            by_route[key] = plan
            result.append(plan)
            continue
        existing["strategies"].append(plan["strategy"])
        existing["strategyLabels"].append(plan["strategyLabel"])
        existing["recommendationReasons"].append(
            f"{plan['strategyLabel']} 与该方案路线和时间安排完全相同，已合并展示。"
        )
    return result


def _comparison_precheck(problem):
    """先保留原有门票和餐费诊断，再证明有正交通费时的额外缺口。"""
    first = precheck(problem)
    if first.reason_code != "PRECHECK_PASSED":
        return first
    # 起终点不能是候选点，访问 k 个不同地点必然走 k+1 条非自环边。
    required = set(problem.required)
    attractions = sum(c.place.id in required and c.place.kind == "attraction" for c in problem.candidates)
    visits = (max(attractions, problem.min_attractions)
              + max(len(required) - attractions, problem.min_restaurants))
    cheapest = min((cost for (a, b), cost in problem.travel_costs.items() if a != b), default=0)
    if not visits or not cheapest:
        return first
    transport = (visits + 1) * cheapest
    # 只在预检中临时扣除交通下界，搜索仍用完整原请求，避免重复收费。
    second = precheck(replace(problem, budget=max(0, problem.budget - transport)))
    if second.reason_code != "BUDGET_LOWER_BOUND_EXCEEDED" and transport <= problem.budget:
        return first
    minimum = transport + (second.lower_bound or 0)
    return replace(second, status=PROVEN_INFEASIBLE, reason_code="TRANSPORT_BUDGET_LOWER_BOUND",
                   constraint="mandatory_cost + minimum_transport ≤ budget",
                   lower_bound=minimum, available=problem.budget, deficit=minimum - problem.budget,
                   message=f"计入交通下界后至少需要 {minimum} 分，超过团队预算。",
                   suggestions=("请提高预算或减少必去点，实际交通费用可能更高。",),
                   search_skipped=True)


def compare_plans_json(payload: Mapping[str, Any]) -> dict[str, Any]:
    """执行 balanced/mean/min 多策略规划并返回产品服务响应。"""
    try:
        if not isinstance(payload, Mapping):
            raise RequestFormatError("请求顶层必须是对象")
        request, metadata = _parse_request(payload)
        strategies, comparison = _comparison_options(payload, metadata["options"])
        problem, _ = _build_problem(request)
        feasibility = _comparison_precheck(problem)
        feasibility_data = feasibility.as_dict()
        common = {
            "strategies": list(strategies),
            "strategyTimeLimit": comparison["strategy_time_limit"],
            "totalTimeLimit": comparison["total_time_limit"],
            "seed": comparison["seed"],
            "maxIterations": comparison["max_iterations"],
        }
        if feasibility.status in (PROVEN_INFEASIBLE, INVALID_INPUT):
            return {
                "status": feasibility.status,
                "plans": [],
                "strategyRuns": [],
                "diagnostics": {**common, "feasibility": feasibility_data},
            }

        started = monotonic()
        plans: list[dict[str, Any]] = []
        runs: list[dict[str, Any]] = []
        for strategy in strategies:
            remaining = comparison["total_time_limit"] - (monotonic() - started)
            if remaining <= 0:
                runs.append({
                    "strategy": strategy,
                    "strategyLabel": STRATEGY_LABELS[strategy],
                    "solverStatus": SEARCH_TIMEOUT,
                    "elapsedMs": 0,
                    "resultIndex": None,
                    "failureReason": "总请求时间预算已耗尽，未启动该策略。",
                })
                continue
            limit = min(comparison["strategy_time_limit"], remaining)
            strategy_started = monotonic()
            try:
                trip_plan = _run_strategy(
                    problem,
                    strategy,
                    seed=comparison["seed"],
                    max_iterations=comparison["max_iterations"],
                    time_limit=limit,
                )
                elapsed_ms = int(round((monotonic() - strategy_started) * 1000))
                status = _status_for_plan(trip_plan)
                product_plan = _product_plan(
                    trip_plan, request, metadata, strategy, status, elapsed_ms, feasibility_data
                )
                result_index = len(plans) if status == "SUCCESS" else None
                if result_index is not None:
                    plans.append(product_plan)
                runs.append({
                    "strategy": strategy,
                    "strategyLabel": STRATEGY_LABELS[strategy],
                    "solverStatus": status,
                    "elapsedMs": elapsed_ms,
                    "resultIndex": result_index,
                    "failureReason": trip_plan.failure_reason,
                })
            except Exception as exc:  # 每个策略隔离，避免一个策略影响其他展示结果。
                elapsed_ms = int(round((monotonic() - strategy_started) * 1000))
                runs.append({
                    "strategy": strategy,
                    "strategyLabel": STRATEGY_LABELS[strategy],
                    "solverStatus": "INTERNAL_ERROR",
                    "elapsedMs": elapsed_ms,
                    "resultIndex": None,
                    "failureReason": str(exc),
                })

        plans = _deduplicate(plans)
        # 去重后重新关联结果索引，避免同一路线合并时保留失效的旧索引。
        for run in runs:
            if run["solverStatus"] != "SUCCESS":
                continue
            matching = next(
                (index for index, item in enumerate(plans)
                 if run["strategy"] in item["strategies"]),
                None,
            )
            run["resultIndex"] = matching
        _add_explanations(plans)
        successful = sum(run["solverStatus"] == "SUCCESS" for run in runs)
        if successful == len(runs):
            overall = "SUCCESS"
        elif successful:
            overall = "PARTIAL_SUCCESS"
        elif any(run["solverStatus"] == PROVEN_INFEASIBLE for run in runs):
            overall = PROVEN_INFEASIBLE
            feasibility_data.update(status=overall, reason_code="EXHAUSTED_ORDERS", search_skipped=False,
                                    message="已检查全部候选顺序，未找到同时满足地点、预算和时间条件的路线。")
        elif runs and all(run["solverStatus"] == "SEARCH_TIMEOUT" for run in runs):
            overall = "SEARCH_TIMEOUT"
        else:
            overall = "INTERNAL_ERROR"
        return {
            "status": overall,
            "plans": plans,
            "strategyRuns": runs,
            "diagnostics": {
                **common,
                "feasibility": feasibility_data,
                "elapsedMs": int(round((monotonic() - started) * 1000)),
            },
        }
    except (RequestFormatError, ValueError) as exc:
        return {
            "status": INVALID_INPUT,
            "plans": [],
            "strategyRuns": [],
            "error": {"code": "INVALID_INPUT", "message": str(exc)},
        }


__all__ = ["STRATEGIES", "STRATEGY_LABELS", "compare_plans_json"]
