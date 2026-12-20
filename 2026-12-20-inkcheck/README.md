# InkCheck

Draw one digit in an offline browser and see the neural network's ten scores. The reader sends ambiguous predictions to review. The experiment measures how often that rule fails on unfamiliar input.

## Run the demo

From this directory, use Python 3.12 in an activated virtual environment.

```sh
python -m pip install -r requirements.txt
python inkcheck.py
```

Open `results/InkCheck.html` locally. Try the crossed seven, clear the pad and draw a digit. The page works without a server. The Python command trains on the small, bundled scikit-learn digits dataset, then writes a self-contained model and a metrics JSON file. Use `python inkcheck.py --out results-next` for a fresh run. Existing directories are protected.

## How it works

- The dataset contains 1,797 distinct 8×8 images from the UCI optical recognition of handwritten digits collection by E. Alpaydin. The experiment checks for duplicate images, normalizes by a fixed value of 16 and randomly partitions the rows with seed 48. The split is by image, so writer independence is unknown.
- Train on 1,077 originals and four subpixel translations per training image. A 96-unit ReLU network predicts ten classes. The comparison model is logistic regression on the original training rows.
- Use 360 separate calibration images to choose a split conformal threshold on 1 minus the true class score. Target coverage is 95%. Accept only a single candidate above or equal to the threshold. Empty and multi-label sets trigger review.
- Evaluate on the remaining 360 images. Repeat on the same images with clipped Gaussian pixel noise (standard deviation 0.25 after normalization). This is a stress test, not another independent test set.

## Reference run

| Metric | Original | Noisy |
| --- | ---: | ---: |
| Logistic regression accuracy | 95.56% | 88.06% |
| Neural network top-1 accuracy | 97.50% | 78.61% |
| True digit in prediction set | 92.22% | 59.17% |
| Sent to review | 28 | 123 |
| Mistakes among accepted predictions | 0 of 332 | 24 of 237 |

The network gained seven correct answers on clean inputs. Logistic regression held up better under noise. Observed coverage fell short of the 95% target. Split conformal coverage is a marginal result under exchangeability. It does not guarantee accuracy for an individual prediction or for a new drawing style.

The canvas crops and scales strokes, then averages pixels into an 8×8 grid. Drawings differ from the benchmark. A plain seven triggered review during browser testing, while the crossed seven was accepted. Use this for demonstrations only.

## Checks

Install Node.js 22 or newer for the JavaScript parity test. The app itself needs only Python and a browser.

```sh
python -m pip install -r quality.txt
python -m pip check
ruff check inkcheck.py test_inkcheck.py
mypy --check-untyped-defs --ignore-missing-imports inkcheck.py test_inkcheck.py
coverage run --source=inkcheck -m pytest -q
coverage report --fail-under=85
semgrep scan --metrics off --disable-version-check --config semgrep.yml --error inkcheck.py test_inkcheck.py predict.js
pip-audit --disable-pip --no-deps -r requirements.txt -f cyclonedx-json -o sbom.json
```

The tests compare Python and JavaScript scores for all 360 test images and check disjoint splits, review behavior, malformed input and safe output handling. The dependency audit covers the five pinned runtime packages. See [SECURITY.md](SECURITY.md) for limitations.
