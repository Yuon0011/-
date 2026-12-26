import copy
import json
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from shixing_algorithms.ai_integration import run_ai_pipeline
from shixing_algorithms.mvp_server import create_server


ROOT = Path(__file__).resolve().parents[1]


def matrix(nodes, base, step):
    return {
        source: {
            target: 0 if source == target else base + step * abs(i - j)
            for j, target in enumerate(nodes)
        }
        for i, source in enumerate(nodes)
    }


def base_plan():
    nodes = ["hotel", "renmin", "wuhou", "jinli", "jianshe"]
    return {
        "members": [
            {"id": "m1", "weights": {"美食": 1, "历史": 0, "自然": 0, "摄影": 1, "娱乐": 0, "建筑": 0}},
            {"id": "m2", "weights": {"美食": 1, "历史": 0, "自然": 0, "摄影": 0, "娱乐": 0, "建筑": 1}},
        ],
        "places": [
            {"id": "renmin", "kind": "attraction", "features": {"美食": 1, "历史": 0, "自然": 0, "摄影": 1, "娱乐": 0, "建筑": 1}, "ticket_prices": [0, 0], "duration": 90, "opens": 390, "closes": 1320},
            {"id": "wuhou", "kind": "attraction", "features": {"美食": 0, "历史": 1, "自然": 0, "摄影": 1, "娱乐": 0, "建筑": 1}, "ticket_prices": [5000, 5000], "duration": 120, "opens": 480, "closes": 1080},
            {"id": "jinli", "kind": "attraction", "features": {"美食": 1, "历史": 1, "自然": 0, "摄影": 1, "娱乐": 0, "建筑": 1}, "ticket_prices": [0, 0], "duration": 90, "opens": 0, "closes": 1440},
            {"id": "jianshe", "kind": "restaurant", "features": {"美食": 1, "历史": 0, "自然": 0, "摄影": 0, "娱乐": 0, "建筑": 0}, "meal_price": 3500, "diners": 2, "duration": 60, "opens": 660, "closes": 1380},
        ],
        "route": {"start_id": "hotel", "end_id": "hotel", "start_time": 480, "end_by": 1320},
        "travel": {"times": matrix(nodes, 10, 2), "costs": matrix(nodes, 100, 25)},
        "constraints": {"budget": 200000, "min_attractions": 1, "min_restaurants": 1, "required": [], "excluded": []},
        "algorithm": {"method": "alns", "objective": "min", "seed": 7, "max_iterations": 10, "time_limit": 0.5},
    }


def pipeline_payload():
    return {
        "city": "成都",
        "guide": {"text": "先去武侯祠，门票50元，游玩2小时，再逛锦里，最后到建设巷吃小吃。"},
        "members": [
            {"id": "m1", "text": "人均预算500元，喜欢历史和拍照，必去武侯祠，不去锦里。"},
            {"id": "m2", "text": "人均预算500元，喜欢美食和建筑，想去建设巷。"},
        ],
        "plan": base_plan(),
        "tone": "轻松、具体、不要导游腔",
        "mode": "short",
    }


class AIIntegrationTests(unittest.TestCase):
    def test_pipeline_uses_real_d_and_c(self):
        result = run_ai_pipeline(pipeline_payload())
        self.assertTrue(result["success"], result)
        self.assertEqual(result["extraction"]["recognized_place_ids"], ["wuhou", "jinli", "jianshe"])
        self.assertEqual(result["extraction"]["budget_from_ai"], 100000)
        self.assertTrue(result["plan"]["constraints"]["satisfied"])
        self.assertIn("wuhou", result["plan"]["recommendations"]["attractions"])
        self.assertIsNotNone(result["narration"])
        self.assertIn("武侯祠", result["narration"]["data"]["text"])

    def test_unknown_place_is_not_fabricated(self):
        payload = pipeline_payload()
        payload["guide"] = {"text": "去一个月球上的秘密景点"}
        result = None
        with self.assertRaises(Exception) as error:
            run_ai_pipeline(payload)
        self.assertIn("没有识别到", str(error.exception))

    def test_conflicting_ai_constraints_fail(self):
        payload = pipeline_payload()
        payload["members"][1]["text"] = "人均预算500元，喜欢美食，必去锦里，不去锦里。"
        with self.assertRaises(Exception) as error:
            run_ai_pipeline(payload)
        self.assertIn("必去和排斥", str(error.exception))


class AIIntegrationHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0, web_root=ROOT / "web")
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def post(self, path, payload):
        request = Request(
            self.base_url + path,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=10) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            try:
                return error.code, json.load(error)
            finally:
                error.close()

    def test_unified_endpoint_and_d_endpoints(self):
        status, result = self.post("/api/v1/ai/plan", pipeline_payload())
        self.assertEqual(status, 200)
        self.assertTrue(result["success"])
        self.assertIn("plan", result)
        self.assertIn("narration", result)
        status, parsed = self.post("/api/v1/ai/parse", {"city": "成都", "text": "武侯祠和锦里"})
        self.assertEqual(status, 200)
        self.assertEqual([item["placeId"] for item in parsed["data"]["items"]], ["wuhou", "jinli"])

    def test_unified_endpoint_rejects_empty_extraction(self):
        payload = pipeline_payload()
        payload["guide"] = {"text": "这里没有可识别的地点"}
        status, result = self.post("/api/v1/ai/plan", payload)
        self.assertEqual(status, 422)
        self.assertEqual(result["error"]["code"], "AI_EXTRACTION_EMPTY")

    def test_a_frontend_assets_are_served(self):
        for path in (
            "/platform/inspiration.html",
            "/platform/team.html",
            "/platform/plan.html",
            "/platform/assets/js/services/ai.js",
            "/platform/assets/js/services/ai-integration.js",
        ):
            with urlopen(self.base_url + path, timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.read())
