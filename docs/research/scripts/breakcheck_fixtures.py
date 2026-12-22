"""Try breakcheck again with fixtures written by someone who knows the answer.

This is an upper bound, not a fair test: each fixture rebuilds the inputs and
turns the result into plain values that show the change. When the change is in a
method or operator, the fixture binds to the call that creates the object. The
two cases left out are those where breakcheck finds no calls at all.

Run from the repository root:
    uv run --no-project --with pyyaml python docs/research/scripts/breakcheck_fixtures.py
"""

import json
import pathlib
import tempfile

import yaml

from run_tools import BREAKCHECK, RESEARCH, environment, must, run

PD, NP = "import pandas as pd", "import numpy as np"
CSV = PD + "\nfrom io import StringIO"
IRIS = "from sklearn.datasets import load_iris\nX, y = load_iris(return_X_y=True)"
BLOBS = "from sklearn.datasets import make_blobs\nX, _ = make_blobs(n_samples=300, centers=8, random_state=0)"

# Case id: (call to bind, positional arguments, keyword arguments, setup, projection).
FIXTURES = {
    "pd-cow-column-write": ("pandas.DataFrame", ['{"a": [1, 2, 3]}'], {}, PD, '(lambda col: (col.iloc.__setitem__(0, 99), outcome["a"].tolist())[1])(outcome["a"])'),
    "pd-string-dtype-check": ("pandas.DataFrame", ['{"name": ["x", "y"], "n": [1, 2]}'], {}, PD, "[str(d) for d in outcome.dtypes]"),
    "pd-datetime-to-int": ("pandas.to_datetime", ['pd.Series(["2024-03-22 11:36"])'], {}, PD, 'outcome.astype("int64").tolist()'),
    "pd-groupby-observed": ("pandas.DataFrame", ['{"key": pd.Categorical(["a", "a"], categories=["a", "b"]), "value": [1, 2]}'], {}, PD, 'outcome.groupby("key")["value"].sum().tolist()'),
    "pd-read-csv-none": ("pandas.read_csv", ['StringIO("name\\nNone\\nAda\\n")'], {}, CSV, 'int(outcome["name"].isna().sum())'),
    "pd-merge-inner-order": ("pandas.merge", ['pd.DataFrame({"a": [1, 2, 1]})', 'pd.DataFrame({"a": [1, 2]})'], {"on": '"a"'}, PD, 'outcome["a"].tolist()'),
    "pd-get-dummies-bool": ("pandas.get_dummies", ['pd.Series(["a", "b"])'], {}, PD, "[str(d) for d in outcome.dtypes]"),
    "pd-read-csv-category": ("pandas.read_csv", ['StringIO("zip\\n02139\\n10001\\n")'], {"dtype": '"category"'}, CSV, 'outcome["zip"].tolist()'),
    "np-float32-scalar-promotion": ("numpy.array", ["[1, 2]"], {"dtype": "np.float32"}, NP, "str((outcome * np.float64(0.5)).dtype)"),
    "np-string-to-bool": ("numpy.array", ['["0", "1"]'], {}, NP, "outcome.astype(bool).tolist()"),
    "np-solve-batched": ("numpy.linalg.solve", ["np.stack([np.eye(2), 2 * np.eye(2)])", "np.array([[1.0, 2.0], [3.0, 4.0]])"], {}, NP, "outcome.tolist()"),
    "np-eig-complex": ("numpy.linalg.eigvals", ["np.array([[2.0, 1.0], [0.0, 3.0]])"], {}, NP, "str(outcome.dtype)"),
    "np-clip-nan": ("numpy.clip", ["np.array([1.0, 2.0, 3.0])", "np.nan", "2.0"], {}, NP, "[str(v) for v in outcome.tolist()]"),
    "np-genfromtxt-str": ("numpy.genfromtxt", ['StringIO("a,b")'], {"delimiter": '","', "dtype": "None"}, "from io import StringIO", "outcome.tolist()"),
    "sk-kmeans-n-init": ("sklearn.cluster.KMeans", [], {"n_clusters": "8", "random_state": "0"}, BLOBS, "float(outcome.fit(X).inertia_)"),
    "sk-tree-value-fraction": ("sklearn.tree.DecisionTreeClassifier", [], {"random_state": "0"}, IRIS, "outcome.fit(X, y).tree_.value[0].tolist()"),
    "sk-pca-sign": ("sklearn.decomposition.PCA", [], {}, IRIS, "outcome.fit(X).components_.tolist()"),
    "sk-log-loss-eps": ("sklearn.metrics.log_loss", ["[0, 1]", "[1.0, 0.0]"], {}, "", "float(outcome)"),
}


def binding(case_id, candidate):
    api, args, kwargs, setup, projection = FIXTURES[case_id]
    table = ", ".join(f"{name} = {json.dumps(value)}" for name, value in kwargs.items())
    return "\n".join([
        "schema_version = 1", "", "[[binding]]", 'fixture_authored_by = "agent"', 'file = "app.py"',
        f"line = {candidate['line']}", f"column = {candidate['column']}", f"api = {json.dumps(api)}",
        f"args = {json.dumps(args)}", f"kwargs = {{{table}}}", f"setup = {json.dumps(setup)}",
        f"projection = {json.dumps(projection)}", "",
    ])


def one(case):
    with tempfile.TemporaryDirectory() as folder:
        root = pathlib.Path(folder).resolve()
        project = root / "project"
        project.mkdir()
        (project / "app.py").write_text(case["code"])
        python = "3.11" if case["python"] == "3.10" else case["python"]
        bin = environment(root / "env", python, [BREAKCHECK, f"{case['library']}=={case['old']}", *case["extra"]], seed=True)
        for side in ("old", "new"):
            must(bin / "python", "-m", "pip", "download", "-q", "--only-binary=:all:", "--dest", root / "wheels",
                 f"{case['library']}=={case[side]}", *case["extra"])
        command = [bin / "breakcheck", f"{case['library']}@{case['new']}", "--wheelhouse", root / "wheels", "--allow-empty", "--json"]
        # The first run only tells us the position of the call to bind.
        run(*command, "--output", root / "r1.json", "--coverage-report", root / "c1.json", cwd=project)
        found = json.loads((root / "c1.json").read_text())["payload"]["candidates"]
        candidate = next(c for c in found if c["api"] == FIXTURES[case["id"]][0])
        fixtures = project / "breakcheck.fixtures.toml"
        fixtures.write_text(binding(case["id"], candidate))
        code, out, err = run(*command, "--output", root / "r2.json", "--fixtures", fixtures, "--fixture-policy", "allow", cwd=project)
        if not (root / "r2.json").exists():
            return {"id": case["id"], "error": (out + err).replace(str(root), "TMP")[-500:]}
        findings = json.loads((root / "r2.json").read_text())["payload"]["findings"]
        finding = next(f for f in findings if f["candidate_id"] == candidate["candidate_id"])
        return {"id": case["id"], "line": candidate["line"], "verdict": finding["verdict"],
                "reason": finding["reason_code"], "old": finding["old"], "new": finding["new"]}


def main():
    cases = yaml.safe_load((RESEARCH / "cases.yaml").read_text())["cases"]
    results = []
    for case in cases:
        if case["id"] in FIXTURES:
            results.append(one(case))
            print(results[-1].get("verdict") or results[-1]["error"], case["id"], flush=True)
    (RESEARCH / "breakcheck-fixtures.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
