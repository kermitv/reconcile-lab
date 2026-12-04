#!/bin/bash
source ~/Scratch/mlx-env/bin/activate
python -m mlx_lm server \
  --model /Users/kermitv/Models/mlx/models--mlx-community--Qwen2.5-Coder-32B-Instruct-4bit/snapshots/d1e3b690c8e225d7795bccddf971ca6be68b2012 \
  --port 8080
