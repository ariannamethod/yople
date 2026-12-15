"""Compare a portable download on stdin with a trusted, unpacked Yople catalog."""
import argparse
import json
from pathlib import Path
import sys

from import_record import convert
from portable_record import MAX_BYTES, MEDIA_TYPES, canonical, load_record, serialize


def read_record(raw: bytes, format: str, catalog: Path) -> dict:
    """Return the full record, including kind-specific data, without running it."""
    if format not in MEDIA_TYPES:
        raise ValueError("Choose json, yaml or md")
    record = convert(raw, f"portable-{format}@1")["record"]
    expected = load_record(catalog, record["kind"], record["id"])
    if canonical(record) != canonical(expected):
        raise ValueError("Record differs from the selected catalog")
    # JSON also parses as YAML. Require exact bytes for both formats.
    # In Markdown, the terminal block is authoritative even after prose edits.
    if format != "md" and raw != serialize(expected, format).encode("utf-8"):
        raise ValueError("Expected the original JSON or YAML download")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("format", choices=MEDIA_TYPES)
    args = parser.parse_args()
    try:
        record = read_record(sys.stdin.buffer.read(MAX_BYTES + 1), args.format, args.catalog)
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        parser.exit(2, "Cannot verify this download. Check the format, catalog and dependencies.\n")
    print(json.dumps({key: record[key] for key in ("kind", "id", "locale", "snapshot", "sha256")}))
