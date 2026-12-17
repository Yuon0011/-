"""完整的前后端 JSON 调用示例。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shixing_algorithms.service import plan_trip_json_text


def build_request() -> dict:
    nodes = ["hotel", "museum", "park", "food", "cafe"]
    times = {
        source: {target: 10 + abs(nodes.index(source) - nodes.index(target)) * 3
                 for target in nodes if target != source}
        for source in nodes
    }
    costs = {
        source: {target: 100 + abs(nodes.index(source) - nodes.index(target)) * 50
                 for target in nodes if target != source}
        for source in nodes
    }
    return {
        "members": [
            {"id": "alice", "weights": {"culture": 0.9, "nature": 0.6, "food": 0.3}},
            {"id": "bob", "weights": {"culture": 0.3, "nature": 0.7, "food": 0.9}},
        ],
        "places": [
            {"id": "museum", "kind": "attraction",
             "features": {"culture": 0.95, "nature": 0.2, "food": 0.1},
             "ticket_prices": [1000, 500], "duration": 30, "opens": 0, "closes": 200},
            {"id": "park", "kind": "attraction",
             "features": {"culture": 0.2, "nature": 0.9, "food": 0.1},
             "ticket_prices": [200, 200], "duration": 20, "opens": 0, "closes": 200},
            {"id": "food", "kind": "restaurant",
             "features": {"culture": 0.1, "nature": 0.2, "food": 0.95},
             "meal_price": 700, "diners": 2, "duration": 30, "opens": 50, "closes": 150},
            {"id": "cafe", "kind": "restaurant",
             "features": {"culture": 0.2, "nature": 0.3, "food": 0.7},
             "meal_price": 400, "diners": 2, "duration": 20, "opens": 0, "closes": 200},
        ],
        "route": {"start_id": "hotel", "end_id": "hotel", "start_time": 0, "end_by": 200},
        "travel": {"times": times, "costs": costs},
        "constraints": {
            "budget": 4000,
            "min_attractions": 1,
            "min_restaurants": 1,
            "required": [],
            "excluded": [],
        },
        "algorithm": {
            "method": "alns",
            "objective": "min",
            "seed": 7,
            "max_iterations": 30,
            "time_limit": 2.0,
        },
    }


if __name__ == "__main__":
    response = json.loads(plan_trip_json_text(json.dumps(build_request())))
    print(json.dumps(response, ensure_ascii=False, indent=2))
