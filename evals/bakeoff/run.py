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


def configure(entry):
    """Point reconcile at a local server or a remote chat endpoint.

    A string entry is a local snapshot and keeps requesting default_model.
    An object may set url, model, and api_key_env. The key stays in the
    environment named by api_key_env. Returns an error string, or None.
    """
    os.environ.pop("MLX_API_KEY", None)
    if isinstance(entry, str):
        os.environ["MLX_MODEL"] = "default_model"
        return None
    if not isinstance(entry, dict):
        return "model entry must be a snapshot path or an object"
    os.environ["MLX_MODEL"] = entry.get("model") or "default_model"
    if entry.get("url"):
        os.environ["MLX_URL"] = entry["url"]
    key_env = entry.get("api_key_env")
    if key_env:
        token = os.environ.get(key_env, "")
        if not token:
            return f"Set {key_env} in the environment."
        os.environ["MLX_API_KEY"] = token
    return None


def is_remote(entry):
    if not isinstance(entry, dict) or not entry.get("url"):
        return False
    host = urlparse(entry["url"]).hostname
    return host not in {None, "localhost", "127.0.0.1", "::1"}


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
    entry = local[slug]
    error = configure(entry)
    if error:
        print(error, file=sys.stderr)
        return 2
    RESULTS.mkdir(parents=True, exist_ok=True)
    if is_remote(entry):
        memory_path = RESULTS / f"{slug}.memory.txt"
        memory_path.write_text("resident_mb: not applicable\n")
    else:
        resident = server_resident()
        if resident is None:
            print("MLX server is not listening. Start it, then run this again.", file=sys.stderr)
            return 1
        memory_path = write_memory(slug, resident)
    print(f"memory {memory_path.relative_to(ROOT)}")
    tasks = sorted(path for path in TASKS.iterdir() if path.is_dir())
    failed = 0
    for task_dir in tasks:
        failed += run_task(slug, task_dir) != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
