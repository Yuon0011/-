"""透明、可解释的偏好评价；不负责地点选择或路线优化。"""

from dataclasses import dataclass
from math import isfinite
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Member:
    id: str
    weights: Mapping[str, float]


@dataclass(frozen=True)
class Place:
    id: str
    kind: str  # attraction 或 restaurant
    features: Mapping[str, float]


@dataclass(frozen=True)
class PreferenceEvaluation:
    member_ids: tuple[str, ...]
    place_ids: tuple[str, ...]
    utility_matrix: tuple[tuple[float, ...], ...]
    selected_place_ids: tuple[str, ...]
    member_satisfaction: tuple[float, ...]
    mean_satisfaction: float
    min_satisfaction: float


def _validate_values(values: Mapping[str, float], label: str) -> None:
    if not values:
        raise ValueError(f"{label}不能为空")
    for key, value in values.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"{label}维度名必须是非空字符串")
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not isfinite(value) or not 0 <= value <= 1):
            raise ValueError(f"{label}.{key}必须是[0,1]内的有限数值")


def _validate_ids(ids: Sequence[str], label: str) -> None:
    if any(not isinstance(item, str) or not item.strip() for item in ids):
        raise ValueError(f"{label}必须是非空字符串")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{label}不能重复")


def evaluate_preferences(
    members: Sequence[Member],
    places: Sequence[Place],
    selected_place_ids: Sequence[str],
) -> PreferenceEvaluation:
    """矩阵按输入顺序排列；满意度按所选地点等权平均。

    所有成员和地点须使用完全相同的维度。零权重允许，但每人总权重须大于零。
    空成员、空地点、空选择和重复选择均报 ValueError，避免含糊的平均值。
    """
    if not members or not places or not selected_place_ids:
        raise ValueError("成员、地点和已选地点均不能为空")
    member_ids = tuple(member.id for member in members)
    place_ids = tuple(place.id for place in places)
    selected = tuple(selected_place_ids)
    _validate_ids(member_ids, "成员ID")
    _validate_ids(place_ids, "地点ID")
    _validate_ids(selected, "已选地点ID")

    dimensions = tuple(members[0].weights)
    for member in members:
        _validate_values(member.weights, f"成员{member.id}权重")
        if set(member.weights) != set(dimensions):
            raise ValueError("所有成员必须使用相同维度")
        if sum(member.weights.values()) <= 0:
            raise ValueError("成员总权重必须大于零")
    for place in places:
        if place.kind not in ("attraction", "restaurant"):
            raise ValueError("地点类型必须为attraction或restaurant")
        _validate_values(place.features, f"地点{place.id}特征")
        if set(place.features) != set(dimensions):
            raise ValueError("地点特征与成员权重的维度必须完全一致")

    index = {place_id: i for i, place_id in enumerate(place_ids)}
    if any(place_id not in index for place_id in selected):
        raise ValueError("已选地点ID必须存在于候选地点中")
    matrix = tuple(
        tuple(sum(member.weights[d] * place.features[d] for d in dimensions)
              / sum(member.weights.values()) for place in places)
        for member in members
    )
    satisfaction = tuple(
        sum(row[index[place_id]] for place_id in selected) / len(selected)
        for row in matrix
    )
    return PreferenceEvaluation(
        member_ids, place_ids, matrix, selected, satisfaction,
        sum(satisfaction) / len(satisfaction), min(satisfaction),
    )
