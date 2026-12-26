"""独立的满意度模型候选实现。

本模块不修改 ``preferences.py`` 的原始平均效用，也不接入 ALNS。它只对给定
成员、地点特征和已选地点计算可复现的候选满意度，供 3.4.3 的离线精确对照使用。
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite
from typing import Mapping, Sequence

from .preferences import Member, Place


UTILITY_MODELS = frozenset({"average", "saturation", "coverage"})


@dataclass(frozen=True)
class UtilityModelEvaluation:
    """一个模型对一条地点集合的成员级评价。"""

    model: str
    tau: float | None
    member_satisfaction: tuple[float, ...]
    mean_satisfaction: float
    min_satisfaction: float
    coverage_rate: float
    member_coverage: tuple[float, ...]
    selected_place_ids: tuple[str, ...]

    def as_dict(self) -> dict:
        return {
            "model": self.model,
            "tau": self.tau,
            "member_satisfaction": list(self.member_satisfaction),
            "mean_satisfaction": self.mean_satisfaction,
            "min_satisfaction": self.min_satisfaction,
            "coverage_rate": self.coverage_rate,
            "member_coverage": list(self.member_coverage),
            "selected_place_ids": list(self.selected_place_ids),
        }


def _validate_inputs(members: Sequence[Member], places: Sequence[Place],
                     selected_place_ids: Sequence[str]) -> tuple[tuple[str, ...], dict[str, Place]]:
    if not members:
        raise ValueError("members 不能为空")
    if not places:
        raise ValueError("places 不能为空")
    member_ids = tuple(member.id for member in members)
    place_ids = tuple(place.id for place in places)
    if any(not isinstance(item, str) or not item.strip() for item in member_ids) or len(set(member_ids)) != len(member_ids):
        raise ValueError("成员ID必须非空且唯一")
    if any(not isinstance(item, str) or not item.strip() for item in place_ids) or len(set(place_ids)) != len(place_ids):
        raise ValueError("地点ID必须非空且唯一")
    selected = tuple(selected_place_ids)
    if any(not isinstance(item, str) or not item.strip() for item in selected) or len(set(selected)) != len(selected):
        raise ValueError("已选地点ID必须非空、唯一")
    if not set(selected) <= set(place_ids):
        raise ValueError("已选地点必须来自候选地点")
    dimensions = set(members[0].weights)
    if not dimensions:
        raise ValueError("成员权重维度不能为空")
    for member in members:
        if set(member.weights) != dimensions:
            raise ValueError("所有成员必须使用相同兴趣维度")
        for key, value in member.weights.items():
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not isfinite(value) or not 0 <= value <= 1):
                raise ValueError(f"成员权重 {key} 必须位于[0,1]")
        if sum(member.weights.values()) <= 0:
            raise ValueError("每名成员至少需要一个正权重维度")
    for place in places:
        if set(place.features) != dimensions:
            raise ValueError("地点特征维度必须与成员权重一致")
        for key, value in place.features.items():
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not isfinite(value) or not 0 <= value <= 1):
                raise ValueError(f"地点特征 {key} 必须位于[0,1]")
    return selected, {place.id: place for place in places}


def _normalized_weights(member: Member) -> dict[str, float]:
    total = float(sum(member.weights.values()))
    return {key: float(value) / total for key, value in member.weights.items()}


def evaluate_utility_model(
    model: str,
    members: Sequence[Member],
    places: Sequence[Place],
    selected_place_ids: Sequence[str],
    *,
    tau: float = 1.0,
) -> UtilityModelEvaluation:
    """计算 ``average``、``saturation`` 或 ``coverage`` 模型。

    空地点集合定义为所有成员满意度和覆盖率均为 0；这与原始生产评价器
    拒绝空路线的规则有意区分，便于对候选模型做数学性质测试。模型 B 的
    ``tau`` 必须为正有限数；模型 A/C 不使用该参数。
    """
    if model not in UTILITY_MODELS:
        raise ValueError(f"model 必须是 {sorted(UTILITY_MODELS)}")
    if isinstance(tau, bool) or not isinstance(tau, (int, float)) or not isfinite(tau) or tau <= 0:
        raise ValueError("tau 必须是正的有限数")
    selected, place_map = _validate_inputs(members, places, selected_place_ids)
    normalized = tuple(_normalized_weights(member) for member in members)
    if not selected:
        zeros = tuple(0.0 for _ in members)
        return UtilityModelEvaluation(model, float(tau) if model == "saturation" else None,
                                      zeros, 0.0, 0.0, 0.0, zeros, selected)

    raw: list[float] = []
    coverage: list[float] = []
    for member, weights in zip(members, normalized):
        average_raw = sum(
            sum(float(member.weights[dimension]) * float(place_map[place_id].features[dimension])
                for dimension in weights) / sum(member.weights.values())
            for place_id in selected
        ) / len(selected)
        covered = sum(
            weight * max(float(place_map[place_id].features[dimension]) for place_id in selected)
            for dimension, weight in weights.items()
        )
        raw.append(average_raw)
        coverage.append(covered)
    if model == "average":
        values = tuple(raw)
        used_tau = None
    elif model == "saturation":
        # 公式使用选中地点的效用总和，而不是平均效用。
        values = tuple(1.0 - exp(-value * len(selected) / float(tau)) for value in raw)
        used_tau = float(tau)
    else:
        values = tuple(coverage)
        used_tau = None
    mean = sum(values) / len(values)
    return UtilityModelEvaluation(
        model, used_tau, values, mean, min(values),
        sum(coverage) / len(coverage), tuple(coverage), selected,
    )


def evaluate_all_models(
    members: Sequence[Member], places: Sequence[Place], selected_place_ids: Sequence[str],
    *, taus: Sequence[float] = (1.0, 2.0, 3.0, 5.0),
) -> dict[str, UtilityModelEvaluation]:
    """便捷计算 A、C 及多个 tau 的 B 模型。"""
    result = {
        "average": evaluate_utility_model("average", members, places, selected_place_ids),
        "coverage": evaluate_utility_model("coverage", members, places, selected_place_ids),
    }
    for tau in taus:
        result[f"saturation_tau_{tau:g}"] = evaluate_utility_model(
            "saturation", members, places, selected_place_ids, tau=tau)
    return result


__all__ = ["UTILITY_MODELS", "UtilityModelEvaluation", "evaluate_utility_model", "evaluate_all_models"]
