import base64
import json
import os
import threading
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from shixing_ai.api import PREFIX, dispatch
from shixing_ai.understand import PLACES, preferences, parse
from shixing_algorithms.mvp_server import create_server

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "platform/docs/examples"


def example(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


class TestUnderstanding(unittest.TestCase):
    def test_alias_order_price_and_dedup(self):
        data = parse({"city": "成都市", "text": "锦里，武 侯 祠 门票50.50元 玩1.5小时。锦里古街"})
        self.assertEqual([p["placeId"] for p in data["items"]], ["jinli", "wuhou"])
        self.assertEqual(data["items"][1]["priceCents"], 5050)
        self.assertEqual(data["items"][1]["recommendedDurationMinutes"], 90)

    def test_unknown(self):
        for city, text in [("上海", "人民公园"), ("成都", "推荐小吃和摄影")]:
            self.assertEqual(parse({"city": city, "text": text})["total"], 0)

    def test_member(self):
        data = preferences({"memberId": "m1", "city": "成都",
                            "text": "人均预算500元，喜欢历史和拍照，必去武侯祠，不去锦里，不想爬山，不吃辣，坐地铁"})
        self.assertEqual(data["budgetCents"], 50000)
        self.assertEqual(data["required"], ["wuhou"])
        self.assertEqual(data["excluded"], ["jinli"])
        self.assertEqual(data["avoid"], ["爬山", "辣"])
        self.assertEqual(data["transport"], "地铁")
        self.assertEqual(data["member"]["weights"], {"历史": 1, "摄影": 1, "自然": 0, "娱乐": 0, "美食": 0, "建筑": 0})

    def test_group_budget_and_conflict(self):
        data = preferences({"memberId": "m2", "city": "成都", "text": "团队预算2000元，必去锦里，不去锦里"})
        self.assertIsNone(data["budgetCents"])
        self.assertTrue(any("排除" in warning for warning in data["warnings"]))

    def test_knowledge_graph(self):
        for place in PLACES.values():
            self.assertTrue(set(place["related"]).issubset(PLACES))
            self.assertEqual(parse({"city": place["city"], "text": place["name"]})["items"][0]["placeId"], place["id"])

    @unittest.skipUnless(os.getenv("SHIXING_TEST_FONT"), "设置中文字体路径启用真实 OCR")
    def test_ocr(self):
        from PIL import Image, ImageDraw, ImageFont
        image = Image.new("RGB", (980, 220), "white")
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(os.environ["SHIXING_TEST_FONT"], 52)
        draw.text((35, 20), "成都旅行  先去武侯祠，再逛锦里", fill="black", font=font)
        draw.text((35, 110), "下午到人民公园喝茶", fill="black", font=font)
        buf = BytesIO()
        image.save(buf, format="PNG")
        data = parse({"city": "成都", "imageBase64": base64.b64encode(buf.getvalue()).decode()})
        self.assertEqual([p["placeId"] for p in data["items"]], ["wuhou", "jinli", "renmin"])


class TestAIContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(port=0)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join(timeout=2)

    def setUp(self):
        self.request = example("ai-narration.request.json")
        env = patch.dict(os.environ, {"SHIXING_CHAT_URL": "", "SHIXING_MODEL": "", "SHIXING_API_KEY": ""})
        env.start()
        self.addCleanup(env.stop)

    def post(self, action, payload):
        url = f"http://127.0.0.1:{self.server.server_port}{PREFIX}{action}"
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        try:
            response = urlopen(Request(url, data=body, headers={"Content-Type": "application/json"}), timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_exact_frontend_example(self):
        status, result = self.post("narration", self.request)
        template = example("ai-narration.response.json")
        self.assertEqual(status, 200)
        self.assertEqual(set(result), set(template))
        self.assertEqual(set(result["data"]), set(template["data"]))
        self.assertEqual(result["meta"]["source"], "mock")
        self.assertTrue(result["requestId"].startswith("req_"))
        self.assertEqual(result["data"]["sources"], ["knowledge.json#renmin", "knowledge.json#wuhou"])
        self.assertIn("甜水面", result["data"]["text"])

    def test_http_errors(self):
        for action, value in [("narration", {}), ("narration", b"{"), ("parse", []),
                              ("parse", {"city": "成都", "imageBase64": "bad!"}),
                              ("preferences", {"memberId": "m1", "city": "成都", "text": 12})]:
            status, body = self.post(action, value)
            self.assertEqual(status, 400)
            self.assertEqual(set(body["error"]), {"code", "message", "details"})
            self.assertFalse(body["success"])
        self.assertEqual(self.post("missing", {})[0], 404)

    def test_extensions(self):
        for action in ("parse", "preferences"):
            status, response = self.post(action, example("ai-" + action + ".request.json"))
            self.assertEqual(status, 200)
            self.assertEqual(response["data"], example("ai-" + action + ".response.json")["data"])

    def test_personalization(self):
        self.request["context"] = {"activities": ["wuhou"], "interests": ["摄影"], "next": "jinli", "mode": "short"}
        result = self.post("narration", self.request)[1]["data"]
        self.assertIn("镜头", result["text"])
        self.assertIn("锦里古街", result["text"])
        self.request["context"]["question"] = "附近还有什么？"
        self.assertIn("关联游览点", self.post("narration", self.request)[1]["data"]["text"])
        self.request["context"]["question"] = "门票多少钱？"
        result = self.post("narration", self.request)[1]["data"]
        self.assertEqual(result["sources"], [])
        self.assertIn("资料不足", result["text"])

    def test_model_adapter_and_fallback(self):
        config = {"SHIXING_CHAT_URL": "https://example.invalid/chat/completions",
                  "SHIXING_MODEL": "test", "SHIXING_API_KEY": "local-test"}
        self.request["context"] = {"activities": ["wuhou"]}
        with patch.dict(os.environ, config), patch("shixing_ai.model.urlopen") as send:
            reply = {"choices": [{"message": {"content": "武侯祠的竹影映在红墙上。"}}]}
            send.return_value.__enter__.return_value.read.return_value = json.dumps(reply).encode()
            self.assertEqual(dispatch(PREFIX + "narration", self.request)["meta"]["engine"], "model")
            send.side_effect = TimeoutError
            self.assertEqual(dispatch(PREFIX + "narration", self.request)["meta"]["engine"], "fallback")
