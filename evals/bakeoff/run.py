#!/usr/bin/env python3
"""Run the four bake-off tasks against the MLX server and save the records."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

os.environ["MLX_MODEL"] = "default_model"
os.environ.setdefault("MLX_MAX_TOKENS", "1024")

ROOT = Path(__file__).resolve().parents[2]
BAKE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(BAKE))

import reconcile  # noqa: E402
import score  # noqa: E402

TASKS = BAKE / "tasks"
RESULTS = BAKE / "results"


def server_resident():
    url = os.environ.get("MLX_URL", "http://localhost:8080/v1/chat/completions")
    port = urlparse(url).port or 8080
    try:
        listed = subprocess.run(
            ["lsof", "-nP", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return None
    pids = [line for line in listed.stdout.splitlines() if line.strip()]
    if listed.returncode != 0 or not pids:
        return None
    pid = pids[0].strip()
    rss = subprocess.run(
        ["ps", "-o", "rss=", "-p", pid],
        check=False,
        capture_output=True,
        text=True,
    )
    if rss.returncode != 0 or not rss.stdout.strip():
        return None
    return pid, float(rss.stdout.strip()) / 1024


def write_memory(slug, resident):
    pid, megabytes = resident
    path = RESULTS / f"{slug}.memory.txt"
    path.write_text(f"pid: {pid}\nresident_mb: {megabytes:.1f}\n")
    return path


def run_task(slug, task_dir):
    name = task_dir.name
    bank = json.loads((task_dir / "bank.json").read_text())
    app = json.loads((task_dir / "app.json").read_text())
    expected = json.loads((task_dir / "expected.json").read_text())
    print(f"{name} …", flush=True)
    started = time.perf_counter()
    try:
        reply = reconcile.reconcile(bank, app)
        score_text, code = score.report(expected, reply)
    except Exception as exc:
        reply = f"ERROR: {exc}"
        score_text, code = f"fail schema: {exc}\nfail\n", 1
    elapsed = time.perf_counter() - started
    record = f"slug: {slug}\ntask: {name}\nseconds: {elapsed:.3f}\n\n{reply}\n"
    (RESULTS / f"{name}-{slug}.txt").write_text(record)
    (RESULTS / f"{name}-{slug}.score.txt").write_text(score_text)
    verdict = score_text.strip().splitlines()[-1]
    print(f"{name} {verdict} {elapsed:.3f}s")
    return code


def main():
    if len(sys.argv) != 2:
        print("usage: run.py <slug>", file=sys.stderr)
        return 2
    slug = sys.argv[1]
    local = json.loads((BAKE / "models.local.json").read_text())
    if slug not in local:
        print(f"unknown slug {slug}", file=sys.stderr)
        return 2
    resident = server_resident()
    if resident is None:
        print("MLX server is not listening. Start it, then run this again.", file=sys.stderr)
        return 1
    RESULTS.mkdir(parents=True, exist_ok=True)
    memory_path = write_memory(slug, resident)
    print(f"memory {memory_path.relative_to(ROOT)}")
    tasks = sorted(path for path in TASKS.iterdir() if path.is_dir())
    failed = 0
    for task_dir in tasks:
        failed += run_task(slug, task_dir) != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
