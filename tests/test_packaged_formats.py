"""Exercise the actual ZIP's converter, readers and separate HowTo artifacts."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class PackagedFormats(unittest.TestCase):
    def test_zip_clients_and_registered_prompt_adapter(self):
        with tempfile.TemporaryDirectory() as folder:
            with ZipFile(ROOT / "dist/yople.zip") as archive:
                archive.extractall(folder)
            unpacked = Path(folder) / "Yople"
            for format, identity in (("json", "roles/accounting-analyst"),
                                     ("md", "workflows/kit-return-readiness")):
                raw = (unpacked / f"exports/v1/{identity}.{format}").read_bytes()
                result = subprocess.run([sys.executable, "-B", "-E", "-S", "-m",
                                         "examples.portable.read", ".", format],
                                        input=raw, cwd=unpacked, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["id"], identity.split("/")[1])
            fixture = ROOT / "tests/fixtures/source_import/numbered-prompt.txt"
            stage = Path(folder) / "review"
            command = [sys.executable, "-B", "-E", "-S", "import_record.py", str(fixture),
                       "--adapter", "numbered-prompt@1", "--staging", str(stage)]
            first = subprocess.run(command, cwd=unpacked, capture_output=True)
            again = subprocess.run(command, cwd=unpacked, capture_output=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual((first.stdout, first.stderr), (again.stdout, again.stderr))
            reports = list(stage.glob("*.json"))
            self.assertEqual(len(reports), 1)
            report = json.loads(reports[0].read_bytes())
            self.assertFalse(report["validation"]["valid"])
            self.assertEqual(report["publication"], "disabled")

    def test_howto_pairs_cover_only_eligible_workflows_and_match_zip(self):
        root = ROOT / "dist"
        library = json.loads((root / "library.json").read_bytes())
        index = json.loads((root / "exports/howto-v1/index.json").read_bytes())
        self.assertEqual(index["snapshot"], library["snapshot"])
        self.assertFalse(index["round_trip"])
        eligible = {r["id"] for r in index["records"]}
        declined = {r["id"] for r in index["declined"]}
        self.assertTrue(eligible)
        self.assertTrue(declined)
        self.assertFalse(eligible & declined)
        self.assertEqual(eligible | declined, {r["id"] for r in library["records"] if r["kind"] == "workflow"})
        with ZipFile(root / "yople.zip") as archive:
            for row in index["records"]:
                for label in ("document", "report"):
                    item = row[label]
                    raw = (root / item["path"]).read_bytes()
                    self.assertEqual(sha256(raw).hexdigest(), item["sha256"])
                    self.assertEqual(archive.read("Yople/" + item["path"]), raw)
                report = json.loads((root / row["report"]["path"]).read_bytes())
                self.assertEqual(report["projection_sha256"], row["document"]["sha256"])
                self.assertEqual(report["snapshot"], library["snapshot"])
