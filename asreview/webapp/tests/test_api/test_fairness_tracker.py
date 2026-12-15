"""Verify the add-on with the LAB upload, screening and CSV export endpoints."""

from pathlib import Path

from asreview.webapp.tests.utils import api_utils as api
from asreview.webapp.utils import get_projects
from fairness_tracker.tracker import report

DEMO = Path(__file__).resolve().parents[4] / "fairness_tracker" / "demo"


def test_synthetic_export(client_no_auth, tmp_path):
    with (DEMO / "input.csv").open("rb") as source:
        response = api.create_project(client_no_auth, file=(source, "synthetic.csv"))
    assert response.status_code == 201
    project = get_projects()[0]
    for record_id, label in [(0, 1), (1, 0)]:
        response = api.label_project_record(client_no_auth, project, record_id, label)
        assert response.status_code in (200, 201)
    # LAB selects unseen records from the latest ranking.
    with project.db as db:
        db.add_last_ranking([0, 1, 2], "nb", "max", "double", "tfidf", 2)
    response = api.export_project_dataset(
        client_no_auth, project, "csv", ["relevant", "not_seen", "irrelevant"]
    )
    assert response.status_code == 200
    export = tmp_path / "export.csv"
    export.write_bytes(response.data)
    result = report(export, DEMO / "reasons.csv")
    for count in ["Included: 1", "Excluded: 1", "Unseen: 1", "Exported records: 3"]:
        assert count in result
    for key, decision in [("01", "Included"), ("02", "Excluded"), ("03", "Unseen")]:
        assert f"SYN-{key} | {decision}" in result
