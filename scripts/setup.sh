#!/usr/bin/env bash
# One-time setup: venv + dependencies + settings.json
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v python3 >/dev/null 2>&1; then
  echo "Ошибка: python3 не найден. Установите Python 3.10+ (https://www.python.org/downloads/)."
  exit 1
fi

echo "Создание виртуального окружения .venv …"
python3 -m venv .venv

echo "Установка зависимостей …"
.venv/bin/python -m pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

if [[ ! -f settings.json ]]; then
  cp settings.json.example settings.json
  echo "Создан settings.json из примера."
fi

echo ""
echo "Готово. Запуск приложения:"
echo "  ./scripts/run.sh"
echo "или:"
echo "  source .venv/bin/activate && python main.py"
