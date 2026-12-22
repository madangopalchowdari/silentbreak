"""Run existing tools on each selected case and save their raw output.

Run from the repository root:
    uv run --no-project --with pyyaml python docs/research/scripts/run_tools.py

This only collects output. Scores are judged by hand in tool-results.md.
Two control cases check that the tools are set up right: a removed name for the
static tools, and a changed text result for breakcheck.
"""

import concurrent.futures
import json
import pathlib
import subprocess
import tempfile

import yaml

RESEARCH = pathlib.Path(__file__).parents[1]
TOOLS = ["pyupcheck==0.30.1", "pyright==1.1.414", "ruff==0.17.8"]
BREAKCHECK = "breakcheck==2.0.1"
CONTROLS = [{
    "id": "control-removed-name", "library": "numpy", "old": "1.26.4", "new": "2.0.2", "python": "3.12",
    "extra": [], "code": "import numpy as np\n\nresult = np.float_(3)\n", "flag": "result = np.float_(3)",
}, {
    "id": "control-changed-text", "library": "numpy", "old": "2.1.3", "new": "2.2.6", "python": "3.12",
    "extra": [], "code": "import numpy as np\n\nresult = np.array_repr(np.arange(2000))\n",
    "flag": "result = np.array_repr(np.arange(2000))",
}]
PYRIGHT_CONFIG = {"typeCheckingMode": "strict", "reportDeprecated": "warning"}


def run(*command, cwd=None):
    done = subprocess.run([str(part) for part in command], cwd=cwd, text=True, capture_output=True)
    return done.returncode, done.stdout, done.stderr


def must(*command, cwd=None):
    code, out, err = run(*command, cwd=cwd)
    if code:
        raise RuntimeError(f"{command}: {err[-800:]}")
    return out


def environment(folder, python, packages, seed=False):
    must("uv", "venv", "-q", *(["--seed"] if seed else []), "--python", python, folder)
    must("uv", "pip", "install", "-q", "--only-binary", ":all:", "--python", folder / "bin/python", *packages)
    return folder / "bin"


def pyupcheck(bin, case, project):
    base = [bin / "pyupcheck", "check", case["library"], case["new"], "-d", ".", "--fail-on", "never"]
    found = {}
    for name, extra in {"normal": [], "deep": ["--deep"]}.items():
        code, out, err = run(*base, "-v", "--min-severity", "warning", "-f", "json", *extra, cwd=project)
        try:
            result = json.loads(out)["results"][0]
        except (ValueError, LookupError):
            found[name] = {"exit": code, "error": (out + err)[-800:]}
            continue
        keep = ("line", "api", "severity", "confidence", "change_kind", "change_version", "change_description")
        found[name] = {
            "exit": code, "current": result["current_version"], "warnings": result["warnings"],
            "unchecked": result["unchecked"], "findings": [{k: risk[k] for k in keep} for risk in result["risks"]],
        }
        # What a user sees without -v.
        found[name]["default_text"] = run(*base, *extra, cwd=project)[1].strip()
    return found


def ruff(bin, project):
    code, out, err = run(
        bin / "ruff", "check", "--isolated", "--no-cache", "--preview", "--select", "ALL", "--output-format", "json", ".",
        cwd=project)
    return [{"line": d["location"]["row"], "code": d["code"], "message": d["message"]} for d in json.loads(out)]


