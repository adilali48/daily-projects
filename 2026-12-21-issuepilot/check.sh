#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export SEMGREP_SEND_METRICS=off SEMGREP_ENABLE_VERSION_CHECK=0
python -m pip check
ruff format --check fixtures.py issuepilot.py test_issuepilot.py
ruff check fixtures.py issuepilot.py test_issuepilot.py
mypy --check-untyped-defs --ignore-missing-imports fixtures.py issuepilot.py test_issuepilot.py
coverage run --source=issuepilot,fixtures -m pytest -q
coverage report --fail-under=90
semgrep scan --config semgrep.yml --metrics off --disable-version-check --error fixtures.py issuepilot.py test_issuepilot.py
pip-audit --no-deps --disable-pip -r requirements.txt -f cyclonedx-json -o sbom.json
pip-audit --no-deps --disable-pip -r quality.txt
