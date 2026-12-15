import copy
import json
from pathlib import Path
import unittest

from static.check_community import evaluate, check_lending_chain

ROOT = Path(__file__).resolve().parents[1]


class LendingReceipts(unittest.TestCase):
    def test_independently_specified_composed_cases(self):
        cases = json.loads((ROOT / 'community/composition.json').read_bytes())['cases']
        for case in cases:
            with self.subTest(case=case['name']):
                self.assertEqual(check_lending_chain(case['input']), case['expected'])
        # Each stage can look valid in isolation while referring to another request.
        wrong = next(c['input'] for c in cases if c['name'] == 'wrong-request')
        self.assertEqual(evaluate('kit-handoff-review', wrong['handoff'])['status'], 'review')
        self.assertEqual(check_lending_chain(wrong), {'status': 'hold'})

    def test_duration_is_supplied_and_receipt_keeps_its_identity(self):
        row = json.loads((ROOT / 'community/inputs.json').read_bytes())['kit-loan-window']['control']
        row = copy.deepcopy(row)
        row.update(duration_minutes=45, staffed_return=[645], candidates=[600])
        self.assertEqual(evaluate('kit-loan-window', row), {
            'status': 'review', 'request': 'Q1', 'preparer': 'A', 'kit': 'K1',
            'pickup': 600, 'due': 645})
        row.pop('request')
        self.assertEqual(evaluate('kit-loan-window', row), {'status': 'hold'})


if __name__ == '__main__':
    unittest.main()
