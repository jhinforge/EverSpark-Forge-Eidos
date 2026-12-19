"""Loopback-only Eidos preview service. No file uploads or directory listing."""

import argparse
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from body import build, native, svg

ROOT = Path(__file__).resolve().parent
DEFAULTS = {
    "height_mm": 1595.4,
    "heads": native.REFERENCE_HEADS,
    "width": 1024,
    "height": 1536,
    "fill": 0.9,
}
FACTORS = {
    "thigh",
    "shin",
    "upper_arm",
    "forearm",
    "shoulder_width",
    "waist_width",
    "hip_width",
    "waist_girth",
    "hip_girth",
}


VIEW = {"width", "height", "fill"}
SEGMENTS = FACTORS | {"torso", "frame", "head_height"}


def preview(values):
    if not isinstance(values, dict):
        raise TypeError("参数不完整")
    values = values.copy()
    mode = values.pop("mode", "linked")
    if mode not in ("linked", "free"):
        raise ValueError("模式无效")
    style = {
        "adaptive_head": values.pop("adaptive_head", False),
        "youth": values.pop("youth", 0.0),
    }
    if (
        type(style["adaptive_head"]) is not bool
        or type(style["youth"]) not in (int, float)
        or not math.isfinite(style["youth"])
    ):
        raise ValueError("头部参数无效")
    required = VIEW | SEGMENTS if mode == "free" else DEFAULTS.keys() | FACTORS
    if not required <= values.keys() <= required | {"torso", "frame"}:
        raise ValueError("参数不完整")
    if not all(
        type(x) in (int, float) and math.isfinite(x) and x > 0 for x in values.values()
    ):
        raise ValueError("请使用正数")
    if any(type(values[key]) is not int for key in ("width", "height")):
        raise ValueError("画布尺寸应为整数")
    viewport = {k: values.pop(k) for k in VIEW}
    if mode == "free":
        height, heads, factors = native.independent_body(values)
    else:
        height = values.pop("height_mm")
        heads = values.pop("heads")
        factors = values
    data = build(height, heads, factors, **viewport, **style)
    data["mode"] = mode
    m = data["measurements_mm"]
    linked = native.reference_factors(height, heads, factors)
    return {
        "data": data,
        "svg": svg(data),
        "linked": linked | style | viewport | {"height_mm": height, "heads": heads},
        "free": {k: m[k] for k in SEGMENTS} | style | viewport,
    }


class Handler(BaseHTTPRequestHandler):
    def respond(self, content, mime="application/json", status=200):
        if not isinstance(content, bytes):
            content = json.dumps(content, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path == "/":
            return self.respond((ROOT / "panel.html").read_bytes(), "text/html")
        if path == "/defaults":
            return self.respond(DEFAULTS | dict.fromkeys(FACTORS, 1))
        if path in ("/custom.svg", "/custom.json", "/body.svg", "/body.json"):
            file = ROOT.parent / "output" / path[1:]
            if file.is_file() and not file.is_symlink():
                return self.respond(
                    file.read_bytes(),
                    "image/svg+xml" if file.suffix == ".svg" else "application/json",
                )
        self.send_error(404)

    def do_POST(self):
        if (
            self.path != "/preview"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send_error(400)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                return self.send_error(413)
            result = preview(json.loads(self.rfile.read(size)))
        except (TypeError, ValueError, OverflowError, RecursionError) as error:
            return self.respond({"error": str(error)}, status=422)
        self.respond(result)

    def log_request(self, code="-", size="-"):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    with ThreadingHTTPServer(
        ("127.0.0.1", parser.parse_args().port), Handler
    ) as server:
        print("Eidos panel ready", server.server_address, flush=True)
        server.serve_forever()
