#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

# Environment variables win over mlx.env. Values are KEY=value, with optional quotes.
if [ -f mlx.env ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line#"${line%%[![:space:]]*}"}"
    case "$line" in
      ''|\#*) continue ;;
    esac
    key="${line%%=*}"
    value="${line#*=}"
    key="${key%"${key##*[![:space:]]}"}"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%\"}"
    value="${value#\"}"
    value="${value%\'}"
    value="${value#\'}"
    if [ -z "$key" ] || [ -n "${!key:-}" ]; then
      continue
    fi
    case "$value" in
      \~/*) value="$HOME/${value#\~/}" ;;
    esac
    export "$key=$value"
  done < mlx.env
fi

if [ -z "${VIRTUAL_ENV:-}" ]; then
  VENV="${MLX_VENV:-.venv}"
  case "$VENV" in
    \~/*) VENV="$HOME/${VENV#\~/}" ;;
  esac
  if [ ! -f "$VENV/bin/activate" ]; then
    echo "No virtualenv at $VENV. Set MLX_VENV, or activate an env that has mlx-lm." >&2
    exit 1
  fi
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
fi

if [ -z "${MLX_MODEL:-}" ]; then
  echo "Set MLX_MODEL to a Hugging Face repo id or a local model directory." >&2
  exit 1
fi

exec python -m mlx_lm server \
  --model "$MLX_MODEL" \
  --port "${MLX_PORT:-8080}"
