"""D 组 AI 到 C 组规划算法的轻量适配层。

本模块不修改偏好、选点、路线或 ALNS 核心实现。D 组负责本地规则解析，
调用方仍需提供完整的 C 组候选地点、交通矩阵和时间约束；解析出的地点只
用于校验和展示，不会在未经确认时凭空加入候选方案。
"""

from __future__ import annotations

import copy
import json
from http.server import BaseHTTPRequestHandler
from typing import Any, Mapping
from uuid import uuid4

from shixing_ai.guide import narration
from shixing_ai.understand import parse, preferences

from .service import plan_trip_json


MAX_BODY_BYTES = 7 * 1024 * 1024


class AIIntegrationError(ValueError):
    """可安全返回给产品端的适配错误。"""

    def __init__(self, message: str, code: str = "AI_INTEGRATION_ERROR", status: int = 422):
        super().__init__(message)
        self.code = code
        self.status = status


def _object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise AIIntegrationError(f"{label} 必须是对象", "INVALID_REQUEST", 400)
    return dict(value)


def _string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AIIntegrationError(f"{label} 必须是非空字符串", "INVALID_REQUEST", 400)
    return value.strip()


def _ids(values: Any, label: str) -> list[str]:
    if values is None:
        return []
    if not isinstance(values, list):
        raise AIIntegrationError(f"{label} 必须是数组", "INVALID_REQUEST", 400)
    return [_string(value, f"{label}[]") for value in values]


