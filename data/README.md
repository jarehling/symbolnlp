# 10,000-verb table

`verbs-10000.csv` is a table intermediate with attribution and data-license columns
on each row. The formatted Excel table is in `outputs/verbs-10000/verbs-10000.xlsx`.
The runtime lexicon and complete dataset attribution are in `symbolnlp/data/`.

Build-only packages: wordfreq 3.1.1, lemminflect 0.2.3 and pyinflect 0.5.1. Source OEWN 2025 gzip
URL and SHA-256 are recorded in `verbs-10000.manifest.json`. Run
`PYTHONPATH=.build-deps python3 scripts/build_verb_lexicon.py` to rebuild the runtime
resource, CSV and workbook JSON intermediate, then use the bundled Node runtime
to run `scripts/build_verb_workbook.mjs` (requires the bundled artifact-tool).

The frequency ranking is a proxy over OEWN verb lemmas including multiword verbs,
not POS-specific corpus counts. Morphology-status columns distinguish sourced,
composed, and unverified forms. Missing source frames are never invented.
