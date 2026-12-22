#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3.12 -m venv .venv
# This is an explicit installation command; dependency resolution is not a qualification.
if [[ -f requirements/dev.lock ]]; then
  .venv/bin/python -m pip install --require-hashes -r requirements/dev.lock
  .venv/bin/python -m pip install --no-deps -e .
else
  printf '%s\n' 'No reviewed dependency lock; installing development requirements only.' >&2
  .venv/bin/python -m pip install -e '.[dev,http]'
fi
printf '%s\n' 'Local environment installed; qualification was not run.' 
