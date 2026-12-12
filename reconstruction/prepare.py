"""Reconcile archived attempts and produce private, chronological Stage A inputs."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

from reconstruction.archive import ROOT, POSITIONS, BACKUP, digest, refs, require
from reconstruction.context import select_context, summary_provenance
from ledger import retrospectives as ledger

PIN = "10e9f2a5f27608a42eb02a982eac62f36e8b5364"
SNAP = ROOT / "snapshot"
TIP = "bd1f519172406a9560bd5c90e61000691bb69a07"
REPO = "https://github.com/turboderp-org/exllamav3"
ISSUE = (REPO + "/issues/2", "9e6ddb16998f9246c0189dde72e5d199aed956ed2d0e1b9700ca434a484b837d")
REASONS = {
    6: ("candidate", "Missing header repair only. Setup blocker remains. Static verification."),
    9: ("candidate", "Relative setup sources repair. Require build probe before native claims."),
    12: ("exclude", "Confirmed proxy-error return mismatch. No derived target approved."),
    294: ("candidate", "Routed gate/up precision only. Fused capacity and return behavior are inherited."),
    295: ("candidate", "FP32 gated products with even length and FP16 destination. Inherited limits unchanged."),
    297: ("hold", "New override integration leaves the requested loader metrics unavailable."),
    299: ("hold", "New exact-key selection uses filenames and the cached trie can miss additions."),
    300: ("candidate", "Template formatting only. Check BOS and stop IDs with a fixture."),
}


# Administrative cross-checks only. These records do not enlarge the evidence allowlist.
REVIEW_RECORDS = {
    294: (("all-expert-fused-shape--r012", 139), ("fused-output-dtype-override--r005", 184)),
    295: (("all-expert-fused-shape--r013", 139), ("fused-output-dtype-override--r006", 184),
          ("activation-odd-tail--r003", 1), ("fp32-mlp-intermediate-contract--r003", 71)),
    297: (("override-load-metrics--r001", 297), ("variant-collection-loader-api--r004", 119),
          ("deferred-bf16-odd-tail--r004", 119)),
    299: (("trie-exact-prefix-uses-filename--r001", 299),
          ("trie-cached-index-after-additions--r001", 299),
          ("override-load-metrics--r002", 297), ("variant-collection-loader-api--r005", 119)),
}


def review_links(n, order):
    links = []
    for suffix, intro in REVIEW_RECORDS.get(n, ()):
        key = "exllamav3-" + suffix
        path = SNAP / "reports/defect-ledger" / (key + ".json")
        record = read(path)
        require(key == record["defect_id"] + "--" + record["revision_id"], key)
        require(record["status"] == "suspected" and record["affected_revisions"]["repository"] == REPO, key)
        require(order[n-1] in record["affected_revisions"]["verified_shas"], key)
        require({(i["repository"], i["sha"]) for i in record["introductions"]} ==
                {(REPO, order[intro-1])}, key)
        links.append(dict(record=key, sha256=digest(path.read_bytes()), introduced_at=intro,
                          status=record["status"], introduced_here=n == intro))
    return links


def git(*args):
    return subprocess.check_output(["git", "--git-dir=" + str(ROOT / "upstream.git"), *args])


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    tmp.replace(path)


def screen(order):
    require(digest(Path(ledger.__file__).read_bytes()) ==
            "1520b92062779bc5885086d50236947ed5ffffd742b0ba2110709d90fe6e1252", "ledger version")
    allowed = {(REPO, sha) for sha in order[:950]} | {ISSUE}
    cutoff = git("show", "-s", "--format=%cI", order[949]).decode().strip()
    records, quarantine = [], []
    for path in sorted((SNAP / "reports/defect-ledger").glob("*.json")):
        record = read(path)
        if not record.get("dependencies"):
            quarantine.append(path.name)
            continue
        if not all(ledger.dependency_identity(d) in allowed for d in record["dependencies"]):
            continue
        for dep in record["dependencies"]:
            dep["available_at"] = dep["available_at"].replace("Z", "+00:00")
        try:
            ledger.validate(record)
        except ValueError:
            quarantine.append(path.name)
            continue
        records.append(record)
    eligible = ledger.eligible_revisions(records, cutoff, allowed)
    save(ROOT / "allowlist.json", sorted(allowed))
    return dict(cutoff=cutoff, policy=PIN + ":docs/defect-retrospectives.md",
                allowlist_sha256=digest((ROOT / "allowlist.json").read_bytes()),
                quarantined=quarantine, eligible=[r["defect_id"] + "--" + r["revision_id"] for r in eligible])


def packet(n, walk, order, members, checked):
    sha = order[n-1]
    attempts = [x for x in walk["runs"] if x["position"] == n]
    current, = [x for x in attempts if x["run"] in walk["approved_entries"]]
    run = SNAP / current["run"]
    audit = []
    for x in attempts:
        path = SNAP / x["run"]
        audit.append(dict(run=x["run"], journal=x["status"], review=read(path/"review.json")["status"],
                          manifest=members[Path(x["packet"]).name + "/manifest.json"]))
    key = Path(current["packet"]).name
    path = ROOT / (key + ".json")
    m, review, prov, draft = read(path), read(run/"review.json"), read(run/"provenance.json"), read(run/"draft.json")
    require(current["status"] == "approved_reviewed" and review["status"] == "approved"
            and review["ancestor_context_approved"] and not review["training_eligible"], key)
    require(digest(path.read_bytes()) == members[key+"/manifest.json"] ==
            review["packet_manifest_sha256"] == prov["packet_manifest_sha256"], key)
    require(set(review["approved_artifacts"]) >= {"draft.json","provenance.json","raw-transcript.json"}, key)
    for name, expected in review["approved_artifacts"].items():
        require(digest((run/name).read_bytes()) == expected, name)
    for name in ("draft.json", "draft.md", "review.json", "provenance.json", "coverage.json",
                 "raw-transcript.json", "status.json"):
        pinned = subprocess.check_output(["git", "show", PIN + ":" + current["run"] + "/" + name])
        require(pinned == (run/name).read_bytes(), name)
    verdicts = {}
    for line in review["review_log"]:
        match = re.search(r"(reviews/verdicts/[\w.-]+\.md).*?sha256 ([a-f0-9]{64})", line)
        if match:
            verdict, checksum = match.groups()
            require(digest(subprocess.check_output(["git","show",PIN+":"+verdict])) == checksum, verdict)
            verdicts[verdict] = checksum
    parent, = git("show", "-s", "--format=%P", sha).decode().split()
    require(sha == current.get("sha",sha) == draft["sha"] == review["sha"] == m["task_sha"], key)
    require([parent] == m["task_parents"] == draft["parent_shas"] and parent == m["base_commit"], key)
    keys = refs(m)
    for k in keys - checked:
        require(digest((ROOT/"blobs"/k).read_bytes()) == k, k)
    checked.update(keys)
    patch = git("diff","--binary","--full-index","--no-ext-diff","--no-textconv",parent,sha,"--")
    message = git("show","-s","--format=%B",sha).decode().rstrip("\n")
    date = git("show","-s","--format=%cI",sha).decode().strip()
    header = f"Commit: {sha}\nParents: {parent}\nDate: {date}\n\n{message}\n\n".encode()
    require(message == m.get("task_commit_message",message) and
            (ROOT/"blobs"/m["shows"][sha]).read_bytes() == header + patch and patch, key)
    paths = git("diff","--no-renames","--name-only",parent,sha).decode().splitlines()
    require(paths == m["task_changed_files"], key)
    tree = m["commits"][parent]["tree"]
    listing = git("ls-tree","-r",parent).decode().splitlines()
    require(len(tree) == len(listing), key)
    for line in listing:
        meta, filename = line.split("\t")
        mode, kind, oid = meta.split()
        raw = (ROOT/"blobs"/tree[filename]["blob"]).read_bytes()
        require(mode == tree[filename]["mode"] and kind == "blob" and
                hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() == oid, filename)
    graph = read(ROOT/"blobs"/m["graphs"][parent]["snapshot"])
    require(graph["sha"] == parent, parent)
    source = {p:(ROOT/"blobs"/tree[p]["blob"]).read_text() for p in paths if p in tree}
    # Supply the implementation behind the precision option, from the parent only.
    if n == 294:
        module = "exllamav3/modules/block_sparse_mlp.py"
        source[module] = (ROOT/"blobs"/tree[module]["blob"]).read_text()
    selected, edges, selection = select_context(tree, graph, paths, patch.decode(), source)
    evidence = dict(message=message, diff=patch.decode(), parent_files=source,
                    parent_paths=selected, parent_edges=edges)
    save(ROOT/"author"/f"{n:06}.json",evidence)
    save(ROOT/"parents"/f"{n:06}.json",tree)
    status, reason = REASONS[n]
    return dict(position=n, split="train", target=sha, parent=parent, paths=paths,
                parent_tree=git("rev-parse",parent+"^{tree}").decode().strip(),
                target_tree=git("rev-parse",sha+"^{tree}").decode().strip(),
                administrative_links=review_links(n, order),
                disposition=status, reason=reason, manifest_has_message="task_commit_message" in m, journal_has_sha="sha" in current, attempts=audit, selected=current["run"],
                verdicts=verdicts, reviewed_by=review["reviewer"], model=prov["model"], artifacts=review["approved_artifacts"],
                review_sha256=digest((run/"review.json").read_bytes()), packet=prov["packet_manifest_sha256"],
                blobs=len(keys), context_selection=selection, findings=[x["id"] for x in draft["annotation"]["findings"]],
                author_sha256=digest((ROOT/"author"/f"{n:06}.json").read_bytes()))


def main():
    walk = read(SNAP/"reports/teacher-walk-001.json")
    order = git("rev-list","--reverse","--topo-order",TIP).decode().split()
    require(walk["history_tip"] == TIP and len(order) == 2264, TIP)
    members = read(ROOT/"members.json")
    checked = set()
    rows = [packet(n,walk,order,members,checked) for n in POSITIONS]
    report = dict(plan=PIN, backup=BACKUP, history=TIP, next_position=walk["next_position"],
                  splits=[[1,950,"train"],[951,1050,"dev"],[1051,1170,"locked"],[1171,2264,"prospective"]],
                  screening=screen(order), manifests=len(members), verified_blobs=len(checked), rows=rows,
                  export=dict(provider=[], student=[], targets=[], redistribution=[]))
    save(ROOT/"audit.json", report)
    # Never overwrite a user's separate approval file.
    template = {}
    for row in rows:
        review = read(SNAP/row["selected"]/"review.json")
        template[str(row["position"])] = dict(
            approved=False, decision_id="", provider="OpenAI", purpose="stage_a_author_only",
            provenance=summary_provenance(row,review))
    save(ROOT/"encyclopedia-disabled.template.json", template)
    print(len(rows), "positions,", len(checked), "distinct verified blobs")


if __name__ == "__main__":
    main()
