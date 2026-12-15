"""Publish separate, explicitly lossy HowTo views of eligible checked briefs."""
from hashlib import sha256

from howto_projection import IneligibleWorkflow, project
from portable_record import canonical, parse_json


def build(root):
    library = parse_json((root / "library.json").read_bytes())
    target = root / "exports/howto-v1"
    target.mkdir(parents=True)
    records, declined = [], []
    for row in library["records"]:
        if row["kind"] != "workflow":
            continue
        key = row["id"]
        try:
            document, report = project(root, key)
        except IneligibleWorkflow as exc:
            declined.append({"id": key, "reason": str(exc)})
            continue
        files = {}
        for label, extension, body in (("document", "jsonld", document), ("report", "report.json", report)):
            name = f"{key}.{extension}"
            (target / name).write_bytes(body)
            files[label] = {"path": f"exports/howto-v1/{name}", "sha256": sha256(body).hexdigest()}
        records.append({"id": key, **files})
    index = {"version": 1, "projection": "howto@1", "snapshot": library["snapshot"],
             "round_trip": False, "records": records, "declined": declined}
    (target / "index.json").write_text(canonical(index) + "\n", encoding="utf8")
