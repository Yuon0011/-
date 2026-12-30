import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from shixing_ai.understand import parse, preferences
from shixing_algorithms.plan_comparison import compare_plans_json
from shixing_algorithms.route_preview import preview_route_json

ROOT = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.local = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value:
                url = urlsplit(value)
                if not url.scheme and not url.netloc and url.path:
                    self.local.add(url.path)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((ROOT / "examples/chengdu_full_request.json").read_text(encoding="utf8"))

    def test_platform_entrypoints_and_assets(self):
        folder = ROOT / "platform"
        for name in ("team", "vote", "guide", "inspiration", "plan", "index", "adjust", "memory"):
            self.assertTrue((folder / (name + ".html")).is_file(), name)
        for page in folder.glob("*.html"):
            parser = Links()
            parser.feed(page.read_text(encoding="utf8"))
            for url in parser.local:
                path = ROOT / url.lstrip("/") if url.startswith("/") else folder / url
                self.assertTrue(path.is_file(), (page.name, url))

    def test_ambiguous_cost_and_duration(self):
        data = parse({"city": "成都", "text": "锦里门票20元，玩1小时。锦里古街票价30元，玩90分钟。"})
        self.assertEqual(data["total"], 1)
        self.assertIsNone(data["items"][0]["priceCents"])
        self.assertIsNone(data["items"][0]["recommendedDurationMinutes"])
        self.assertEqual(len(data["warnings"]), 2)
        same = parse({"city": "成都", "text": "武侯祠门票50元玩1小时。成都武侯祠门票50元，60分钟。"})
        self.assertEqual(same["warnings"], [])
        self.assertEqual(same["items"][0]["priceCents"], 5000)

    def test_personal_range_needs_confirmation(self):
        data = preferences({"city":"成都", "text":"预算500至800元，喜欢拍照", "memberId":"m1"})
        self.assertIsNone(data["budgetCents"])
        self.assertTrue(data["warnings"])

    def test_demo_dimensions(self):
        expected = {"美食", "历史", "自然", "摄影", "娱乐", "建筑"}
        for key, field in (("members", "weights"), ("places", "features")):
            for row in self.payload[key]:
                self.assertEqual(set(row[field]), expected)
        self.assertEqual(self.payload["members"][3]["weights"]["娱乐"], 1)

    def test_boundary(self):
        for budget, code, gap in ((20000,"BUDGET_LOWER_BOUND_EXCEEDED",14000),
                                  (33900,"BUDGET_LOWER_BOUND_EXCEEDED",100),
                                  (34000,"TRANSPORT_BUDGET_LOWER_BOUND",3000)):
            self.payload["constraints"]["budget"] = budget
            r = compare_plans_json(self.payload)
            self.assertEqual(r["status"], "PROVEN_INFEASIBLE")
            self.assertEqual(r["strategyRuns"], [])
            self.assertEqual(r["diagnostics"]["feasibility"]["reason_code"], code)
            self.assertEqual(r["diagnostics"]["feasibility"]["deficit"], gap)

    def test_timeout_is_not_infeasibility(self):
        with patch("shixing_algorithms.plan_comparison.monotonic", side_effect=[0,100,101,102,103]):
            data = compare_plans_json(self.payload)
        self.assertEqual(data["status"], "SEARCH_TIMEOUT")
        self.assertEqual(data["plans"], [])
        self.assertTrue(all(r["solverStatus"] == "SEARCH_TIMEOUT" for r in data["strategyRuns"]))

    def test_closed_stop(self):
        order = ["kuanzhai","renmin","wuhou","dongjiao","jiuyan","jianshe"]
        self.payload["order"] = order
        result = preview_route_json(dict(self.payload,closedPlaceId="kuanzhai"))
        self.assertTrue(result["success"])
        self.assertIsNotNone(result["change"]["replacementId"])
        self.assertNotIn("kuanzhai",result["route"]["order"])
        self.assertEqual(result["route"]["order"][1:],order[1:])
        for place in ("wuhou", "jianshe", "unknown"):
            self.assertFalse(preview_route_json(dict(self.payload,closedPlaceId=place))["success"])
        self.payload["constraints"]["excluded"] = [
            p["id"] for p in self.payload["places"] if p["id"] not in order]
        result = preview_route_json(dict(self.payload,closedPlaceId="kuanzhai"))
        self.assertEqual(result["route"]["order"],order[1:])
        self.assertIsNone(result["change"]["replacementId"])

    def test_exhaustion_is_not_timeout(self):
        self.payload["places"] = [p for p in self.payload["places"] if p["id"] in ("renmin","jianshe")]
        for p in self.payload["places"]:
            p.update(opens=510,closes=600,duration=60)
        self.payload["constraints"]["required"] = []
        data = compare_plans_json(self.payload)
        self.assertEqual(data["status"],"PROVEN_INFEASIBLE")
        self.assertEqual(data["diagnostics"]["feasibility"]["reason_code"],"EXHAUSTED_ORDERS")
        self.assertFalse(data["diagnostics"]["feasibility"]["search_skipped"])

    def test_manual_order(self):
        self.payload["order"] = ["kuanzhai","renmin","wuhou","dongjiao","jiuyan","jianshe"]
        result = preview_route_json(self.payload)
        self.assertTrue(result["success"],result)
        self.assertEqual(result["route"]["order"], self.payload["order"])
        self.assertEqual(result["costs"]["total"],39400)
        self.assertTrue(result["constraints"]["satisfied"])
        for invalid in ([], None, ["renmin"], ["bad"], ["wuhou","wuhou"], [{}]):
            self.assertFalse(preview_route_json(dict(self.payload,order=invalid))["success"])
        self.payload["constraints"]["budget"] = 39399
        self.assertEqual(preview_route_json(self.payload)["error"]["code"], "ORDER_INFEASIBLE")
        self.payload["constraints"]["budget"] = 39400
        self.assertTrue(preview_route_json(self.payload)["success"])
        self.payload["route"]["end_by"] = 1200
        self.assertFalse(preview_route_json(self.payload)["success"])
