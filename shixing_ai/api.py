"""v0.1 JSON 契约和两个扩展接口。"""
import json
import logging
from datetime import datetime
from urllib.parse import urlsplit
from uuid import uuid4

from .retrieval import query_graph, suggest
from .guide import narration
from .understand import parse, preferences
from .validation import Invalid

PREFIX = "/api/v1/ai/"
MAX_LENGTH = 7 * 1024 * 1024


def dispatch(path, payload):
    if not isinstance(payload, dict):
        raise Invalid("请求体必须是 JSON 对象")
    from .model import usage
    usage.set(None)
    method = "local"
    if path == PREFIX + "narration":
        data, method = narration(payload)
    elif path == PREFIX + "vision":
        from .vision import vision
        data = vision(payload)
        method = "vision"
    elif path == PREFIX + "catalog":
        from .retrieval import PLACES
        data = {"places":[{k:p[k] for k in ("id","city","name")} for p in PLACES.values()]}
    elif path == PREFIX + "graph":
        data = query_graph(payload)
    elif path == PREFIX + "suggest":
        data = suggest(payload)
    elif path == PREFIX + "parse":
        data = parse(payload)
        if data["inputType"] == "image":
            method = "rapidocr"
    elif path == PREFIX + "preferences":
        data = preferences(payload)
    else:
        raise Invalid("AI 接口不存在", "NOT_FOUND", 404)
    meta = {"source": "mock", "generatedAt": datetime.now().astimezone().isoformat(timespec="seconds"),
            "engine": method}
    if path == PREFIX + "narration" and method == "fallback":
        from .model import reason
        meta["fallbackReason"] = reason.get() or "unavailable"
    if usage.get():
        meta["usage"] = usage.get()
    return {"success": True, "data": data, "meta": meta}


def handle_post(handler):
    request_id = "req_" + uuid4().hex
    status = 200
    try:
        try:
            length = int(handler.headers.get("Content-Length", "-1"))
            if length < 1 or length > MAX_LENGTH:
                raise Invalid("请求体为空或超过 7 MiB")
            raw = handler.rfile.read(length).decode("utf-8")
            payload = json.loads(raw)
            # 对转义得到的孤立代理字符和非有限数值统一返回 400。
            json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (ValueError, RecursionError):
            raise Invalid("请提交有效的 UTF-8 JSON", "INVALID_JSON") from None
        result = dispatch(urlsplit(handler.path).path, payload)
    except Invalid as exc:
        status = exc.status
        result = {"success": False, "error": {"code": exc.code, "message": str(exc), "details": {}}}
    except Exception:
        logging.exception("AI request failed %s", request_id)
        status = 500
        result = {"success": False, "error": {"code": "AI_ERROR", "message": "处理失败，请稍后再试", "details": {}}}
    result["requestId"] = request_id
    body = json.dumps(result, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)
