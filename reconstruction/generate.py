"""Offline by default. Only explicitly approved request hashes may use the network."""
import argparse
import fcntl
import http.client
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re

from reconstruction.prepare import ROOT, POSITIONS, REASONS, digest, read, require, save

from reconstruction import native
from reconstruction.context import enrichment
from reconstruction.contract import MODEL, EFFORTS, LEVELS, prompt, schema, validate

OUTPUT = 8000
ENDPOINT = "https://api.openai.com/v1/chat/completions"


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def options(parser):
    parser.add_argument("--backend", choices=("codex","api"), default="codex")
    parser.add_argument("--model", choices=[MODEL], default=MODEL)
    parser.add_argument("--assistance", choices=LEVELS, default="directed")
    parser.add_argument("--reasoning", choices=EFFORTS, default="medium")
    parser.add_argument("--encyclopedia-permits", type=Path)


def plan(model=MODEL, assistance="directed", reasoning="medium", permits=None):
    require(model == MODEL and reasoning in EFFORTS and assistance in LEVELS, "unsupported request")
    permissions = None
    if permits is not None:
        permissions = read(permits)
        require(isinstance(permissions,dict), "invalid permits")
        require(set(permissions) == {str(n) for n in POSITIONS}, "incomplete enrichment permissions")
    audit = read(ROOT/"audit.json")
    require(tuple(r["position"] for r in audit["rows"]) == POSITIONS, "pilot order")
    for row in audit["rows"]:
        n = row["position"]
        raw = (ROOT/"author"/f"{n:06}.json").read_bytes()
        require(digest(raw) == row["author_sha256"], "changed evidence")
        provenance = None
        if permissions is not None:
            run = ROOT/"snapshot"/row["selected"]
            item = enrichment(row, (run/"draft.json").read_bytes(), (run/"review.json").read_bytes(),
                              permissions[str(n)])
            data = json.loads(raw)
            data["reviewed_summary"] = item.pop("summary")
            provenance = item
            raw = (json.dumps(data,indent=2,ensure_ascii=False,sort_keys=True)+"\n").encode()
        body = dict(model=model, reasoning_effort=reasoning, max_completion_tokens=OUTPUT, store=False,
                    response_format=dict(type="json_schema", json_schema={
                        "name":"stage_a_v2","strict":True,"schema":schema(assistance)}),
                    messages=[dict(role="system", content=prompt(assistance)), dict(role="user", content=raw.decode())])
        key = digest(encode([ENDPOINT, row["target"], row["packet"], provenance, body]))
        yield dict(packet=row["packet"], position=n, assistance=assistance, enrichment=provenance, key=key, disposition=REASONS[n][0], body=body,
                   target=row["target"], parent=row["parent"], input_bytes=len(encode(body)))


def selected_jobs(args):
    jobs = list(plan(args.model,args.assistance,args.reasoning,args.encyclopedia_permits))
    if args.position is not None:
        jobs = [j for j in jobs if j["position"] == args.position]
    if args.backend == "codex":
        return [native.bind(j) for j in jobs]
    return [dict(j,backend="api") for j in jobs]


def request(body):
    require(body["model"] == MODEL, "model substitution")
    conn = http.client.HTTPSConnection("api.openai.com", timeout=180)
    try:
        conn.request("POST", "/v1/chat/completions", encode(body),
                     {"Content-Type":"application/json", "Authorization":"Bearer "+os.environ["OPENAI_API_KEY"]})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return json.loads(response.read())
    finally:
        conn.close()


def process(job, path, entry, send):
    start = time.monotonic()
    try:
        response = send(job["body"])
        usage = response["usage"]
        tokens = [usage["prompt_tokens"], usage["completion_tokens"]]
        require(all(type(v) is int and v >= 0 for v in tokens), "usage")
        # Integer USD per million tokens expressed in thousandths (nanodollars/token).
        cost = sum(t*r for t,r in zip(tokens,entry["rates"]))
        entry.update(usage=usage, cost_nusd=cost, response_id=response.get("id"),
                     actual_model=response.get("model"), status="review_required")
        require(cost <= entry["reserved_nusd"], "reservation exceeded")
        require(re.fullmatch(re.escape(MODEL) + r"(-20\d{2}-\d{2}-\d{2})?", response.get("model", "")),
                "unexpected response model")
        result = validate(job, response)
        entry["review"] = result["private"]["review"]
        save(path.parent/"private"/path.name, dict(target=job["target"], parent=job["parent"],
             reference_diff=json.loads(job["body"]["messages"][1]["content"])["diff"], **result["private"]))
        if entry["review"]["decision"] != "accept":
            save(path.parent/"quarantine"/path.name, result["student"])
            return
        save(path.parent/"student"/path.name, result["student"])
        entry["status"] = "generated_pending_review"
    except Exception as exc:
        entry["error"] = type(exc).__name__
        if entry["status"] == "reserved":
            entry["status"] = "unknown_charge"
    finally:
        entry["seconds"] = round(time.monotonic()-start, 3)
        save(path, entry)


def reserve_cost(job, rates):
    # Upper planning allowance for byte-based tokenization and message framing.
    return (job["input_bytes"] + 1024) * rates[0] + OUTPUT * rates[1]


