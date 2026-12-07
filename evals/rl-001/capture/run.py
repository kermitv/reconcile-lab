#!/usr/bin/env python3
"""Run the purchase-note experiment without overwriting earlier evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import validate

CAPTURE = Path(__file__).resolve().parent
SLUG = "qwen25-coder-32b"
URL = os.environ.get("MLX_URL", "http://127.0.0.1:8080/v1/chat/completions")


def capture(client, model, prompt, note, max_tokens):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": f"{prompt}\n\nNote:\n{note}"}],
        "max_tokens": max_tokens,
        "temperature": 0,
    }).encode()
    request = urllib.request.Request(
        URL, data=body, headers={"Content-Type": "application/json"}
    )
    started = time.perf_counter()
    with client.open(request, timeout=120) as response:
        payload = json.load(response)
    return payload["choices"][0]["message"]["content"], time.perf_counter() - started


def run_coder(out, notes, prompt, max_tokens):
    endpoint = urllib.parse.urlsplit(URL)
    if endpoint.scheme != "http" or endpoint.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("The capture experiment requires a loopback MLX server")
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    models = json.loads((CAPTURE.parents[1] / "bakeoff/models.local.json").read_text())
    snapshot = str(Path(models[SLUG]).expanduser().resolve())
    models_url = urllib.parse.urlunsplit((endpoint.scheme, endpoint.netloc, "/v1/models", "", ""))
    with client.open(models_url, timeout=10) as response:
        advertised = {entry["id"] for entry in json.load(response)["data"]}
    if snapshot not in advertised:
        raise ValueError("The configured coder snapshot is not listening")
    timing = []
    for note in notes:
        note_id = note["id"]
        content, elapsed = capture(client, snapshot, prompt, note["text"], max_tokens)
        (out / f"{note_id}.txt").write_text(content)
        timing.append({"id": note_id, "seconds": round(elapsed, 3)})
        print(f"{note_id} {elapsed:.3f}s", flush=True)
    return {"model_slug": SLUG, "snapshot": Path(snapshot).name, "endpoint": URL,
            "max_tokens": max_tokens, "network": "loopback client; radio-off not tested",
            "timing": timing}


def run_apple(binary, out, prompt_path, notes_path, notes):
    process = subprocess.run([binary, prompt_path, notes_path, out], capture_output=True, text=True)
    (out / "runner.txt").write_text(process.stdout + process.stderr)
    print(process.stdout, end="", flush=True)
    process.check_returncode()
    for note in notes:
        raw = out / (note["id"] + ".txt")
        if not raw.is_file() or raw.read_text().startswith("ERROR:"):
            raise RuntimeError(f"Apple capture incomplete at {note['id']}; see {out}")
    meta = {"model": "SystemLanguageModel.default", "timing_log": "runner.txt",
            "network": "on-device API; radio-off not tested"}
    identity = out / "identity.json"
    if identity.is_file():
        meta["apple_identity"] = json.loads(identity.read_text())
    meta["host"] = host_facts()
    return meta


def host_facts():
    def read(command):
        try:
            return subprocess.check_output(command, text=True, stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            return "not observed"

    return {"hw_model": read(["sysctl", "-n", "hw.model"]),
            "os_build": read(["sw_vers", "-buildVersion"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--expected", type=Path)
    parser.add_argument("--apple-runner", type=Path, help="compiled apple_on_device.swift")
    args = parser.parse_args()
    if args.version == 1:
        default_notes, default_expected = "notes.json", "expected.json"
    elif args.version == 2:
        default_notes, default_expected = "notes-v2.json", "expected-v2.json"
    else:
        default_notes, default_expected = "notes-v3.json", "expected-v3.json"
    prompt_path = CAPTURE / f"prompt-v{args.version}.txt"
    notes_path = args.notes or CAPTURE / default_notes
    key_path = args.expected or CAPTURE / default_expected
    notes = json.loads(notes_path.read_text())
    expected = json.loads(key_path.read_text())
    backend = "apple" if args.apple_runner else "mlx"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    out = CAPTURE / "results" / f"v{args.version}" / backend / f"{stamp}-{notes_path.stem}"
    out.mkdir(parents=True, exist_ok=False)
    print(f"Result directory: {out}", flush=True)
    max_tokens = 512 if args.version == 3 else 300
    if args.apple_runner:
        meta = run_apple(args.apple_runner.resolve(), out, prompt_path, notes_path, notes)
    else:
        meta = run_coder(out, notes, prompt_path.read_text().strip(), max_tokens)
    meta.update({
        "started_utc": stamp, "os": platform.platform(), "human_review_time": "not observed",
        "prompt_version": f"capture-v{args.version}",
        "notes_file": notes_path.name,
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (prompt_path, notes_path, key_path)},
    })
    (out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    if args.version == 3:
        report = validate.score_directory_v3(out, notes, expected)
        print(
            f"fields {report['fields_correct']}/{report['note_count']} "
            f"evidence {report['evidence_correct']}/{report['note_count']} "
            f"review {report['needs_review']} "
            f"false {report['false_payment_cents']} missed {report['missed_payment_cents']}"
        )
    else:
        report = validate.score_directory(out, notes, expected, strict=args.version == 2)
        for split, totals in report["totals"].items():
            print(f"{split} paid {totals['paid_spending_cents']} gold {totals['gold_paid_spending_cents']}")
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
