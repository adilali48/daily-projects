#!/usr/bin/env bash
set -euo pipefail
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip check
ruff check train.py test_coach.py
mypy --check-untyped-defs --ignore-missing-imports train.py test_coach.py
node --check dist/app.js
node --test coach.test.js
coverage run --source=train -m pytest -q
coverage report --fail-under=75
semgrep scan --metrics off --disable-version-check --config semgrep.yml --error train.py test_coach.py dist/app.js dist/coach.js
pip-audit --disable-pip --no-deps -r requirements.txt -f cyclonedx-json -o sbom.json
