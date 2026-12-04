#!/usr/bin/env python3
import json, os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_mlx_env():
    path = os.path.join(ROOT, "mlx.env")
    if not os.path.isfile(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = os.path.expanduser(value.strip().strip("'\""))
            if key and key not in os.environ:
                os.environ[key] = value


load_mlx_env()

# "default_model" is the model ./start-mlx.sh was started with.
MODEL = os.environ.get("MLX_MODEL", "default_model")
URL = os.environ.get("MLX_URL", "http://localhost:8080/v1/chat/completions")
MAX_TOKENS = int(os.environ.get("MLX_MAX_TOKENS", "300"))
PROMPT = open(os.path.join(ROOT, "prompts/reconcile.txt")).read().strip()

def reconcile(bank, app):
    content = f"{PROMPT}\n\nBank: {json.dumps(bank)}\nApp: {json.dumps(app)}"
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": MAX_TOKENS,
        "temperature": 0.0
    }).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        resp = json.load(r)
    return resp["choices"][0]["message"]["content"]

if __name__ == "__main__":
    bank = json.load(open(sys.argv[1]))
    app = json.load(open(sys.argv[2]))
    started = time.perf_counter()
    reply = reconcile(bank, app)
    elapsed = time.perf_counter() - started
    print(f"seconds: {elapsed:.3f}")
    print(reply)