def pyright(bin, case, project, root):
    (project / "pyrightconfig.json").write_text(json.dumps(PYRIGHT_CONFIG))
    found = {}
    for side in ("old", "new"):
        env = environment(root / f"pyright-{side}", case["python"], [f"{case['library']}=={case[side]}", *case["extra"]])
        stubs = "none"
        pandas = case[side] if case["library"] == "pandas" else next(
            (p.split("==")[1] for p in case["extra"] if p.startswith("pandas==")), None)
        if pandas:
            wanted = f"pandas-stubs=={pandas}.*"
            code, _, _ = run("uv", "pip", "install", "-q", "--no-deps", "--python", env / "python", wanted)
            if code:  # No stubs for this exact release: use its minor series.
                wanted = f"pandas-stubs=={pandas.rsplit('.', 1)[0]}.*"
                code, _, _ = run("uv", "pip", "install", "-q", "--no-deps", "--python", env / "python", wanted)
            frozen = must("uv", "pip", "freeze", "--python", env / "python").split()
            stubs = next((p for p in frozen if p.startswith("pandas-stubs")), "unavailable")
        out = run(bin / "pyright", "--outputjson", "--pythonpath", env / "python", "app.py", cwd=project)[1]
        found[side] = {"stubs": stubs, "findings": [
            {"line": d["range"]["start"]["line"] + 1, "severity": d["severity"], "rule": d.get("rule"), "message": d["message"]}
            for d in json.loads(out)["generalDiagnostics"]]}
    return found


def breakcheck(case, project, root):
    # Its environments do not build with uv's Python 3.10 on macOS, so use 3.11 there.
    python = "3.11" if case["python"] == "3.10" else case["python"]
    bin = environment(root / "breakcheck", python,
                      [BREAKCHECK, f"{case['library']}=={case['old']}", *case["extra"]], seed=True)
    wheels = root / "wheels"
    for side in ("old", "new"):
        must(bin / "python", "-m", "pip", "download", "-q", "--only-binary=:all:", "--dest", wheels,
             f"{case['library']}=={case[side]}", *case["extra"])
    code, out, err = run(
        bin / "breakcheck", f"{case['library']}@{case['new']}", "--wheelhouse", wheels, "--output", root / "report.json",
        "--coverage-report", root / "coverage.json", "--allow-empty", "--json", cwd=project)
    if not (root / "report.json").exists():
        return {"exit": code, "error": (out + err)[-1200:]}
    report = json.loads((root / "report.json").read_text())["payload"]
    coverage = json.loads((root / "coverage.json").read_text())["payload"]
    keep = ("api", "line", "bucket", "reason_code", "raw_type")
    return {
        "exit": code, "python": python, "summary": report["summary"],
        "candidates": [{k: c.get(k) for k in keep} for c in coverage["candidates"]],
        "changed": [f for f in report["findings"] if f["verdict"].startswith("CHANGED")],
    }


def one(case, bin):
    with tempfile.TemporaryDirectory() as folder:
        root = pathlib.Path(folder).resolve()  # breakcheck refuses symlinked paths
        project = root / "project"
        project.mkdir()
        (project / "app.py").write_text(case["code"])
        (project / "requirements.txt").write_text("\n".join([f"{case['library']}=={case['old']}", *case["extra"]]) + "\n")
        result = {"id": case["id"], "flag_line": case["code"].splitlines().index(case["flag"]) + 1}
        steps = {
            "pyupcheck": lambda: pyupcheck(bin, case, project),
            "ruff": lambda: ruff(bin, project),
            "breakcheck": lambda: breakcheck(case, project, root),
            "pyright": lambda: pyright(bin, case, project, root),
        }
        for name, step in steps.items():
            try:
                result[name] = step()
            except Exception as error:
                result[name] = {"error": f"{type(error).__name__}: {error}"[-1200:]}
        print("done", case["id"], flush=True)
        text = json.dumps(result).replace(str(root), "TMP")
        return json.loads(text)


def main():
    cases = [c for c in yaml.safe_load((RESEARCH / "cases.yaml").read_text())["cases"] if c["status"] == "selected"]
    with tempfile.TemporaryDirectory() as folder:
        bin = environment(pathlib.Path(folder) / "tools", "3.13", TOOLS)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda case: one(case, bin), [*CONTROLS, *cases]))
    report = {"tools": [*TOOLS, BREAKCHECK], "pyright_config": PYRIGHT_CONFIG, "cases": results}
    (RESEARCH / "tool-output.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
