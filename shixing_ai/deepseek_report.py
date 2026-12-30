"""Local five-case comparison. No provider requests unless explicitly selected."""
import getpass
import html
import json
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path
from statistics import median
from .evaluate import evaluate_guide
from .model import DEEPSEEK_MODEL, DEEPSEEK_URL
from .understand import PLACES


def summarize(rows, engine):
    good = [r for r in rows if r["engine"] == engine]
    billed = [r["usage"] for r in rows if r.get("usage")]
    return dict(samples=len(rows), accepted=len(good), fallback=sum(r["engine"]=="fallback" for r in rows),
                topicHits=sum(r["topicHit"] for r in good), sourceHits=sum(r["sourceHit"] for r in good),
                medianMs=median(r["elapsedMs"] for r in good) if good else None,
                metered=len(billed), inputTokens=sum(u["inputTokens"] for u in billed) if billed else None,
                outputTokens=sum(u["outputTokens"] for u in billed) if billed else None,
                estimatedCost=sum(u["cost"] for u in billed) if billed and all(
                    u.get("cost") is not None for u in billed) else None)


def export(folder, live=False):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().astimezone()
    dest=folder/stamp.strftime("DeepSeek-%Y%m%d-%H%M%S-%f")
    report={"time":stamp.isoformat(),"model":os.getenv("DEEPSEEK_MODEL") or DEEPSEEK_MODEL}
    body=["""<!DOCTYPE html><html lang="zh"><meta charset="utf-8"><title>拾行 AI 讲解评测</title>
    <style>body{font:16px/1.7 system-ui;color:#143a38;margin:4% auto;padding:16px;max-width:980px}
    section{padding:20px;background:#eef6f4;margin:16px 0;break-inside:avoid}
    small{color:#586c69}h2{border-bottom:2px solid #18716a}p{overflow-wrap:anywhere}</style>
    <h1>拾行 AI · 讲解对照评测</h1>""",html.escape(report["time"]),
    "<p>同组成都地点，每题使用简短讲解。主题按关键词计分，来源仅校验知识条目标识。请人工核实事实。回退内容不计入模型得分。</p>"]
    for provider,label,engine in [("local","本地知识库","local"),("deepseek","DeepSeek","model")]:
        body.append("<h2>"+label+"</h2>")
        if provider=="deepseek" and not live:
            report[provider]={"status":"skipped"}
            body.append("<p>本次未调用远程服务。</p>")
            continue
        rows=evaluate_guide(provider)
        s=summarize(rows,engine)
        report[provider]={"summary":s,"rows":rows}
        n=s["accepted"]
        body.append(f"<p>有效 {n}/{len(rows)}　回退 {s['fallback']}　")
        if n:
            body.append(f"主题命中 {s['topicHits']}/{n}　来源匹配 {s['sourceHits']}/{n}　耗时中位数 {s['medianMs']} ms")
        else:
            body.append("没有通过校验的远程回答，无法计分。")
        if provider=="deepseek":
            body.append("<p>模型 "+html.escape(report["model"])+f"　收到用量 {s['metered']} 条</p>")
            if s["metered"]:
                cost=s["estimatedCost"]
                body.append(f"<p>输入 {s['inputTokens']} / 输出 {s['outputTokens']} Token，已报告用量的费用估值 "+(
                    str(round(cost,8)) if cost is not None else "未配置费率")+"</p>")
        for row in rows:
            title=PLACES[row["place"]]["name"]+" · "+row["topic"]
            info=row["engine"]+" "+(row["reason"] or "")
            body.append("<section><b>"+html.escape(title)+"</b><p>"+html.escape(row["text"])+
                        "</p><small>"+html.escape(info)+f" · {row['elapsedMs']} ms · knowledge.json#{row['place']}</small></section>")
    body.append("<p>http_401 请检查密钥，http_402 请检查余额，http_429 表示限流。validation 表示输出校验未通过。回退也可能产生费用，以平台账单为准。</p></html>")
    dest.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    dest.with_suffix(".html").write_text("".join(body),encoding="utf8")
    return dest.with_suffix(".html")


def main():
    live="--offline" not in sys.argv
    if live:
        if not sys.stdin.isatty():
            raise SystemExit("请从交互终端启动或使用 --offline")
        print("将向 DeepSeek 官方接口提交五组示例资料，可能产生费用。")
        if input("输入 Y 确认，其他键只运行本地评测：").strip().lower()!="y":
            live=False
        else:
            key=os.getenv("DEEPSEEK_API_KEY") or getpass.getpass("输入新密钥（不显示）：").strip()
            if not key or not key.isascii() or not key.isprintable() or " " in key:
                raise SystemExit("密钥格式无效，未调用接口。")
            os.environ.update(DEEPSEEK_API_KEY=key,DEEPSEEK_CHAT_URL=DEEPSEEK_URL,DEEPSEEK_MODEL=DEEPSEEK_MODEL)
    try:
        path=export(Path.home()/"ShixingReports",live)
    finally:
        os.environ.pop("DEEPSEEK_API_KEY",None)
    print(path)
    if "--no-browser" not in sys.argv:
        webbrowser.open(path.as_uri())


if __name__=="__main__":
    main()
