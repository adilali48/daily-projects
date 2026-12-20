import json
import subprocess
from pathlib import Path

import pytest

from train import EVAL, TRAIN, examples, train


def test_classification():
    model, metrics, _ = train()
    assert len(model["labels"]) == 4
    assert metrics["accuracy"] > metrics["baseline"]
    assert metrics["macro_f1"] > .6


def test_disjoint():
    x = [s.lower() for v in TRAIN.values() for s in v.split("|")]
    y = [s.lower() for s, _ in examples(EVAL)]
    assert len(set(x+y)) == len(x+y) == 100


def test_no_leakage(monkeypatch):
    monkeypatch.setitem(EVAL, "other", ["I tested three options"])
    with pytest.raises(ValueError):
        train()


def test_reproducible():
    model, _, _ = train()
    expected = Path("dist/model.js").read_text().split(" = ", 1)[1].rstrip(";\n")
    saved = json.loads(expected)
    assert saved["labels"] == model["labels"]
    assert saved["bias"] == pytest.approx(model["bias"], abs=1e-6)
    assert saved["features"].keys() == model["features"].keys()
    for key, values in model["features"].items():
        assert saved["features"][key] == pytest.approx(values, abs=1e-6)


def test_js_parity():
    _, _, classifier = train()
    samples = [s for s, _ in examples(EVAL)] + [s for v in TRAIN.values() for s in v.split("|")]
    script = Path("dist/model.js").read_text() + """
const {classify} = require('./dist/coach.js');
const rows = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(rows.map(t=>classify(model,t))));
"""
    result = subprocess.run(["node", "-e", script], input=json.dumps(samples),
                            capture_output=True, text=True, timeout=20, check=True)
    assert json.loads(result.stdout) == classifier.predict(samples).tolist()
