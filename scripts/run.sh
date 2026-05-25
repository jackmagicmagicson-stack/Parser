#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -d .venv ]]; then
  echo "Сначала выполните: ./scripts/setup.sh"
  exit 1
fi

if [[ ! -f settings.json ]]; then
  cp settings.json.example settings.json
fi

exec .venv/bin/python main.py
