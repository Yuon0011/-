import json
import os
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from shixing_ai.deepseek_report import export
from shixing_ai.model import DEEPSEEK_URL


class DeepSeekReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = tmp.name
        env = patch.dict(os.environ, {"DEEPSEEK_API_KEY":"dummy-private-value",
                                      "DEEPSEEK_CHAT_URL":"","DEEPSEEK_MODEL":""})
        env.start()
        self.addCleanup(env.stop)

    @patch("shixing_ai.model.urlopen")
    def test_offline(self,call):
        path = export(self.folder)
        call.assert_not_called()
        result = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
        self.assertEqual(result["deepseek"]["status"],"skipped")
        self.assertEqual(result["local"]["summary"]["accepted"],5)

    @patch("shixing_ai.model.urlopen")
    def test_mixed(self,call):
        call.return_value.__enter__.return_value.read.return_value=json.dumps({
            "choices":[{"message":{"content":"武侯祠红墙竹影"}}],
            "usage":{"prompt_tokens":10,"completion_tokens":5}})
        path=export(self.folder,True)
        self.assertEqual(call.call_count,5)
        self.assertEqual(call.call_args.args[0].full_url,DEEPSEEK_URL)
        raw=path.with_suffix(".json").read_text(encoding="utf8")
        self.assertNotIn("dummy-private-value",raw+path.read_text(encoding="utf8"))
        s=json.loads(raw)["deepseek"]["summary"]
        self.assertEqual((s["accepted"],s["fallback"],s["inputTokens"]),(1,4,50))

    @patch("shixing_ai.model.urlopen")
    def test_denied(self,call):
        call.side_effect=HTTPError(DEEPSEEK_URL,401,"unauthorized",{},None)
        path=export(self.folder,True)
        r=json.loads(path.with_suffix(".json").read_text(encoding="utf8"))["deepseek"]
        self.assertEqual(r["summary"]["accepted"],0)
        self.assertIsNone(r["summary"]["medianMs"])
        self.assertEqual(r["rows"][0]["reason"],"http_401")

    @patch("shixing_ai.model.urlopen")
    def test_default_with_key(self,call):
        from shixing_ai.model import generate
        call.return_value.__enter__.return_value.read.return_value=json.dumps({
            "choices":[{"message":{"content":"本地测试"}}]})
        with patch.dict(os.environ,{"SHIXING_API_KEY":""}):
            self.assertEqual(generate([], "自然", "", "short")[1], "model")
        self.assertEqual(call.call_args.args[0].full_url,DEEPSEEK_URL)
        self.assertEqual(generate([], "自然", "", "short","local")[1],"local")
        self.assertEqual(call.call_count,1)
