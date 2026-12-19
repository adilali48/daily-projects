# CSV Lens

Check a dataset before training a model or importing orders. Get JSON for a pipeline and an offline HTML dashboard for review. No installation, accounts or runtime dependencies beyond Python 3.10+.

## Try the example

Run from this directory. On Windows you can substitute `py` for `python`.

```sh
python csv_lens.py sample.csv --numeric amount --html report.html
python -m unittest -v
```

Open report.html in a browser. The six synthetic orders contain one repeat, two missing cells and one invalid amount. The repeat is included in the totals. View [the example report source](sample.html) or open the downloaded file locally.

## Gate an import

```sh
python csv_lens.py orders.csv --numeric amount --numeric quantity --strict
```

| Exit | Meaning |
| --- | --- |
| 0 | Analysis completed. Without strict mode this includes review findings. |
| 1 | Strict mode detected a duplicate, blank field or invalid number. |
| 2 | Invalid input, arguments or output path. Errors go to stderr. |

Use a new HTML filename each time. Existing files are never overwritten by the HTML writer. JSON goes to stdout. The tool does not change or clean the input.

## Rules and limits

- Use comma-separated UTF-8 with optional BOM, unique nonempty headers and consistent row widths. Entirely blank lines are skipped.
- Whitespace is trimmed. Empty fields count as missing. Literal NA is text. Duplicates compare all trimmed fields as strings, so 01 and 1 differ.
- Numeric checks use finite Python floats. Missing cells are counted separately. Mixed types are informational unless a numeric check is requested. A pass only covers these checks.
- Up to 32 MiB, 256 columns and 250,000 rows. The Python CSV field size limit also applies. Row fingerprints are kept in memory for duplicate detection.
- See [security and privacy](SECURITY.md) before sharing a report.
