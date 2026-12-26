"""旅游AI项目：多人偏好评价与 V1.0 统一规划入口。"""

from .preferences import Member, Place, PreferenceEvaluation, evaluate_preferences
from .planner import TripPlan, TripRequest, plan_trip
from .service import RequestFormatError, plan_trip_json, plan_trip_json_text
from .plan_comparison import compare_plans_json

__all__ = [
    "Member", "Place", "PreferenceEvaluation", "evaluate_preferences",
    "TripRequest", "TripPlan", "plan_trip",
    "RequestFormatError", "plan_trip_json", "plan_trip_json_text", "compare_plans_json",
]
