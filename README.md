# reconcile-lab

Experiments with local MLX for matching a bank transaction to an app transaction.

With thinking off, the local models matched the opposite-sign Amazon row, while Grok 4.7 correctly left it empty.

Scored results for the simple tasks and the harder cases are in [docs/results.md](docs/results.md).

## Setup
- Copy `mlx.env.example` to `mlx.env` and set `MLX_MODEL` to a Hugging Face repo id or a local model directory. Set `MLX_VENV` if `mlx-lm` is not installed in `.venv`.
- `./start-mlx.sh` serves that model on port 8080 (`MLX_PORT` to change it).

## Run

Start the server in one terminal and leave it running. In a second terminal, from the repo root:

```bash
python scripts/reconcile.py data/bank_sample.json data/app_sample.json
```

The request uses `MLX_URL` when set, otherwise `http://localhost:8080/v1/chat/completions`. If `MLX_MODEL` is unset, the script asks the server for `default_model`, which is the model the server was started with. Output is printed to the terminal.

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
