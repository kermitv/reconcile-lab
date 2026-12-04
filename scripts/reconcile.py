#!/usr/bin/env python3
import json, sys, urllib.request

MODEL = "/Users/kermitv/Models/mlx/models--mlx-community--Qwen2.5-Coder-32B-Instruct-4bit/snapshots/d1e3b690c8e225d7795bccddf971ca6be68b2012"
URL = "http://localhost:8080/v1/chat/completions"
PROMPT = open("prompts/reconcile.txt").read().strip()

def reconcile(bank, app):
    content = f"{PROMPT}\n\nBank: {json.dumps(bank)}\nApp: {json.dumps(app)}"
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": 300,
        "temperature": 0.0
    }).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        resp = json.load(r)
    return resp["choices"][0]["message"]["content"]

if __name__ == "__main__":
    bank = json.load(open(sys.argv[1]))
    app = json.load(open(sys.argv[2]))
    print(reconcile(bank, app))
