import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from import_record import convert, stage

FIXTURES = ROOT / "tests/fixtures/source_import"


class SourceAdapters(unittest.TestCase):
    def test_n8n_linear_preserves_decimal_version_but_omits_runtime_values(self):
        raw = (FIXTURES / "n8n-linear.json").read_bytes()
        with patch("urllib.request.urlopen", side_effect=AssertionError("No network")), patch("subprocess.run", side_effect=AssertionError("No execution")):
            report = convert(raw, "n8n-json@1")
        self.assertEqual(report["ir"]["steps"][1]["source_version"], "4.2")
        self.assertEqual(report["draft"]["data"]["stages"][1]["depends_on"], ["step-1"])
        self.assertEqual(report["draft"]["data"]["completion_nodes"], ["step-2"])
        self.assertEqual(report["source"]["version"], "fixture-v1")
        self.assertEqual(report["ir"]["edges"][0]["source_pointer"], "/connections/Receive fixture/main/0/0")
        self.assertFalse(report["validation"]["valid"])
        self.assertEqual(report["publication"], "disabled")
        encoded = json.dumps(report)
        self.assertNotIn("DO-NOT-COPY", encoded)
        self.assertNotIn("example.invalid", encoded)
        self.assertTrue(any(row["path"] == "/nodes/1/parameters/url" for row in report["losses"]))
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(stage(report, tmp), stage(convert(raw, "n8n-json@1"), tmp))

    def test_n8n_branches_cycles_joins_and_unknown_ports_never_become_completions(self):
        source = json.loads((FIXTURES / "n8n-linear.json").read_bytes())
        cases = []
        branch = copy.deepcopy(source)
        branch["nodes"][0]["type"] = "n8n-nodes-base.if"
        branch["nodes"].append({"id": "c", "name": "Alternative", "type": "n8n-nodes-base.noOp", "typeVersion": 1})
        branch["connections"]["Receive fixture"]["main"].append([{"node": "Alternative", "type": "main", "index": 0}])
        cases.append(branch)
        cycle = copy.deepcopy(source)
        cycle["connections"]["Prepare draft"] = {"main": [[{"node": "Receive fixture", "type": "main", "index": 0}]]}
        cases.append(cycle)
        specialized = copy.deepcopy(source)
        specialized["connections"]["Receive fixture"] = {"ai_tool": [[{"node": "Prepare draft", "type": "ai_tool", "index": 0}]]}
        cases.append(specialized)
        disconnected = copy.deepcopy(source)
        disconnected["connections"] = {}
        cases.append(disconnected)
        joined = copy.deepcopy(branch)
        joined["connections"]["Alternative"] = {"main": [[{"node": "Prepare draft", "type": "main", "index": 0}]]}
        cases.append(joined)
        for data in cases:
            with self.subTest(connections=data["connections"]):
                report = convert(json.dumps(data).encode(), "n8n-json@1")
                self.assertIsNone(report["draft"])
                self.assertFalse(report["ir"]["linear"])
                self.assertTrue(any(row["path"] == "/connections" for row in report["losses"]))
        self.assertEqual(convert(json.dumps(branch).encode(), "n8n-json@1")["ir"]["edges"][1]["output"], 1)

    def test_n8n_rejects_bad_identity_duplicate_keys_and_resource_overflow(self):
        source = json.loads((FIXTURES / "n8n-linear.json").read_bytes())
        bad = copy.deepcopy(source)
        bad["nodes"][1]["name"] = bad["nodes"][0]["name"]
        missing = copy.deepcopy(source)
        missing["connections"]["Receive fixture"]["main"][0][0]["node"] = "Missing"
        deep = copy.deepcopy(source)
        deep["settings"] = json.loads("[" * 33 + "0" + "]" * 33)
        for raw in (json.dumps(bad).encode(), json.dumps(missing).encode(), json.dumps(deep).encode(),
                    b'{"nodes":[],"nodes":[]}', b'{"nodes":NaN}', b'x' * 1048577,
                    b'{"nodes":[', b'{"value":"\\ud800"}'):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                convert(raw, "n8n-json@1")

    def test_agent_sop_extracts_numbered_steps_and_retains_conditions_without_authority(self):
        report = convert((FIXTURES / "agent-sop.md").read_bytes(), "agent-sop-markdown@1")
        self.assertEqual(report["source"]["version"], "2")
        self.assertEqual(len(report["ir"]["steps"]), 2)
        self.assertEqual(report["ir"]["steps"][0]["source_pointer"], "line:12")
        self.assertIn("Hold a mismatched list", report["draft"]["data"]["stages"][0]["instruction"])
        self.assertEqual(report["draft"]["data"]["stages"][0]["timeout_seconds"], 0)
        self.assertEqual(report["draft"]["data"]["stages"][1]["depends_on"], [])
        self.assertEqual(report["draft"]["data"]["stages"][0]["approval_gates"], [])
        self.assertFalse(report["validation"]["valid"])
        self.assertEqual(len(report["losses"]), 4)
        for raw in (b'# T\n## Steps\n### 2. Gap\n', b'# T\n## Steps\n### 1. A\n### 1. B\n',
                    b'# T\n## Steps\n### 1.   \n', b'# T\n## Steps\n### 1. \t \n',
                    b'# T\n## Steps\n### 1. A\n## Steps\n### 1. B\n', b'# T\n## Steps\n### 1. A\n```\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                convert(raw, "agent-sop-markdown@1")


if __name__ == "__main__":
    unittest.main()