def run(jobs, config, workers, directory, send=request):
    rates = config["rates_nusd_per_token"]
    cap = config["cap_nusd"]
    require(len(rates) == 2 and all(type(v) is int and v > 0 for v in [*rates, cap]), "positive rates and cap")
    require(1 <= workers <= 8, "worker count")
    approved = set(config["approved_hashes"])
    require(approved and approved <= {j["key"] for j in jobs if j["disposition"] == "candidate"}, "unapproved or held")
    directory.mkdir(parents=True, exist_ok=True)
    with (directory/".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        past = [read(p) for p in directory.glob("*.json")]
        spent = sum(r.get("cost_nusd", r["reserved_nusd"]) for r in past)
        pending = []
        for j in jobs:
            path = directory/(j["key"]+".json")
            if j["key"] not in approved or path.exists():
                continue
            reserve = reserve_cost(j, rates)
            spent += reserve
            require(spent <= cap, "batch exceeds budget")
            entry = dict(key=j["key"], position=j["position"], model=j["body"]["model"],
                         assistance=j["assistance"], enrichment=j.get("enrichment"),
                         reasoning=j["body"]["reasoning_effort"],
                         rates=rates, reserved_nusd=reserve, status="reserved", started=time.time())
            pending.append((j,path,entry))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = []
            for job,path,entry in pending:
                save(path, entry)
                futures.append(pool.submit(process,job,path,entry,send))
            for future in futures:
                future.result()
        rows = sorted((read(p) for p in directory.glob("*.json")), key=lambda r:r["position"])
        summary = dict(known_nusd=sum(r.get("cost_nusd",0) for r in rows),
                       outstanding_nusd=sum(r["reserved_nusd"] for r in rows if "cost_nusd" not in r), rows=rows)
        save(directory/"reports"/"usage.json", summary)
        return summary


def main():
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--live", type=Path, metavar="APPROVAL_JSON")
    options(p)
    p.add_argument("--estimate-rates", nargs=2, type=int, metavar=("INPUT_NUSD", "OUTPUT_NUSD"))
    p.add_argument("--position", type=int, choices=POSITIONS)
    p.add_argument("--workers", type=int, default=3)
    args = p.parse_args()
    jobs = selected_jobs(args)
    require(1 <= args.workers <= 8, "worker count")
    if not args.live:
        rows = [{k:v for k,v in j.items() if k!="body"} for j in jobs]
        if args.backend == "codex":
            require(not args.estimate_rates, "no API rates for ChatGPT")
            save(ROOT/"codex-dry-run.json",dict(backend="codex",requests_sent=0,rows=rows,
                 workers=args.workers,model=MODEL,reasoning="medium",assistance=args.assistance))
            for row in rows:
                print(row["position"],row["disposition"],row["input_bytes"],row["key"][:12])
            return
        if args.estimate_rates:
            require(min(args.estimate_rates) > 0, "rates must be positive")
            for row in rows:
                row["reservation_nusd"] = reserve_cost(row, args.estimate_rates)
        save(ROOT/"dry-run.json", dict(requests_sent=0, cost_nusd=0, rows=rows, model=args.model,
                                       estimate_rates=args.estimate_rates,
                                       endpoint=ENDPOINT, output_limit=OUTPUT, reasoning=args.reasoning, prompt=prompt(args.assistance)))
        for row in rows:
            print(row["position"],row["disposition"],row["input_bytes"],row["key"][:12])
        return
    config = read(args.live)
    if args.encyclopedia_permits is not None:
        require(config.get("encyclopedia_permits_sha256") == digest(args.encyclopedia_permits.read_bytes()),
                "enrichment release missing")
    require(config.get("backend") == args.backend, "backend approval mismatch")
    require(config["audit_sha256"] == digest((ROOT/"audit.json").read_bytes()), "audit changed")
    require(all(config.get(k) is True for k in ("terms_verified","mechanical_export_approved",
            "defect_and_split_review_complete")), "approval incomplete")
    if args.backend == "codex":
        summary = native.run(jobs,config,args.workers,ROOT/"codex-runs")
        print(summary["tokens"], "unknown usage", summary["unknown_usage"])
        if summary["unscheduled"] or any(r["status"] != "generated_pending_review"
                for r in summary["rows"] if r["key"] in config["approved_hashes"]):
            raise SystemExit("Stopped. Inspect private Codex checkpoints before continuing.")
        return
    require(config.get("astra_access_verified") is True, "verify project access to Astra")
    require(os.getenv("OPENAI_API_KEY"), "model and API key required")
    require(config.get("authorize_spend") is True and config.get("billing_verified") is True,
            "paid API approval incomplete")
    rates = config["rates_nusd_per_token"]
    require(rates[0] >= 8000 and rates[1] >= 40000, "below Standard rates")
    require(all(j["input_bytes"] + 1024 <= 272000 for j in jobs), "review long-context pricing")
    summary = run(jobs, config, args.workers, ROOT/"charges")
    print(summary["known_nusd"], "known nUSD,", summary["outstanding_nusd"], "unresolved nUSD")
    if any(r["status"] != "generated_pending_review" for r in summary["rows"]):
        raise SystemExit("Review charge records before any retries")


if __name__ == "__main__":
    main()
