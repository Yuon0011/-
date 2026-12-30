"""Reproducible retrieval and optional OCR probes; no remote requests."""
import base64
import io
import json
import os
from .retrieval import search, EDGES, DOCS
from .api import dispatch, PREFIX

CASES = [
    ("renmin","竹椅怎样摆放","历史"), ("renmin","盖碗茶怎么尝","美食"),
    ("renmin","怎样拍湖边树影","摄影"), ("wuhou","红墙竹影","摄影"),
    ("wuhou","诸葛亮和刘备","历史"), ("wuhou","附近吃什么小吃","美食"),
    ("jinli","拍夜景","摄影"), ("museum","文物的来历","历史"),
    ("panda","取景技巧","摄影"), ("kuanzhai","文化故事","历史"),
    ("jianshe","口味推荐","美食"), ("dongjiao","构图方法","摄影")
]


def run():
    modes=["keyword","vector","hybrid"]
    if os.getenv("SHIXING_BGE_DIR"):
        modes.extend(["semantic","fusion"])
    rows=[]
    for pid,q,gold in CASES:
        row=dict(id=pid,question=q,expected=gold,first="综合")
        for mode in modes:
            row[mode]=search(pid,q,mode)[0]["topic"]
        rows.append(row)
    result=dict(chunks=len(DOCS),edges=len(EDGES),rows=rows,
                hits={m:sum(r[m]==r["expected"] for r in rows)
                      for m in modes})
    if os.getenv("SHIXING_TEST_FONT"):
        from PIL import Image,ImageDraw,ImageFont
        font=ImageFont.truetype(os.environ["SHIXING_TEST_FONT"],46)
        pages=[]
        for lines in [[(20,"武侯祠 门票50元"),(1780,"锦里古街"),(2350,"宽窄巷子")],
                      [(20,"四川博物院"),(110,"锦里古街")]]:
            image=Image.new("RGB",(800,lines[-1][0]+110),"white")
            for top,text in lines:
                ImageDraw.Draw(image).text((25,top),text,font=font,fill="black")
            b=io.BytesIO()
            image.save(b,format="PNG")
            pages.append(base64.b64encode(b.getvalue()).decode())
        data=dispatch(PREFIX+"parse",dict(city="成都",images=pages))["data"]
        result["ocr"]=dict(pages=data["pages"],found=sorted(p["placeId"] for p in data["items"]),
                           expected=["jinli","kuanzhai","museum","wuhou"])
    return result


if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
