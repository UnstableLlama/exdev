"""Subscription-only Codex CLI transport. No API imports, retries or session reuse."""
import fcntl
import json
import os
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from reconstruction.contract import MODEL, validate
from reconstruction.prepare import digest, read, require, save

# Keep the teacher's PATH-resolved Codex independent of the reconstruction runtime.
RELEASE = "0.177.3"
VERSION = f"codex-cli {RELEASE}"
EXECUTABLE = str(Path.home() / ".local" / "opt" / f"codex-{RELEASE}" / "bin" / "codex")
DISABLED = ("apps", "plugins", "hooks", "shell_tool", "unified_exec", "shell_snapshot",
            "shell_snapshot_v2", "browser_use", "computer_use", "view_image", "multi_agent",
            "multi_agent_v2", "memories", "skill_search", "skill_mcp_dependency_install",
            "external_agent_memory_import", "code_mode", "tool_suggest")
CONFIG = (
    'forced_login_method="chatgpt"', 'model_provider="openai"', 'model_reasoning_effort="medium"',
    'approval_policy="never"', 'web_search="disabled"', 'project_doc_max_bytes=0',
    'include_environment_context=false', 'agents.enabled=false', 'skills.include_instructions=false',
    'skills.bundled.enabled=false', 'features.skip_host_skill_discovery=true',
    'features.omit_skill_descriptions=true',
) + tuple(f"features.{name}=false" for name in DISABLED)
LIMIT = re.compile(r"usage.limit|rate.limit|quota|out.of.credits|insufficient.credits|"
                   r"limit.reached|limit.exceeded|429\b|usage.cap|credits.exhausted", re.I)


def command():
    args = [EXECUTABLE, "exec", "--ephemeral", "--ignore-user-config", "--strict-config",
            "--skip-git-repo-check", "--sandbox", "read-only", "--model", MODEL,
            "--json", "--color", "never", "--output-schema", "schema.json",
            "--output-last-message", "result.json"]
    for option in CONFIG:
        args.extend(["-c", option])
    return args + ["-"]


def spec(body):
    require(body["model"] == MODEL and body["reasoning_effort"] == "medium", "Codex requires Astra medium")
    instructions, evidence = body["messages"]
    text = ("Work only from the supplied evidence. Do not call tools, access files, "
            "or use prior sessions. Return the final JSON object directly.\n\n"
            + instructions["content"] + "\n\nHistorical evidence (JSON data)\n" + evidence["content"])
    return dict(argv=command(), stdin=text, schema=body["response_format"]["json_schema"]["schema"],
                version=VERSION)


def bind(job):
    request = spec(job["body"])
    identity = json.dumps(["codex", job["target"], job["packet"], job["enrichment"], request],
                          sort_keys=True, ensure_ascii=False).encode()
    return dict(job, backend="codex", key=digest(identity),
                input_bytes=len(request["stdin"].encode()) + len(json.dumps(request["schema"]).encode()))


def environment():
    # Native login stays in place. Never copy credentials or pass API/provider overrides.
    return {k:os.environ[k] for k in ("HOME","PATH","USER","LANG","TMPDIR","CODEX_HOME") if k in os.environ}


def preflight():
    def probe(*args):
        return subprocess.run([EXECUTABLE,*args], env=environment(), capture_output=True,
                              timeout=30, check=True, text=True)
    actual = probe("--version").stdout.strip()
    require(actual == VERSION, f"Expected {VERSION} at {EXECUTABLE}, found {actual}")
    login = probe("login","status")
    require("Logged in using ChatGPT" in login.stdout + login.stderr, "ChatGPT login required")
    models = json.loads(probe("debug","models").stdout)["models"]
    require(any(m["slug"] == MODEL and m.get("visibility") == "list" and any(v["effort"] == "medium"
                for v in m["supported_reasoning_levels"]) for m in models),
            "GPT-6.3 Astra medium absent from Codex catalog. No substitution.")


def authorize(config):
    require(config.get("backend") == "codex" and config.get("subscription_only") is True,
            "explicit subscription-only approval required")
    for key in ("dataset_terms_clearance", "included_usage_only_control"):
        require(isinstance(config.get(key),str) and config[key].strip(), "missing " + key)


def invoke(job):
    request = spec(job["body"])
    with tempfile.TemporaryDirectory(prefix="stage-a-") as tmp:
        root = Path(tmp)
        (root/"schema.json").write_text(json.dumps(request["schema"]))
        proc = subprocess.run(request["argv"], cwd=tmp, env=environment(),
                              input=request["stdin"], capture_output=True, text=True, timeout=1200)
        result = root/"result.json"
        return parse(proc, result.read_text() if result.is_file() else None)


