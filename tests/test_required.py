import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from shixing_algorithms.rooms import room
from shixing_algorithms.route_preview import preview_route_json
from shixing_ai.understand import preferences, parse


class RequiredTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples/chengdu_full_request.json"
        self.req = json.loads(path.read_text(encoding="utf8"))
        self.req["order"] = ["kuanzhai","renmin","wuhou","dongjiao","jiuyan","jianshe"]

    def test_rooms(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"SHIXING_DB": folder+"/team.db"}):
            _, a = room(dict(action="create"))
            _, b = room(dict(action="join", code=a["code"]))
            self.assertEqual(room(dict(a, action="save"))[0], 409)
            self.assertEqual(room(dict(b, action="publish"))[0], 403)
            self.assertEqual(room(dict(a, action="read", token="wrong"))[0], 403)
            _, saved = room(dict(b, action="save", prefs={"budget":123}, votes={"jinli":"like"}))
            self.assertEqual(saved["ballots"]["m2"]["jinli"], "like")
            _, restored = room(dict(a, action="read"))
            self.assertEqual(restored["prefs"]["m2"]["budget"], 123)
            self.assertNotIn("seats", restored)
            for status in (200,200,409):
                self.assertEqual(room(dict(action="join",code=a["code"]))[0],status)

    def test_personal_cap(self):
        self.req["constraints"]["splitEqually"] = True
        for member in self.req["members"]:
            member["limitCents"] = 50000
        self.req["members"][0]["limitCents"] = 9849
        self.assertFalse(preview_route_json(self.req)["success"])
        self.req["members"][0]["limitCents"] = 9850
        self.assertTrue(preview_route_json(self.req)["success"])

    def test_dietary(self):
        self.req["constraints"]["dietary"] = ["花生"]
        self.assertFalse(preview_route_json(self.req)["success"])
        for item in self.req["places"]:
            if item["kind"] == "restaurant":
                item["confirmedAvoid"] = ["花生"]
        self.assertTrue(preview_route_json(self.req)["success"])

    def test_meal(self):
        self.req["constraints"]["mealWindow"] = "lunch"
        self.assertFalse(preview_route_json(self.req)["success"])

    def test_progress(self):
        original = preview_route_json(self.req)["route"]["visits"]
        now = original[0]["departure"] + 5
        self.req["progress"] = dict(completed=["kuanzhai"], starts=[original[0]["start"]], now=now, optimize=True)
        result = preview_route_json(self.req)
        self.assertTrue(result["success"], result)
        visits = result["route"]["visits"]
        self.assertEqual(visits[0], original[0])
        self.assertGreaterEqual(visits[1]["start"], now+self.req["travel"]["times"]["kuanzhai"][visits[1]["place_id"]])
        self.assertFalse(preview_route_json(dict(self.req,closedPlaceId="kuanzhai"))["success"])
        self.req["progress"]["now"] = 1439
        self.assertFalse(preview_route_json(self.req)["success"])

    def test_intent(self):
        p = preferences(dict(memberId="m1",city="成都",text="不愿意去锦里，花生过敏，不吃辣"))
        self.assertIn("jinli",p["excluded"])
        self.assertEqual(p["avoid"],["花生","辣"])
        self.assertFalse(parse(dict(text="上海人民公园",city="成都"))["items"])
