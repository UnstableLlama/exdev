"""Verify the December archive before selectively caching private pilot inputs."""
import argparse
import hashlib
import json
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path("data/stage-a")
POSITIONS = (6, 9, 12, 294, 295, 297, 299, 300)
BACKUP = "4f21c73f3072f24fadc01468bd82fde77e19e96674889b68c6c09dcd9780ed22"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def refs(m):
    keys = set(m["shows"].values())
    for commit in m["commits"].values():
        keys.update(x["blob"] for x in commit["tree"].values())
    for graph in m["graphs"].values():
        keys.update(graph.values())
    for entry in m["ancestor_entries"]:
        keys.update([entry["prose_blob"], *entry["chapters"].values()])
    keys.update(x["blob"] for x in m["evidence"])
    for key in ("ancestor_catalog_blob", "ancestor_search_blob"):
        if m.get(key):
            keys.add(m[key])
    require(all(re.fullmatch("[0-9a-f]{64}", k) for k in keys), "invalid blob ID")
    return keys


def verify(source):
    import zstandard
    parts = [source / "full-backup-2026-12-12" /
             f"exdev-walk-2026-12-12.tar.zst.part-a{x}" for x in "abcde"]
    whole = hashlib.sha256()
    for part in parts:
        with part.open("rb") as stream:
            for chunk in iter(lambda: stream.read(4194304), b""):
                whole.update(chunk)
    expected = (source / "full-backup-2026-12-12.sha256.txt").read_text().split()[0]
    require(whole.hexdigest() == expected == BACKUP, "backup checksum")
    archives = sorted((source / "packet-manifests-2026-12-12").glob("manifests-*.tar.zst"))
    require(len(archives) == 52, "archive count")
    members = {}
    wanted = set()
    for path in archives:
        side = json.loads(Path(str(path) + ".sha256.json").read_bytes())
        require(side["archive"] == path.name and digest(path.read_bytes()) == side["archive_sha256"], path)
        got = {}
        with path.open("rb") as src, zstandard.ZstdDecompressor().stream_reader(src) as data, \
                tarfile.open(fileobj=data, mode="r|", bufsize=1048576) as tar:
            for item in tar:
                if not item.isfile():
                    continue
                name = item.name.removeprefix("./")
                require(re.fullmatch(r"\d{6}-\d{3}/manifest.json", name) and name not in members, name)
                raw = tar.extractfile(item).read()
                got[name] = members[name] = digest(raw)
                require(got[name] == side["members"][name], name)
                if int(name[:6]) in POSITIONS:
                    (ROOT / (name[:10] + ".json")).write_bytes(raw)
                    wanted.update(refs(json.loads(raw)))
        require(got == side["members"], path)
    (ROOT / "members.json").write_text(json.dumps(members, indent=2))
    (ROOT / "blobs").mkdir(exist_ok=True)
    positions = "|".join(f"{n:06}" for n in POSITIONS)
    selected = re.compile(rf"\.teacher/runs/commit-({positions})-\d+/[\w.-]+|reports/teacher-walk-001.json|reports/defect-ledger/[\w.-]+\.json")
    with subprocess.Popen(["cat", *parts], stdout=subprocess.PIPE) as proc, \
            zstandard.ZstdDecompressor().stream_reader(proc.stdout) as data, \
            tarfile.open(fileobj=data, mode="r|", bufsize=1048576) as tar:
        for item in tar:
            tar.members.clear()
            if not item.isfile() or not item.name.startswith("exdev/"):
                continue
            name = item.name[6:]
            key = name.split("/")[-1]
            if selected.fullmatch(name):
                path = ROOT / "snapshot" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(tar.extractfile(item).read())
            elif name.startswith(".teacher/") and key in wanted:
                raw = tar.extractfile(item).read()
                require(digest(raw) == key, key)
                (ROOT / "blobs" / key).write_bytes(raw)
                wanted.remove(key)
        while data.read(1048576):
            pass
        require(proc.wait() == 0, "archive read failed")
    require(not wanted, f"{len(wanted)} missing blobs")
    print(len(members), "verified packet manifests")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    ROOT.mkdir(parents=True, exist_ok=True)
    verify(parser.parse_args().source)