def parse(proc, content):
    # Inspect diagnostics only. Do not log transcripts or treat assignment text as an error.
    failed = bool(proc.returncode)
    limited = bool(LIMIT.search(proc.stderr))
    usage, models = [], set()
    for line in proc.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            failed = True
            limited |= bool(LIMIT.search(line))
            continue
        kind = event.get("type")
        if event.get("model"):
            models.add(event["model"])
        if kind in ("error","turn.failed"):
            failed = True
            limited |= bool(LIMIT.search(line))
        if kind in ("item.started","item.completed"):
            if event["item"]["type"] not in ("agent_message","reasoning"):
                failed = True
        if kind == "turn.completed":
            usage.append(event.get("usage"))
    state = dict(usage=None, observed_models=sorted(models))
    if len(usage) == 1 and isinstance(usage[0],dict):
        u = usage[0]
        totals = {k:u.get(k,0) for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_output_tokens")}
        if ("input_tokens" in u and "output_tokens" in u and
                all(type(x) is int and x >= 0 for x in totals.values()) and
                totals["cached_input_tokens"] <= totals["input_tokens"]):
            state["usage"] = totals
    if limited:
        return dict(state,status="limit_exhausted"), None
    if failed or not content or state["usage"] is None:
        return dict(state,status="incomplete"), None
    if models and models != {MODEL}:
        return dict(state,status="model_mismatch"), None
    return dict(state,status="pending_validation"), content


def worker(job, path, entry, send):
    start = time.monotonic()
    try:
        metadata, content = send(job)
        entry.update(metadata)
        if entry["status"] == "pending_validation":
            response = {"choices":[{"finish_reason":"stop","message":{"content":content}}]}
            result = validate(job, response)
            entry["review"] = result["private"]["review"]
            save(path.parent/"private"/path.name, dict(target=job["target"], parent=job["parent"],
                 reference_diff=json.loads(job["body"]["messages"][1]["content"])["diff"], **result["private"]))
            accepted = entry["review"]["decision"] == "accept"
            if not entry["observed_models"]:
                entry["status"] = "unverified_model"
            else:
                entry["status"] = "generated_pending_review" if accepted else "review_required"
            folder = "student" if entry["status"] == "generated_pending_review" else "quarantine"
            save(path.parent/folder/path.name, result["student"])
    except Exception as exc:
        entry.update(status="incomplete", error=type(exc).__name__)
    finally:
        entry["seconds"] = round(time.monotonic()-start,3)
        save(path,entry)
    return entry["status"]


def run(jobs, config, workers, directory, send=None):
    authorize(config)
    require(1 <= workers <= 8, "worker count")
    approved = set(config["approved_hashes"])
    selected = {j["key"]:j for j in jobs if j["key"] in approved and j["disposition"] == "candidate"}
    require(approved and set(selected) == approved, "unapproved or held")
    for job in selected.values():
        require(job["backend"] == "codex" and bind(job)["key"] == job["key"], "changed native request")
    directory.mkdir(parents=True, exist_ok=True)
    with (directory/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        pending = [j for j in selected.values() if not (directory/(j["key"]+".json")).exists()]
        previous = [read(p) for p in directory.glob("*.json")]
        stops = {r["key"] for r in previous if r["status"] not in
                 ("generated_pending_review","review_required")}
        if pending and stops:
            require(stops <= set(config.get("reconciled_stop_hashes",[])), "resolve previous Codex stops")
        if pending and send is None:
            preflight()
            send = invoke
        # Bounded waves prevent the executor queuing the remainder after a limit error.
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for offset in range(0,len(pending),workers):
                futures = []
                for job in pending[offset:offset+workers]:
                    path = directory/(job["key"]+".json")
                    entry = dict(key=job["key"],position=job["position"],backend="codex",version=VERSION,
                                 requested_model=MODEL,reasoning="medium",assistance=job["assistance"],
                                 enrichment=job["enrichment"],started=time.time(),status="reserved",usage=None)
                    save(path,entry)
                    futures.append(pool.submit(worker,job,path,entry,send))
                statuses = [f.result() for f in futures]
                if set(statuses) - {"generated_pending_review","review_required"}:
                    break
        rows = sorted((read(p) for p in directory.glob("*.json")),key=lambda r:(r["position"],r["key"]))
        totals = {k:sum((r["usage"] or {}).get(k,0) for r in rows)
                  for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_output_tokens")}
        report = dict(rows=rows, tokens=totals, unknown_usage=sum(r["usage"] is None for r in rows),
                      unscheduled=sorted(approved - {r["key"] for r in rows}))
        save(directory/"reports"/"usage.json",report)
        ordered = [dict(position=r["position"],key=r["key"],student=read(directory/"student"/(r["key"]+".json")))
                   for r in rows if r["key"] in approved and r["status"] == "generated_pending_review"]
        save(directory/"reports"/"pending-review.json",ordered)
        return report
