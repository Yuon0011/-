"""实体链接和自然语言偏好。金额统一使用分，空值保留给用户确认。"""
import json
import re
import unicodedata
from decimal import Decimal
from pathlib import Path

from .ocr import recognize
from .validation import Invalid, string

PLACES = {item["id"]: item for item in json.loads(
    Path(__file__).with_name("knowledge.json").read_text(encoding="utf-8")
)}
INTERESTS = {
    "美食": "美食|吃货|小吃|川菜|火锅|好吃|探店",
    "历史": "历史|人文|博物馆|博物院|三国|文物|文化",
    "自然": "自然|风景|山水|爬山|徒步|动物|熊猫",
    "摄影": "拍照|摄影|打卡|出片|拍摄",
    "娱乐": "娱乐|夜生活|音乐|演出|酒吧",
    "建筑": "建筑|园林|老街|古建|院落",
}
INTENT = re.compile(
    r"(?P<negative>不(?:愿意|愿|感兴趣|想|要|喜欢|爱|去|吃|能|看|乐意)|讨厌|避开|排除|跳过|别去|拒绝)"
    r"|(?P<required>必去|一定要|必须|务必|想去|想看)|(?P<positive>喜欢|偏爱|想要)"
)
BUDGET = re.compile(r"(?:预算|人均|每人|不超过|最多花|上限)[为是约在有到共:\s]*(?:不超过|最多|控制在)?\s*[¥￥]?\s*(\d{1,8}(?:\.\d{1,2})?)(?![\d.])")
SPLIT = re.compile(r"[，,。！!？?；;\n]|但是|不过|但|然后")


def normalize(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text)).casefold()


names = {}
for place in PLACES.values():
    catalog = names.setdefault(place["city"], {})
    for name in [place["id"],place["name"],*place["aliases"]]:
        catalog[normalize(name)] = place
patterns = {city:re.compile("|".join(map(re.escape, sorted(
    (key for key in catalog if not key.isascii()), key=len, reverse=True))))
    for city,catalog in names.items()}


def lookup(value, city):
    return names.get(city.removesuffix("市"), {}).get(normalize(value))


def matches(text, city):
    key = city.removesuffix("市")
    if key in patterns:
        for match in patterns[key].finditer(text):
            yield match, names[key][match.group()]


def cents(amount):
    return int(Decimal(amount) * 100)


def parse(payload):
    city = string(payload.get("city"), "city")
    if "images" in payload:
        from .ocr import read_lines
        pages = payload["images"]
        if (not isinstance(pages,list) or not 1<=len(pages)<=5 or "text" in payload or "imageBase64" in payload):
            raise Invalid("请单独提交 1 至 5 张图片")
        rows = [read_lines(string(value,"images",7000000)) for value in pages]
        text = "。".join(chr(10).join(row["text"] for row in page) for page in rows)
        data = parse(dict(city=city,text=text))
        data.update(inputType="image",pages=rows)
        return data
    if ("imageBase64" in payload) == ("text" in payload):
        raise Invalid("请提供 text 或 imageBase64 中的一项")
    image = "imageBase64" in payload
    raw = recognize(string(payload["imageBase64"], "imageBase64", 7000000)) if image else payload["text"]
    raw = string(raw, "text", 30000)
    items = {}
    values = {}
    warnings = []
    for line in re.split(r"[。；;！!]", raw):
        line = normalize(line)
        hits = list(matches(line, city))
        for i, (match, place) in enumerate(hits):
            prefix = line[:match.start()]
            if (foreign := re.search(r"(北京|上海|西安|郑州|重庆|武汉|广州|深圳|南京|杭州|昆明|南充)市?(?:的)?$", prefix)) and foreign[1] != city.removesuffix("市"):
                warnings.append(f'{match.group()}疑似其他城市的同名地点，已跳过，请核实城市')
                continue
            stop = hits[i + 1][0].start() if i + 1 < len(hits) else len(line)
            details = line[match.end():stop]
            prices = re.findall(r"(?:门票|人均|票价|消费|¥|￥)[:约为¥￥]*(\d{1,7}(?:\.\d{1,2})?)(?![\d.])", details)
            durations = re.findall(r"(\d{1,3}(?:\.\d)?)(个?小时|分钟)", details)
            item = items.setdefault(place["id"], {
                "placeId": place["id"], "name": place["name"], "city": place["city"],
                "category": place["category"], "tags": place["tags"],
                "mention": match.group(), "needsReview": True,
                "priceCents": None, "recommendedDurationMinutes": None,
            })
            fees, minutes = values.setdefault(place["id"], (set(), set()))
            fees.update(cents(value) for value in prices)
            minutes.update(int(Decimal(value) * (1 if unit == "分钟" else 60)) for value, unit in durations)
    for place_id, (fees, minutes) in values.items():
        item = items[place_id]
        for field, label, candidates in (("priceCents", "费用", fees), ("recommendedDurationMinutes", "时长", minutes)):
            if len(candidates) == 1:
                item[field] = next(iter(candidates))
            elif len(candidates) > 1:
                message = f'{item["name"]}的{label}有多个数值，请核实原文'
                item.setdefault("reviewReasons", []).append(message)
                warnings.append(message)
    return {"items": list(items.values()), "total": len(items), "text": raw,
            "inputType": "image" if image else "text",
            "warnings": warnings if items or warnings else ["当前地点库未匹配到地点，请确认城市和名称"]}


