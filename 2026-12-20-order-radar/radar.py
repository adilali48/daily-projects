"""Order Radar. Reproducible anomaly ranking on a synthetic order stream."""
import json
from pathlib import Path

import numpy as np
from scipy.special import expit
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

FEATURES = ["Basket / usual", "Orders last hour", "Account days", "New device",
            "Distance km", "Failed attempts", "Overnight"]
SEED = 73


def simulate(n=30000, seed=SEED):
    """One row per order. All inputs are available at checkout."""
    rng = np.random.default_rng(seed)
    late = np.arange(n) >= n * .8
    amount = rng.lognormal(.18 * late, .8)
    velocity = rng.poisson(.8 + .3 * late)
    age = rng.exponential(170, n)
    device = rng.binomial(1, .14 + .08 * late)
    km = rng.lognormal(3 + .65 * device, 1.25)
    fails = rng.poisson(.18 + .32 * device)
    night = rng.binomial(1, .17, n)
    x = np.column_stack([amount, velocity, age, device, km, fails, night])
    risk = (-5.35 + .65 * night + .5 * device + .45 * np.log(amount)
            + 3.5 * ((velocity >= 2) & (age < 45))
            + 3.8 * ((amount > 2.5) & (km > 80))
            + 3.2 * ((fails >= 1) & (device == 1))
            + .8 * late * (velocity >= 2))
    return x, rng.binomial(1, expit(risk))


def periods(n):
    edges = [0, n * 5 // 10, n * 6 // 10, n * 7 // 10, n * 8 // 10, n]
    return [slice(a, b) for a, b in zip(edges, edges[1:])]


def top(scores, fraction):
    if not 0 < fraction <= 1:
        raise ValueError("Review fraction must be in (0, 1].")
    k = max(1, int(len(scores) * fraction))
    return np.argsort(-np.asarray(scores), kind="stable")[:k]


def metrics(y, p):
    hits = int(y[top(p, .05)].sum())
    return {"AP": float(average_precision_score(y, p)),
            "AUROC": float(roc_auc_score(y, p)),
            "Brier": float(brier_score_loss(y, p)),
            "hits": hits, "recall": hits / int(y.sum())}


def drift(train, test):
    """Population stability index using bins defined on training data only."""
    cuts = np.unique(np.quantile(train, np.arange(1, 10) / 10))
    bins = np.r_[-np.inf, cuts, np.inf]

    def distribution(x):
        counts = np.histogram(x, bins=bins)[0] + .5
        return counts / counts.sum()

    a, b = distribution(train), distribution(test)
    return float(np.sum((a - b) * np.log(a / b)))


class Radar:
    def fit(self, x, y, train, stack, calibrate):
        self.reference = np.median(x[train], axis=0)
        self.base = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        self.base.fit(x[train], y[train])
        self.tree = HistGradientBoostingClassifier(
            max_iter=110, max_leaf_nodes=12, min_samples_leaf=45,
            l2_regularization=3, early_stopping=False, random_state=SEED
        ).fit(x[train], y[train])
        normal = x[train][y[train] == 0]
        self.forest = IsolationForest(n_estimators=80, random_state=SEED).fit(normal)
        self.stack = make_pipeline(StandardScaler(), LogisticRegression())
        self.stack.fit(self.signals(x[stack]), y[stack])
        raw = self.raw(x[calibrate])
        self.calibrator = LogisticRegression(C=100).fit(raw[:, None], y[calibrate])
        return self

    def signals(self, x):
        return np.column_stack([self.base.decision_function(x),
                                self.tree.decision_function(x),
                                -self.forest.score_samples(x)])

    def raw(self, x):
        return self.stack.decision_function(self.signals(x))

    def predict(self, x):
        return self.calibrator.predict_proba(self.raw(x)[:, None])[:, 1]

    def explain(self, x, original):
        # One-feature-at-a-time sensitivity, with all other values held fixed.
        variants = np.repeat(x, x.shape[1], axis=0)
        j = np.arange(len(variants)) % x.shape[1]
        variants[np.arange(len(j)), j] = self.reference[j]
        return original[:, None] - self.predict(variants).reshape(x.shape)


@threadpool_limits.wrap(limits=2)
def experiment():
    x, y = simulate()
    train, stack, cal, valid, test = periods(len(y))
    model = Radar().fit(x, y, train, stack, cal)
    validation = model.predict(x[valid])
    threshold = float(validation[top(validation, .05)[-1]])
    xt, yt = x[test], y[test]
    p = model.predict(xt)
    idx = top(p, .1)
    effects = model.explain(xt[idx], p[idx])
    rows = []
    for i, changes in zip(idx, effects):
        j = int(np.argmax(changes))
        rows.append(dict(order=int(test.start + i + 1), score=float(p[i]), label=int(yt[i]),
                         factor=FEATURES[j] if changes[j] > 0 else "No positive change",
                         value=round(float(xt[i, j]), 2), delta=max(0., float(changes[j]))))
    predictions = {"Logistic baseline": model.base.predict_proba(xt)[:, 1],
                   "Boosted trees": model.tree.predict_proba(xt)[:, 1],
                   "Order Radar": p}
    return dict(n=len(yt), positives=int(yt.sum()), threshold=threshold,
                alerts=int((p >= threshold).sum()),
                threshold_hits=int(yt[p >= threshold].sum()),
                metrics={k: metrics(yt, v) for k, v in predictions.items()},
                drift={k: drift(x[train, j], xt[:, j]) for j, k in enumerate(FEATURES)},
                rows=rows)


if __name__ == "__main__":
    from report import render

    result = experiment()
    Path("metrics.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    Path("OrderRadar.html").write_text(render(result), encoding="utf8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2))
