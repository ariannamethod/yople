"""Exercise the batch boundary between unsupported content and damaged files."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, Literal, Namespace, URIRef

from portable_record import canonical
from scripts import howto, portable

DIST = Path(__file__).resolve().parents[1] / "dist"
LINEAR = "kit-loan-window"
BRANCH = "term-bank-reconciliation"


def catalog(root):
    """Build a real pair of portable workflows with their original role charters."""
    library = json.loads((DIST / "library.json").read_bytes())
    paths = {f"workflows/{key}.json" for key in (LINEAR, BRANCH)}
    roles = {stage["role"] for path in paths for stage in json.loads((DIST / path).read_bytes())["stages"]}
    paths.update(f"roles/{role}.json" for role in roles)
    rows = [row for row in library["records"] if row["path"] in paths]
    for path in paths:
        target = root / path
        target.parent.mkdir(exist_ok=True)
        target.write_bytes((DIST / path).read_bytes())
    library.update(records=rows, snapshot=sha256(canonical(rows).encode()).hexdigest())
    (root / "library.json").write_text(canonical(library), encoding="utf-8")
    (root / "index.json").write_bytes((DIST / "index.json").read_bytes())
    portable.build(root)


class HowToBatch(unittest.TestCase):
    @patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS lookup"))
    @patch("socket.socket.connect", side_effect=AssertionError("Unexpected connection"))
    def test_every_indexed_pair_matches_its_workflow_after_reordering(self, connect, dns):
        schema = Namespace("https://schema.org/")
        index = json.loads((DIST / "exports/howto-v1/index.json").read_bytes())
        for item in index["records"]:
            with self.subTest(workflow=item["id"]):
                envelope = (DIST / "exports/v1/workflows" / (item["id"] + ".json")).read_bytes()
                record = json.loads(envelope)
                report = json.loads((DIST / item["report"]["path"]).read_bytes())
                self.assertEqual(report["envelope_sha256"], sha256(envelope).hexdigest())
                self.assertEqual(report["source_file_sha256"], record["sha256"])
                self.assertEqual(report["provenance"], record["provenance"])
                self.assertEqual(report["snapshot"], record["snapshot"])

                raw = (DIST / item["document"]["path"]).read_bytes()
                doc = json.loads(raw)
                self.assertEqual(doc["@context"], {"@vocab": "https://schema.org/"})
                doc["step"].reverse()
                graph = Graph().parse(data=json.dumps(doc), format="json-ld")
                self.assertEqual(set(graph), set(Graph().parse(data=raw, format="json-ld")))
                subject = URIRef(record["url"] + "#howto")
                nodes = set(graph.objects(subject, schema.step))
                stages = record["data"]["stages"]
                self.assertEqual(len(nodes), len(stages))
                for position, stage in enumerate(stages, 1):
                    node = URIRef(record["url"] + "#howto-step-" + stage["id"])
                    self.assertIn(node, nodes)
                    self.assertEqual(graph.value(node, schema.position, any=False), Literal(position))
                    text = str(graph.value(node, schema.text, any=False))
                    self.assertIn("Role — " + stage["role"], text)
                    self.assertTrue(text.endswith(stage["instruction"]))
                    for gate in stage["approval_gates"]:
                        self.assertIn("Human approval required for " + gate + ".", text)
        connect.assert_not_called()
        dns.assert_not_called()

    def test_only_the_unsupported_workflow_is_declined(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            catalog(root)
            howto.build(root)
            target = root / "exports/howto-v1"
            index = json.loads((target / "index.json").read_bytes())
            self.assertEqual([r["id"] for r in index["records"]], [LINEAR])
            self.assertEqual([r["id"] for r in index["declined"]], [BRANCH])
            self.assertIn("chain", index["declined"][0]["reason"])
            self.assertEqual({p.name for p in target.iterdir()},
                             {"index.json", f"{LINEAR}.jsonld", f"{LINEAR}.report.json"})

    def test_corruption_aborts_the_batch_even_for_a_declined_workflow(self):
        for path, reason in ((f"workflows/{LINEAR}.json", "digest"),
                             ("roles/chief-of-staff.json", "digest"),
                             (f"workflows/{BRANCH}.json", "digest"),
                             (f"exports/v1/workflows/{BRANCH}.json", "envelope")):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve()
                catalog(root)
                damaged = root / path
                damaged.write_bytes(damaged.read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, reason):
                    howto.build(root)
                self.assertFalse((root / "exports/howto-v1/index.json").exists())
