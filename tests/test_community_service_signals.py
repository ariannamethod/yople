"""Independent examples for the integrated service decisions."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

from static.check_service_signals import IDS, evaluate


HERE = Path(__file__).resolve().parents[1] / "community"
DATA = HERE.parent / "data"
FEATURE = "observed-feature-demand"
SUPPORT = "support-cumulative-deadline-capacity"
HOLD = {"status": "hold"}


def read(path):
    if path == HERE / "workflows.json":
        return [row for row in json.loads((DATA / "community.json").read_bytes()) if row["id"] in IDS]
    value = json.loads(path.read_bytes())
    if path == HERE / "sources.json":
        return [row for row in value if set(row["workflows"]) & set(IDS)]
    if path.parent == HERE and isinstance(value, dict):
        return {key: value[key] for key in IDS}
    return value


def sample(workflow):
    return read(HERE / "inputs.json")[workflow]["case"]


class ServiceSignals(unittest.TestCase):
    def test_supplied_examples(self):
        inputs, expected = read(HERE / "inputs.json"), read(HERE / "expected.json")
        self.assertEqual(set(IDS), {FEATURE, SUPPORT})
        self.assertEqual(set(inputs), set(expected))
        self.assertEqual(set(inputs), set(IDS))
        original = deepcopy(inputs)
        for workflow in IDS:
            self.assertEqual(set(inputs[workflow]), {"case", "control"})
            self.assertEqual(set(inputs[workflow]), set(expected[workflow]))
            for name, row in inputs[workflow].items():
                with self.subTest(workflow=workflow, name=name):
                    self.assertEqual(evaluate(workflow, row), expected[workflow][name])
        self.assertEqual(inputs, original)

    def test_only_explicit_fictional_records(self):
        for workflow in IDS:
            row = sample(workflow)
            for value in (None, False, 1, "true", [], {}):
                self.assertEqual(evaluate(workflow, dict(row, fictional=value)), HOLD)
                self.assertEqual(evaluate(workflow, value), HOLD)
            for key in row:
                self.assertEqual(evaluate(workflow, {k: v for k, v in row.items() if k != key}), HOLD)
            self.assertEqual(evaluate(workflow, dict(row, note="free text")), HOLD)
            self.assertEqual(evaluate("unknown", row), HOLD)
            self.assertEqual(evaluate([], row), HOLD)
        self.assertEqual(evaluate(FEATURE, sample(SUPPORT)), HOLD)

    def test_independent_label_count_survives_proposal_changes(self):
        row = sample(FEATURE)
        row["label"] = row["proposal"]["label"] = "F7"
        row["proposal"]["issues"] = ["I9", "I4", "I9"]
        row["snapshot"]["issues"] = [
            {"id": "I9", "labels": []},
            {"id": "I8", "labels": ["F7", "F1", "F7"]},
            {"id": "I4", "labels": ["F7"]},
            {"id": "I8", "labels": ["F1", "F7"]},
        ]
        self.assertEqual(evaluate(FEATURE, row), {
            "status": "review", "board": "B1", "as_of": "2026-04-07", "label": "F7",
            "proposal_source": "D1", "snapshot_source": "D2",
            "observed_count": 2, "observed_ids": ["I4", "I8"],
            "proposal_only": ["I9"], "observed_only": ["I8"],
        })
        row["proposal"]["issues"] = []
        self.assertEqual(evaluate(FEATURE, row)["observed_only"], ["I4", "I8"])

    def test_explicit_empty_snapshot_differs_from_missing(self):
        row = sample(FEATURE)
        row["snapshot"]["issues"] = []
        result = evaluate(FEATURE, row)
        self.assertEqual(result["observed_count"], 0)
        self.assertEqual(result["proposal_only"], ["I1", "I2"])
        del row["snapshot"]["issues"]
        self.assertEqual(evaluate(FEATURE, row), HOLD)

    def test_snapshot_evidence_and_scope(self):
        for section, changes in (
            ("snapshot", {"date": "2026-04-06"}), ("snapshot", {"date": None}),
            ("snapshot", {"complete": 1}), ("snapshot", {"independent": False}),
            ("snapshot", {"source": "D1"}), ("snapshot", {"board": "B2"}),
            ("snapshot", {"issues": [{"id": "I2", "labels": None}]}),
            ("snapshot", {"issues": [{"id": "I2", "labels": ["F1"] * 13}]}),
            ("snapshot", {"issues": [{"id": "I2", "labels": [], "text": "x"}]}),
            ("snapshot", {"issues": [{"id": "I2", "labels": []}] * 101}),
            ("proposal", {"board": "B2"}), ("proposal", {"label": "F2"}),
            ("proposal", {"date": "2026-04-08"}), ("proposal", {"date": "2026-02-29"}),
            ("proposal", {"issues": ["I1"] * 101}), ("proposal", {"issues": ["I01"]}),
            ("proposal", {"issues": ["I1\n"]}), ("proposal", {"issues": ["I１"]}),
            ("proposal", {"issues": [{}]}), ("proposal", {"issues": ["I1000"]}),
        ):
            row = sample(FEATURE)
            row[section].update(changes)
            with self.subTest(section=section, changes=changes):
                self.assertEqual(evaluate(FEATURE, row), HOLD)
        row = sample(FEATURE)
        row["as_of"] = row["snapshot"]["date"] = "2026-04-31"
        self.assertEqual(evaluate(FEATURE, row), HOLD)
        row = sample(FEATURE)
        row["snapshot"]["issues"][1]["labels"] = ["F2"]
        self.assertEqual(evaluate(FEATURE, row), HOLD)

    def test_group_ties_find_first_deficit_and_keep_later_rows(self):
        row = sample(SUPPORT)
        row["slots"] = 2
        row["tickets"] = [
            {"id": "T3", "minutes": 4, "due": 10},
            {"id": "T1", "minutes": 4, "due": 5},
            {"id": "T5", "minutes": 2, "due": 20},
            {"id": "T4", "minutes": 9, "due": 15},
            {"id": "T2", "minutes": 3, "due": 10},
        ]
        row["capacity"] = [
            {"by": 15, "cumulative_minutes": 14}, {"by": 20, "cumulative_minutes": 23},
            {"by": 10, "cumulative_minutes": 10}, {"by": 5, "cumulative_minutes": 8},
        ]
        self.assertEqual(evaluate(SUPPORT, row), {
            "status": "hold", "first_deficit": {"by": 10, "minutes": 1},
            "deadlines": [
                {"by": 5, "due_minutes": 4, "capacity_minutes": 8, "shortfall": 0},
                {"by": 10, "due_minutes": 11, "capacity_minutes": 10, "shortfall": 1},
                {"by": 15, "due_minutes": 20, "capacity_minutes": 14, "shortfall": 6},
                {"by": 20, "due_minutes": 22, "capacity_minutes": 23, "shortfall": 0},
            ],
        })

    def test_later_work_can_use_earlier_slack(self):
        row = sample(SUPPORT)
        row["tickets"][0]["minutes"] = 5
        row["tickets"][1]["minutes"] = 55
        self.assertEqual(evaluate(SUPPORT, row), {
            "status": "review", "first_deficit": None, "deadlines": [
                {"by": 20, "due_minutes": 5, "capacity_minutes": 20, "shortfall": 0},
                {"by": 60, "due_minutes": 60, "capacity_minutes": 60, "shortfall": 0},
            ],
        })
        row["capacity"] = [{"by": 20, "cumulative_minutes": 0}, {"by": 60, "cumulative_minutes": 40}]
        self.assertEqual(evaluate(SUPPORT, row)["first_deficit"], {"by": 20, "minutes": 5})

    def test_incomplete_or_impossible_queue(self):
        for changes in (
            {"complete": False}, {"available_now": 1}, {"divisible": False},
            {"slots": 0}, {"slots": 9}, {"slots": True}, {"tickets": []}, {"capacity": []},
            {"capacity": [{"by": 60, "cumulative_minutes": 60}]},
            {"capacity": [{"by": 20, "cumulative_minutes": 19}, {"by": 60, "cumulative_minutes": 60}]},
        ):
            with self.subTest(changes=changes):
                self.assertEqual(evaluate(SUPPORT, dict(sample(SUPPORT), **changes)), HOLD)
        for section, changes in (
            ("tickets", {"id": "T1"}), ("tickets", {"id": []}), ("tickets", {"owner": "x"}),
            ("tickets", {"minutes": True}), ("tickets", {"minutes": -1}), ("tickets", {"minutes": 1441}),
            ("tickets", {"due": 0}), ("tickets", {"due": 60.0}), ("tickets", {"due": 1441}),
            ("capacity", {"by": 20}), ("capacity", {"by": 50}), ("capacity", {"by": []}),
            ("capacity", {"cumulative_minutes": None}), ("capacity", {"cumulative_minutes": False}),
            ("capacity", {"cumulative_minutes": 19}), ("capacity", {"cumulative_minutes": 61}),
            ("capacity", {"note": "x"}),
        ):
            row = sample(SUPPORT)
            row[section][1].update(changes)
            with self.subTest(section=section, changes=changes):
                self.assertEqual(evaluate(SUPPORT, row), HOLD)

    def test_community_shape_dependencies_and_gates(self):
        cards = read(HERE / "workflows.json")
        keys = read(HERE / "keys.json")
        template = read(DATA / "community.json")[0]
        previous = {p.stem for p in (DATA / "workflows").glob("*.json")}
        for group in ("pilot", "practice", "fieldwork", "teamwork", "atlas", "community"):
            previous.update(r["id"] for r in read(DATA / (group + ".json")))
        previous.difference_update(IDS)
        self.assertEqual([r["id"] for r in cards], list(IDS))
        self.assertEqual(set(keys), set(IDS))
        for card in cards:
            self.assertEqual(set(card), set(template))
            self.assertEqual(set(card["brief"]), set(template["brief"]))
            self.assertEqual(set(keys[card["id"]]), {"check", "gap"})
            self.assertNotIn(card["id"], previous)
            self.assertIn(card["nearest_id"], previous)
            self.assertTrue((DATA / "departments" / (card["department"] + ".json")).is_file())
            sop = read(DATA / "sops" / (card["sop"] + ".json"))
            self.assertEqual(len(card["stages"]), 2)
            first, last = card["stages"]
            self.assertNotEqual(first["role"], last["role"])
            self.assertEqual(first["depends_on"], [])
            self.assertEqual(last["depends_on"], [first["id"]])
            self.assertEqual(card["completion_nodes"], [last["id"]])
            for stage in card["stages"]:
                self.assertEqual(set(stage), set(template["stages"][0]))
                role = read(DATA / "roles" / (stage["role"] + ".json"))
                self.assertTrue(set(role["approval_gates"] + sop["approval_gates"]) <= set(stage["approval_gates"]))

    def test_source_bindings_and_notice(self):
        sources = read(HERE / "sources.json")
        cards = read(HERE / "workflows.json")
        notice = (DATA.parent / "ATTRIBUTION.md").read_text(encoding="utf-8").split("```text\n")[1].split("```")[0]
        self.assertEqual(hashlib.sha256(notice.encode()).hexdigest(),
                         "6825d50e8e1630060a12f808f57dcb0fa208371172ffd11e0887f3f9c91c0566")
        self.assertEqual(len(sources), len(cards))
        for source, card in zip(sources, cards):
            ref = source["reference"]
            self.assertEqual(source["workflows"], [card["id"]])
            self.assertEqual(ref["revision"], "a68f2250a99303676e8e2e6dbd1bf7aa825d5270")
            self.assertEqual(ref["url"], f'https://github.com/{ref["repository"]}/blob/{ref["revision"]}/{ref["file"]}')
            self.assertEqual(card["references"], [ref["url"]])
            self.assertEqual(ref["content_license"], "MIT")
            self.assertEqual(ref["notice_sha256"], hashlib.sha256(notice.encode()).hexdigest())


if __name__ == "__main__":
    unittest.main()
