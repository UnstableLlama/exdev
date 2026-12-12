"""Rank parent-only context and isolate optional, explicitly approved commentary."""
import json
import re
from collections import Counter

from reconstruction.archive import digest, require


def select_context(tree, graph, paths, patch, sources):
    lines = patch.splitlines()
    churn = sum(l.startswith(("+","-")) and not l.startswith(("+++","---")) for l in lines)
    hunks = sum(l.startswith("@@ ") for l in lines)
    score = churn + 8*(len(paths)-1) + 3*max(0,hunks-1)
    tier, path_limit, edge_limit = (("small",16,28) if score <= 10 else
                                    ("medium",40,72) if score <= 65 else ("large",96,160))
    files = {n["qn"]:n["file"] for n in graph["nodes"] if n["file"] in tree}
    focus = set(paths) | set(sources)
    terms = set(re.findall(r"[A-Za-z_]\w{3,}", patch.lower()))
    weights = Counter()
    edges = []
    for edge in graph["edges"]:
        left, kind, right = edge
        ends = {files.get(left),files.get(right)} - {None}
        if not ends.intersection(focus):
            continue
        overlap = len(terms.intersection(re.findall(r"\w+", (left+" "+right).lower())))
        value = 4*bool(ends.intersection(paths)) + 3*(kind in ("CALLS","IMPORTS","INHERITS")) + overlap
        value += 3*(len(ends) > 1)
        edges.append((-value,edge))
        for path in ends:
            weights[path] += value
    selected = sorted(tree, key=lambda p:(p not in focus, -weights[p],
                      -len(terms.intersection(re.findall(r"\w+",p.lower()))), p))
    selected = selected[:max(path_limit,len(focus))]
    chosen = [e for _,e in sorted(edges) if all(files.get(k) in selected
                                               for k in (e[0],e[2]))][:edge_limit]
    return selected, chosen, dict(tier=tier, churn=churn, hunks=hunks, eligible_edges=len(edges),
                                  paths=len(selected), edges=len(chosen))


def enrichment(row, raw, review_raw, permit):
    """Only the reviewed summary can enter the author context. No implicit rights."""
    require(digest(review_raw) == row["review_sha256"], "review hash")
    review, draft = json.loads(review_raw), json.loads(raw)
    require(draft["sha"] == row["target"], "draft identity")
    require(review["status"] == "approved" and review["approval_kind"] == "reviewed"
            and review["sha"] == row["target"], "review")
    require(digest(raw) == row["artifacts"]["draft.json"] == review["approved_artifacts"]["draft.json"],
            "draft hash")
    provenance = summary_provenance(row, review)
    require(isinstance(draft["annotation"]["summary"], str) and draft["annotation"]["summary"].strip(),
            "empty or invalid summary")
    require(permit.get("provenance") == provenance and permit.get("provider") == "OpenAI"
            and permit.get("purpose") == "stage_a_author_only" and permit.get("approved") is True
            and isinstance(permit.get("decision_id"),str) and permit["decision_id"].strip(), "export permission")
    return dict(summary=draft["annotation"]["summary"], provenance=provenance, decision_id=permit["decision_id"])


def summary_provenance(row, review):
    return dict(target=row["target"], run=row["selected"], model=row["model"],
                      reviewer=row["reviewed_by"], reviewed_at=review["reviewed_at"],
                      draft_sha256=row["artifacts"]["draft.json"], review_sha256=row["review_sha256"],
                      packet_sha256=row["packet"], field="annotation.summary")
