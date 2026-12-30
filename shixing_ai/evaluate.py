"""固定样本比较名称匹配、别名匹配，以及可选讲解模型。"""
import argparse
import json
import os
import time
from unittest.mock import patch

from .guide import narration
from .understand import PLACES, parse, preferences

CASES = [
    ("武侯祠、锦里古街", ["wuhou", "jinli"]),
    ("人民公园喝茶，再逛宽窄巷子", ["renmin", "kuanzhai"]),
    ("川博看展、建设巷吃小吃", ["museum", "jianshe"]),
    ("熊猫基地和成都大熊猫繁育研究基地是同一个地方", ["panda"]),
    ("玉林路小酒馆和九眼桥", ["yulin", "jiuyan"]),
    ("从青城山到东郊记忆", ["qingcheng", "dongjiao"]),
    ("锦 里，武 侯 祠", ["jinli", "wuhou"]),
    ("只知道想拍照", []),
    ("天府广场", []),
    ("宽窄巷子、鹤鸣茶社、锦里", ["kuanzhai", "renmin", "jinli"]),
]
QUESTIONS = [
    ("wuhou", "摄影", ["镜头", "竹影", "构图"]),
    ("renmin", "美食", ["茶香", "盖碗", "杯盖"]),
    ("museum", "历史", ["画像砖", "展签"]),
    ("dongjiao", "摄影", ["红砖", "铁架"]),
    ("jianshe", "美食", ["蛋烘糕", "钵钵鸡"]),
]
PREFS = [
    ("预算300，喜欢摄影和历史", 30000, ["摄影", "历史"]),
    ("每人500元，不想爬山，喜欢火锅", 50000, ["美食"]),
    ("不喜欢摄影，偏爱建筑", None, ["建筑"]),
    ("爱好音乐和自然", None, ["娱乐", "自然"]),
    ("人均88.50元，喜欢好吃的", 8850, ["美食"]),
]


def extraction(aliases):
    hits = predicted = expected = exact = 0
    for text, labels in CASES:
        if aliases:
            places = parse({"city": "成都", "text": text})["items"]
            found = {item["placeId"] for item in places}
        else:
            found = {p["id"] for p in PLACES.values() if p["name"] in text}
        hits += len(found.intersection(labels))
        predicted += len(found)
        expected += len(labels)
        exact += found == set(labels)
    return {"cases": len(CASES), "exact": exact, "precision": round(hits / max(1, predicted), 3),
            "recall": round(hits / expected, 3), "f1": round(2 * hits / (predicted + expected), 3)}


from .model import usage, reason, DEEPSEEK_MODEL

def evaluate_guide(provider="local"):
    results = []
    for place, topic, words in QUESTIONS:
        start = time.monotonic()
        data, engine = narration({"planId": "plan_eval", "dayId": "day_1", "city": "成都", "tone": "自然",
                                  "context": {"provider":provider,"activities": [place], "interests": [topic], "mode": "short"}})
        results.append({"reason":reason.get(),"topic":topic,"usage": usage.get(), "place": place, "engine": engine, "elapsedMs": round((time.monotonic() - start) * 1000, 3),
                        "topicHit": any(word in data["text"] for word in words),
                        "sourceHit": data["sources"] == ["knowledge.json#" + place], "text": data["text"]})
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", action="store_true", help="使用已配置的 QWEN_* 和 DEEPSEEK_*")
    args = parser.parse_args()
    exact = 0
    for text, budget, labels in PREFS:
        data = preferences({"city": "成都", "memberId": "demo", "text": text})
        found = {key for key, value in data["member"]["weights"].items() if value}
        exact += data["budgetCents"] == budget and found == set(labels)
    with patch.dict(os.environ, {"SHIXING_CHAT_URL": "", "SHIXING_API_KEY": "", "SHIXING_MODEL": ""}):
        report = {"nameOnly": extraction(False), "aliases": extraction(True),
                  "preferences": {"exact": exact, "cases": len(PREFS)}, "local": evaluate_guide()}
    if args.models:
        for provider in ("QWEN", "DEEPSEEK"):
            name = os.getenv(provider+"_MODEL") or (DEEPSEEK_MODEL if provider=="DEEPSEEK" else "")
            if not name or not os.getenv(provider+"_API_KEY") or (provider=="QWEN" and not os.getenv("QWEN_CHAT_URL")):
                report[provider] = {"status":"skipped","reason":"missing configuration"}
                continue
            report[provider] = {"model":name,"results":evaluate_guide(provider.lower())}
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
