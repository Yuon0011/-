"""旅游规划 MVP 的轻量 HTTP 服务。

仅使用 Python 标准库，提供健康检查、JSON 规划接口和静态演示页。
仅房间接口提供成员凭证与持久化，适合本地演示而非直接生产部署。
"""

from __future__ import annotations

import argparse
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from shixing_ai.api import handle_post as handle_ai_post

from .rooms import room
from .ai_integration import handle_ai_plan
from .plan_comparison import compare_plans_json
from .service import plan_trip_json
from .route_preview import preview_route_json


DEFAULT_WEB_ROOT = Path(__file__).resolve().parents[1] / "web"
PLATFORM = DEFAULT_WEB_ROOT.parent / "platform"
STATIC_TYPES = {".json":"application/json; charset=utf-8",".html": "text/html; charset=utf-8", ".css": "text/css",
                ".js": "text/javascript", ".svg": "image/svg+xml"}
MAX_BODY_BYTES = 2 * 1024 * 1024


class MVPRequestHandler(BaseHTTPRequestHandler):
    """处理 MVP 所需的三个 HTTP 路径。"""

    web_root = DEFAULT_WEB_ROOT
    server_version = "TravelPlanningMVP/0.1"

    def _send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(body, "application/json; charset=utf-8", status)

    def _error(self, code: str, message: str, status: int) -> None:
        self._send_json({"success": False, "error": {"code": code, "message": message}}, status)

    def do_GET(self) -> None:  # noqa: N802 - 标准库处理器要求的方法名
        path = urlsplit(self.path).path
        if path.startswith("/platform/"):
            relative = path.removeprefix("/platform/") or "team.html"
            file = (PLATFORM / relative).resolve()
            if (file.is_relative_to(PLATFORM) and file.suffix in STATIC_TYPES
                    and (file.parent == PLATFORM or file.is_relative_to(PLATFORM / "assets"))
                    and file.is_file()):
                self._send_bytes(file.read_bytes(), STATIC_TYPES[file.suffix])
            else:
                self._error("NOT_FOUND", "资源不存在", 404)
            return
        if path == "/health":
            self._send_json({"status": "ok", "service": "travel-planning-mvp"})
            return
        if path in ("/", "/index.html"):
            index = self.web_root / "index.html"
            try:
                body = index.read_bytes()
            except OSError:
                self._error("SERVER_MISCONFIGURED", "演示页面文件不存在", 500)
                return
            self._send_bytes(body, "text/html; charset=utf-8")
            return
        self._error("NOT_FOUND", "资源不存在", 404)

    def do_POST(self) -> None:  # noqa: N802 - 标准库处理器要求的方法名
        path = urlsplit(self.path).path
        if path == "/api/v1/ai/plan":
            handle_ai_plan(self)
            return
        if path.startswith("/api/v1/ai/"):
            handle_ai_post(self)
            return
        if path not in ("/api/v1/rooms", "/api/plan", "/api/v1/plans/compare", "/api/v1/plans/preview"):
            self._error("NOT_FOUND", "接口不存在", 404)
            return
        raw_length = self.headers.get("Content-Length")
        try:
            length = int(raw_length) if raw_length is not None else -1
        except ValueError:
            length = -1
        if length < 0:
            self._error("INVALID_CONTENT_LENGTH", "请求必须提供有效的 Content-Length", 400)
            return
        if length > MAX_BODY_BYTES:
            self._error("REQUEST_TOO_LARGE", "请求体超过演示服务限制", 413)
            return
        try:
            raw = self.rfile.read(length).decode("utf-8")
        except (UnicodeDecodeError, OSError) as exc:
            self._error("INVALID_BODY", str(exc), 400)
            return
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            self._error("INVALID_JSON", str(exc), 400)
            return
        if not isinstance(payload, dict):
            self._error("INVALID_REQUEST", "请求 JSON 顶层必须是对象", 400)
            return
        try:
            if path == "/api/v1/rooms":
                status, result = room(payload)
                if status >= 400:
                    code = {400:"INVALID_REQUEST",403:"FORBIDDEN",404:"NOT_FOUND",
                            409:"CONFLICT",503:"UNAVAILABLE"}[status]
                    result.update(success=False, error=dict(code=code, message=result["message"]))
                self._send_json(result, status)
                return
            if path == "/api/v1/plans/preview":
                result = preview_route_json(payload)
            elif path == "/api/v1/plans/compare":
                result = compare_plans_json(payload)
            else:
                result = plan_trip_json(payload)
        except OverflowError:
            self._error("INVALID_REQUEST", "数值超出可处理范围", 400)
            return
        except Exception:
            logging.exception("Planning failed")
            self._error("PLANNING_ERROR", "算法服务暂时异常，请稍后重试", 500)
            return
        status = 400 if "error" in result or result.get("status") == "INVALID_INPUT" else 200
        self._send_json(result, status)

    def log_message(self, format: str, *args: Any) -> None:
        # 演示服务保持终端输出简洁；异常仍由客户端收到结构化响应。
        return


def create_server(host: str = "127.0.0.1", port: int = 8000, *, web_root: Path | str | None = None) -> ThreadingHTTPServer:
    """创建服务实例；测试或宿主程序可自行调用 ``serve_forever``。"""
    root = Path(web_root) if web_root is not None else DEFAULT_WEB_ROOT

    class Handler(MVPRequestHandler):
        pass

    Handler.web_root = root
    return ThreadingHTTPServer((host, port), Handler)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = create_server(host, port)
    print(f"多人协作入口 http://{host}:{server.server_address[1]}/platform/team.html")
    print(f"旅游规划演示服务已启动: http://{host}:{server.server_address[1]}/")
    print("按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="启动本项目旅游规划 MVP 服务")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    run_server(args.host, args.port)


if __name__ == "__main__":
    main()
