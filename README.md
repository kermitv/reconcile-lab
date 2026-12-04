# reconcile-lab

Experiments with local MLX for bank/app transaction reconciliation.

## Setup
- MLX server running on http://localhost:8080
- Model path: /Users/kermitv/Models/mlx/models--mlx-community--Qwen2.5-Coder-32B-Instruct-4bit/snapshots/d1e3b690c8e225d7795bccddf971ca6be68b2012

## Quick test
cd ~/Projects/reconcile-lab
python scripts/reconcile.py data/bank_sample.json data/app_sample.json

## What we learned
- Tighter prompt (one match per bank_id, no extras) produces clean JSON
- Local 32B 4-bit Coder model handles exact/near matches reliably

## Running the local MLX server

The reconcile script talks to an MLX server on port 8080. Start that server in one terminal and leave it running:

```bash
./start-mlx.sh
```

In a second terminal, activate the same venv the server uses, then run a sample reconciliation. Output is printed to the terminal.

```bash
source ~/Scratch/mlx-env/bin/activate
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
