import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from reconstruction import generate as g


def fake_response(level="directed", decision="accept"):
    result = dict(
        student=dict(assistance=level, request="Add support", architecture="Layer configuration",
                     constraints=["Keep behavior"],
                     resources=[] if level == "independent" else [dict(path="a.py",purpose="builder")],
                     investigation={"independent":[],"directed":["Trace it"],"guided":["Trace","Compare"]}[level],
                     acceptance=[dict(id="A",criterion="Preserve outputs")]),
        private=dict(checks=[dict(acceptance_id="A", evidence="diff", procedure="Inspect",
                                  parent_expected="old", reference_expected="new", environment="static")],
                     latitude="any", dependencies=[], risks=[],
                     review=dict(decision=decision,reasons=["inspected"],grounded=True,
                                 leakage_free=True,scope_clear=True)))
    return dict(model=g.MODEL,usage=dict(prompt_tokens=20, completion_tokens=10),
                choices=[dict(finish_reason="stop", message=dict(content=json.dumps(result)))])


class GenerationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.jobs = [dict(position=i, key=str(i), target="abcdef12345", parent="1234567",
                          disposition="candidate", assistance="directed", input_bytes=100,
                          body=dict(model=g.MODEL, reasoning_effort="medium", messages=[{}, {"content":'{"diff":"+example","parent_paths":["a.py"]}'}]))
                     for i in (6,9)]
        self.cfg = dict(rates_nusd_per_token=[2,3], cap_nusd=60000, approved_hashes=["6","9"])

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
        self.assertEqual(set(g.read(self.root/"student/6.json")), {"request","architecture","constraints","resources","investigation","assistance","acceptance"})
        self.assertIn("reference_diff",g.read(self.root/"private/6.json"))

    def test_unknown_charge_survives_resume(self):
        def timeout(body):
            raise TimeoutError
        report = self.run_fake(timeout)
        self.assertEqual(report["outstanding_nusd"],52496)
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

    def test_assistance_levels(self):
        for level in g.LEVELS:
            job = dict(self.jobs[0], assistance=level)
            self.assertEqual(g.validate(job,fake_response(level))["student"]["assistance"],level)
        with self.assertRaises(ValueError):
            g.validate(job,fake_response())

    def test_invalid_results(self):
        for change in (
            lambda r:r["private"]["checks"].clear(),
            lambda r:r["private"]["checks"][0].update(acceptance_id="missing"),
            lambda r:r["private"]["review"].update(grounded=False),
            lambda r:r["student"].update(private="leak"),
            lambda r:r["student"]["resources"][0].update(path="future.py"),
            lambda r:r["student"].update(investigation=[]),
        ):
            response = fake_response()
            message = response["choices"][0]["message"]
            result = json.loads(message["content"])
            change(result)
            message["content"] = json.dumps(result)
            with self.assertRaises(ValueError):
                g.validate(self.jobs[0],response)

    def test_review_quarantine(self):
        decisions = iter(["revise","hold"])
        report = self.run_fake(lambda _:fake_response(decision=next(decisions)))
        self.assertEqual({r["review"]["decision"] for r in report["rows"]},{"revise","hold"})
        self.assertFalse((self.root/"student").exists())
        self.assertTrue((self.root/"quarantine/6.json").exists())

    def test_no_fallback(self):
        with self.assertRaises(ValueError):
            list(g.plan("other"))
        with self.assertRaises(ValueError):
            list(g.plan(reasoning="none"))
        report = self.run_fake(lambda _:dict(fake_response(),model="other"))
        self.assertEqual(report["known_nusd"],140)
        self.assertFalse((self.root/"student").exists())

    def test_default_is_offline(self):
        with patch.object(g,"ROOT",self.root), patch.object(g,"plan",return_value=[]), \
                patch("sys.argv",["generate"]), patch.object(g,"run") as run:
            g.main()
            run.assert_not_called()
            report = g.read(self.root/"codex-dry-run.json")
            self.assertEqual(report["requests_sent"],0)
            self.assertEqual(report["workers"],3)


if __name__ == "__main__":
    unittest.main()
