"""先按城市和地点定位知识节点，再按问题和兴趣选择片段。"""
import re

from . import model
from .understand import PLACES, lookup
from .validation import Invalid, string, strings

TOPICS = {"摄影": "拍|摄影|出片|镜头", "美食": "吃|美食|小吃|口味|喝",
          "历史": "历史|故事|由来|建筑|文化|典故|年代", "综合": "值得|推荐|看什么|看点|自然|娱乐|综合"}


def retrieve(place, query, count):
    notes = place["notes"]
    selected = [topic for topic, pattern in TOPICS.items() if re.search(pattern, query)]
    if re.search("票价|门票|预约|营业|几点|开放|多少钱|天气|路况|排队", query):
        return []
    if re.search("附近|周边|顺路", query):
        related = [PLACES[key]["name"] for key in place["related"]]
        return ["关联游览点有" + "、".join(related) + "，出发前请核对实际距离。"] if related else []
    order = dict.fromkeys(selected + list(notes))
    return [notes[key] for key in list(order)[:count]]


def narration(payload):
    for key in ("planId", "dayId"):
        string(payload.get(key), key)
    city = string(payload.get("city"), "city")
    tone = string(payload.get("tone"), "tone", 200)
    ctx = payload.get("context")
    if not isinstance(ctx, dict):
        raise Invalid("context 应为对象")
    activities = strings(ctx.get("activities"), "context.activities")
    if not activities:
        raise Invalid("请至少提供一个行程地点")
    food = strings(ctx.get("food", []), "context.food")
    interests = strings(ctx.get("interests", []), "context.interests")
    mode = string(ctx.get("mode", "standard"), "context.mode")
    if mode not in ("short", "standard", "deep"):
        raise Invalid("mode 仅支持 short、standard、deep")
    question = string(ctx["question"], "context.question", 300) if "question" in ctx else ""
    query = question or " ".join(interests) or tone
    count = 1 if question else {"short": 1, "standard": 2, "deep": 4}[mode]
    facts, highlights, sources, missing = [], [], [], []
    seen = set()
    for activity in activities:
        place = lookup(activity, city)
        if not place:
            missing.append(activity)
            continue
        if place["id"] in seen:
            continue
        seen.add(place["id"])
        notes = retrieve(place, query, count)
        if question and not re.search("|".join(TOPICS.values()) + "|附近|周边|顺路", question):
            notes = []
        if not notes:
            missing.append(activity)
            continue
        facts.append({"name": place["name"], "notes": notes})
        sources.append("knowledge.json#" + place["id"])
        highlights.append(place["tags"][0])
    previous = lookup(string(ctx["previous"], "previous"), city) if "previous" in ctx else None
    following = lookup(string(ctx["next"], "next"), city) if "next" in ctx else None
    method = "local"
    text = ""
    if facts:
        lead = "今天的行程从这里开始。" if "轻松" in tone and not question and not previous else ""
        text = lead + "\n".join(f'在{item["name"]}，' + "".join(item["notes"]) for item in facts)
        generated, method = model.generate(facts, tone, question, mode)
        if generated:
            positions = [generated.find(item["name"]) for item in facts]
            if min(positions) >= 0 and positions == sorted(positions) and not re.search(r"\d|门票|票价|营业|元钱", generated):
                text = generated
            else:
                method = "fallback"
        if previous and not question and mode != "short":
            text = f'刚才那一站是{previous["name"]}。' + text
        if following and not question:
            text += f' 接下来是{following["name"]}。'
        if food and not question:
            text += "\n你收藏的美食有" + "、".join(food) + "，到店后可再确认供应情况。"
    if missing:
        text += "\n" + "、".join(missing) + "的相关资料不足，请以现场公告或官方信息为准。"
    return {"text": text.strip(), "highlights": highlights, "sources": sources}, method
