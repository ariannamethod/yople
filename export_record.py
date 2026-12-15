"""Write a digest-checked portable record from an extracted Yople ZIP to stdout."""
import argparse
from pathlib import Path
import sys

from portable_record import COLLECTIONS, MEDIA_TYPES, load_record, serialize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=COLLECTIONS)
    parser.add_argument("id", help="Exact public ID, including SOP capitalization")
    parser.add_argument("--format", choices=MEDIA_TYPES, default="json")
    parser.add_argument("--catalog", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        text = serialize(load_record(args.catalog, args.kind, args.id), args.format)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(2, "Export failed: " + str(exc) + "\n")
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