def merge_ai_into_plan(
    base_plan: Mapping[str, Any],
    parsed: Mapping[str, Any],
    preference_results: list[Mapping[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """把 D 的结构化结果合并到调用方提供的 C JSON 请求。

    ``parsed.items`` 不会自动转成 required；用户必须在前端确认地点后再通过
    原有投票/必去字段传入。这样可以避免把攻略中提到的地点误当成最终选择。
    """

    plan = copy.deepcopy(_object(base_plan, "plan"))
    places = plan.get("places")
    if not isinstance(places, list) or not places:
        raise AIIntegrationError("plan.places 不能为空", "INVALID_REQUEST", 400)
    candidate_ids = {_string(item.get("id"), "plan.places[].id") for item in places if isinstance(item, Mapping)}
    if len(candidate_ids) != len(places):
        raise AIIntegrationError("plan.places 存在非法或重复地点 ID", "INVALID_REQUEST", 400)

    parsed_items = parsed.get("items")
    if not isinstance(parsed_items, list):
        raise AIIntegrationError("D parse 返回的 items 无效", "AI_EXTRACTION_INVALID", 422)
    extracted_ids = []
    for item in parsed_items:
        record = _object(item, "parse.items[]")
        place_id = _string(record.get("placeId"), "parse.items[].placeId")
        if place_id not in candidate_ids:
            raise AIIntegrationError(
                f"地点 {place_id} 不在 C 组候选清单中，请先核对地点库",
                "PLACE_NOT_IN_CANDIDATES",
                422,
            )
        extracted_ids.append(place_id)
    extracted_ids = list(dict.fromkeys(extracted_ids))
    if not extracted_ids:
        raise AIIntegrationError(
            "攻略中没有识别到可规划地点，不生成虚构地点或预算",
            "AI_EXTRACTION_EMPTY",
            422,
        )

    members = plan.get("members")
    if not isinstance(members, list) or not members:
        raise AIIntegrationError("plan.members 不能为空", "INVALID_REQUEST", 400)
    member_by_id = {}
    for member in members:
        item = _object(member, "plan.members[]")
        member_id = _string(item.get("id"), "plan.members[].id")
        if member_id in member_by_id:
            raise AIIntegrationError("plan.members 存在重复成员 ID", "INVALID_REQUEST", 400)
        member_by_id[member_id] = item

    budgets: list[int] = []
    preference_summary = []
    for raw in preference_results:
        result = _object(raw, "preferences[]")
        member = _object(result.get("member"), "preferences[].member")
        member_id = _string(member.get("id"), "preferences[].member.id")
        if member_id not in member_by_id:
            raise AIIntegrationError(
                f"D 偏好成员 {member_id} 不在 C 组成员中",
                "MEMBER_NOT_IN_PLAN",
                422,
            )
        weights = member.get("weights")
        if not isinstance(weights, Mapping) or not any(bool(value) for value in weights.values()):
            raise AIIntegrationError(
                f"成员 {member_id} 没有识别到兴趣，请先人工补选",
                "AI_PREFERENCE_INCOMPLETE",
                422,
            )
        member_by_id[member_id]["weights"] = dict(weights)
        budget = result.get("budgetCents")
        if budget is not None:
            if type(budget) is not int or budget < 0:
                raise AIIntegrationError("D 返回的 budgetCents 无效", "AI_EXTRACTION_INVALID", 422)
            budgets.append(budget)
        preference_summary.append({
            "member_id": member_id,
            "budget_cents": budget,
            "required": _ids(result.get("required", []), "preferences.required"),
            "excluded": _ids(result.get("excluded", []), "preferences.excluded"),
            "warnings": list(result.get("warnings", [])) if isinstance(result.get("warnings", []), list) else [],
        })
        for place_id in preference_summary[-1]["required"] + preference_summary[-1]["excluded"]:
            if place_id not in candidate_ids:
                raise AIIntegrationError(
                    f"偏好约束地点 {place_id} 不在 C 组候选清单中",
                    "PLACE_NOT_IN_CANDIDATES",
                    422,
                )

    constraints = _object(plan.get("constraints", {}), "plan.constraints")
    required = _ids(constraints.get("required", []), "plan.constraints.required")
    excluded = _ids(constraints.get("excluded", []), "plan.constraints.excluded")
    for item in preference_summary:
        required.extend(item["required"])
        excluded.extend(item["excluded"])
    required = list(dict.fromkeys(required))
    excluded = list(dict.fromkeys(excluded))
    conflict = sorted(set(required) & set(excluded))
    if conflict:
        raise AIIntegrationError(
            "地点同时被识别为必去和排斥，请人工确认：" + ", ".join(conflict),
            "AI_CONSTRAINT_CONFLICT",
            422,
        )
    constraints["required"] = required
    constraints["excluded"] = excluded
    if len(budgets) == len(preference_results) and budgets:
        constraints["budget"] = sum(budgets)
    plan["members"] = list(member_by_id.values())
    plan["constraints"] = constraints
    return plan, {
        "recognized_place_ids": extracted_ids,
        "preference_results": preference_summary,
        "budget_from_ai": sum(budgets) if len(budgets) == len(preference_results) and budgets else None,
        "needs_manual_confirmation": any(
            bool(item.get("warnings")) for item in preference_summary
        ) or any(bool(item.get("needsReview", True)) for item in parsed_items),
    }


def build_narration_request(
    plan_result: Mapping[str, Any],
    *,
    city: str,
    tone: str = "轻松、具体、不要导游腔",
    mode: str = "standard",
) -> dict[str, Any]:
    route = _object(plan_result.get("route", {}), "plan.route")
    order = route.get("order")
    if not isinstance(order, list) or not order:
        raise AIIntegrationError("规划结果没有可讲解的路线", "NARRATION_EMPTY", 422)
    recommendations = _object(plan_result.get("recommendations", {}), "plan.recommendations")
    restaurants = [str(item) for item in recommendations.get("restaurants", [])]
    satisfaction = _object(plan_result.get("satisfaction", {}), "plan.satisfaction")
    interests = []
    for member in satisfaction.get("members", []):
        # 讲解兴趣由调用方传入更准确；这里仅保留空数组，避免从分数反推偏好。
        if not isinstance(member, Mapping):
            continue
    return {
        "planId": "ai-integrated-plan",
        "dayId": "day-1",
        "city": city,
        "tone": tone,
        "context": {
            "activities": [str(item) for item in order],
            "food": restaurants,
            "interests": interests,
            "mode": mode,
        },
    }


def run_ai_pipeline(payload: Mapping[str, Any]) -> dict[str, Any]:
    """执行 parse → preferences → C 规划 → D 讲解的本地最小闭环。"""

    body = _object(payload, "请求")
    city = _string(body.get("city"), "city")
    guide = _object(body.get("guide"), "guide")
    if ("text" in guide) == ("imageBase64" in guide):
        raise AIIntegrationError("guide 需要提供 text 或 imageBase64 中的一项", "INVALID_REQUEST", 400)
    parse_payload = {"city": city, "text": guide["text"]} if "text" in guide else {
        "city": city,
        "imageBase64": guide["imageBase64"],
    }
    parsed = parse(parse_payload)
    members = body.get("members")
    if not isinstance(members, list) or not members:
        raise AIIntegrationError("members 不能为空", "INVALID_REQUEST", 400)
    preference_results = []
    for index, raw in enumerate(members):
        item = _object(raw, f"members[{index}]")
        preference_results.append(preferences({
            "memberId": _string(item.get("id"), f"members[{index}].id"),
            "city": city,
            "text": _string(item.get("text"), f"members[{index}].text",),
        }))
    plan_payload, extraction = merge_ai_into_plan(body.get("plan"), parsed, preference_results)
    plan_result = plan_trip_json(plan_payload)
    response: dict[str, Any] = {
        "success": bool(plan_result.get("success")),
        "extraction": {"parse": parsed, "preferences": preference_results, **extraction},
        "plan": plan_result,
        "narration": None,
    }
    if plan_result.get("success") and plan_result.get("constraints", {}).get("satisfied"):
        narration_payload = build_narration_request(
            plan_result,
            city=city,
            tone=str(body.get("tone", "轻松、具体、不要导游腔")),
            mode=str(body.get("mode", "standard")),
        )
        narration_data, method = narration(narration_payload)
        response["narration"] = {"success": True, "data": narration_data, "engine": method}
    return response


def handle_ai_plan(handler: BaseHTTPRequestHandler) -> None:
    """处理 ``POST /api/v1/ai/plan``，与 D 原有三个端点共用错误格式。"""

    request_id = "req_" + uuid4().hex
    status = 200
    try:
        length = int(handler.headers.get("Content-Length", "-1"))
        if length < 1 or length > MAX_BODY_BYTES:
            raise AIIntegrationError("请求体为空或超过 7 MiB", "INVALID_REQUEST", 400)
        raw = handler.rfile.read(length).decode("utf-8")
        payload = json.loads(raw)
        result = run_ai_pipeline(payload)
    except AIIntegrationError as exc:
        status = exc.status
        result = {"success": False, "error": {"code": exc.code, "message": str(exc), "details": {}}}
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError):
        status = 400
        result = {"success": False, "error": {"code": "INVALID_JSON", "message": "请提交有效的 UTF-8 JSON", "details": {}}}
    except Exception:
        status = 500
        result = {"success": False, "error": {"code": "AI_PIPELINE_ERROR", "message": "AI 联调服务暂时异常，请稍后重试", "details": {}}}
    result["requestId"] = request_id
    body = json.dumps(result, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


__all__ = ["AIIntegrationError", "build_narration_request", "handle_ai_plan", "merge_ai_into_plan", "run_ai_pipeline"]
