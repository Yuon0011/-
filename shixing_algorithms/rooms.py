"""Four fixed seats. Only a seat holder can update its ballot and preferences."""
import json
import os
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path


def valid_profile(profile, votes):
    if not isinstance(profile, dict) or not isinstance(votes, dict):
        return False
    for key, value in profile.items():
        if key == "budget":
            if type(value) not in (int, float) or not 0 <= value <= 10000000:
                return False
        elif key in ("pace", "transport"):
            if not isinstance(value, str) or len(value) > 30:
                return False
        elif key in ("interests", "avoid", "must", "excluded"):
            if not isinstance(value, list) or len(value) > 100 or any(
                    not isinstance(v, str) or len(v) > 80 for v in value):
                return False
        else:
            return False
    return len(votes) <= 100 and all(k.isalnum() and v in ("must", "like", "hold", "no")
                                    for k, v in votes.items())


def room(body):
    path = os.getenv("SHIXING_DB", str(Path.home() / ".shixing-rooms.sqlite3"))
    try:
        with closing(sqlite3.connect(path, timeout=4)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY, data TEXT)")
            db.execute("BEGIN IMMEDIATE")
            return dispatch(db, body)
    except sqlite3.Error:
        return 503, {"message": "团队数据库暂不可用，请重试"}


def dispatch(db, body):
    action = body.get("action")
    code = body.get("code")
    if action == "create":
        code = secrets.token_hex(8)
        state = dict(version=0, seats={}, prefs={}, ballots={}, plan=None)
    else:
        row = isinstance(code, str) and db.execute(
            "SELECT data FROM rooms WHERE code=?", (code,)).fetchone()
        if not row:
            return 404, {"message": "邀请码无效"}
        state = json.loads(row[0])
    seats = state["seats"]
    token = body.get("token")
    if action in ("create", "join"):
        if len(seats) >= 4:
            return 409, {"message": "四个席位已满"}
        seat = f"m{len(seats)+1}"
        token = seats[seat] = secrets.token_urlsafe(32)
    else:
        seat = next((k for k, v in seats.items() if v == token), None)
        if not seat:
            return 403, {"message": "成员凭证无效"}
        if action != "read" and body.get("version") != state["version"]:
            return 409, {"message": "团队已有更新，请先载入最新版本再修改"}
        if action == "save":
            prefs, votes = body.get("prefs"), body.get("votes")
            if not valid_profile(prefs, votes):
                return 400, {"message": "偏好或选票格式无效"}
            if prefs != state["prefs"].get(seat) or votes != state["ballots"].get(seat):
                state["plan"] = None
            state["prefs"][seat], state["ballots"][seat] = prefs, votes
        elif action == "publish":
            if seat != "m1":
                return 403, {"message": "由团长发布路线"}
            plan = body.get("plan")
            if not isinstance(plan, dict) or not plan.get("snapshot") or not plan.get("route"):
                return 400, {"message": "缺少路线"}
            state["plan"] = plan
        elif action != "read":
            return 400, {"message": "未知操作"}
    if action != "read":
        state["version"] += 1
        db.execute("INSERT OR REPLACE INTO rooms VALUES (?, ?)", (code, json.dumps(state)))
    return 200, dict(code=code, token=token, seat=seat, count=len(seats),
                     **{k: v for k, v in state.items() if k != "seats"})
