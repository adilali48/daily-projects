# IssuePilot — selective NLP support routing

IssuePilot recommends a team for an English customer support message or asks a person to review it. It runs locally, without an LLM service or saved customer messages. The five teams are account access, billing, delivery, returns and technical support.

## Quick start

Python 3.12 on Linux/macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python issuepilot.py
printf '%s\n' 'my invoice amount is wrong' | python issuepilot.py --ticket
```

The first command after installation benchmarks the model. The second emits JSON with the suggested queue, top model score, margin over the second score and similarity to the nearest training example. Try an unrelated message and inspect whether it is deferred. The score is a model output, with no guarantee of calibrated real-world correctness.

For real practice use a private local input file outside this checkout, and redact names, IDs and contact details first.

```bash
python issuepilot.py --ticket < /path/to/local-ticket.txt
```

The CLI accepts one nonempty text message of up to 1,500 characters. One optional final LF or CRLF is excluded from this limit. Internal line breaks count toward it. It rejects control characters other than ordinary whitespace, invalid or oversized messages and empty normalized text. It re-fits on fictional fixtures at startup. Reports never echo the message.

## Model design

- A deterministic word unigrams/bigrams TF-IDF model is the ablation baseline. The hybrid adds character 3–5-gram TF-IDF for partial words, plurals and some spelling differences.
- Multiclass logistic regression learns queue weights. The top probability, gap to the runner-up, and normalized maximum training-vector overlap determine whether a case is deferred. For each feature family the TF-IDF vectors have unit norm when nonzero. The combined overlap is the dot product divided by the number of families.
- Pick a policy from a fixed threshold grid only using validation. First minimize the number of unknown messages incorrectly routed, then maximize micro-F1 and precision. Unknown messages have the review label and are excluded from training. The test set is held out.
- The keyword baseline uses whole-word prefixes, takes the class with the most matched terms and sends ties to review.

## Reproducible evaluation

Run `python issuepilot.py` to reproduce results. The fixtures contain 70 training messages, 26 validation messages (6 unrelated) and 48 test messages (8 unrelated), all independently written fictional English examples. The split checker rejects duplicate normalized messages across all partitions. Vocabularies and model parameters are fit on training only. There is no sampling from public or customer tickets.

| Method | Correct routes / routed | Precision | Recall | F1 | Unknown misroutes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Keywords | 26 / 26 | 100% | 65% | 0.788 | 0 / 8 |
| Word-only ML | 26 / 26 | 100% | 65% | 0.788 | 0 / 8 |
| Hybrid ML | 35 / 36 | 97.22% | 87.5% | 0.921 | 1 / 8 |

Precision counts correct routes among accepted predictions. Recall counts correct routes among 40 in-scope tickets. The hybrid model sends 12 tickets to review and incorrectly routes one unrelated ticket. The cutoff is (score 0.2, margin 0.2, overlap 0.05); it is derived from validation, not optimized on test. The dataset is small, constructed, single-label, English-only and written by one author. Estimates are not production results. Novel in-scope phrasing, sarcasm, multilingual or multi-intent requests and out-of-domain text may be routed incorrectly. Have a person confirm every recommendation.

## Quality and security

```bash
python -m pip install -r quality.txt
bash check.sh
# From repo root, with Gitleaks 8.24.3 installed and changes staged
git diff --cached --check
gitleaks git --staged --redact --no-banner .
```

The workflow at [issuepilot.yml](../.github/workflows/issuepilot.yml) runs on project changes, with read-only permissions, pinned actions and a digest-pinned Gitleaks container with networking disabled. It runs the same quality script. The dependency audit uses public vulnerability metadata and generates a local CycloneDX inventory of pinned runtime dependencies (`sbom.json`). See SECURITY.md for scope and limitations.

Local checks (Python 3.12.16) passed: 25 pytest cases, 99% statement coverage across implementation and fixtures, Ruff lint/format and mypy (with untyped bodies checked and missing dependency stubs ignored). Tests cover malformed input, output privacy, fit/policy isolation from test data, disjoint splits, reproducibility, and baseline gains. The two local Semgrep rules scanned all three Python files with zero findings. pip-audit reported no known vulnerabilities in the five pinned runtime packages and six direct quality packages; SBOM generation completed.
