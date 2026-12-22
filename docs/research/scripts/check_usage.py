"""Check usage.yaml: every quoted line is at its commit, and every pattern changes.

Run from the repository root:
    uv run --no-project --with pyyaml python docs/research/scripts/check_usage.py

Add --quotes to skip the patterns. Files are read from GitHub without logging in.
No code from the listed projects is run: patterns are our own snippets.
"""

import collections
import json
import pathlib
import re
import sys
import tempfile
import urllib.parse
import urllib.request

import yaml

from reproduce import run_version, verdict

RESEARCH = pathlib.Path(__file__).parents[1]


def fetch(usage, path, pages):
    url = f"https://raw.githubusercontent.com/{usage['repo']}/{usage['commit']}/{urllib.parse.quote(path)}"
    if url not in pages:
        with urllib.request.urlopen(url, timeout=60) as response:
            pages[url] = [line.strip() for line in response.read().decode().splitlines()]
    return pages[url]


def check_quotes(usage, pages):
    problems = []
    if usage["status"] not in ("confirmed", "possible"):
        problems.append(f"unknown status {usage['status']}")
    if not re.fullmatch(r"[0-9a-f]{40}", usage["commit"]):
        problems.append("commit must be a full hash")
    source = fetch(usage, usage["path"], pages)
    for number, text in usage["lines"].items():
        if number > len(source) or source[number - 1] != text:
            problems.append(f"line {number} does not match")
    required = usage["requires"]
    if required and required["line"] not in fetch(usage, required["file"], pages):
        problems.append(f"requirement not found in {required['file']}")
    return problems


def main(run_patterns):
    usages = yaml.safe_load((RESEARCH / "usage.yaml").read_text())["usages"]
    cases = yaml.safe_load((RESEARCH / "cases.yaml").read_text())["cases"]
    cases = {case["id"]: case for case in cases if case["status"] == "selected"}
    pages, built, failed, results = {}, {}, 0, []
    for usage in usages:
        problems = check_quotes(usage, pages) if usage["case"] in cases else ["unknown case"]
        failed += bool(problems)
        print("FAIL" if problems else "ok  ", usage["case"], usage["repo"], *problems, sep="  ")

    confirmed = {usage["case"] for usage in usages if usage["status"] == "confirmed"}
    patterns = {usage["case"]: usage["pattern"] for usage in usages if "pattern" in usage}
    if set(patterns) != confirmed:
        print("FAIL each confirmed case needs a pattern:", sorted(confirmed ^ set(patterns)))
        failed += 1
    if run_patterns:
        with tempfile.TemporaryDirectory() as folder:
            for name, code in patterns.items():
                case = {**cases[name], "code": code}
                old, new = (run_version(case, case[s], pathlib.Path(folder), built) for s in ("old", "new"))
                outcome = verdict(old, new)
                failed += outcome != "pass"
                print(f"{outcome:30} {name}", flush=True)
                results.append({"case": name, "verdict": outcome, "old": old, "new": new})
        if not failed:
            (RESEARCH / "usage-patterns.json").write_text(json.dumps(results, indent=1) + "\n")
    print("usages", dict(collections.Counter(usage["status"] for usage in usages)))
    print(f"confirmed cases: {len(confirmed)} of {len(cases)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main("--quotes" not in sys.argv[1:]))
