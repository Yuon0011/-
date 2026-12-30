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


    def test_booking_cost_and_location(self):
        base = preview_route_json(self.req)
        visits = base["route"]["visits"]
        progress = dict(completed=["kuanzhai"], starts=[visits[0]["start"]],
                        now=visits[0]["departure"]+1, location="renmin", extraPaid=101,
                        booked={"wuhou": visits[2]["start"]})
        result = preview_route_json(dict(self.req, progress=progress))
        self.assertTrue(result["success"],result)
        self.assertEqual(result["route"]["visits"][2]["start"], visits[2]["start"])
        self.assertEqual(result["costs"]["total"],39501-self.req["travel"]["costs"]["kuanzhai"]["renmin"])
        progress.update(now=1439)
        self.assertFalse(preview_route_json(dict(self.req,progress=progress,closedPlaceId="jiuyan"))["success"])
        self.assertEqual(preview_route_json(self.req),base)

    def test_vote_ranking(self):
        scores = []
        for like in (0,1):
            for m in self.req["members"]:
                m["weights"]["like:museum"] = like
            for p in self.req["places"]:
                p["features"]["like:museum"] = int(p["id"]=="museum")
            scores.append([preview_route_json(dict(self.req,order=[id]+self.req["order"][1:]))["satisfaction"]["average"]
                           for id in ["kuanzhai","museum"]])
        self.assertGreater(scores[0][0],scores[0][1])
        self.assertEqual(scores[1], [0.375, 0.375])

    def test_double_negative(self):
        p = preferences(dict(memberId="m1",city="成都",text="不是不想去锦里，但不愿意去武侯祠"))
        self.assertEqual(p["excluded"],["wuhou"])
        self.assertNotIn("jinli",p["required"])

    def test_restart_and_concurrent_writes(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Thread
        from urllib.request import Request, urlopen
        from shixing_algorithms.mvp_server import create_server

        def call(server, **data):
            request = Request("http://127.0.0.1:%d/api/v1/rooms" % server.server_port,
                              json.dumps(data).encode(), {"Content-Type":"application/json"})
            with urlopen(request,timeout=5) as res:
                return json.load(res)

        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"SHIXING_DB":folder+"/room.db"}):
            with create_server(port=0) as s:
                Thread(target=s.serve_forever,daemon=True).start()
                try:
                    a = call(s,action="create")
                    with ThreadPoolExecutor(2) as pool:
                        results = list(pool.map(room,[dict(a,action="save",prefs={"budget":n},votes={"jinli":"like"})
                                                      for n in (100,200)]))
                    self.assertEqual(sorted(r[0] for r in results),[200,409])
                    plan = dict(route={"order":["jinli"]},snapshot={"test":True})
                    saved = call(s,**dict(a,action="publish",version=2,plan=plan))
                finally:
                    s.shutdown()
            with create_server(port=0) as s:
                Thread(target=s.serve_forever,daemon=True).start()
                try:
                    self.assertEqual(call(s,**dict(a,action="read")),saved)
                finally:
                    s.shutdown()

    def test_split_remainder(self):
        self.req["constraints"]["splitEqually"] = True
        for m in self.req["members"]:
            m["limitCents"] = 9850
        self.req["travel"]["costs"]["hotel"]["kuanzhai"] += 1
        self.assertFalse(preview_route_json(self.req)["success"])
        for m in self.req["members"]:
            m["limitCents"] += 1
        self.assertEqual(preview_route_json(self.req)["costs"]["total"],39401)
