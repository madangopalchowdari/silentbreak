"""Check cases.yaml: structure, snippets, and that each quote is at its cited lines.

Run from the repository root:
    uv run --no-project --with pyyaml python docs/research/scripts/check_cases.py
"""

import collections
import pathlib
import re
import sys
import urllib.request

import yaml

CASES = pathlib.Path(__file__).parents[1] / "cases.yaml"
URL = re.compile(r"https://github\.com/([^/]+/[^/]+)/blob/([^/]+)/(.+)#L(\d+)-L(\d+)")


def squash(text):
    return " ".join(text.split())


def check(case, pages):
    problems = []
    try:
        compile(case["code"], case["id"], "exec")
    except SyntaxError as error:
        problems.append(f"snippet does not compile: {error}")
    lines = case["code"].splitlines()
    if lines.count(case["flag"]) != 1:
        problems.append("flag must match exactly one snippet line")
    if not re.search(r"^(_, )?result = ", case["code"], re.M):
        problems.append("snippet never sets result")
    if case["old"] == case["new"]:
        problems.append("old and new versions are the same")

    repo, tag, path, first, last = URL.fullmatch(case["source"]["url"]).groups()
    raw = f"https://raw.githubusercontent.com/{repo}/{tag}/{path}"
    if raw not in pages:
        with urllib.request.urlopen(raw, timeout=60) as response:
            pages[raw] = response.read().decode().splitlines()
    cited = "\n".join(pages[raw][int(first) - 1 : int(last)])
    if squash(case["source"]["quote"]) not in squash(cited):
        problems.append(f"quote not found at lines {first}-{last}")
    return problems


def main():
    cases = yaml.safe_load(CASES.read_text())["cases"]
    pages, failed = {}, 0
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        print("FAIL duplicate ids")
        failed += 1
    for case in cases:
        problems = check(case, pages)
        failed += bool(problems)
        print("FAIL" if problems else "ok  ", case["id"], *problems, sep="  ")
    selected = [case for case in cases if case["status"] == "selected"]
    if len(selected) != 20:
        print(f"FAIL expected 20 selected cases, found {len(selected)}")
        failed += 1
    for field in ("library", "kind"):
        print(field, dict(collections.Counter(case[field] for case in selected)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
