#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Run in a clean, owner-approved Python 3.12 environment with pip-tools provisioned.
# Never replace a verified lock with a handwritten approximation.
python -c 'import sys; assert sys.version_info[:2] == (3,12)'
python -m piptools compile --generate-hashes --resolver=backtracking --output-file=requirements/runtime.lock requirements/runtime.in
python -m piptools compile --generate-hashes --resolver=backtracking --output-file=requirements/dev.lock requirements/dev.in
printf 'Generated lock files; review platform markers and artifacts before promotion.\n'
