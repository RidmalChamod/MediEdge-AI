"""Stand-in medical AI for the Docker test (#109): starts in measured steps, then answers on port 8000.

GET  /ready          404 until ready, then {step: ms}
POST /answer         a 224 x 224 RGB image as bytes -> {"ms": time in the server}
POST /make?mb=N      makes N MB of made-up patient data (not real, not measured)
GET  /state          saves the patient data: bytes + checksum (header X-Sha256, time in X-Ms)
POST /state          restores it and checks the checksum -> {"ms": ..., "ok": ...}
"""
import time
T0 = time.perf_counter()

import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402
from urllib.parse import parse_qs, urlparse  # noqa: E402

WARM_UP = 10                     # practice answers before "ready"
steps, state, lock, model, torch = {}, b"", threading.Lock(), None, None


def answer(image: bytes) -> int:
    x = torch.frombuffer(bytearray(image), dtype=torch.uint8).reshape(1, 224, 224, 3)
    with torch.inference_mode():
        return int(model(x.to("cuda").permute(0, 3, 1, 2).float() / 255).argmax())      # .argmax() -> int waits for the GPU


def start():
    """The steps of 0007: load (libraries, model into memory), GPU start (driver, model onto the GPU), warm-up."""
    global model, torch
    t = [T0]

    def done(name):
        t.append(time.perf_counter())
        steps[name] = (t[-1] - t[-2]) * 1000

    import torch as _torch
    import torchvision
    torch = _torch
    done("load_libraries")
    m = torchvision.models.resnet50(weights=None)
    m.load_state_dict(torch.load("model.pt"))
    m.eval()
    done("load_model")
    torch.zeros(1).to("cuda")
    torch.cuda.synchronize()
    done("gpu_start")
    model = m.to("cuda")
    torch.cuda.synchronize()
    done("model_to_gpu")
    for _ in range(WARM_UP):
        answer(bytes(224 * 224 * 3))
    done("warm_up")
    steps["model_mb"] = os.path.getsize("model.pt") / 1e6
    steps["gpu_mb"] = torch.cuda.memory_reserved() / 1e6
    steps["ready"] = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True
    wbufsize = -1                                             # header and body in one packet

    def reply(self, body=b"", code=200, **headers):
        self.send_response(code)
        for k, v in {"Content-Length": len(body), **headers}.items():
            self.send_header(k.replace("_", "-"), str(v))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/ready":
            self.reply(json.dumps(steps).encode(), 200 if "ready" in steps else 404)
        elif self.path == "/state":
            with lock:
                t = time.perf_counter()
                data = bytes(memoryview(state))
                check = hashlib.sha256(data).hexdigest()
                ms = (time.perf_counter() - t) * 1000
            self.reply(data, X_Sha256=check, X_Ms=ms)
        else:
            self.reply(code=404)

    def do_POST(self):
        global state
        url = urlparse(self.path)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if url.path == "/answer":
            with lock:
                t = time.perf_counter()
                answer(body)
                ms = (time.perf_counter() - t) * 1000
            self.reply(json.dumps({"ms": ms}).encode())
        elif url.path == "/make":
            state = os.urandom(int(float(parse_qs(url.query)["mb"][0]) * 1e6))
            self.reply()
        elif url.path == "/state":
            t = time.perf_counter()
            ok = hashlib.sha256(body).hexdigest() == self.headers["X-Sha256"]
            if ok:
                state = bytearray(body)
            self.reply(json.dumps({"ms": (time.perf_counter() - t) * 1000, "ok": ok}).encode())
        else:
            self.reply(code=404)

    def log_message(self, *args):
        pass


threading.Thread(target=start, daemon=True).start()
ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