def intent(prefix):
    last = None
    for match in INTENT.finditer(prefix):
        last = match.lastgroup
    return last


def preferences(payload):
    city = string(payload.get("city"), "city")
    text = unicodedata.normalize("NFKC", string(payload.get("text"), "text", 3000))
    budget = BUDGET.search(text)
    if not budget:
        budget = re.search(r"(\d{1,8}(?:\.\d{1,2})?)元(?:以内|预算|左右)", text)
    weights = dict.fromkeys(INTERESTS, 0)
    required, excluded, avoid = [], [], []
    for clause in SPLIT.split(text):
        clause = normalize(clause)
        clause = re.sub(r"并?不是不喜欢|并非不喜欢", "喜欢", clause)
        clause = re.sub(r"并?不是不想去|并非不想去", "考虑", clause)
        for topic, pattern in INTERESTS.items():
            for hit in re.finditer(pattern, clause):
                if intent(clause[:hit.start()]) != "negative":
                    weights[topic] = 1
                    break
        for match, place in matches(clause, city):
            choice = intent(clause[:match.start()])
            if choice == "negative":
                excluded.append(place["id"])
            elif choice == "required" or clause[match.end():].startswith("必去"):
                required.append(place["id"])
        for item in ["爬山", "排队", "早起", "门票贵", "辣", "海鲜", "花生", "香菜"]:
            if re.search(r"(?:不想|不喜欢|不愿|不要|不吃|不能吃|避免|避开|讨厌|怕|忌|过敏).{0,4}" + item, clause) or re.search(item + r"(?:严重)?过敏", clause):
                avoid.append(item)
    required = list(dict.fromkeys(required))
    excluded = list(dict.fromkeys(excluded))
    warnings = []
    if re.search("不是不|并非不", text):
        warnings.append("包含双重否定，请确认意愿和忌口")
    if not any(weights.values()):
        warnings.append("请补选兴趣后再规划")
    if set(required) & set(excluded):
        warnings.append("同一地点同时被列为必去和排除，请确认")
    if budget and re.match(r"\s*元?\s*(?:到|至|[-~—])\s*[¥￥]?\d", text[budget.end():]):
        budget = None
        warnings.append("预算为区间，请确认个人预算上限")
    if len(BUDGET.findall(text)) > 1 or re.search(r"总预算|团队预算|一共|合计", text):
        budget = None
        warnings.append("请单独确认每人预算")
    return {
        "member": {"id": string(payload.get("memberId"), "memberId"), "weights": weights},
        "budgetCents": cents(budget[1]) if budget else None,
        "required": required, "excluded": excluded, "avoid": list(dict.fromkeys(avoid)),
        "transport": next((mode for mode in ["公交", "地铁", "步行", "打车"] if mode in text and
                           not re.search(r"不(?:想|要)?(?:坐|乘)?" + mode, text)), None),
        "pace": next((label + "型" for label in ["轻松", "均衡", "紧凑"] if label in text), None),
        "warnings": warnings,
    }
