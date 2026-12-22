"""Run each selected case on its old and new version and record the results.

Run from the repository root:
    uv run --no-project --with pyyaml python docs/research/scripts/reproduce.py

Pass case ids to run only those. Environments are built in a temporary folder.
A case passes if every run finishes, runs agree within each version, and the
two versions differ. Numbers within a relative 1e-9 count as equal.
"""

import datetime
import json
import math
import os
import pathlib
import platform
import subprocess
import sys
import tempfile

import yaml

RESEARCH = pathlib.Path(__file__).parents[1]
RUNS = 5
TOLERANCE = 1e-9

# Runs inside each environment, so it must work on every library version.
CHILD = r'''
import json, sys, warnings

def describe(value):
    kind = type(value).__module__.split(".")[0] + "." + type(value).__name__
    if kind.startswith("pandas.") and hasattr(value, "columns"):
        return {"type": kind, "columns": describe(list(value.columns)),
                "dtypes": [str(d) for d in value.dtypes],
                "index": describe(value.index.tolist()),
                "values": describe(value.values.tolist())}
    if kind.startswith("pandas.") and hasattr(value, "index"):
        return {"type": kind, "name": str(value.name), "dtype": str(value.dtype),
                "index": describe(value.index.tolist()), "values": describe(value.tolist())}
    if kind == "numpy.ndarray":
        return {"type": kind, "dtype": str(value.dtype), "shape": list(value.shape),
                "values": describe(value.tolist())}
    if isinstance(value, (list, tuple)):
        return [describe(item) for item in value]
    if isinstance(value, complex):
        return {"type": kind, "real": value.real, "imag": value.imag}
    if value is None or type(value) in (bool, int, float, str):
        return value
    if isinstance(value, float):
        return {"type": kind, "value": float(value)}
    return {"type": kind, "text": repr(value)}

code = sys.stdin.read()
report = {}
with warnings.catch_warnings(record=True) as caught:
    scope = {"__name__": "__main__"}
    try:
        exec(compile(code, "snippet.py", "exec"), scope)
        report["result"] = describe(scope["result"])
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
report["warnings"] = [
    {"category": w.category.__name__, "message": " ".join(str(w.message).split()),
     "line": w.lineno if w.filename == "snippet.py" else None}
    for w in caught]
print("@@" + json.dumps(report))
'''


def same(left, right):
    if isinstance(left, float) and isinstance(right, float):
        if math.isnan(left) and math.isnan(right):
            return True
        return math.isclose(left, right, rel_tol=TOLERANCE)
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(map(same, left, right))
    return left == right


def uv(*args):
    return subprocess.run(["uv", *args], check=True, text=True, capture_output=True).stdout


def run_version(case, version, root, built):
    wanted = [f"{case['library']}=={version}", *case["extra"]]
    key = (case["python"], *wanted)
    if key not in built:
        folder = root / str(len(built))
        uv("venv", "-q", "--python", case["python"], str(folder))
        python = str(folder / "bin" / "python")
        uv("pip", "install", "-q", "--only-binary", ":all:", "--python", python, *wanted)
        built[key] = python, uv("pip", "freeze", "--python", python).split()
    python, packages = built[key]
    # One thread and a fixed hash seed, so runs don't differ by chance.
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONHASHSEED": "0"}
    env.pop("PYTHONWARNINGS", None)
    runs = []
    for _ in range(RUNS):
        done = subprocess.run(
            [python, "-c", CHILD], input=case["code"], text=True, capture_output=True, env=env, cwd=root
        )
        lines = [line for line in done.stdout.splitlines() if line.startswith("@@")]
        runs.append(json.loads(lines[-1][2:]) if lines else {"error": done.stderr[-500:], "warnings": []})
    stable = all(same(run, runs[0]) for run in runs)
    return {"version": version, "packages": packages, "stable": stable, **runs[0]}


def verdict(old, new):
    for side in (old, new):
        if "error" in side:
            return f"fail: error on {side['version']}"
        if not side["stable"]:
            return f"fail: runs disagree on {side['version']}"
    return "fail: same result" if same(old["result"], new["result"]) else "pass"


def main(only):
    cases = yaml.safe_load((RESEARCH / "cases.yaml").read_text())["cases"]
    cases = [c for c in cases if (c["id"] in only if only else c["status"] == "selected")]
    report = {
        "date": datetime.date.today().isoformat(),
        "system": f"{platform.system()} {platform.release()} {platform.machine()}",
        "runs_per_version": RUNS,
        "cases": [],
    }
    built = {}
    with tempfile.TemporaryDirectory() as folder:
        for case in cases:
            old, new = (run_version(case, case[side], pathlib.Path(folder), built) for side in ("old", "new"))
            outcome = verdict(old, new)
            print(f"{outcome:30} {case['id']}", flush=True)
            report["cases"].append({"id": case["id"], "python": case["python"], "verdict": outcome, "old": old, "new": new})
    if not only:
        (RESEARCH / "reproduction.json").write_text(json.dumps(report, indent=1) + "\n")
    else:
        print(json.dumps([{k: v for k, v in c.items()} for c in report["cases"]], indent=1))
    return 0 if all(c["verdict"] == "pass" for c in report["cases"]) else 1


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
