"""Synthetic subprocess results only. No subscription calls in this suite."""
import json
import os
from pathlib import Path
from subprocess import CompletedProcess
import tempfile
import threading
import unittest
from unittest.mock import patch

from reconstruction import generate as g, native, preview
from reconstruction.test_generate import fake_response


def job(n):
    evidence = dict(message="task",diff="+example",parent_paths=["a.py"])
    body = dict(model=g.MODEL,reasoning_effort="medium",
                messages=[dict(content=g.prompt("directed")),dict(content=json.dumps(evidence)+"\n")],
                response_format=dict(json_schema=dict(schema=g.schema("directed"))))
    return native.bind(dict(body=body,position=n,target="abcdef1"+str(n),parent="fedcba2",packet=str(n),
                            assistance="directed",enrichment=None,disposition="candidate"))


def completed(model=g.MODEL,decision="accept"):
    event = dict(type="turn.completed",usage=dict(input_tokens=10,output_tokens=6,
                                                 cached_input_tokens=5,reasoning_output_tokens=2))
    if model:
        event["model"] = model
    content = fake_response(decision=decision)["choices"][0]["message"]["content"]
    return native.parse(CompletedProcess([],0,json.dumps(event),""),content)


class NativeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.jobs = [job(n) for n in (300,294,6,295)]
        self.config = dict(backend="codex",subscription_only=True,dataset_terms_clearance="fixture",
                           included_usage_only_control="fixture",approved_hashes=[j["key"] for j in self.jobs])

    def run_fake(self,send,workers=3):
        return native.run(self.jobs,self.config,workers,self.root,send)

    def test_parallel_dedup_resume_order(self):
        barrier = threading.Barrier(3)
        def send(j):
            if j["position"] != 295:
                barrier.wait(timeout=3)
            return completed()
        self.jobs.append(self.jobs[0])
        result = self.run_fake(send)
        self.assertEqual(result["tokens"]["input_tokens"],40)
        self.assertEqual(result["tokens"]["cached_input_tokens"],20)
        self.assertEqual(result,self.run_fake(lambda _:self.fail("duplicate")))
        ordered = g.read(self.root/"reports/pending-review.json")
        self.assertEqual([r["position"] for r in ordered],[6,294,295,300])
        self.assertNotIn("private",ordered[0]["student"])

    def test_limit_stops_and_requires_reconciliation(self):
        def exhausted(j):
            return native.parse(CompletedProcess([],1,'{"type":"turn.failed","error":"usage_limit_reached"}',""),None)
        report = self.run_fake(exhausted,1)
        self.assertEqual(report["rows"][0]["status"],"limit_exhausted")
        self.assertEqual(len(report["unscheduled"]),3)
        with self.assertRaisesRegex(ValueError,"previous"):
            self.run_fake(exhausted)
        self.config["reconciled_stop_hashes"] = [report["rows"][0]["key"]]
        self.assertEqual(self.run_fake(lambda _:completed())["tokens"]["input_tokens"],30)

    def test_unverified_model_quarantined(self):
        report = self.run_fake(lambda _:completed(None),1)
        self.assertEqual(report["rows"][0]["status"],"unverified_model")
        self.assertFalse((self.root/"student").exists())
        self.assertEqual(completed("other")[0]["status"],"model_mismatch")

    def test_auth_and_approval_blocks(self):
        for key in ("subscription_only","dataset_terms_clearance","included_usage_only_control"):
            with self.assertRaises(ValueError):
                native.authorize(dict(self.config,**{key:False}))
        with patch.object(native.subprocess,"run") as run:
            run.side_effect = [CompletedProcess([],0,s,"") for s in
                               (native.VERSION,"Logged in using ChatGPT",'{"models":[]}')]
            with self.assertRaisesRegex(ValueError,"absent"):
                native.run(self.jobs,self.config,3,self.root)
            self.assertEqual(run.call_count,3)
        self.assertFalse(list(self.root.glob("*.json")))

    def test_reconstruction_executable_and_preflight(self):
        binary = str(Path.home()/".local/opt/codex-0.177.3/bin/codex")
        self.assertEqual(native.command()[:2], [binary, "exec"])
        self.assertEqual(native.spec(self.jobs[0]["body"])["version"], "codex-cli 0.177.3")
        catalog = {"models":[{"slug":g.MODEL,"visibility":"list",
                              "supported_reasoning_levels":[{"effort":"medium"}]}]}
        with patch.object(native.subprocess, "run") as run:
            run.side_effect = [CompletedProcess([],0,s,"") for s in
                               ("codex-cli 0.177.3","Logged in using ChatGPT",json.dumps(catalog))]
            native.preflight()
            self.assertEqual([c.args[0] for c in run.call_args_list],
                             [[binary,"--version"],[binary,"login","status"],[binary,"debug","models"]])

    def test_teacher_version_or_missing_binary_never_falls_back(self):
        with patch.object(native.subprocess,"run") as run:
            run.return_value = CompletedProcess([],0,"codex-cli 0.167.0","")
            with self.assertRaisesRegex(ValueError,"0.177.3"):
                native.preflight()
            run.assert_called_once()
            run.reset_mock()
            run.side_effect = FileNotFoundError()
            with self.assertRaises(FileNotFoundError):
                native.preflight()
            run.assert_called_once()

    def test_hidden_or_wrong_effort_is_unavailable(self):
        for visibility, effort in (("hide","medium"),("list","high")):
            catalog = {"models":[{"slug":g.MODEL,"visibility":visibility,
                                  "supported_reasoning_levels":[{"effort":effort}]}]}
            with patch.object(native.subprocess,"run") as run:
                run.side_effect = [CompletedProcess([],0,s,"") for s in
                                   (native.VERSION,"Logged in using ChatGPT",json.dumps(catalog))]
                with self.assertRaisesRegex(ValueError,"absent"):
                    native.preflight()

    def test_fresh_process_and_preview(self):
        dirs = []
        def simulated(args,**kwargs):
            root = Path(kwargs["cwd"])
            dirs.append(root)
            self.assertEqual([p.name for p in root.iterdir()],["schema.json"])
            self.assertEqual(kwargs["input"],(self.root/"000294.stdin.txt").read_text())
            self.assertEqual((root/"schema.json").read_bytes(),(self.root/"000294.schema.json").read_bytes())
            self.assertNotIn("OPENAI_API_KEY",kwargs["env"])
            self.assertNotIn("CODEX_API_KEY",kwargs["env"])
            self.assertEqual(args[0],native.EXECUTABLE)
            self.assertIn("--ephemeral",args)
            self.assertIn('forced_login_method="chatgpt"',args)
            self.assertNotIn("resume",args)
            self.assertEqual(args[args.index("--model")+1],g.MODEL)
            return CompletedProcess([],1,"","rate limit")
        pilot = self.jobs[1]
        preview.render_native(pilot,self.root)
        with patch.dict(os.environ,OPENAI_API_KEY="dummy",CODEX_API_KEY="dummy"), \
                patch.object(native.subprocess,"run",side_effect=simulated):
            for _ in range(2):
                self.assertEqual(native.invoke(pilot)[0]["status"],"limit_exhausted")
        self.assertNotEqual(*dirs)
        self.assertFalse(any(d.exists() for d in dirs))

    def test_malformed_usage_and_rejected_output(self):
        event = '{"type":"turn.completed","usage":{"input_tokens":1,"output_tokens":3,"cached_input_tokens":2}}'
        self.assertEqual(native.parse(CompletedProcess([],0,event,""),"{}")[0]["status"],"incomplete")
        report = self.run_fake(lambda _:completed(decision="hold"))
        self.assertEqual(report["rows"][0]["status"],"review_required")
        self.assertFalse((self.root/"student").exists())

    def test_tamper_and_no_http_fallback(self):
        self.jobs[0]["body"]["reasoning_effort"] = "low"
        with patch.object(g,"request") as api, self.assertRaises(ValueError):
            self.run_fake(lambda _:completed())
        api.assert_not_called()
