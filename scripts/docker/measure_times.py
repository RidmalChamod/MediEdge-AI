"""Measures the stand-in medical AI in Docker (Phase 4 task 8, #109, decision 0007).

Every repeat starts a new container with the GPU, waits until the AI is ready, measures answers and the copy of made-up
patient data, and removes the container. The image is already on the computer; the download is measured separately.

  container_start   from `docker run` until Python runs in the container (total minus the steps in the server)
  load_libraries, load_model, gpu_start, model_to_gpu, warm_up    measured in the server
  preparation       from `docker run` until the AI says it is ready
  answer            one picture, in the server and seen from outside
  save / restore    copy and checksum in the server; *_total also has the transfer on this computer, no real network

--cold empties the disk cache of Docker's Linux before every start, as on a server that has the image but has not used it lately.
Without --cold, one extra start comes first and is not counted, because the first start after a build or a break is slower.

Usage (Docker Desktop running, an NVIDIA GPU, nothing else heavy on the computer):
  python scripts/docker/measure_times.py --build --repeats 3      # builds the image first; a short trial
  python scripts/docker/measure_times.py --repeats 20             # warm
  python scripts/docker/measure_times.py --repeats 20 --cold

Output (git-ignored): results/docker/docker_times_<warm|cold>.csv, one row per repeat, times in ms. Repeat 0 is the extra start.
Also the Docker version, the image store, and in MB:
  gpu_mb     GPU memory of the AI
  model_mb   the model file
  image_mb   the image as Docker reports it: the download size with Docker's containerd image store, else the unpacked size
"""
import argparse
import csv
import http.client
import json
import os
import statistics as st
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE, NAME = "mediedge-standin:test", "mediedge-standin-test"


def docker(*args, timeout=120) -> str:
    r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise SystemExit(f"[stop] docker {args[0]}: {r.stderr.strip()[-600:]}")
    return r.stdout.strip()


def call(port, method, path, body=None, headers=None, con=None):
    c = con or http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    c.request(method, path, body, headers or {})
    r = c.getresponse()
    return r.status, r.read(), r.headers


def wait_ready(port, limit_s=120) -> dict:
    end, check = time.perf_counter() + limit_s, time.perf_counter() + 1
    while time.perf_counter() < end:
        try:
            code, body, _ = call(port, "GET", "/ready")
            if code == 200:
                return json.loads(body)
        except (OSError, http.client.HTTPException):
            pass
        if time.perf_counter() > check:                       # takes about 0.2 s, so only once a second
            if docker("inspect", "-f", "{{.State.Running}}", NAME) != "true":
                raise SystemExit("[stop] the container ended:\n" + subprocess.run(["docker", "logs", NAME], capture_output=True, text=True).stderr[-1500:])
            check = time.perf_counter() + 1
        time.sleep(0.02)
    raise SystemExit("[stop] not ready in time")


def one(port, answers, sizes, cold, image_mb) -> dict:
    if cold:
        docker("run", "--rm", "--privileged", "--network", "none", "--entrypoint", "sh", IMAGE, "-c", "sync; echo 3 > /proc/sys/vm/drop_caches")
    t = time.perf_counter()
    docker("run", "-d", "--name", NAME, "--gpus", "all", "-p", f"127.0.0.1:{port}:8000", IMAGE)
    try:
        steps = wait_ready(port)
        total = (time.perf_counter() - t) * 1000
        fixed = {"gpu_mb": steps.pop("gpu_mb"), "model_mb": steps.pop("model_mb"), "image_mb": image_mb}
        steps.pop("ready")
        row = {"container_start": total - sum(steps.values()), **steps, "preparation": total}
        con, inside, outside = http.client.HTTPConnection("127.0.0.1", port, timeout=60), [], []
        for _ in range(answers):
            image = os.urandom(224 * 224 * 3)
            t = time.perf_counter()
            _, body, _ = call(port, "POST", "/answer", image, con=con)
            outside.append((time.perf_counter() - t) * 1000)
            inside.append(json.loads(body)["ms"])
        row |= {"answer_server": st.median(inside), "answer_outside": st.median(outside),
                "answer_outside_p95": sorted(outside)[int(0.95 * len(outside))]}
        for mb in sizes:
            call(port, "POST", f"/make?mb={mb}", con=con)
            t = time.perf_counter()
            _, data, h = call(port, "GET", "/state", con=con)
            mid = time.perf_counter()
            _, body, _ = call(port, "POST", "/state", data, {"X-Sha256": h["X-Sha256"]}, con=con)
            end, back = time.perf_counter(), json.loads(body)
            assert back["ok"] and len(data) == int(mb * 1e6), "the patient data changed on the way"
            row |= {f"save_{mb}mb": float(h["X-Ms"]), f"restore_{mb}mb": back["ms"],
                    f"save_{mb}mb_total": (mid - t) * 1000, f"restore_{mb}mb_total": (end - mid) * 1000}
        return row | fixed
    finally:
        subprocess.run(["docker", "rm", "-f", NAME], capture_output=True, stdin=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--answers", type=int, default=200, help="pictures per repeat")
    ap.add_argument("--sizes", type=int, nargs="+", default=[1, 10, 100], help="patient data, MB")
    ap.add_argument("--cold", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--port", type=int, default=18080)
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "docker")
    a = ap.parse_args()
    if a.build:
        docker("build", "-t", IMAGE, str(ROOT / "docker" / "standin"), timeout=900)
    others = docker("ps", "--format", "{{.Names}}").split()
    if others:
        raise SystemExit(f"[stop] other containers are running and would change the times: {', '.join(others)}")
    image_mb = int(docker("image", "inspect", "-f", "{{.Size}}", IMAGE)) / 1e6
    store = "containerd" if "containerd" in docker("info", "-f", "{{.DriverStatus}}") else "classic"
    about = {"docker": docker("version", "-f", "{{.Server.Version}}"), "image_store": store}
    rows = []
    for i in range(1 if a.cold else 0, a.repeats + 1):
        rows.append({"repeat": i, **one(a.port, a.answers, a.sizes, a.cold, image_mb), **about})
        name = f"{i} of {a.repeats}" if i else "extra start, not counted"
        print(f"{name}: ready after {rows[-1]['preparation'] / 1000:.1f} s", flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    f = a.out / f"docker_times_{'cold' if a.cold else 'warm'}.csv"
    with open(f, "w", newline="") as h:
        w = csv.DictWriter(h, rows[0])
        w.writeheader()
        w.writerows(rows)
    print(f"\n{'step':<24}{'mean':>10}{'sd':>9}{'min':>10}{'max':>10}   (ms; *_mb: MB)")
    for k in rows[0]:
        if k == "repeat" or k in about:
            continue
        v = [r[k] for r in rows if r["repeat"]]
        print(f"{k:<24}{st.mean(v):>10.1f}{st.stdev(v) if len(v) > 1 else 0:>9.1f}{min(v):>10.1f}{max(v):>10.1f}")
    print(f"Docker {about['docker']}, image store: {store}\n[ok] {f}")


if __name__ == "__main__":
    main()
