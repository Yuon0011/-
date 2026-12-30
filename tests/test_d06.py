import os
import json
import unittest
from unittest.mock import patch
from shixing_ai.api import dispatch,PREFIX
from shixing_ai.validation import Invalid
from shixing_ai.retrieval import search


class V06(unittest.TestCase):
    def test_city(self):
        for city,place in [("西安","钟楼"),("杭州","断桥")]:
            req={"text":place,"city":city}
            self.assertEqual(dispatch(PREFIX+"parse",req)["data"]["total"],1)
            req["city"]="成都"
            self.assertEqual(dispatch(PREFIX+"parse",req)["data"]["total"],0)

    def test_graph(self):
        p=dict(placeId="renmin",depth=2)
        two=dispatch(PREFIX+"graph",p)["data"]
        self.assertTrue(any(e["subject"]=="kuanzhai" for e in two["edges"]))
        with self.assertRaises(Invalid):
            dispatch(PREFIX+"graph",dict(p,depth=5))

    def test_fallback(self):
        with patch.dict(os.environ,{"SHIXING_BGE_DIR":""}):
            self.assertEqual(search("wuhou","摄影","fusion")[0]["backend"],"character")
            with self.assertRaises(Invalid):
                search("wuhou","摄影","semantic")

    @unittest.skipUnless(os.getenv("SHIXING_BGE_DIR"),"optional model")
    def test_bge(self):
        self.assertEqual(search("wuhou","摄影","fusion")[0]["backend"],"bge")

    def test_vision(self):
        req=dict(city="成都",imageBase64="/9j/AA==")
        with patch.dict(os.environ,dict(SHIXING_VISION_URL="https://test.invalid",SHIXING_VISION_MODEL="example",
                                        SHIXING_VISION_API_KEY="test")),patch("shixing_ai.vision.urlopen") as call:
            with self.assertRaises(Invalid):
                dispatch(PREFIX+"vision",req)
            call.assert_not_called()
            call.return_value.__enter__.return_value.read.return_value=json.dumps(
                {"choices":[{"message":{"content":"武侯祠"}}]})
            self.assertEqual(dispatch(PREFIX+"vision",dict(req,consent=True))["data"]["total"],1)

    def test_unrelated(self):
        with patch("shixing_ai.model.generate",return_value=("武侯祠和西安钟楼","model")):
            data=dispatch(PREFIX+"narration",dict(planId="p",dayId="d",city="成都",tone="自然",
                                                   context=dict(activities=["武侯祠"])))
            self.assertEqual(data["meta"]["engine"],"fallback")
