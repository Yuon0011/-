"""旅游AI项目 V1.0 最小可运行示例。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shixing_algorithms import Member, Place
from shixing_algorithms.joint_selection import JointCandidate
from shixing_algorithms.planner import TripRequest, plan_trip
from shixing_algorithms.route_optimization import RoutePlace


def build_request() -> TripRequest:
    members = (
        Member("culture_fan", {"culture": 0.9, "food": 0.2}),
        Member("food_fan", {"culture": 0.2, "food": 0.9}),
    )
    candidates = (
        JointCandidate(
            Place("museum", "attraction", {"culture": 0.9, "food": 0.2}),
            ticket_prices=(1000, 500),
        ),
        JointCandidate(
            Place("park", "attraction", {"culture": 0.6, "food": 0.3}),
            ticket_prices=(200, 200),
        ),
        JointCandidate(
            Place("food", "restaurant", {"culture": 0.2, "food": 0.95}),
            meal_price=700,
            diners=2,
        ),
        JointCandidate(
            Place("cafe", "restaurant", {"culture": 0.3, "food": 0.7}),
            meal_price=400,
            diners=2,
        ),
    )
    route_places = (
        RoutePlace("museum", "attraction", 30, 0, 300),
        RoutePlace("park", "attraction", 20, 0, 300),
        RoutePlace("food", "restaurant", 30, 40, 260),
        RoutePlace("cafe", "restaurant", 20, 0, 300),
    )
    nodes = ("hotel", "museum", "park", "food", "cafe")
    travel_times = {
        (a, b): 8 + abs(nodes.index(a) - nodes.index(b)) * 3
        for a in nodes for b in nodes if a != b
    }
    travel_costs = {
        (a, b): 80 + abs(nodes.index(a) - nodes.index(b)) * 40
        for a in nodes for b in nodes if a != b
    }
    return TripRequest(
        members=members,
        candidates=candidates,
        places=route_places,
        travel_times=travel_times,
        travel_costs=travel_costs,
        start_id="hotel",
        end_id="hotel",
        budget=5000,
        start_time=30,
        end_by=300,
        min_attractions=1,
        min_restaurants=1,
    )


def main() -> None:
    request = build_request()
    for method in ("exhaustive", "greedy", "2opt", "alns"):
        plan = plan_trip(
            request,
            method=method,
            objective="min",
            seed=7,
            max_iterations=30,
            time_limit=1.0,
        )
        print(f"\n[{method}]")
        print(json.dumps(plan.as_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

