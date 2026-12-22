"""Check why the results differ, using reproduction.json from reproduce.py.

1. For each changed default, set the old default explicitly on the new version.
   Getting the old result back shows that the default caused the difference.
2. Run each old version with every warning filter on, to find warnings that
   Python hides by default.

Run from the repository root:
    uv run --no-project --with pyyaml python docs/research/scripts/check_attribution.py
"""

import json
import pathlib
import subprocess
import sys
import tempfile

import yaml

from reproduce import CHILD, RESEARCH, run_version, same

# Case id: (text in the snippet, replacement that sets the old default).
OLD_DEFAULTS = {
    "pd-groupby-observed": ('groupby("key")', 'groupby("key", observed=False)'),
    "pd-get-dummies-bool": ('"b"]))', '"b"]), dtype="uint8")'),
    "np-genfromtxt-str": ("dtype=None)", 'dtype=None, encoding="bytes")'),
    "sk-kmeans-n-init": ("random_state=0).fit", "random_state=0, n_init=10).fit"),
    "sk-hgb-categorical-default": ("max_leaf_nodes=2)", "max_leaf_nodes=2, categorical_features=None)"),
    "sk-log-loss-eps": ("[1.0, 0.0])", "[1.0, 0.0], eps=1e-15)"),
}


def main():
    cases = yaml.safe_load((RESEARCH / "cases.yaml").read_text())["cases"]
    recorded = {c["id"]: c for c in json.loads((RESEARCH / "reproduction.json").read_text())["cases"]}
    built, failed = {}, 0
    with tempfile.TemporaryDirectory() as folder:
        root = pathlib.Path(folder)
        for case in cases:
            if case["id"] not in OLD_DEFAULTS:
                continue
            before, after = OLD_DEFAULTS[case["id"]]
            if case["code"].count(before) != 1:
                raise ValueError(f"{case['id']}: expected {before!r} exactly once")
            edited = {**case, "code": case["code"].replace(before, after)}
            run = run_version(edited, case["new"], root, built)
            restored = "result" in run and same(run["result"], recorded[case["id"]]["old"]["result"])
            failed += not restored
            print("restored    " if restored else "NOT RESTORED", case["id"], flush=True)

        for case in cases:
            if case["id"] not in recorded:
                continue
            old = recorded[case["id"]]["old"]
            run_version(case, case["old"], root, built)
            python = built[(case["python"], f"{case['library']}=={case['old']}", *case["extra"])][0]
            done = subprocess.run(
                [python, "-W", "always", "-c", CHILD], input=case["code"], text=True, capture_output=True, check=True
            )
            found = json.loads(done.stdout.split("@@", 1)[1])["warnings"]
            shown = {w["message"] for w in old["warnings"]}
            for warning in found:
                if warning["message"] not in shown:
                    print("hidden warning", case["id"], warning["category"], warning["message"], flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
