# reconcile-lab

Experiments with local MLX for bank/app transaction reconciliation.

## Why this exists

This lab tests whether a recent local mixture-of-experts model, Qwen4-35B-A3B, can handle bank-to-app matching for a personal finance app.

| Model | Date near-miss | Duplicates | Sign flip | Format |
|---|---|---|---|---|
| Qwen4-35B-A3B 4-bit | pass, fenced, 4.3s | pass, fenced, 3.3s | fail, linked the opposite sign, 3.3s | ~25 GB on an M5 Max; reasoning filled the 300- and 1024-token caps on the date case. These times are thinking off at 2048 tokens. |
| Qwen2.5-Coder | pass, raw, 6.7s | pass, raw, 6.5s | fail, linked the opposite sign, 4.7s | raw JSON at 1024 tokens; no token-cap miss. These times are at 2048 tokens. The model has no thinking switch. |
| Grok 4.7 | pass, raw, 5.1s | pass, raw, 10.1s | pass, raw, 9.4s | raw JSON at 1024 tokens; no token-cap miss. These times are at 2048 tokens with reasoning set to low. Reasoning cannot be turned off. |
| Qwen3.5-27B 4-bit | pass, raw, 6.7s | pass, raw, 6.8s | fail, linked the opposite sign, 5.1s | With thinking on, earlier replies were empty. These times are thinking off at 2048 tokens: raw JSON, no token-cap miss. |

## Setup
- Copy `mlx.env.example` to `mlx.env` and set `MLX_MODEL` to a Hugging Face repo id or a local model directory. Set `MLX_VENV` if `mlx-lm` is not installed in `.venv`.
- `./start-mlx.sh` serves that model on port 8080 (`MLX_PORT` to change it).

## Quick test
From the repo root, with the server already running:

python scripts/reconcile.py data/bank_sample.json data/app_sample.json

## What we learned
- Tighter prompt (one match per bank_id, no extras) produces clean JSON
- Local 32B 4-bit Coder model handles exact/near matches reliably

## Running the local MLX server

The reconcile script talks to an MLX server on port 8080. Start that server in one terminal and leave it running:

```bash
./start-mlx.sh
```

In a second terminal, from the repo root, run a sample reconciliation. Output is printed to the terminal. The request uses `MLX_URL` when set, otherwise `http://localhost:8080/v1/chat/completions`. If `MLX_MODEL` is unset, the script asks the server for `default_model`, which is the model the server was started with.

```bash
python scripts/reconcile.py data/bank_sample.json data/app_sample.json
```

## Experiment workflow

Keep each prompt or data change on its own branch so you can compare runs.

```bash
git checkout -b experiment/tighter-prompt
```

Edit `prompts/reconcile.txt`, or the JSON under `data/`. With the MLX server still running, rerun the script from the project root:

```bash
python scripts/reconcile.py data/bank_sample.json data/app_sample.json
```

When the printed matches look right, commit the prompt and data you changed:

```bash
git add prompts/reconcile.txt data/
git commit -m "Try a tighter match prompt"
```
