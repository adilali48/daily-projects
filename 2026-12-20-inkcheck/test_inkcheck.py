import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from sklearn.datasets import load_digits

import inkcheck as ink


@pytest.fixture(scope="module")
def trained():
    return ink.experiment()


def test_disjoint_and_reproducible():
    parts = ink.partition(1797)
    assert [len(x) for x in parts] == [1077, 360, 360]
    np.testing.assert_array_equal(np.sort(np.concatenate(parts)), np.arange(1797))
    for left, right in zip(parts, ink.partition(1797), strict=True):
        np.testing.assert_array_equal(left, right)


@pytest.mark.parametrize("bad", [[], [[2]], [[-1]*64], [[17]*64], [[np.nan]*64], [[np.inf]*64]])
def test_invalid_pixels(bad):
    with pytest.raises(ValueError):
        ink.normalize(bad)


def test_padding_never_wraps():
    x = np.zeros((1, 64))
    x[0, 0] = 1
    a, labels = ink.augment(x, np.array([7]))
    assert np.all(a[:, 7] == 0) and np.all(a[:, 56] == 0)
    assert labels.tolist() == [7]*5
    assert np.max(a[1:, 1]) == pytest.approx(.6)


def test_small_sample_correction():
    p = np.array([[.6, .4], [.1, .9], [.8, .2]])
    y = np.array([0, 1, 0])
    assert ink.cutoff(p, y, .5) == pytest.approx(.8)
    assert ink.cutoff(p, y, .05) == 0
    with pytest.raises(ValueError):
        ink.cutoff(p, y, 1)


def test_review_empty_and_multiple():
    p = np.array([[.45, .55], [.7, .3]])
    y = np.array([1, 1])
    assert ink.assess(p, y, .8)["auto_accuracy"] is None
    assert ink.assess(p, y, .4)["review"] == 1
    assert ink.assess(p, y, .4)["auto_errors"] == 1


def test_baseline_and_shift(trained):
    _, metrics, _ = trained
    clean = metrics["clean"]
    assert clean["accuracy"] > .94
    assert clean["accuracy"] >= clean["baseline"] - .01
    assert metrics["noisy"]["review"] > clean["review"] > 0


def test_js_matches_sklearn(trained):
    data, _, model = trained
    test = ink.partition(1797)[2]
    images = ink.normalize(load_digits().data[test])
    script = """
    const predict = require('./predict.js');
    const [net, rows] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    require('node:assert').throws(()=>predict(net, [-1]));
    console.log(JSON.stringify(rows.map(x=>predict(net,x))));
    """
    output = subprocess.run(["node", "-e", script], cwd=Path(ink.__file__).parent,
                            input=json.dumps([data, images.tolist()]), text=True,
                            check=True, capture_output=True, timeout=30)
    results = json.loads(output.stdout)
    expected = model.predict_proba(images)
    np.testing.assert_allclose([r["scores"] for r in results], expected, atol=1e-10)
    for r, scores in zip(results, expected, strict=True):
        candidates = np.flatnonzero(scores >= data["threshold"])
        assert r["digit"] == (int(candidates[0]) if len(candidates) == 1 else None)


def test_export_no_overwrite(tmp_path, trained):
    dest = tmp_path / "report"
    with patch.object(ink, "experiment", return_value=trained):
        ink.export(dest)
        html = (dest / "InkCheck.html").read_text(encoding="utf8")
        assert "/*NETWORK*/" not in html and "function predict" in html
        assert "default-src 'none'" in html
        with pytest.raises(FileExistsError):
            ink.export(dest)
