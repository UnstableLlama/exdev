import unittest

from reconstruction.context import digest, enrichment, select_context
from reconstruction.generate import encode


class ContextTests(unittest.TestCase):
    def test_limits_and_parent_boundary(self):
        tree = {f"p{i}":{} for i in range(200)}
        graph = dict(nodes=[dict(qn=p,file=p) for p in tree],
                     edges=[["p0","CALLS",p] for p in tree]+[["p0","CALLS","future"]])
        for churn, limit in [(1,16),(15,40),(100,96)]:
            paths, edges, info = select_context(tree,graph,["p0","new"],"+x\n"*churn,{"p0":""})
            self.assertEqual(len(paths),limit)
            self.assertIn("p0",paths)
            self.assertNotIn("new",paths)
            self.assertNotIn(["p0","CALLS","future"],edges)
            self.assertEqual(info["edges"],len(edges))

    def test_enrichment_requires_matching_review_and_grant(self):
        raw = encode(dict(sha="T", annotation=dict(summary="summary", findings=["private"])))
        review = encode(dict(status="approved",approval_kind="reviewed",sha="T",reviewed_at="date",
                             approved_artifacts={"draft.json":digest(raw)}))
        row = dict(selected="run",model="author",reviewed_by="reviewer",target="T",packet="hash",
                   artifacts={"draft.json":digest(raw)},review_sha256=digest(review))
        provenance = dict(target="T",run="run",model="author",reviewer="reviewer",reviewed_at="date",
                          draft_sha256=digest(raw),review_sha256=digest(review),packet_sha256="hash",
                          field="annotation.summary")
        permit = dict(provenance=provenance,provider="OpenAI",purpose="stage_a_author_only",
                      approved=True,decision_id="test")
        result = enrichment(row,raw,review,permit)
        self.assertEqual(result["summary"],"summary")
        self.assertNotIn("private",str(result))
        for bad in ({},dict(permit,approved=False),dict(permit,provider="other"),
                    dict(permit,provenance=dict(provenance,field="findings"))):
            with self.assertRaises(ValueError):
                enrichment(row,raw,review,bad)
        with self.assertRaises(ValueError):
            enrichment(row,raw+b" ",review,permit)
