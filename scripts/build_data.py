#!/usr/bin/env python3
"""Build Apple Silicon status table for every Bioconda package.

Reads bioconda repodata for each platform and writes site/data.json.

Status per package (based on the newest version available anywhere):
  native   - newest version has an osx-arm64 build
  noarch   - newest version is noarch (platform-independent, runs on Apple Silicon
             as long as its dependencies do)
  blocked  - noarch, but a dependency has no osx-arm64 or noarch build in
             either bioconda or conda-forge
  lagging  - an osx-arm64 build exists, but only for an older version
  rosetta  - only osx-64 (Intel) builds; runs under Rosetta 2
  linux    - Linux only; use Docker or a Linux VM on a Mac
"""
import bz2
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PLATFORMS = ["osx-arm64", "osx-64", "linux-64", "linux-aarch64", "noarch"]
URL = "https://conda.anaconda.org/{}/{}/repodata.json.bz2"


def vkey(v):
    """Rough version sort key good enough for picking the newest version."""
    parts = []
    for p in v.replace("-", ".").replace("_", ".").split("."):
        num = "".join(c for c in p if c.isdigit())
        rest = p[len(num):] if p.startswith(num) else p
        parts.append((int(num) if num and p.startswith(num) else -1, rest))
    return parts


def load(platform, cache_dir, channel="bioconda"):
    path = Path(cache_dir) / f"{channel}-{platform}.json.bz2"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL.format(channel, platform), path)
    data = json.loads(bz2.decompress(path.read_bytes()))
    pkgs = {**data.get("packages", {}), **data.get("packages.conda", {})}
    versions, deps = {}, {}
    for rec in pkgs.values():
        n, v = rec["name"], rec["version"]
        versions.setdefault(n, set()).add(v)
        deps.setdefault((n, v), set()).update(
            d.split()[0] for d in rec.get("depends", []))
    return versions, deps


def newest(vs):
    return max(vs, key=vkey) if vs else None


def main(cache_dir="data", out="site/data.json"):
    loaded = {p: load(p, cache_dir) for p in PLATFORMS}
    per = {p: loaded[p][0] for p in PLATFORMS}
    noarch_deps = loaded["noarch"][1]
    # names installable on Apple Silicon from either channel
    arm_ok = set(per["osx-arm64"]) | set(per["noarch"])
    for p in ("osx-arm64", "noarch"):
        arm_ok |= set(load(p, cache_dir, "conda-forge")[0])
    del loaded
    names = sorted(set().union(*[set(v) for v in per.values()]))
    rows = []
    for n in names:
        latest = {p: newest(per[p].get(n, set())) for p in PLATFORMS}
        overall = newest({v for v in latest.values() if v})
        arm = latest["osx-arm64"]
        if latest["noarch"] and latest["noarch"] == overall:
            status = "noarch"
        elif arm and arm == overall:
            status = "native"
        elif arm:
            status = "lagging"
        elif latest["osx-64"]:
            status = "rosetta"
        else:
            status = "linux"
        blockers = []
        if status == "noarch":
            for d in sorted(noarch_deps.get((n, latest["noarch"]), ())):
                if d.startswith("__") or d in arm_ok:
                    continue
                blockers.append(d)
            if blockers:
                status = "blocked"
        rows.append({
            "n": n,
            "s": status,
            "v": overall,
            "arm": arm,
            "x86mac": latest["osx-64"],
            "aarch64": latest["linux-aarch64"],
            **({"b": blockers} if blockers else {}),
        })
    counts = {}
    for r in rows:
        counts[r["s"]] = counts.get(r["s"], 0) + 1
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "channel": "bioconda",
        "total": len(rows),
        "counts": counts,
        "packages": rows,
    }, separators=(",", ":")))
    print(json.dumps({"total": len(rows), "counts": counts}))


if __name__ == "__main__":
    main(*sys.argv[1:])
