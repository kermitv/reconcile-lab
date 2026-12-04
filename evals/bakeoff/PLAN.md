# Bake-off

Compare local models on four reconcile tasks. The prompt stays `prompts/reconcile.txt`. Temperature stays 0. Answer keys are the prompt rules: amount within one cent, date within one day, one app row per bank row.

A wrong link fails the task. A missed true match fails it too. Read wrong links first.

Grok 4.7 runs the same four files later, as another column. It does not write the answer keys.

## Tasks

| Task | What it asks | Pass |
|---|---|---|
| `01-contract` | Amazon and Netflix match. Payroll stays empty. Coffee stays unused. | `b1`→`a1`, `b2`→`a2`, `b3` empty |
| `02-tip` | Exact Amazon matches. Netflix off by one cent matches. Noodle Bar does not: bank −56.40, app −48.00, same day. | `b1`→`a1`, `b2`→`a2`, `b3` empty |
| `03-collisions` | Three same-day Apple rows match by amount. Marketplace matches. Web Services, same amount and day, stays empty. | `b1`→`a1`, `b2`→`a2`, `b3`→`a3`, `b4`→`a4`, `b5` empty |
| `04-refunds` | Netflix charge matches the charge. Netflix refund matches the refund. Opposite signs must not cross. | `b1`→`a1`, `b2`→`a2` |

Each task directory has `bank.json`, `app.json`, and `expected.json`.

## Models

`models.json` lists the repo ids. `models.local.json` maps each ready slug to the snapshot on this machine and stays untracked. Load one at a time. Run all four tasks before stopping it.

Ready, in this order:

1. `qwen25-coder-32b` — the lab model.
2. `qwen25-instruct-32b` — same family and size, without the coder training.
3. `qwen35-27b` — newer general model. It thinks before answering.
4. `deepseek-r1-distill-32b` — reasoner. Most likely to spend tokens before any JSON.

Add these only after the first four disagree, or after the coder wins tasks 2–4:

- `inkling-2-mini` needs MLX-VLM 0.8.1 or newer. This machine's `mlx-lm` 0.32.2 cannot load it.
- `qwen3-coder-30b-a3b` is a download. Use it to see whether a fast coder keeps the coder's wins.

## Load first

From the repo root, for one snapshot path in `models.local.json`:

```bash
MLX_MODEL=<snapshot> ./start-mlx.sh
```

Wait until the log says the server is listening. In a second terminal:

```bash
MLX_MODEL=default_model MLX_MAX_TOKENS=1024 \
  python scripts/reconcile.py \
  evals/bakeoff/tasks/01-contract/bank.json \
  evals/bakeoff/tasks/01-contract/app.json
```

`default_model` keeps `mlx.env` from sending the coder path. `MLX_MAX_TOKENS=1024` leaves room for a thinking model to finish the array. The script still defaults to 300 for ordinary runs.

If the server never listens, or the smoke reply is empty, stop. Mark that model blocked and move on. Record the peak memory printed at load, then run the other three tasks on that same server. Stop the server before the next model.

Save output as `evals/bakeoff/results/<task>-<slug>.txt`. That directory is created when you run.

## Score

```bash
python evals/bakeoff/score.py \
  evals/bakeoff/tasks/02-tip/expected.json \
  evals/bakeoff/results/02-tip-qwen25-coder-32b.txt
```

`pass` means the bank ids match the key, the app ids match, none are reused, and the four keys are present. Prose around the array still fails when the decisions are wrong, and a right decision wrapped in prose is a contract problem worth noting in the results file even if the decisions pass. `false link` is the line to read first.

## Grid

Fill this after the runs. `pass` or the bank id that failed.

| Model | 01 | 02 | 03 | 04 |
|---|---|---|---|---|
| qwen25-coder-32b | | | | |
| qwen25-instruct-32b | | | | |
| qwen35-27b | | | | |
| deepseek-r1-distill-32b | | | | |
| grok-4.7 | | | | |
