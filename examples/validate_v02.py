"""复跑计划书的成都四人样例。需在仓库根目录执行 python -m examples.validate_v02。"""

import json
from copy import deepcopy
from pathlib import Path

from shixing_algorithms.plan_comparison import compare_plans_json
from shixing_algorithms.route_preview import preview_route_json


def check(result, payload):
    seen = set()
    for plan in result["plans"]:
        route = plan["route"]
        costs = plan["costs"]
        limits = payload["constraints"]
        timing = payload["route"]
        places = {p["id"]: p for p in payload["places"]}
        order = route["order"]
        assert len(set(order)) == len(order) and set(limits["required"]) <= set(order)
        assert not set(limits["excluded"]).intersection(order)
        assert len(order) == len(route["visits"])
        assert tuple(order) not in seen
        seen.add(tuple(order))
        now, previous = timing["start_time"], timing["start_id"]
        fare = transit = waiting = tickets = dining = 0
        for pid, visit in zip(order, route["visits"]):
            place = places[pid]
            assert pid == visit["place_id"]
            minutes = payload["travel"]["times"][previous][pid]
            fare += payload["travel"]["costs"][previous][pid]
            transit += minutes
            assert now + minutes == visit["arrival"]
            start = max(visit["arrival"], place["opens"])
            assert start == visit["start"] and start - visit["arrival"] == visit["waiting"]
            waiting += visit["waiting"]
            now = start + place["duration"]
            assert now == visit["departure"] and now <= place["closes"]
            if place["kind"] == "restaurant":
                dining += place["meal_price"] * place["diners"]
            else:
                tickets += sum(place["ticket_prices"])
            previous = pid
        end = timing["end_id"]
        minutes = payload["travel"]["times"][previous][end]
        assert now + minutes == route["end_arrival"] <= timing["end_by"]
        assert transit + minutes == route["travel_time"] and waiting == route["waiting_time"]
        fare += payload["travel"]["costs"][previous][end]
        assert (tickets,dining,fare) == (costs["attraction"],costs["dining"],costs["transport"])
        assert tickets + dining + fare == costs["total"] <= limits["budget"]
        scores = [m["satisfaction"] for m in plan["memberSatisfaction"]]
        assert len(scores) == len(payload["members"])
        assert abs(sum(scores)/len(scores) - plan["meanSatisfaction"]) < 1e-10
        assert min(scores) == plan["minimumSatisfaction"]


def main():
    demo = json.loads(Path(__file__).with_name("chengdu_full_request.json").read_text(encoding="utf-8"))
    demo["comparison"] = {"strategies":["balanced","mean","min"], "seed":7,
                          "strategy_time_limit":3, "total_time_limit":9, "max_iterations":200}
    cases = {}
    for name in ["default", "exclude", "200", "339", "340", "timeout"]:
        request = deepcopy(demo)
        if name.isdecimal():
            request["constraints"]["budget"] = int(name)*100
        if name == "exclude":
            request["constraints"]["excluded"] = ["kuanzhai"]
        if name == "timeout":
            # 下界恰好为 370 元，搜索时限极短，检查未找到路线时的状态。
            request["constraints"]["budget"] = 37000
            request["comparison"]["total_time_limit"] = 0.0001
        response = compare_plans_json(request)
        check(response, request)
        expected = ("PROVEN_INFEASIBLE" if name.isdecimal() else
                    "SEARCH_TIMEOUT" if name == "timeout" else "SUCCESS")
        assert response["status"] == expected, (name, response)
        cases[name] = {"constraints":request["constraints"], "comparison":request["comparison"],
                       "response":response}
    plans = cases["default"]["response"]["plans"]
    assert len(plans) == 2 and plans[0]["strategies"] == ["balanced","mean"]
    assert plans[1]["minimumSatisfaction"] > plans[0]["minimumSatisfaction"]
    assert plans[0]["costs"]["total"] == 39400
    order = plans[0]["route"]["order"]
    assert order[0] == "kuanzhai"
    expected = ["museum", *order[1:]]
    alternate = next(p for p in cases["exclude"]["response"]["plans"] if "min" in p["strategies"])
    assert alternate["route"]["order"] == expected and alternate["costs"]["total"] == 39400
    cases["closure"] = preview_route_json(dict(demo, order=order, closedPlaceId="kuanzhai"))
    assert cases["closure"]["route"]["order"] == expected
    print(json.dumps(cases,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
