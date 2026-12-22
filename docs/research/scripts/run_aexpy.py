"""Diff the library versions behind each case with AexPy and save what it says.

Run from the repository root:
    uv run --no-project --with pyyaml python docs/research/scripts/run_aexpy.py

AexPy compares two library versions. It never reads user code, so it cannot
flag a line and does not count towards the gate. It needs Python 3.12, so cases
whose versions have no 3.12 wheel are recorded as not run, not as misses.
"""

import concurrent.futures
import json
import pathlib
import re
import tempfile

import yaml

from run_tools import RESEARCH, environment, must, run

AEXPY = "aexpy==0.4.3"
# How AexPy names the API in each case. A class also covers its own members.
APIS = {
    "pd-cow-column-write": ["_iLocIndexer", "_LocIndexer", "Series.iloc"],
    "pd-string-dtype-check": ["Series.dtype", "DataFrame.__init__"],
    "pd-datetime-to-int": ["to_datetime", "NDFrame.astype"],
    "pd-groupby-observed": ["DataFrame.groupby"],
    "pd-read-csv-none": ["read_csv"],
    "pd-merge-inner-order": ["reshape.merge.merge"],
    "pd-get-dummies-bool": ["get_dummies"],
    "pd-read-csv-category": ["read_csv"],
    "np-float32-scalar-promotion": ["ndarray.__mul__"],
    "np-string-to-bool": ["ndarray.astype"],
    "np-solve-batched": ["linalg.solve"],
    "np-eig-complex": ["linalg.eigvals"],
    "np-clip-nan": ["numpy.clip"],
    "np-genfromtxt-str": ["genfromtxt"],
    "sk-kmeans-n-init": ["KMeans"],
    "sk-tree-value-fraction": ["DecisionTreeClassifier", "Tree"],
    "sk-pca-sign": ["PCA"],
    "sk-lda-covariance": ["LinearDiscriminantAnalysis"],
    "sk-hgb-categorical-default": ["HistGradientBoostingRegressor"],
    "sk-log-loss-eps": ["log_loss"],
}


def describe(key, root):
    """Extract one version's API. Returns (file, None) or (None, why not)."""
    library, version, extra = key
    folder = root / "-".join([library, version, *extra])
    folder.mkdir()
    try:
        bin = environment(folder / "env", "3.12", [f"{library}=={version}", *extra, AEXPY], seed=True)
    except RuntimeError as error:
        return None, str(error).replace(str(root), "<temp>")[-600:]
    must(bin / "python", "-m", "pip", "download", "-q", "--no-deps", "--only-binary=:all:", "--dest", folder,
         f"{library}=={version}")
    wheel = next(folder.glob("*.whl"))
    must(bin / "aexpy", "preprocess", "-w", wheel, folder / "dist.json")
    # -j is documented as the default, but without it 0.4.3 reads the input as a ZIP.
    code, out, err = run(bin / "aexpy", "extract", "-j", "--no-temp", folder / "dist.json", folder / "api.json")
    return (folder / "api.json", None) if code == 0 else (None, (out + err).replace(str(root), "<temp>")[-600:])


def about(message, names):
    target = re.search(r"\(([\w.<>]+)\)", message)
    return bool(target) and any(re.search(rf"(^|\.){re.escape(n)}(\.|$)", target[1]) for n in names)


def compare(pair, described):
    """Return (changes, None) or ([], why it was not run)."""
    old, new = (described[key] for key in pair)
    if old[1] or new[1]:
        return [], {"old": old[1], "new": new[1]}
    target = old[0].with_name(f"to-{new[0].parent.name}.json")
    must(old[0].parent / "env/bin/aexpy", "diff", old[0], new[0], target)
    entries = json.loads(target.read_text())["entries"]
    entries = list(entries.values()) if isinstance(entries, dict) else entries
    return sorted(entries, key=lambda e: (e["kind"], e["message"])), None  # AexPy's own order varies


def main():
    cases = [c for c in yaml.safe_load((RESEARCH / "cases.yaml").read_text())["cases"] if c["status"] == "selected"]
    # The companion pins are part of the key, so each case is compared on its own pins.
    pairs = {c["id"]: tuple((c["library"], c[side], tuple(c["extra"])) for side in ("old", "new")) for c in cases}
    with tempfile.TemporaryDirectory() as temp, concurrent.futures.ThreadPoolExecutor(6) as pool:
        root = pathlib.Path(temp).resolve()
        keys = sorted({key for pair in pairs.values() for key in pair})
        described = dict(zip(keys, pool.map(lambda key: describe(key, root), keys), strict=True))
        unique = sorted(set(pairs.values()))
        compared = dict(zip(unique, pool.map(lambda pair: compare(pair, described), unique), strict=True))
    results = []
    for case in cases:
        entries, problem = compared[pairs[case["id"]]]
        result = {"id": case["id"], "library": case["library"], "old": case["old"], "new": case["new"]}
        if problem:
            result["not_run"] = problem
        else:
            result["changes_in_library"] = len(entries)
            result["about_this_api"] = [
                {k: e[k] for k in ("kind", "rank", "message")} for e in entries
                if not e["kind"].endswith("Alias") and about(e["message"], APIS[case["id"]])]
        results.append(result)
        print(case["id"], "not run" if problem else f"{len(result['about_this_api'])} of {len(entries)}")
    (RESEARCH / "aexpy-output.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
