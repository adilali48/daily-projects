# GridCast

**[Open the live demo](https://gridcast.adil-ali-1037.chatgpt.site)** to explore a 24-hour forecast, compare 28 days of simulated load with predictions, and export hourly data as CSV. No login required.

Forecast the next 24 hourly electricity loads in MW with a median and a calibrated uncertainty interval. Compare against daily and weekly seasonal baselines on held-out data before generating a forecast. Runs locally on a CPU.

## Quick start

Use Python 3.12 in a virtual environment. Run from this directory.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python gridcast.py
```

The default run simulates 210 days with seed 42. Inspect `results/forecast.csv` for the 24 predictions and `results/metrics.json` for backtest metrics. Use a new output directory for each run to preserve earlier results.

## Bring your own data

```sh
python gridcast.py --csv readings.csv --out results-local
```

Supply 2,856 to 100,000 consecutive hourly UTC readings in chronological order. Use finite nonnegative MW values. Missing hours and duplicates are rejected. Example format for the first two readings follows.

```csv
timestamp,mw
2025-01-06T00:00:00,201.4
2025-01-06T01:00:00,197.8
```

## How the backtest works

1. For target hour t, use calendar features, load at t−24, t−48 and t−168, and the mean and standard deviation from t−47 through t−24. Every input is available at the start of the forecast day.
2. Fit three histogram gradient boosting regressors for quantiles 0.05, 0.50 and 0.95. Sort their outputs to prevent crossing.
3. Reserve the next 28 days for split conformal calibration. Use the finite-sample 90th percentile of the larger signed interval miss, floored at zero, to widen both ends. Clip the lower bound at zero.
4. Freeze the models and evaluate the final 28 days in successive 24-hour forecasts. Completed days supply lag readings for later forecasts. Refit only after evaluation, reserving the latest 28 days for calibration.

## Synthetic benchmark

| Forecast | Mean absolute error |
| --- | ---: |
| Same hour yesterday | 15.24 MW |
| Same hour last week | 8.42 MW |
| GridCast median | 8.01 MW |

The median reduced MAE by 4.8% relative to the stronger weekly baseline over 672 hours. Calibration increased observed hourly coverage from 76.34% to 87.50% with a mean width of 32.69 MW. Weekly coverage ranged from 77.98% to 94.64%.

The 90% target was missed. Serial dependence and changing load patterns can violate the exchangeability assumption behind standard conformal coverage guarantees. Coverage is hourly, not simultaneous for all 24 predictions. Results are from one synthetic series. Validate across real seasons and sites before operational use.

`time-series` · `quantile-regression` · `conformal-prediction` · `scikit-learn`
