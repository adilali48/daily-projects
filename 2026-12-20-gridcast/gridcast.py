"""Day-ahead load forecasting with conformalized quantile regression."""
import argparse
import csv
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

DAY = 24
WEEK = 168
CAL = 28 * DAY
TEST = 28 * DAY
MIN_ROWS = WEEK + 56 * DAY + CAL + TEST
ALPHA = 0.10
HOUR = timedelta(hours=1)


def simulate(days=210, seed=42):
    """Hourly MW with daily and weekly cycles, correlated noise and peaks."""
    rng = np.random.default_rng(seed)
    t = np.arange(days * DAY)
    hour = t % DAY
    weekend = t // DAY % 7 >= 5
    weather = np.repeat(rng.normal(0, 6, days), DAY)
    peak = np.exp(-((hour - 19) / 3) ** 2)
    load = (220 + 0.003 * t - 27 * weekend + 40 * peak
            + 29 * np.sin((hour - 8) * np.pi / 12) + weather
            + rng.normal(size=len(t)) * (4 + 5 * peak))
    return datetime(2025, 1, 6), load


def read_csv(path):
    values = []
    start = None
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        if next(reader, []) != ["timestamp", "mw"]:
            raise ValueError("Expected timestamp,mw header")
        for i, row in enumerate(reader):
            if i >= 100000 or len(row) != 2:
                raise ValueError("Limit 100000 rows with two fields each")
            stamp = datetime.strptime(row[0], "%Y-%m-%dT%H:%M:%S")
            if i == 0:
                start = stamp
            if stamp != start + i * HOUR or stamp.minute or stamp.second:
                raise ValueError("Use continuous hourly UTC data without gaps")
            values.append(float(row[1]))
    return start, np.array(values)


def features(start, y, indices):
    # At target hour t, the newest reading allowed is t-24.
    t = np.asarray(indices)
    if t.min() < WEEK or t.max() >= len(y) + DAY:
        raise ValueError("Insufficient history for forecast horizon")
    hour = (start.hour + t) % DAY
    weekday = (start.weekday() + (start.hour + t) // DAY) % 7
    recent = np.lib.stride_tricks.sliding_window_view(y, DAY)[t - 47]
    return np.column_stack([np.sin(hour * np.pi / 12), np.cos(hour * np.pi / 12),
                            weekday, weekday >= 5, y[t - DAY], y[t - 48],
                            y[t - WEEK], recent.mean(axis=1), recent.std(axis=1)])


def correction(actual, lower, upper, alpha=ALPHA):
    scores = np.maximum(lower - actual, actual - upper)
    rank = math.ceil((len(scores) + 1) * (1 - alpha))
    if not 1 <= rank <= len(scores):
        raise ValueError("Invalid calibration rank")
    return max(0., float(np.partition(scores, rank - 1)[rank - 1]))


def quantiles(models, x):
    # Rearrange crossing quantiles before calibration.
    return np.sort([m.predict(x) for m in models], axis=0)


def fit(start, y):
    split = len(y) - CAL
    x = features(start, y, np.arange(WEEK, split))
    models = [HistGradientBoostingRegressor(
        loss="quantile", quantile=q, max_iter=90, max_leaf_nodes=15,
        min_samples_leaf=25, l2_regularization=1, early_stopping=False,
        random_state=42).fit(x, y[WEEK:split]) for q in (.05, .5, .95)]
    lo, _, hi = quantiles(models, features(start, y, np.arange(split, len(y))))
    return models, correction(y[split:], lo, hi)


def interval(models, adjust, x):
    lo, mid, hi = quantiles(models, x)
    return np.maximum(0, lo - adjust), mid, hi + adjust


def mae(a, b):
    return float(np.mean(np.abs(a - b)))


@threadpool_limits.wrap(limits=2)
def run(start, y):
    if len(y) < MIN_ROWS or not np.isfinite(y).all() or (y < 0).any():
        raise ValueError(f"Need at least {MIN_ROWS} finite nonnegative hourly readings")
    # Frozen evaluation model. Earlier test observations become lagged inputs only.
    models, adjust = fit(start, y[:-TEST])
    idx = np.arange(len(y) - TEST, len(y))
    x = features(start, y, idx)
    lo, mid, hi = interval(models, adjust, x)
    actual = y[idx]
    covered = (actual >= lo) & (actual <= hi)
    raw_lo, _, raw_hi = quantiles(models, x)
    stats = dict(test_hours=TEST, weekly_mae=mae(actual, y[idx - WEEK]),
                 daily_mae=mae(actual, y[idx - DAY]), model_mae=mae(actual, mid),
                 raw_coverage=float(np.mean((actual >= raw_lo) & (actual <= raw_hi))),
                 coverage=float(covered.mean()), mean_width=float(np.mean(hi - lo)),
                 calibration_mw=adjust, weekly_coverage=covered.reshape(4, WEEK).mean(1).tolist())
    # Refit only after evaluation, reserving the latest 28 days for calibration.
    final, delta = fit(start, y)
    future = features(start, y, np.arange(len(y), len(y) + DAY))
    return stats, np.column_stack(interval(final, delta, future))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Hourly UTC readings")
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    try:
        start, y = read_csv(args.csv) if args.csv else simulate()
        stats, forecast = run(start, y)
        stats["source"] = "user CSV" if args.csv else "synthetic"
        args.out.mkdir(parents=True, exist_ok=False)
        with (args.out / "forecast.csv").open("w", newline="", encoding="utf8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "lower_mw", "median_mw", "upper_mw"])
            for i, row in enumerate(forecast):
                writer.writerow([(start + (len(y) + i) * HOUR).isoformat(), *row.round(3)])
        report = json.dumps(stats, indent=2)
        (args.out / "metrics.json").write_text(report + "\n", encoding="utf8")
        print(report)
    except (OSError, ValueError, csv.Error, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
