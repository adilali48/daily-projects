"""Train a digit reader and export a standalone browser demo."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from threadpoolctl import threadpool_limits

SEED = 48
ALPHA = 0.05


def normalize(images):
    x = np.asarray(images, dtype=float)
    if x.ndim != 2 or x.shape[1] != 64 or not len(x):
        raise ValueError("Expected a batch of flat 8 by 8 images")
    if not np.isfinite(x).all() or x.min() < 0 or x.max() > 16:
        raise ValueError("Pixel intensities must be finite and in [0, 16]")
    return x / 16


def partition(n):
    # Independent random permutation. No labels are used in assigning splits.
    pool, test = train_test_split(np.arange(n), test_size=0.2, random_state=SEED)
    train, cal = train_test_split(pool, test_size=0.25, random_state=SEED + 1)
    return train, cal, test


def augment(x, y):
    """Translate only training images by a fraction of one pixel, padding with zeros."""
    batch = x.reshape(-1, 8, 8)
    padded = np.pad(batch, ((0, 0), (1, 1), (1, 1)))
    variants = [x]
    for row, col in [(0, 1), (2, 1), (1, 0), (1, 2)]:
        shifted = padded[:, row:row + 8, col:col + 8]
        variants.append((0.4 * batch + 0.6 * shifted).reshape(-1, 64))
    return np.vstack(variants), np.tile(y, len(variants))


def cutoff(prob, labels, alpha=ALPHA):
    """Minimum included probability using split conformal nonconformity 1-p."""
    if not 0 < alpha < 1 or not len(labels):
        raise ValueError("Invalid calibration settings")
    scores = 1 - prob[np.arange(len(labels)), labels]
    rank = math.ceil((len(scores) + 1) * (1 - alpha))
    if rank > len(scores):
        return 0.0
    return float(1 - np.sort(scores)[rank - 1])


def assess(prob, y, threshold):
    selected = prob >= threshold
    automatic = selected.sum(axis=1) == 1
    correct = prob.argmax(axis=1) == y
    return {
        "samples": len(y),
        "accuracy": float(np.mean(correct)),
        "set_coverage": float(selected[np.arange(len(y)), y].mean()),
        "review": int((~automatic).sum()),
        "auto_errors": int((automatic & ~correct).sum()),
        "auto_accuracy": float(correct[automatic].mean()) if automatic.any() else None,
    }


@threadpool_limits.wrap(limits=1)
def experiment():
    raw, y = load_digits(return_X_y=True)
    x = normalize(raw)
    train, cal, test = partition(len(y))
    if len(np.unique(x, axis=0)) != len(x):
        raise ValueError("Group duplicate images before splitting")
    base = LogisticRegression(max_iter=1500).fit(x[train], y[train])
    model = MLPClassifier(hidden_layer_sizes=(96,), learning_rate_init=0.003,
                          max_iter=220, random_state=SEED, tol=0.0001)
    model.fit(*augment(x[train], y[train]))
    threshold = cutoff(model.predict_proba(x[cal]), y[cal])
    noisy = np.clip(x[test] + np.random.default_rng(SEED).normal(0, .25, x[test].shape), 0, 1)
    data = {"weights": [w.tolist() for w in model.coefs_],
            "bias": [b.tolist() for b in model.intercepts_], "threshold": threshold}
    metrics = {"train": len(train), "calibration": len(cal), "seed": SEED}
    for label, batch in [("clean", x[test]), ("noisy", noisy)]:
        result = assess(model.predict_proba(batch), y[test], threshold)
        result["baseline"] = float(base.score(batch, y[test]))
        metrics[label] = result
    return data, metrics, model


def export(directory):
    data, metrics, _ = experiment()
    root = Path(__file__).resolve().parent
    html = (root / "demo.html").read_text(encoding="utf-8")
    js = (root / "predict.js").read_text(encoding="utf-8")
    # Insert only parameters produced by this training run and trusted local code.
    page = html.replace("/*NETWORK*/", json.dumps(data, allow_nan=False)).replace("/*CODE*/", js)
    report = json.dumps(metrics, indent=2, allow_nan=False)
    directory.mkdir(exist_ok=False)
    (directory / "InkCheck.html").write_text(page, encoding="utf-8")
    (directory / "metrics.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    try:
        export(args.out)
    except OSError as error:
        parser.error(error.strerror or "Could not write the report")
