"""Small-corpus character TF-IDF index and typed graph, rebuilt on process start."""
import math, os, logging
import re
from collections import Counter
from difflib import SequenceMatcher
from .understand import PLACES, normalize
from .validation import Invalid, string

TOPICS = {"摄影":"拍|摄影|出片|镜头|取景|构图", "美食":"吃|美食|小吃|口味|喝|尝|餐饮",
          "历史":"历史|故事|由来|建筑|文化|典故|年代|来历", "综合":"值得|推荐|看什么|看点|自然|娱乐|综合"}


def tokens(text):
    s = "".join(c for c in normalize(text) if c.isalnum())
    return Counter(list(s) + [s[i:i+2] for i in range(len(s)-1)])


DOCS = [(p["id"], topic, note) for p in PLACES.values() for topic,note in p["notes"].items()]
DF = Counter(word for _, topic, note in DOCS for word in tokens(topic+note))


def vector(text):
    weights = {k:(1+math.log(n))*(1+math.log((1+len(DOCS))/(1+DF[k])))
               for k,n in tokens(text).items() if k in DF}
    norm = math.sqrt(sum(v*v for v in weights.values())) or 1
    return {k:v/norm for k,v in weights.items()}


INDEX = [(pid,t,n,vector(t+n)) for pid,t,n in DOCS]
EDGES = [(p["id"],rel,target) for p in PLACES.values()
         for rel,items in (("related",p["related"]),("tag",p["tags"]),("topic",p["notes"]),("city",[p["city"]]))
         for target in items]


def search(pid, query, method="hybrid"):
    if method not in ("keyword","vector","hybrid","semantic","fusion"):
        raise Invalid("未知检索方式")
    dense = {}
    if method in ("semantic","fusion") and os.getenv("SHIXING_BGE_DIR"):
        try:
            from .semantic import scores
            dense = scores(pid,query,DOCS)
        except Exception:
            logging.warning("BGE unavailable, using character index")
    if method == "semantic" and not dense:
        raise Invalid("中文语义模型不可用","BGE_UNAVAILABLE",503)
    q = vector(query)
    hits = []
    for key,t,n,v in INDEX:
        if key != pid:
            continue
        sim = sum(x*v.get(k,0) for k,x in q.items())
        match = int(bool(re.search(TOPICS.get(t,re.escape(t)),query)))
        fusion = .45*match+.2*sim+.35*dense.get(t,0) if dense else .65*match+.35*sim
        score = {"fusion":fusion,"semantic":dense.get(t,0),"keyword":match, "vector":sim, "hybrid":match*0.65+sim*0.35}[method]
        hits.append(dict(topic=t,text=n,backend="bge" if dense else "character",score=round(score,5),source=f"knowledge.json#{pid}/notes/{t}"))
    return sorted(hits,key=lambda h:-h["score"])


def query_graph(body):
    pid = string(body.get("placeId"),"placeId",80)
    if pid not in PLACES:
        raise Invalid("未知地点")
    rel = body.get("relation")
    if rel not in (None,"related","tag","topic","city"):
        raise Invalid("未知关系")
    edges = [dict(subject=a,relation=b,target=c) for a,b,c in EDGES
             if (a==pid or (b=="related" and c==pid)) and (not rel or b==rel)]
    hits = search(pid,string(body["query"],"query",300),body.get("method","fusion")) if "query" in body else []
    depth = body.get("depth",1)
    if type(depth) is not int or not 1<=depth<=3:
        raise Invalid("depth 取值 1 至 3")
    visited = {pid}
    if rel in (None,"related"):
        for _ in range(depth-1):
            visited.update(x[k] for x in edges if x["relation"]=="related" for k in ("subject","target"))
            edges = [dict(subject=a,relation=b,target=c) for a,b,c in EDGES
                     if (b=="related" and (a in visited or c in visited)) or (not rel and a in visited)]
    return {"edges":edges,"hits":hits}


def suggest(body):
    name = normalize(string(body.get("name"),"name",80))
    city = string(body.get("city"),"city",50).removesuffix("市")
    result = []
    for p in PLACES.values():
        if city != p["city"]:
            continue
        score = max(SequenceMatcher(None,name,normalize(a)).ratio() for a in [p["name"],*p["aliases"]])
        if score >= .55:
            result.append(dict(placeId=p["id"],name=p["name"],similarity=round(score,3),needsReview=True))
    return {"candidates":sorted(result,key=lambda item:-item["similarity"])[:3]}
