# Fairness Evidence Tracker

A read-only companion for ASReview LAB v3.1.2. Pair each exported screening decision with the reviewer's written reason and generate a plain-text report. The example asks whether a synthetic paper reports a between-group fairness measure. All demo papers, judgments and rationales are fictional.

## Run the demo

From the repository root, use Python 3.11 or later. The reporter uses only the standard library.

```sh
python fairness_tracker/tracker.py fairness_tracker/demo/export.csv fairness_tracker/demo/reasons.csv > evidence.txt
cat evidence.txt
```

Expect three exported papers, one included, one excluded and one unseen. The reasons file deliberately reverses the screened papers' order. See [the example report](demo/report.txt).

## Use an existing review

1. Choose a source column that identifies each paper uniquely, for example a complete DOI column. For a new review, you can instead assign a permanent text ID such as `SYN-01` in an `evidence_id` column before importing your dataset. Keep IDs stable across exports. A review without a suitable column needs a verified source identifier before its reasons can be joined reliably.
2. Screen normally in ASReview LAB. Under **Collection → Export**, select relevant, irrelevant and unseen records, and choose CSV. Counts cover only the records in that export. LAB reads unseen records from the latest ranking. Before a ranking exists, the export can omit unseen papers even with that collection selected. ASReview can export group membership for duplicates. Group IDs may repeat and cannot identify individual papers.
3. Create a UTF-8 reasons CSV with headers `evidence_id,decision,reason`. Include one row per screened ID, with decision `included` or `excluded` and a nonblank reason. Omit unseen records. For a different ID column, use that header in both files.
4. Run the following command, substituting your column and file names. Choose a fresh output filename. Shell redirection opens the output file before Python validates the inputs.

```sh
python fairness_tracker/tracker.py export.csv reasons.csv --id-column doi > report.txt
```

The report lists the ID, title, current decision, exported timestamp when available, and reason in export order. It is a snapshot, so earlier label revisions cannot be reconstructed. A mismatch between the sidecar decision and the exported label fails validation. Names, emails and ASReview notes are outside the report fields. IDs compare as case-sensitive strings after trimming outer whitespace.

## Verify

```sh
python -m unittest fairness_tracker.test_tracker
python -m venv .venv
. .venv/bin/activate
python -m pip install -e . pytest
ASREVIEW_PATH="$PWD/.asreview-test" python -m pytest -q asreview/webapp/tests/test_api/test_fairness_tracker.py
```

The integration test creates an isolated, unauthenticated LAB project through Flask's test client, uploads the synthetic source CSV, assigns two labels, supplies a deterministic ranking, requests all three collections from the CSV export endpoint and passes its response to the tracker. The upstream exporter joins decisions to source data and writes `asreview_label` (one, zero or blank) and `asreview_time`. See [the upstream exporter](../asreview/webapp/_api/projects.py) and [upstream export documentation](../docs/source/lab/progress.rst). The add-on uses the source ID because export order can change between screening sessions.

Based on the ASReview Authors' ASReview LAB v3.1.2. The upstream [license](../LICENSE) and [citation](../CITATION.cff) apply.
