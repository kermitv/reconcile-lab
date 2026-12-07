#!/bin/bash
# Download the text-only Qwen4 4-bit weights and install mlx-lm with Qwen4 support.
# Does not start the server. After it finishes: ./start-mlx.sh qwen4
set -euo pipefail

MODEL_DIR="${HOME}/Models/Qwen4-35B-A3B-4bit-text"
VENV="${HOME}/Scratch/mlx-qwen4"
REPO="mlx-community/Qwen4-35B-A3B-4bit-text"

mkdir -p "${HOME}/Models" "${HOME}/Scratch"

python3 -m venv "$VENV"
"$VENV/bin/pip" install -U pip
"$VENV/bin/pip" install -U huggingface_hub mlx==0.32.5 \
  "mlx-lm @ git+https://github.com/ml-explore/mlx-lm.git@refs/pull/2141/head"
"$VENV/bin/python" -c 'import sys; from huggingface_hub import snapshot_download; snapshot_download(repo_id=sys.argv[1], local_dir=sys.argv[2])' \
  "$REPO" "$MODEL_DIR"

echo "Weights: $MODEL_DIR"
echo "Virtualenv: $VENV"
echo "Start the server with: ./start-mlx.sh qwen4"
