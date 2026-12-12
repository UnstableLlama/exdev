import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from reconstruction import generate as g


def fake_response():
    result = {"student": dict(request="Add support", constraints="Keep behavior", acceptance="Test it"),
              "private": dict(evidence="file", checks="verify", latitude="any", dependencies="none", risks="review")}
    return dict(usage=dict(prompt_tokens=20, completion_tokens=10),
                choices=[dict(finish_reason="stop", message=dict(content=json.dumps(result)))])


class GenerationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.jobs = [dict(position=i, key=str(i), target="abcdef12345", parent="1234567",
                          disposition="candidate", input_bytes=100,
                          body=dict(model="fake", messages=[{}, {"content":'{"diff":"+example"}'}]))
                     for i in (6,9)]
        self.cfg = dict(rates_nusd_per_token=[2,3], cap_nusd=30000, approved_hashes=["6","9"])

    def run_fake(self, send):
        return g.run(self.jobs,self.cfg,2,self.root,send)

    def test_parallel_resume_and_separation(self):
        barrier = threading.Barrier(2)
        def send(body):
            barrier.wait(timeout=5)
            return fake_response()
        report = self.run_fake(send)
        self.assertEqual(report["known_nusd"],140)
        self.assertEqual(report,self.run_fake(lambda _: self.fail("duplicate")))
        self.assertEqual(set(g.read(self.root/"student/6.json")), {"request","constraints","acceptance"})
        self.assertIn("reference_diff",g.read(self.root/"private/6.json"))

    def test_unknown_charge_survives_resume(self):
        def timeout(body):
            raise TimeoutError
        report = self.run_fake(timeout)
        self.assertEqual(report["outstanding_nusd"],22496)
        self.assertEqual(report,self.run_fake(lambda _: self.fail("duplicate")))
        self.assertFalse((self.root/"student").exists())

    def test_budget_and_eligibility_block_before_dispatch(self):
        self.cfg["cap_nusd"] = 15000
        with self.assertRaisesRegex(ValueError,"budget"):
            self.run_fake(fake_response)
        self.assertFalse(list(self.root.glob("*.json")))
        self.jobs[0]["disposition"] = "hold"
        with self.assertRaisesRegex(ValueError,"held"):
            self.run_fake(fake_response)

    def test_leaky_outputs_charged_and_quarantined(self):
        def send(body):
            r = fake_response()
            msg = r["choices"][0]["message"]
            msg["content"] = msg["content"].replace("Add support","abcdef1")
            return r
        report = self.run_fake(send)
        self.assertEqual(report["known_nusd"],140)
        self.assertEqual(report["rows"][0]["status"],"review_required")
        self.assertFalse((self.root/"student").exists())

    def test_default_is_offline(self):
        with patch.object(g,"ROOT",self.root), patch.object(g,"plan",return_value=[]), \
                patch("sys.argv",["generate"]), patch.object(g,"run") as run:
            g.main()
            run.assert_not_called()
            self.assertEqual(g.read(self.root/"dry-run.json")["requests_sent"],0)


if __name__ == "__main__":
    unittest.main()
