"""Re-run the reachability check for every source in sources.yaml.

Prints a status for each source. It doesn't edit the YAML: update `access` and
`last_checked` by hand after reviewing the results.

Usage:  python scripts/check_sources.py [--priority 1]
"""
from __future__ import annotations

import argparse
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
UA = "WhyshutBot/0.1 (student project; checks public notice pages twice a day)"


def status(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return f"ok {r.status}"
    except urllib.error.HTTPError as e:
        return "blocked_403" if e.code == 403 else f"http_{e.code}"
    except Exception as e:  # timeouts, DNS, TLS
        return f"timeout ({type(e).__name__})"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--priority", type=int, help="only check this priority")
    args = ap.parse_args()
    sources = yaml.safe_load((ROOT / "sources" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    for s in sources:
        if args.priority and s["priority"] != args.priority:
            continue
        print(f"{s['id']:<28} {s['access']:<12} -> {status(s['url'])}")


if __name__ == "__main__":
    main()
