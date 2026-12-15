import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import import_record as importer
from portable_record import load_record, serialize


class ImportRecords(unittest.TestCase):
    def test_yaml_literal_unicode_line_breaks_require_explicit_escapes(self):
        for code in (0x85, 0x2028, 0x2029):
            literal = "A " + chr(code) + "   B"
            for text in ('"key": "' + literal + '"\n', '"' + literal + '": "value"\n'):
                with self.subTest(code=code, text=text), self.assertRaisesRegex(ValueError, "literal Unicode line"):
                    importer.parse_yaml(text.encode())
            escaped = '"key": "A \\u%04x   B"\n' % code
            self.assertEqual(importer.parse_yaml(escaped.encode()), {"key": literal})

    def test_lossless_portable_formats_for_every_entity_kind(self):
        rows = json.loads((ROOT / "dist/library.json").read_bytes())["records"]
        for kind in ("workflow", "role", "sop", "company", "enterprise", "graph"):
            row = next(r for r in rows if r["kind"] == kind)
            record = load_record(ROOT / "dist", kind, row["id"])
            for format in ("json", "yaml", "md"):
                with self.subTest(kind=kind, format=format), patch("urllib.request.urlopen", side_effect=AssertionError("No network")):
                    report = importer.convert(serialize(record, format).encode(), f"portable-{format}@1")
                    self.assertEqual(report["record"], record)
                    self.assertEqual(report["losses"], [])
                    self.assertTrue(report["validation"]["valid"])
                    self.assertEqual(report["validation"]["catalog_admission"], "not-run")
                    self.assertEqual(report["publication"], "disabled")
                    self.assertIsNone(report["draft"])

    def test_ambiguous_or_malformed_documents_are_not_accepted(self):
        for raw in (b'"a": on', b'"a": 2026-12-15', b'"a": 01', b'"a": 1.2',
                    b'"a": &item "x"', b'"a": !note "x"', b'"a": 1\n"a": 2',
                    b'"a": 1\n---\n"a": 2', b'"<<": {}', b'"a": [', b''):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                importer.parse_yaml(raw)
        self.assertEqual(importer.parse_yaml(b'"a": "on"\n"b": true\n"c": 12'), {"a": "on", "b": True, "c": 12})
        for raw, adapter in ((b'{}', "portable-json@1"), (b'{}', "portable-json@2"),
                             (b'not a record', "portable-md@1"), (b'[]', "portable-json@1"),
                             (b'\xff', "markdown-headings@1"), (b'x' * (importer.MAX_BYTES + 1), "portable-json@1")):
            with self.subTest(adapter=adapter, size=len(raw)), self.assertRaises(ValueError):
                importer.convert(raw, adapter)
        with self.assertRaises(ValueError):
            importer.parse_yaml(('[' * 34 + '"ok"' + ']' * 34).encode())

    def test_headings_report_losses_without_invented_order_or_approval(self):
        raw = b'# Kit handoff\n\nBackground detail\n## Count pieces\nCompare the checklist.\n## Hold incomplete kits\nAsk the shift lead.\n'
        with patch("urllib.request.urlopen", side_effect=AssertionError("No network")), patch("subprocess.run", side_effect=AssertionError("No execution")):
            report = importer.convert(raw, "markdown-headings@1")
        self.assertIsNone(report["record"])
        self.assertFalse(report["validation"]["valid"])
        self.assertEqual(report["draft"]["data"]["stages"][0]["role"], "")
        self.assertEqual(report["draft"]["data"]["stages"][1]["depends_on"], [])
        self.assertEqual(report["ir"]["steps"][0]["source_pointer"], "line:4")
        self.assertEqual(len(report["losses"]), 2)
        with self.assertRaises(ValueError):
            importer.convert(b'# Title\nA paragraph, no explicit steps.', "markdown-headings@1")
        fenced = b'# Title\n## Actual step\n````text\n```\n## Quoted heading\n````\n'
        self.assertEqual(len(importer.convert(fenced, "markdown-headings@1")["ir"]["steps"]), 1)

    def test_malformed_portable_steps_have_a_bounded_cli_error(self):
        record = load_record(ROOT / "dist", "workflow", "kit-return-readiness")
        for value in (None, True, "step", {}, [None], ["not a mapping"]):
            damaged = copy.deepcopy(record)
            damaged["data"]["stages"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "array of objects"):
                importer.convert(json.dumps(damaged).encode(), "portable-json@1")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "damaged.json"
            path.write_text(json.dumps(damaged))
            run = subprocess.run([sys.executable, str(ROOT / "import_record.py"), str(path),
                                  "--adapter", "portable-json@1"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, "")
            self.assertIn("array of objects", run.stderr)
            self.assertNotIn("Traceback", run.stderr)

    def test_staging_is_idempotent_and_cli_errors_leave_no_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "input.md"
            source.write_text('# Title\n## First step\nRead the supplied list.\n')
            command = [sys.executable, str(ROOT / "import_record.py"), str(source),
                       "--adapter", "markdown-headings@1", "--staging", str(root / "staging")]
            first = subprocess.run(command, capture_output=True, text=True, check=True)
            second = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(len(list((root / "staging").iterdir())), 1)
            destination = Path(first.stdout.strip())
            destination.write_text("preserve me")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(destination.read_text(), "preserve me")
            source.write_text('ambiguous plain text')
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(len(list((root / "staging").iterdir())), 1)

    def test_heading_title_comes_from_unquoted_structure_and_damaged_fences_hold(self):
        raw = b'```text\n# Quoted title\n## Quoted step\n```\n# Actual title\n## Count\nRead only.\n'
        report = importer.convert(raw, 'markdown-headings@1')
        self.assertEqual(report['ir']['title'], 'Actual title')
        self.assertEqual(len(report['ir']['steps']), 1)
        self.assertEqual(report['ir']['steps'][0]['source_pointer'], 'line:6')
        self.assertTrue({'line:1', 'line:2', 'line:3', 'line:4'} <= {x['path'] for x in report['losses']})
        for invalid in (b'## \n', b'# Title\n## \t\nText', b'# Title\n## Step\n```text\nUnclosed',
                        b'# One\n# Two\n## Step\nRead only.',
                        b'## Step\n# Late title\nRead only.'):
            with self.subTest(raw=invalid), self.assertRaises(ValueError):
                importer.convert(invalid, 'markdown-headings@1')
        untitled = importer.convert(b'## Step\nRead only.', 'markdown-headings@1')
        self.assertTrue(any('title' in item['reason'] for item in untitled['losses']))

    def test_report_limit_includes_final_newline_before_creating_files(self):
        overhead = len(importer.encode_report({"text": ""}))
        report = {"text": "A" * (importer.MAX_BYTES - overhead)}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            accepted = importer.stage(report, root / "accepted")
            self.assertEqual(accepted.stat().st_size, importer.MAX_BYTES)
            report["text"] += "A"
            self.assertEqual(len(importer.canonical(report).encode()), importer.MAX_BYTES)
            with self.assertRaises(ValueError):
                importer.stage(report, root / "refused")
            self.assertFalse((root / "refused").exists())
            source = root / "large.txt"
            source.write_bytes(b'1. ' + b'A' * 400_000)
            result = subprocess.run([sys.executable, "-B", str(ROOT / "import_record.py"),
                                     str(source), "--adapter", "numbered-prompt@1"], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            self.assertNotIn(b"Traceback", result.stderr)

    @unittest.skipUnless(os.name == "posix", "POSIX access permissions")
    def test_staging_refuses_shared_existing_locations_without_chmod(self):
        report = importer.convert(b'# Count\n## Reconcile\nRead the supplied list.\n', 'markdown-headings@1')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            folder = root / 'review'
            folder.mkdir(mode=0o755)
            folder.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'private staging directory'):
                importer.stage(report, folder)
            self.assertEqual(list(folder.iterdir()), [])
            self.assertEqual(folder.stat().st_mode & 0o777, 0o755)
            folder.chmod(0o700)
            destination = importer.stage(report, folder)
            before = destination.read_bytes()
            destination.chmod(0o644)
            with self.assertRaisesRegex(ValueError, 'report is not private'):
                importer.stage(report, folder)
            self.assertEqual(destination.read_bytes(), before)
            self.assertEqual(destination.stat().st_mode & 0o777, 0o644)


if __name__ == "__main__":
    unittest.main()
