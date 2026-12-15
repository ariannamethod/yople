"""Offline examples and independent counterexamples for the three review sheets."""
from copy import deepcopy
from itertools import permutations, product
import json
from pathlib import Path
import unittest

from static.check_review_evidence import IDS, evaluate


ROOT = Path(__file__).resolve().parents[1] / "community"
BOARD = "dashboard-replacement-quorum"
COPY = "copy-retention-completeness"
EDIT = "protected-ripple-edit-review"
HOLD = {"status": "hold"}


def read(name):
    value = json.loads((ROOT / name).read_bytes())
    return {key: value[key] for key in IDS}


class ReviewEvidence(unittest.TestCase):
    def setUp(self):
        self.inputs = read("inputs.json")
        self.board = self.inputs[BOARD]["control"]
        self.copy = self.inputs[COPY]["control"]
        self.edit = self.inputs[EDIT]["control"]

    def test_case_control_pairs(self):
        expected = read("expected.json")
        self.assertEqual(set(IDS), {BOARD, COPY, EDIT})
        self.assertEqual(set(IDS), set(self.inputs))
        self.assertEqual(set(IDS), set(expected))
        for key in IDS:
            self.assertEqual(set(self.inputs[key]), {"case", "control"})
            self.assertEqual(set(expected[key]), {"case", "control"})
            for name, row in self.inputs[key].items():
                with self.subTest(key=key, name=name):
                    original = deepcopy(row)
                    self.assertEqual(evaluate(key, row), expected[key][name])
                    self.assertEqual(row, original)

    def test_unknown_or_incomplete_evidence_holds(self):
        for unknown in (None, [], {}, "other"):
            self.assertEqual(evaluate(unknown, self.board), HOLD)
        for key in IDS:
            row = self.inputs[key]["control"]
            for missing in row:
                sample = row.copy()
                del sample[missing]
                self.assertEqual(evaluate(key, sample), HOLD)
            for value in (None, [], 0, "true", dict(row, fictional=1), dict(row, fictional=False),
                          dict(row, private_note="ignore")):
                self.assertEqual(evaluate(key, value), HOLD)
        for key, subkey in ((COPY, "receipt"), (COPY, "inventory"), (EDIT, "timeline"), (EDIT, "proposal")):
            row = self.inputs[key]["control"]
            for field in row[subkey]:
                sample = deepcopy(row)
                del sample[subkey][field]
                self.assertEqual(evaluate(key, sample), HOLD)
            sample = deepcopy(row)
            sample[subkey]["extra"] = "ignore"
            self.assertEqual(evaluate(key, sample), HOLD)

    def test_dashboard_required_feeds_are_independent_of_minimum(self):
        receipts = self.board["receipts"]
        receipts[1]["state"] = "failed"
        receipts[3]["state"] = "success"
        self.assertEqual(evaluate(BOARD, self.board), {
            "status": "hold", "preserve": "S7", "candidate": "S8", "successful": ["A", "C", "D"],
            "duplicates": 0, "missing_required": ["B"], "shortfall": 0,
        })

    def test_dashboard_all_success_subsets_and_thresholds(self):
        for flags in product((False, True), repeat=4):
            for receipt, success in zip(self.board["receipts"], flags):
                receipt["state"] = "success" if success else "failed"
            for minimum in range(1, 5):
                result = evaluate(BOARD, dict(self.board, minimum=minimum))
                ready = flags[0] and flags[1] and sum(flags) >= minimum
                self.assertEqual(result["status"], "review" if ready else "hold")
                self.assertEqual(result["preserve"], "S7")

    def test_dashboard_duplicate_order_and_conflicting_receipts(self):
        receipts = self.board["receipts"]
        for order in permutations(receipts):
            result = evaluate(BOARD, dict(self.board, receipts=[*order, receipts[0], receipts[3]]))
            self.assertEqual(result["successful"], ["A", "B", "C"])
            self.assertEqual(result["duplicates"], 2)
            self.assertEqual(result["status"], "review")
        for patch in ({"state": "failed"}, {"snapshot": "S7"}, {"feed": "X"},
                      {"feed": []}, {"state": "pending"}, {"extra": 0}):
            receipt = dict(receipts[0], **patch)
            self.assertEqual(evaluate(BOARD, dict(self.board, receipts=receipts + [receipt])), HOLD)

    def test_dashboard_bound_policy_and_preserved_snapshot(self):
        for changes in (dict(prior=None), dict(prior="S8"), dict(candidate="S7"), dict(required=[]),
                        dict(required=["A", "A"]), dict(required=["X"]), dict(roster=["A", "A"]),
                        dict(prior="S" * 17), dict(prior="bad/id"), dict(receipts=[{}] * 65),
                        dict(minimum=True), dict(minimum=0), dict(minimum=5), dict(minimum=1.0)):
            self.assertEqual(evaluate(BOARD, dict(self.board, **changes)), HOLD)
        self.board["receipts"][-1]["state"] = "success"
        self.assertEqual(evaluate(BOARD, dict(self.board, minimum=4))["status"], "review")

    def test_copy_exhaustion_is_independent_of_matching_counts(self):
        for limit in (3, 4):
            sample = dict(self.copy, item_limit=limit)
            for exhausted in (False, 1, None, "yes"):
                sample["inventory"]["exhausted"] = exhausted
                self.assertEqual(evaluate(COPY, sample), HOLD)
            sample["inventory"]["exhausted"] = True
            self.assertEqual(evaluate(COPY, sample)["status"], "review")

    def test_copy_inventory_identity_bounds_and_distinct_items(self):
        inventory = self.copy["inventory"]
        for changes in (dict(copy="C8"), dict(items=["P1", "P1", "P3"]), dict(items=["P1", "P2"]),
                        dict(items=[["P1"], "P2", "P3"]), dict(elapsed_seconds=5),
                        dict(elapsed_seconds=-1), dict(elapsed_seconds=True)):
            sample = dict(self.copy, inventory=dict(inventory, **changes))
            self.assertEqual(evaluate(COPY, sample), HOLD)
        for changes in (dict(item_limit=2), dict(item_limit=65), dict(time_limit_seconds=0),
                        dict(time_limit_seconds=86401), dict(time_limit_seconds=False)):
            self.assertEqual(evaluate(COPY, dict(self.copy, **changes)), HOLD)

    def test_copy_requires_the_matching_isolated_receipt(self):
        for changes in (dict(copy="C8"), dict(destination="A1"), dict(mode="move"),
                        dict(isolated=False), dict(isolated=1), dict(followed_links=True),
                        dict(followed_links=0), dict(exclusions_checked=False), dict(count=True),
                        dict(count=2), dict(dated="2028-03-01")):
            receipt = dict(self.copy["receipt"], **changes)
            self.assertEqual(evaluate(COPY, dict(self.copy, receipt=receipt)), HOLD)

    def test_copy_review_clock_is_supplied_and_calendar_valid(self):
        pending = evaluate(COPY, dict(self.copy, as_of="2028-02-28"))
        self.assertEqual((pending["status"], pending["timing"]), ("hold", "pending"))
        self.assertEqual(evaluate(COPY, dict(self.copy, as_of="2028-03-01"))["status"], "review")
        for field in ("as_of", "due_on"):
            for day in ("2027-02-29", "2028-02-23", "2028-02-30", "2028-W09-2", "20280229", True, None):
                self.assertEqual(evaluate(COPY, dict(self.copy, **{field: day})), HOLD)

    def test_ripple_backward_motion_and_exact_contact(self):
        self.edit["timeline"]["protected"] = [[0, 20], [125, 140]]
        self.edit["proposal"]["duration"] = 20
        result = evaluate(EDIT, self.edit)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["delta_frames"], -10)
        self.assertEqual(result["projected"], [["A", 30, 50], ["B", 65, 85], ["C", 140, 160]])
        self.edit["proposal"]["duration"] = 19
        self.assertEqual(evaluate(EDIT, self.edit)["conflicts"], ["C"])

    def test_ripple_checks_all_ranges_even_after_a_conflict(self):
        self.edit["timeline"]["protected"] = [[69, 81], [179, 192]]
        self.assertEqual(evaluate(EDIT, self.edit)["conflicts"], ["A", "B", "C"])
        self.edit["timeline"]["protected"] = [[63, 64], [99, 100]]
        self.edit["proposal"]["duration"] = 60
        # B moves from [75,95) to [105,125), crossing the second protected span.
        self.assertEqual(evaluate(EDIT, self.edit)["conflicts"], ["A", "B"])

    def test_ripple_against_discrete_frame_oracle(self):
        for delta in (-11, -1, 1, 11):
            self.edit["proposal"]["duration"] = 30 + delta
            # Enumerate occupied frames one step at a time, independently of interval arithmetic.
            moved = {key: set() for key in "ABC"}
            direction = 1 if delta > 0 else -1
            for step in range(0, delta + direction, direction):
                moved["A"].update(range(30, 60 + step))
                moved["B"].update(range(75 + step, 95 + step))
                moved["C"].update(range(150 + step, 170 + step))
            for frame in range(20, 200):
                self.edit["timeline"]["protected"] = [[4, 18], [frame, frame + 1]]
                expected = [key for key in moved if frame in moved[key]]
                result = evaluate(EDIT, self.edit)
                self.assertEqual(result["conflicts"], expected)
                self.assertEqual(result["status"], "hold" if expected else "review")

    def test_ripple_requires_pinned_cut_track_and_timebase(self):
        for changes in (dict(cut="R6"), dict(sequence="T3"), dict(track="V2"), dict(fps=24),
                        dict(fps=25.0), dict(coordinates="source"), dict(permitted=1),
                        dict(playback_checked=False), dict(rollback_cut="R4"), dict(clip="X"),
                        dict(clip="C"), dict(duration=True), dict(duration=30), dict(duration=101)):
            sample = dict(self.edit, proposal=dict(self.edit["proposal"], **changes))
            self.assertEqual(evaluate(EDIT, sample), HOLD)

    def test_ripple_requires_a_complete_valid_manifest(self):
        timeline = self.edit["timeline"]
        for changes in (dict(clips=timeline["clips"][:-1]), dict(protected=[[4, 18]]),
                        dict(protected=[[4, 18], [22, 22]]), dict(protected=[[4, 18], [220, 241]]),
                        dict(clip_count=4.0), dict(protected_count=True), dict(fps=True),
                        dict(frames=179), dict(frames=1_000_001), dict(clips=[["X", 0, 1]] * 65)):
            self.assertEqual(evaluate(EDIT, dict(self.edit, timeline=dict(timeline, **changes))), HOLD)
        for clip in (["B", 150, 170], ["C", 94, 170], ["C", 170, 170], ["C", 150, 240.0], []):
            timeline["clips"][3] = clip
            self.assertEqual(evaluate(EDIT, self.edit), HOLD)


if __name__ == "__main__":
    unittest.main()
