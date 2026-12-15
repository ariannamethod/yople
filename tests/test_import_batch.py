import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from import_batch import run, validate_manifest


class BatchImport(unittest.TestCase):
    def test_actual_inputs_hash_duplicates_holds_losses_and_repeat(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            raw = b'# Checklist\n## Count pieces\nRead the supplied list.\n'
            for name in ('one.md', 'copy.md', 'corrupt.md'):
                (root / name).write_bytes(raw if name != 'corrupt.md' else b'changed')
            def row(name, decision='adapt'):
                return {'path': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'adapter': 'markdown-headings@1',
                        'canonical_url': 'https://example.invalid/'+name, 'revision': 'fictional-v1',
                        'license': 'Apache-2.0', 'rights_decision': decision,
                        'rights_evidence': 'https://example.invalid/LICENSE'}
            manifest = {'version':1, 'items':[row('one.md'), row('copy.md'), row('unread.md','hold'), row('idea.md','original-ideas')]}
            with patch('urllib.request.urlopen', side_effect=AssertionError('No fetching')):
                first = run(manifest, root, root/'staging')
                second = run(manifest, root, root/'staging')
            self.assertEqual(first, second)
            self.assertEqual([r['status'] for r in first['results']], ['staged','duplicate','held','held'])
            self.assertFalse(first['results'][0]['valid_envelope'])
            self.assertEqual(len(list((root/'staging').iterdir())), 1)
            # A declared digest already seen elsewhere cannot hide changed bytes.
            bad = {'version':1,'items':[row('one.md'),row('corrupt.md')]}
            self.assertEqual(run(bad, root, root/'staging')['results'][1]['status'],'error')
            self.assertEqual(first['publication'],'disabled')

    def test_manifest_rejects_unknown_adapters_duplicate_rows_and_unsafe_paths(self):
        base={'version':1,'items':[{'path':'file.md','sha256':'a'*64,'adapter':'markdown-headings@1',
             'canonical_url':'https://example.invalid/file.md','revision':'v1','license':'Apache-2.0',
             'rights_decision':'adapt','rights_evidence':'https://example.invalid/LICENSE'}]}
        for key, value in [('adapter','unreviewed@1'),('sha256','unknown'),('revision',''),('license','  '),('rights_decision','public'),
                           ('canonical_url','https://'),('rights_evidence','https://')]:
            changed=copy.deepcopy(base);changed['items'][0][key]=value
            with self.assertRaises(ValueError): validate_manifest(changed)
        with self.assertRaises(ValueError): validate_manifest({'version':1,'items':base['items']*2})
        with tempfile.TemporaryDirectory() as temp:
            for path in ('../outside.md','/outside.md','a/../file.md','a\\file.md'):
                changed=copy.deepcopy(base);changed['items'][0]['path']=path
                result=run(changed, Path(temp).resolve(),Path(temp)/'staging')
                self.assertEqual(result['results'][0]['status'],'error')
                self.assertFalse((Path(temp)/'staging').exists())
