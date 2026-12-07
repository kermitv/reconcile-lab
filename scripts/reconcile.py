#!/usr/bin/env python3
import json, os, sys, time, urllib.error, urllib.request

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
    model = os.environ.get("MLX_MODEL", MODEL)
    url = os.environ.get("MLX_URL", URL)
    max_tokens = int(os.environ.get("MLX_MAX_TOKENS", str(MAX_TOKENS)))
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": max_tokens,
        "temperature": 0.0
    }).encode()
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("MLX_API_KEY")
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            resp = json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from None
    reply = resp["choices"][0]["message"].get("content")
    if not isinstance(reply, str):
        raise RuntimeError("model returned no content")
    return reply

if __name__ == "__main__":
    bank = json.load(open(sys.argv[1]))
    app = json.load(open(sys.argv[2]))
    started = time.perf_counter()
    reply = reconcile(bank, app)
    elapsed = time.perf_counter() - started
    print(f"seconds: {elapsed:.3f}")
    print(reply)
