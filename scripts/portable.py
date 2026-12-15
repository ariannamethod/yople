"""Emit portable representations from the checked public catalog allowlist."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from portable_record import MEDIA_TYPES, envelope, parse_json, serialize


def build(root):
    library = parse_json((root / "library.json").read_bytes())
    index = parse_json((root / "index.json").read_bytes())
    context = {"schema_version": 1, "snapshot": library["snapshot"], "source": index["source"],
        "source_verified": index["source_verified"], "license": index["license"],
        "original_source": "https://github.com/sipyourdrink-ltd/yople",
        "notices": ["https://yople.org/ATTRIBUTION.md", "https://yople.org/NOTICE", "https://yople.org/NOTICE-org-kit"]}
    target = root / "exports/v1"
    target.mkdir(parents=True)
    (target / "context.json").write_text(json.dumps(context, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf8")
    exports = []
    for row in library["records"]:
        path = root / row["path"]
        raw = path.read_bytes()
        if path.resolve() != path or hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Unexpected catalog source: " + row["path"])
        record = envelope(row, parse_json(raw), context)
        formats = {}
        for format, mime in MEDIA_TYPES.items():
            relative = "exports/v1/" + row["path"][:-5] + "." + format
            dest = root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            body = serialize(record, format).encode("utf-8")
            dest.write_bytes(body)
            formats[format] = {"path": relative, "media_type": mime, "sha256": hashlib.sha256(body).hexdigest()}
        exports.append({"kind": row["kind"], "id": row["id"], "formats": formats})
    (target / "index.json").write_text(json.dumps({"schema_version": 1, "snapshot": library["snapshot"], "records": exports}, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf8")
