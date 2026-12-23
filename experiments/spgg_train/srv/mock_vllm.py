"""极简 vLLM 替身：只为本地验证 HTTP 路径（不产生任何精度证据）。

用法： python -m spgg_train.srv.mock_vllm --port 18099
然后用 --backbone vllm --base-url http://127.0.0.1:18099/v1 跑两三个 update。
"""
import argparse
import json
import math
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def effort(params):
    e = 0.45 * (params.get("max_tokens", 256) / 512.0)
    e += 0.30 * (1.0 - (params.get("temperature", 0.7) - 0.1) / 1.1)
    e += 0.15 * (params.get("top_p", 0.9) - 0.5) / 0.5
    e += 0.10 * (params.get("repetition_penalty", 1.0) - 1.0) / 0.4
    return max(0.0, min(1.0, e))


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/v1/models"):
            return self._send({"object": "list",
                               "data": [{"id": "writer", "object": "model"}]})
        if self.path.startswith("/health"):
            return self._send({"ok": True})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(n) or b"{}")
        text = json.dumps(payload.get("messages", []), sort_keys=True)
        d = (zlib.crc32(text.encode()) % 1000) / 1000.0
        p = 1.0 / (1.0 + math.exp(-8.0 * (effort(payload) - d * 0.6)))
        det = zlib.crc32(json.dumps([text, effort(payload)], sort_keys=True).encode())
        ok = (det % 1000) / 1000.0 < p
        ans = (det // 1000) % 900 + 100 if ok else (det // 7) % 900 + 101
        ntok = max(8, int(payload.get("max_tokens", 256) * 0.6))
        body = {"id": "cmpl-1", "object": "chat.completion", "created": 0,
                "model": payload.get("model", "writer"),
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant",
                                         "content": f"思考...\nANSWER: {ans}"}}],
                "usage": {"prompt_tokens": 200, "completion_tokens": ntok,
                          "total_tokens": 200 + ntok}}
        return self._send(body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=18099)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    print("mock vllm on", a.port, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
