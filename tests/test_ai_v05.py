import unittest
from unittest.mock import patch
from shixing_ai.api import dispatch, PREFIX
from shixing_ai.retrieval import search, EDGES, PLACES
from shixing_ai.validation import Invalid


class KnowledgeTests(unittest.TestCase):
    def test_graph(self):
        for a,r,b in EDGES:
            if r=="related":
                self.assertIn(b,PLACES)
        result=dispatch(PREFIX+"graph",dict(placeId="wuhou",query="取景"))["data"]
        self.assertTrue(result["edges"])
        self.assertEqual(result["hits"][0]["topic"],"摄影")
        with self.assertRaises(Invalid):
            search("wuhou","历史","bad")

    def test_suggest(self):
        p=dispatch(PREFIX+"suggest",dict(city="成都",name="武侯词"))
        self.assertEqual(p["data"]["candidates"][0]["placeId"],"wuhou")

    def test_merge(self):
        with patch("shixing_ai.ocr.read_lines",side_effect=[
                [dict(text="武侯祠门票50元",confidence=.9)],
                [dict(text="武侯祠门票60元",confidence=.8)]]):
            r=dispatch(PREFIX+"parse",dict(city="成都",images=["a","b"]))["data"]
            self.assertEqual(r["total"],1)
            self.assertIsNone(r["items"][0]["priceCents"])
            self.assertEqual(len(r["pages"]),2)

    def test_followup(self):
        ctx=dict(activities=["武侯祠"],question="详细点",history=["怎么拍照"],provider="local")
        p=dict(planId="a",dayId="b",city="成都",tone="标准",context=ctx)
        self.assertIn("镜头",dispatch(PREFIX+"narration",p)["data"]["text"])
        ctx["provider"]="other"
        with self.assertRaises(Invalid):
            dispatch(PREFIX+"narration",p)

    def test_provider_usage(self):
        import os
        import json
        cfg = dict(QWEN_MODEL="example",QWEN_CHAT_URL="https://example.invalid/chat",
                   QWEN_API_KEY="test",QWEN_INPUT_PER_MILLION="1",QWEN_OUTPUT_PER_MILLION="2")
        with patch.dict(os.environ,cfg), patch("shixing_ai.model.urlopen") as call:
            call.return_value.__enter__.return_value.read.return_value = json.dumps({
                "choices":[{"message":{"content":"武侯祠红墙竹影"}}],
                "usage":{"prompt_tokens":100,"completion_tokens":10}})
            req=dict(planId="p",dayId="d",city="成都",tone="自然",
                     context=dict(activities=["武侯祠"],provider="qwen"))
            meta=dispatch(PREFIX+"narration",req)["meta"]
            self.assertEqual(meta["engine"],"model")
            self.assertEqual(meta["usage"]["cost"],0.00012)
