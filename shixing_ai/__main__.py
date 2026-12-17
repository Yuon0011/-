from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .api import handle_post


class AIHandler(BaseHTTPRequestHandler):
    do_POST = handle_post


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8010), AIHandler) as server:
        print("拾行 AI 接口 http://127.0.0.1:8010/api/v1/ai/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
