"""Generate a plain-text decision report from an ASReview LAB CSV export."""

import argparse
import csv
from pathlib import Path


LABELS = {"1": "Included", "1.0": "Included", "0": "Excluded", "0.0": "Excluded",
          "": "Unseen"}


def read_rows(path, id_column, required):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)):
            raise ValueError(f"{path.name}: duplicate header")
        missing = {id_column, *required} - set(fields)
        if missing:
            raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
        rows = {}
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name}: malformed row at line {reader.line_num}")
            key = row[id_column].strip()
            if not key or key in rows:
                raise ValueError(f"{path.name}: empty or duplicate ID at line {reader.line_num}")
            rows[key] = row
        return rows


def report(export, reasons, id_column="evidence_id"):
    records = read_rows(export, id_column, ["asreview_label"])
    notes = read_rows(reasons, id_column, ["decision", "reason"])
    if notes.keys() - records.keys():
        raise ValueError("Reasons contain IDs outside this export")
    counts = dict.fromkeys(["Included", "Excluded", "Unseen"], 0)
    trail = []
    for key, row in records.items():
        decision = LABELS.get(row["asreview_label"].strip())
        if decision is None:
            raise ValueError(f"{key}: unknown ASReview label")
        counts[decision] += 1
        note = notes.get(key)
        if decision == "Unseen":
            if note is not None:
                raise ValueError(f"{key}: unseen record has a reason")
            reason = "Awaiting screening"
        else:
            if not note or note["decision"].strip().lower() != decision.lower():
                raise ValueError(f"{key}: missing reason row or decision mismatch")
            reason = note["reason"].strip()
            if not reason:
                raise ValueError(f"{key}: empty reason")
        title = row.get("title") or row.get("primary_title") or "(untitled)"
        timestamp = row.get("asreview_time") or "unavailable"
        trail.extend([f"{key} | {decision} | {title}", f"  Decision time: {timestamp}",
                      f"  Reason: {reason}", ""])
    return "\n".join(["Fairness Evidence Tracker", "Exported decision snapshot", "",
                      f"Exported records: {len(records)}",
                      *(f"{name}: {value}" for name, value in counts.items()),
                      "", "Decision trail (export order)", "", *trail])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("reasons", type=Path)
    parser.add_argument("--id-column", default="evidence_id")
    args = parser.parse_args()
    try:
        print(report(args.export, args.reasons, args.id_column).rstrip())
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
