import json
import threading
import unittest
from unittest.mock import patch
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from shixing_algorithms.mvp_server import create_server


ROOT = Path(__file__).resolve().parents[1]


class MVPServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0, web_root=ROOT / "web")
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        host, port = cls.server.server_address
        cls.base_url = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def get_json(self, path):
        with urlopen(self.base_url + path, timeout=3) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    def post_json(self, path, payload):
        request = Request(
            self.base_url + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            response = urlopen(request, timeout=10)
            return response.status, json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            try:
                return error.code, json.loads(error.read().decode("utf-8"))
            finally:
                error.close()

    def test_health(self):
        status, data = self.get_json("/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

    def test_platform_assets_and_isolation(self):
        for path in ("team.html", "vote.html", "plan.html", "assets/js/services/planning.js",
                     "assets/css/product.css"):
            with urlopen(self.base_url + "/platform/" + path, timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.read())
        for path in ("../web/index.html", "docs/api-contract.draft.md"):
            with self.assertRaises(HTTPError) as ctx:
                urlopen(self.base_url + "/platform/" + path, timeout=3)
            with ctx.exception as error:
                self.assertEqual(error.code, 404)

    def test_algorithm_error_is_structured(self):
        with patch("shixing_algorithms.mvp_server.plan_trip_json", side_effect=RuntimeError("internal")), self.assertLogs():
            status, body = self.post_json("/api/plan", {})
        self.assertEqual(status, 500)
        self.assertEqual(body["error"]["code"], "PLANNING_ERROR")
        self.assertNotIn("internal", str(body))

    def test_infeasible_is_not_an_http_error(self):
        payload = json.loads((ROOT / "examples/mvp_demo_request.json").read_text(encoding="utf-8"))
        payload["constraints"]["budget"] = 0
        status, body = self.post_json("/api/plan", payload)
        self.assertEqual(status, 200)
        self.assertFalse(body["success"])
        self.assertTrue(body["diagnostics"]["failure_reason"])

    def test_index_page(self):
        with urlopen(self.base_url + "/", timeout=3) as response:
            body = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn("旅游规划演示", body)
        self.assertIn("/api/plan", body)

    def test_plan_endpoint_with_frozen_demo_data(self):
        payload = json.loads((ROOT / "examples" / "mvp_demo_request.json").read_text(encoding="utf-8"))
        status, data = self.post_json("/api/plan", payload)
        self.assertEqual(status, 200)
        self.assertTrue(data["success"])
        self.assertTrue(data["constraints"]["satisfied"])
        self.assertIn("recommendation_reasons", data)

    def test_invalid_json_returns_400(self):
        request = Request(
            self.base_url + "/api/plan",
            data=b"{",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=3)
        try:
            body = json.loads(context.exception.read().decode("utf-8"))
        finally:
            context.exception.close()
        self.assertEqual(context.exception.code, 400)
        self.assertEqual(body["error"]["code"], "INVALID_JSON")

    def test_invalid_request_returns_400(self):
        status, data = self.post_json("/api/plan", {"members": []})
        self.assertEqual(status, 400)
        self.assertEqual(data["error"]["code"], "INVALID_REQUEST")

    def test_unknown_path_returns_404(self):
        with self.assertRaises(HTTPError) as context:
            urlopen(self.base_url + "/missing", timeout=3)
        try:
            self.assertEqual(context.exception.code, 404)
        finally:
            context.exception.close()


if __name__ == "__main__":
    unittest.main()
