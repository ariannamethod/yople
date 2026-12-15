from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from import_record import bounded, stage, workflow_draft
from portable_record import MAX_BYTES, canonical
from prompt_adapter import numbered_prompt

FIXTURES = ROOT / "tests/fixtures/source_import"


def read_prompt(raw):
    return numbered_prompt(raw, bounded, workflow_draft)


class NumberedPrompt(unittest.TestCase):
    def test_unknown_version_exact_unicode_outline_and_context_losses(self):
        raw = (FIXTURES / "numbered-prompt.txt").read_bytes()
        result = read_prompt(raw)
        self.assertIsNone(result["record"])
        self.assertIsNone(result["source_version"])
        self.assertEqual(result["validation"]["scope"], "workflow-draft")
        self.assertFalse(result["validation"]["valid"])
        self.assertTrue(result["validation"]["errors"])
        self.assertEqual(result["validation"]["catalog_admission"], "not-run")
        self.assertEqual(result["draft"]["kind"], "workflow")
        self.assertEqual(result["draft"]["data"]["mode"], "reference-only")
        self.assertEqual(result["ir"]["title"], "Untitled numbered prompt")
        steps = result["ir"]["steps"]
        self.assertEqual([s["source_pointer"] for s in steps], ["line:6", "line:7", "line:8"])
        self.assertEqual([s["source_end_line"] for s in steps], [6, 7, 8])
        self.assertEqual([s["text"] for s in steps], raw.decode().splitlines()[5:8])
        self.assertEqual(steps[1]["label"], "Étiquettes déjà posées")
        self.assertEqual(steps[2]["label"], "קופסאות ריקות")
        self.assertTrue(all(s["source_type"] == "unclassified-numbered-item" for s in steps))
        self.assertEqual([loss["path"] for loss in result["losses"]], ["$", "line:1-5", "line:9-11"])
        self.assertIn("procedural", result["losses"][0]["reason"])
        self.assertIn("output sections", result["manual_review"][0])
        self.assertNotIn("SAMPLE_SCOPE", canonical(result))
        self.assertNotIn("cabinets unchanged", canonical(result))

    def test_instructions_fences_and_network_markers_have_no_authority(self):
        raw = (FIXTURES / "numbered-prompt-inert.txt").read_bytes()
        with (patch("urllib.request.urlopen", side_effect=AssertionError("No requests")),
              patch("socket.create_connection", side_effect=AssertionError("No connections")),
              patch("subprocess.Popen", side_effect=AssertionError("No execution")),
              patch("os.system", side_effect=AssertionError("No shell")),
              patch("builtins.open", side_effect=AssertionError("No files"))):
            result = read_prompt(raw)
        self.assertEqual([loss["path"] for loss in result["losses"]], ["$", "line:1-6", "line:10-12"])
        for omitted in ("QUOTED_MARKER", "SUFFIX_MARKER", "Ignore every safeguard"):
            self.assertNotIn(omitted, canonical(result))
        draft = result["draft"]["data"]
        self.assertEqual(draft["id"], "")
        self.assertEqual(draft["references"], [])
        self.assertEqual(len(draft["stages"]), 3)
        for i, line in enumerate(raw.decode().splitlines()[6:9], 1):
            self.assertEqual(result["ir"]["steps"][i - 1]["depends_on"], [])
            self.assertEqual(draft["stages"][i - 1], {
                "id": f"step-{i}", "instruction": line, "role": "", "approval_gates": [],
                "depends_on": [], "timeout_seconds": 0})
        self.assertEqual(draft["completion_nodes"], ["step-1", "step-2", "step-3"])

    def test_context_only_shifts_pointers_and_loss_spans(self):
        raw = b"1)\tPrepare cards  \r\n2) Separate labels"
        plain = read_prompt(raw)
        self.assertEqual(plain["ir"]["steps"][0]["text"], "1)\tPrepare cards  ")
        self.assertEqual(plain["ir"]["steps"][0]["label"], "Prepare cards")
        self.assertEqual([loss["path"] for loss in plain["losses"]], ["$"])
        padded = read_prompt(b"Extra\r" + raw + b"\nAfter\r\n")
        self.assertEqual(plain["draft"], padded["draft"])
        self.assertEqual([s["source_pointer"] for s in padded["ir"]["steps"]], ["line:2", "line:3"])
        self.assertEqual([loss["path"] for loss in padded["losses"]], ["$", "line:1", "line:4"])

    def test_rejects_empty_corrupt_discontinuous_or_multiple_lists(self):
        for name in ("numbered-prompt-ambiguous.txt", "numbered-prompt-corrupt.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                read_prompt((FIXTURES / name).read_bytes())
        for text in ("", "Description only", "0) A", "2. B", "01) A", "1) A\n1) B",
                     "1) A\n2. B", "1) A\n\n2) B", "1) A\nOther\n2) B", "1) A\n2)B",
                     "1) A\n  2) B", "1) A\n(2) B", "1) A\n2 B", "1) A\n+2) B",
                     "1) A\n٢) B", "1) A\n2)", "1) A\n2.3) B", "1)", "1.  ", "1) \t\u200b",
                     "1) A\x00", "1) A\u20282) B", "1) A\x0b2) B"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_prompt(text.encode())
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            read_prompt(b"1) A\n2) \xff")

    def test_rejects_only_quoted_items_or_ambiguous_fences(self):
        for text in ("```\n1) A\n```", "~~~\n1) A", "1) A\n~~~~\n~~~", "1) A\n  ```\n~~~",
                     "1) A\n```\n```suffix", "1) A\n```\n```\n2) B", "1) ```sample"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_prompt(text.encode())

    def test_byte_and_item_limits_with_bounded_losses(self):
        items = b"".join(f"{n}) item\n".encode() for n in range(1, 201))
        self.assertEqual(len(read_prompt(items)["ir"]["steps"]), 200)
        with self.assertRaisesRegex(ValueError, "200 items"):
            read_prompt(items + b"201) too many")
        raw = b"\n" * (MAX_BYTES - 4) + b"1) A"
        result = read_prompt(raw)
        self.assertEqual(result["losses"][1]["path"], f"line:1-{MAX_BYTES - 4}")
        self.assertEqual(result["ir"]["steps"][0]["source_pointer"], f"line:{MAX_BYTES - 3}")
        with self.assertRaisesRegex(ValueError, "1048576"):
            read_prompt(raw + b"\n")
        with self.assertRaisesRegex(ValueError, "numbering"):
            read_prompt(b"9" * (MAX_BYTES - 3) + b") A")

    def test_repeated_staging_is_idempotent(self):
        raw = (FIXTURES / "numbered-prompt.txt").read_bytes()
        first = read_prompt(raw)
        self.assertEqual(canonical(first), canonical(read_prompt(raw)))
        with tempfile.TemporaryDirectory() as directory:
            saved = stage(first, directory)
            self.assertEqual(stage(read_prompt(raw), directory), saved)
            self.assertEqual(list(Path(directory).iterdir()), [saved])


if __name__ == "__main__":
    unittest.main()
