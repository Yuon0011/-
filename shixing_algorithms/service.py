"""面向产品前后端的 JSON 适配层。

本模块只负责把稳定的 JSON 契约转换为 :func:`planner.plan_trip` 的数据结构，
以及把 ``TripPlan`` 转换为前端容易消费的响应。核心算法和 ``plan_trip``
的 Python 接口保持不变。
"""

from __future__ import annotations

import json
from math import isfinite
from typing import Any, Mapping

from .joint_selection import JointCandidate
from .feasibility import INVALID_INPUT, PROVEN_INFEASIBLE, SEARCH_TIMEOUT, precheck
from .planner import TripPlan, TripRequest, _build_problem, plan_trip
from .preferences import Member, Place
from .route_optimization import RoutePlace


class RequestFormatError(ValueError):
    """JSON 请求结构或字段值不符合接口契约。"""


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise RequestFormatError(f"{label} 必须是对象")
    return value


def _list(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise RequestFormatError(f"{label} 必须是数组")
    return value


def _required(mapping: Mapping[str, Any], key: str, label: str) -> Any:
    if key not in mapping:
        raise RequestFormatError(f"{label} 缺少字段 {key}")
    return mapping[key]


def _string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RequestFormatError(f"{label} 必须是非空字符串")
    return value


def _int(value: Any, label: str, *, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise RequestFormatError(f"{label} 必须是大于等于 {minimum} 的整数")
    return value


def _number(value: Any, label: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RequestFormatError(f"{label} 必须是数值")
    value = float(value)
    if not isfinite(value) or value < minimum:
        raise RequestFormatError(f"{label} 必须是有限且不小于 {minimum} 的数值")
    return value


def _parse_matrix(value: Any, label: str) -> dict[tuple[str, str], int]:
    """把 JSON 的 ``{source: {target: value}}`` 转为 tuple-key 字典。"""
    outer = _mapping(value, label)
    result: dict[tuple[str, str], int] = {}
    for source, row_value in outer.items():
        source = _string(source, f"{label} 的起点")
        row = _mapping(row_value, f"{label}.{source}")
        for target, edge_value in row.items():
            target = _string(target, f"{label}.{source} 的终点")
            result[(source, target)] = _int(edge_value, f"{label}.{source}.{target}")
    return result


def _parse_request(payload: Mapping[str, Any]) -> tuple[TripRequest, dict[str, Any]]:
    members_data = _list(_required(payload, "members", "请求"), "members")
    if not members_data:
        raise RequestFormatError("members 不能为空")
    members = []
    for index, raw in enumerate(members_data):
        item = _mapping(raw, f"members[{index}]")
        weights = _mapping(_required(item, "weights", f"members[{index}]"), f"members[{index}].weights")
        members.append(Member(
            _string(_required(item, "id", f"members[{index}]"), f"members[{index}].id"),
            dict(weights),
        ))

    options_in = _mapping(payload.get("constraints", {}), "constraints")
    window = options_in.get("mealWindow", "auto")
    if window not in ("auto", "lunch", "dinner"):
        raise RequestFormatError("mealWindow 应为 auto、lunch 或 dinner")
    places_data = _list(_required(payload, "places", "请求"), "places")
    if not places_data:
        raise RequestFormatError("places 不能为空")
    candidates: list[JointCandidate] = []
    route_places: list[RoutePlace] = []
    for index, raw in enumerate(places_data):
        item = _mapping(raw, f"places[{index}]")
        label = f"places[{index}]"
        place_id = _string(_required(item, "id", label), f"{label}.id")
        kind = _string(_required(item, "kind", label), f"{label}.kind")
        features = _mapping(_required(item, "features", label), f"{label}.features")
        place = Place(place_id, kind, dict(features))
        duration = _int(_required(item, "duration", label), f"{label}.duration")
        opens = _int(_required(item, "opens", label), f"{label}.opens")
        closes = _int(_required(item, "closes", label), f"{label}.closes")
        if kind == "restaurant" and window != "auto":
            lo, hi = (660, 840) if window == "lunch" else (1020, 1200)
            opens, closes = max(opens, lo), min(closes, hi)
            if opens + duration > closes:
                opens = closes
        if opens > closes:
            raise RequestFormatError(f"{label}.opens 不能晚于 closes")
        route_places.append(RoutePlace(place_id, kind, duration, opens, closes))
        if kind == "attraction":
            prices = _list(_required(item, "ticket_prices", label), f"{label}.ticket_prices")
            if len(prices) != len(members):
                raise RequestFormatError(f"{label}.ticket_prices 长度必须等于成员数")
            candidates.append(JointCandidate(place, tuple(_int(v, f"{label}.ticket_prices") for v in prices)))
        elif kind == "restaurant":
            meal_price = _int(_required(item, "meal_price", label), f"{label}.meal_price")
            diners = _int(_required(item, "diners", label), f"{label}.diners")
            if diners > len(members):
                raise RequestFormatError(f"{label}.diners 不能超过成员数")
            candidates.append(JointCandidate(place, meal_price=meal_price, diners=diners))
        else:
            raise RequestFormatError(f"{label}.kind 必须为 attraction 或 restaurant")

    route = _mapping(_required(payload, "route", "请求"), "route")
    start_id = _string(_required(route, "start_id", "route"), "route.start_id")
    end_id = _string(_required(route, "end_id", "route"), "route.end_id")
    start_time = _int(_required(route, "start_time", "route"), "route.start_time")
    end_by_value = route.get("end_by")
    end_by = None if end_by_value is None else _int(end_by_value, "route.end_by")

    travel = _mapping(_required(payload, "travel", "请求"), "travel")
    travel_times = _parse_matrix(_required(travel, "times", "travel"), "travel.times")
    travel_costs = _parse_matrix(_required(travel, "costs", "travel"), "travel.costs")

    constraints = _mapping(payload.get("constraints", {}), "constraints")
    budget = _int(_required(constraints, "budget", "constraints"), "constraints.budget")
    if constraints.get("splitEqually") is True:
        limits = [_int(m.get("limitCents"), "members.limitCents") for m in members_data]
        budget = min(budget, min(limits) * len(limits))
    min_attractions = _int(constraints.get("min_attractions", 1), "constraints.min_attractions")
    min_restaurants = _int(constraints.get("min_restaurants", 1), "constraints.min_restaurants")
    required = tuple(_string(v, "constraints.required[]") for v in _list(constraints.get("required", []), "constraints.required"))
    excluded = tuple(_string(v, "constraints.excluded[]") for v in _list(constraints.get("excluded", []), "constraints.excluded"))

    dietary = {_string(v, "dietary[]") for v in _list(constraints.get("dietary", []), "dietary")}
    if dietary:
        blocked = []
        for item in places_data:
            if item["kind"] != "restaurant":
                continue
            confirmed = {_string(v, "confirmedAvoid[]") for v in
                         _list(item.get("confirmedAvoid", []), "confirmedAvoid")}
            if not dietary <= confirmed:
                blocked.append(item["id"])
        if set(blocked).intersection(required) or len(blocked) + min_restaurants > sum(
                item["kind"] == "restaurant" for item in places_data):
            raise RequestFormatError("餐厅尚未确认全部忌口，请重新核实")
        excluded = tuple(dict.fromkeys((*excluded, *blocked)))

    algorithm = _mapping(payload.get("algorithm", {}), "algorithm")
    method = algorithm.get("method", "alns")
    objective = algorithm.get("objective", "mean")
    if not isinstance(method, str) or not isinstance(objective, str):
        raise RequestFormatError("algorithm.method 和 algorithm.objective 必须是字符串")
    seed = _int(algorithm.get("seed", 0), "algorithm.seed", minimum=0)
    max_iterations = _int(algorithm.get("max_iterations", 200), "algorithm.max_iterations")
    time_limit = _number(algorithm.get("time_limit", 5.0), "algorithm.time_limit", minimum=0.000001)
    tie_tolerance = _number(algorithm.get("tie_tolerance", 1e-12), "algorithm.tie_tolerance")
    max_exhaustive_places = _int(algorithm.get("max_exhaustive_places", 8), "algorithm.max_exhaustive_places", minimum=1)

    request = TripRequest(
        members=tuple(members),
        candidates=tuple(candidates),
        places=tuple(route_places),
        travel_times=travel_times,
        travel_costs=travel_costs,
        start_id=start_id,
        end_id=end_id,
        budget=budget,
        start_time=start_time,
        end_by=end_by,
        min_attractions=min_attractions,
        min_restaurants=min_restaurants,
        required=required,
        excluded=excluded,
    )
    options = {
        "method": method,
        "objective": objective,
        "seed": seed,
        "max_iterations": max_iterations,
        "time_limit": time_limit,
        "tie_tolerance": tie_tolerance,
        "max_exhaustive_places": max_exhaustive_places,
    }
    return request, {"members": members, "constraints": constraints, "options": options}


def _constraint_output(plan: TripPlan, request: TripRequest) -> dict[str, Any]:
    selected = set(plan.selected_attractions) | set(plan.selected_restaurants)
    required_ok = set(request.required) <= selected
    excluded_ok = not selected.intersection(request.excluded)
    count_ok = (
        len(plan.selected_attractions) >= request.min_attractions
        and len(plan.selected_restaurants) >= request.min_restaurants
    ) if plan.success else None
    budget_ok = plan.total_cost is not None and plan.total_cost <= request.budget
    end_ok = plan.route_end_arrival is not None and (request.end_by is None or plan.route_end_arrival <= request.end_by)
    return {
        "satisfied": bool(plan.success and required_ok and excluded_ok and count_ok and budget_ok and end_ok),
        "required": {"ids": list(request.required), "satisfied": required_ok if plan.success else None},
        "excluded": {"ids": list(request.excluded), "satisfied": excluded_ok if plan.success else None},
        "minimum_counts": {
            "attractions": request.min_attractions,
            "restaurants": request.min_restaurants,
            "satisfied": count_ok,
        },
        "budget": {
            "limit": request.budget,
            "used": plan.total_cost,
            "remaining": request.budget - plan.total_cost if plan.total_cost is not None else None,
            "satisfied": budget_ok if plan.success else None,
        },
        "time_window": {
            "start_time": request.start_time,
            "end_by": request.end_by,
            "route_end_arrival": plan.route_end_arrival,
            "satisfied": end_ok if plan.success else None,
        },
    }


def _response(
    plan: TripPlan,
    request: TripRequest,
    metadata: Mapping[str, Any],
    *,
    feasibility: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    visits = [
        {
            "place_id": visit.place_id,
            "arrival": visit.arrival,
            "waiting": visit.start - visit.arrival,
            "start": visit.start,
            "departure": visit.departure,
        }
        for visit in plan.visits
    ]
    member_ids = [member.id for member in metadata["members"]]
    diagnostics = {
        "iterations": plan.iterations,
        "archive_size": plan.archive_size,
        "failure_reason": plan.failure_reason,
    }
    if feasibility is not None:
        diagnostics["feasibility"] = dict(feasibility)
    return {
        "success": plan.success,
        "method": plan.method,
        "objective": plan.objective,
        "recommendations": {
            "attractions": list(plan.selected_attractions),
            "restaurants": list(plan.selected_restaurants),
            "alternatives": [list(item) for item in plan.alternatives],
        },
        "route": {
            "order": [visit["place_id"] for visit in visits],
            "visits": visits,
            "travel_time": plan.travel_time,
            "waiting_time": plan.waiting_time,
            "stay_time": plan.stay_time,
            "end_arrival": plan.route_end_arrival,
        },
        "satisfaction": {
            "members": [
                {"member_id": member_id, "satisfaction": score}
                for member_id, score in zip(member_ids, plan.member_satisfaction)
            ],
            "average": plan.average_satisfaction,
            "minimum": plan.minimum_satisfaction,
        },
        "costs": {
            "attraction": plan.attraction_cost,
            "dining": plan.dining_cost,
            "transport": plan.transport_cost,
            "total": plan.total_cost,
            "currency_unit": "minor",
        },
        "constraints": _constraint_output(plan, request),
        "recommendation_reasons": list(plan.recommendation_reasons),
        "diagnostics": diagnostics,
    }


def plan_trip_json(payload: Mapping[str, Any]) -> dict[str, Any]:
    """执行一次 JSON 对象请求，返回稳定的 JSON 对象响应。

    格式错误不会调用核心算法，而是返回 ``INVALID_REQUEST``；算法找不到可行
    方案时仍返回完整响应，``success`` 为 ``false``。
    """
    try:
        raw = _mapping(payload, "请求")
        request, metadata = _parse_request(raw)
        options = metadata["options"]
        # 预检在 ALNS/基线搜索之前执行；它只证明必要条件无解，
        # 预检通过仍标记 UNKNOWN，保持求解器负责最终可行性判断。
        problem, _ = _build_problem(request)
        feasibility = precheck(problem)
        feasibility_data = feasibility.as_dict()
        if feasibility.status == PROVEN_INFEASIBLE:
            failed = TripPlan(
                False,
                options["method"],
                options["objective"],
                failure_reason=feasibility.message,
            )
            return _response(failed, request, metadata, feasibility=feasibility_data)
        if feasibility.status == INVALID_INPUT:
            failed = TripPlan(
                False,
                options["method"],
                options["objective"],
                failure_reason=feasibility.message,
            )
            return _response(failed, request, metadata, feasibility=feasibility_data)
        plan = plan_trip(request, **options)
        # 原始 ALNS 的时间截止返回仍由核心模块决定；在服务契约中把它显式归类，
        # 不把搜索超时误报成数学无解。
        if (not plan.success and plan.failure_reason
                and ("时间上限" in plan.failure_reason or "超时" in plan.failure_reason)):
            feasibility_data = dict(feasibility_data)
            feasibility_data.update({
                "status": SEARCH_TIMEOUT,
                "reason_code": "SEARCH_TIMEOUT",
                "message": plan.failure_reason,
                "search_skipped": False,
            })
        return _response(plan, request, metadata, feasibility=feasibility_data)
    except (RequestFormatError, ValueError) as exc:
        return {
            "success": False,
            "error": {"code": "INVALID_REQUEST", "message": str(exc)},
        }


def plan_trip_json_text(payload: str | bytes) -> str:
    """执行 JSON 文本请求并返回 UTF-8 JSON 文本。"""
    try:
        data = json.loads(payload)
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        response = {"success": False, "error": {"code": "INVALID_JSON", "message": str(exc)}}
    else:
        response = plan_trip_json(data)
    return json.dumps(response, ensure_ascii=False, sort_keys=True)


__all__ = ["RequestFormatError", "plan_trip_json", "plan_trip_json_text"]
