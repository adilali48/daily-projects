# Order Radar

**Which 300 of 6,000 orders should an analyst review?** This Python experiment ranks synthetic orders and lets you explore the cost of a limited review queue in an offline dashboard. All data and labels are simulated. No customer records, API keys or external datasets are required.

## Run with Python 3.12

Create and activate a virtual environment, then run these commands from this folder.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python radar.py
```

Open `OrderRadar.html` in a browser and move the slider from 1% to 10%. The queue displays five examples per page. The script regenerates this file and `metrics.json` in the current directory, overwriting previous outputs. The dashboard uses precomputed predictions. It does not need a server.

## Model design

1. Generate 30,000 ordered observations with rare positive labels, nonlinear interactions and a simulated change in behavior during the final period.
2. Fit scaled logistic regression, histogram gradient boosting and an Isolation Forest on the earliest 15,000 rows. The anomaly detector uses only normal orders from this period.
3. Train a logistic stacker on the next 3,000 out-of-sample scores. Combine the two supervised decision scores with the anomaly score.
4. Fit sigmoid calibration on the next 3,000 rows. Use another 3,000 to choose a cutoff targeting 5% review volume. No model is fitted on the last 6,000.
5. Compare ranking, calibration and review yield on the final period. Measure feature drift using a smoothed population stability index with training-derived bins. For each of the top 600 orders, replace each feature individually with its training median and show the biggest score decrease in percentage points.

## Reference run

Seed 73 produced 383 positive labels in the final period (6.38%). One alert per row, ties broken by original order.

| Model | Average precision | AUROC | Brier ↓ | Positive labels in top 300 |
| --- | ---: | ---: | ---: | ---: |
| Logistic regression | 0.3019 | 0.8357 | 0.0518 | 118 |
| Boosted trees | 0.5597 | 0.9162 | 0.0403 | 170 |
| Calibrated stack | 0.5584 | 0.9168 | 0.0400 | 170 |

At 5% review capacity the stack had 56.7% precision and 44.4% recall. It missed 213 positives. Boosted trees alone matched the queue yield and slightly led on average precision. The small Brier and AUROC differences do not establish a reliable gain from stacking.

The fixed validation cutoff of 0.2046 selected 520 orders after drift, exceeding the budget by 220. Ranking a completed batch instead guarantees a fixed count. A real-time system would need a separate capacity policy.

## Limitations

The generator encodes the risk patterns. Results describe this simulation only. Median substitution may produce unrealistic feature combinations. It is a sensitivity probe, not a causal explanation. No real payment or account decisions should be based on this experiment. For real applications, validate on representative authorized data across multiple future periods and measure false positives by subgroup.
