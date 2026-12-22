# Existing tools review

Phase 0, step 1. Checked 2026-12-22.

Question: does anything already find Python code that still runs after a
pandas, NumPy or scikit-learn upgrade but gives a different result?

**How to read this.** "Source" means we read the code or schema at the commit
listed. "Docs" means the project says so and we have not checked it. "Ran" means
we executed it. Detection rates on our own cases come in step 4. Dates are the
last commit on the default branch, not GitHub's "pushed" date, which counts any
branch.

## Summary

- We found no tool that combines a catalogue of silent changes in these
  libraries, a scanner that applies each change's trigger condition, and proof
  from running both versions.
- Each part exists separately, mostly in projects under five months old with
  0 to 3 stars.
- The replay engine is the least original part of the plan. Parity and
  regression-records already cover much of it.
- The catalogue plus the trigger-aware scanner is the clearest gap.

## Tools named in the brief

| Tool | What it covers | Silent changes? | Licence | Last commit | Stars |
|---|---|---|---|---|---|
| [pyupcheck](https://github.com/Astronomox/pyupcheck-Astronomox) 0.30.1 | Scans user code against changelogs. `--deep` diffs the API of both versions. Never runs packages. | Partly. A changelog note about behaviour is kept as a low-confidence mention (source: `tests/test_accuracy.py`). Its deep-mode docs list removals and signature changes, not changed default values. | MIT | 2026-12-13 | 3 |
| [Breakwise](https://github.com/breakwise/breakwise) 0.3.0 | Registry of breaking changes. CI runs each example on real versions. | The format does (source). It has a `behavior` type proved by `assert`, and `when: omitted` for changed defaults. No scanner yet. All 16 notices are for pydantic-ai: 2 verified, 14 draft, 2 of type `behavior`. | Apache-2.0, notices CC BY 4.0 | 2026-10-31 | 1 |
| [BBCBench](https://github.com/Elendil3703/BBCFixer) v1 | Benchmark of 100 behavioural breaks in real projects, 41 in Python. Companion to a repair agent, not a scanner. | Yes, as data. | Apache-2.0 | 2026-09-30 | 0 |
| [BreakGuard](https://arxiv.org/abs/2608.20167) (paper) | LLM-generated tests that pass on the old version and fail on the new. | Java and Maven only. Detected 27 of 89 breaks. The authors found it more reliable for crashes than for behaviour changes. | Not checked | Paper, 2026-08-20 | n/a |
| [as-installed](https://github.com/code-with-rashid/as-installed) 0.2.0 | Agent skill. Checks that imports and names exist and are not deprecated. | No (docs). | MIT | 2026-11-27 | 0 |
| [AexPy](https://github.com/StardustDL/aexpy) 0.4.3 | API diff between two versions of a package. | Partly. It has a `ChangeParameterDefault` rule (source), but reports on the library, not on user code. | MPL-2.0 | 2024-04-01 | 25 |
| [NoRegrets](https://github.com/cs-au-dk/NoRegrets) | Type regression testing for npm. | Not Python. | Apache-2.0 per README, no licence file | 2019-07-02 | 22 |

Several unrelated GitHub repositories are also called BreakGuard. The closest,
[Tahiram32/breakguard](https://github.com/Tahiram32/breakguard) (MIT), warns
library maintainers about their own changes. We assume the brief meant the paper.

## Tools not in the brief

| Tool | What it covers | Gap for our users | Licence | Last commit | Stars |
|---|---|---|---|---|---|
| [breakcheck](https://github.com/lovettsendit/breakcheck) 2.0.1 | Finds calls in a repo, runs them on both versions, compares results. | See the test below. Python 3.10 to 3.13, Linux and macOS. | MIT | 2026-08-26 | 1 |
| [Parity](https://github.com/leighshepperson/parity) 0.21.0 (`parity-check`) | Runs one callable in two environments. Policies for dataframe order, dtype, nulls and tolerance. Targets can use Python 3.8+. Includes a pandas 2.3 to 3.0 `groupby` study. | The user supplies the calls and a wrapper. No code scan, no catalogue, no recording of real calls. | Apache-2.0 | 2026-09-06 | 0 |
| [regression-records](https://github.com/ronaldBuddys/regression-records) 0.4.0 | Records real calls and replays them later. Compares arrays and dataframes with tolerances and dtype checks. Pickle is opt-in. | Records only functions the user decorates. Needs Python 3.11+ and NumPy 1.24+, so it cannot record on older stacks. Not on PyPI. | MIT | 2026-11-15 | 0 |

We also saw bumpguard-mcp, willitbreak and impactguard. Their PyPI summaries
describe API-level impact analysis. We did not review them further.

### breakcheck cannot compare these libraries' results by default (ran)

`scripts/breakcheck_result_types.py` passes common result types to breakcheck
2.0.1's own comparison function, on Python 3.13.18 with NumPy 2.5.5, pandas
3.1.2 and scikit-learn 1.10.0.

| Result type | Outcome |
|---|---|
| Python float, list of floats | Accepted |
| Python NaN | Refused |
| `np.float64`, `np.float32`, `np.int64`, `np.bool_`, `ndarray`, `dtype` | Refused |
| `Series`, `DataFrame`, `Timestamp` | Refused |
| Fitted-model type (`KMeans`, unfitted instance) | Refused |

A user can work around this with a hand-written fixture that turns the result
into plain Python values. This tests one function, not the full tool. Step 4
runs the full tool on all 20 cases.

To reproduce:

```sh
uv run --no-project --python 3.13 --with breakcheck==2.0.1 \
  --with numpy==2.5.5 --with pandas==3.1.2 --with scikit-learn==1.10.0 \
  python -I docs/research/scripts/breakcheck_result_types.py
```

## Evidence we can build on

**Changed defaults are already catalogued.** [Montandon et al., 2024](https://arxiv.org/abs/2408.05129)
found 93 changed default arguments: 77 in scikit-learn, 11 in pandas and 5 in
NumPy. They report that 35% of scikit-learn clients, 21% of pandas clients and
0.13% of NumPy clients rely on at least one. Data: [Zenodo](https://doi.org/10.5281/zenodo.11584961),
CC BY 4.0, 7.5 GB.

Limits of that study:

- It stops at scikit-learn 1.1.2, and its notebooks were collected in 2020.
- It covers changed defaults only, not changes such as Copy-on-Write or NEP 50.
- A changed default does not always change the result, so 35% is not the share of
  users who got different numbers.

**BBCBench has real downstream breaks.** By its `library` column, 14 of the 41
Python cases are ours: 8 NumPy, 5 pandas and 1 scikit-learn. They are not all
silent. In several the project ends in an exception, and one was a NumPy bug that
was later reverted. We must check each one before using it.

Five of its cases describe silent float32 to float64 changes under NumPy 2 in
xarray and scikit-image. They could count towards the real-code criterion.

## What this means for each phase

| Phase | Closest existing work | What would still be new |
|---|---|---|
| 1. Registry | Breakwise's format and CI | Data-library cases, triggers that depend on values or dtypes |
| 2. Scanner | pyupcheck. Breakwise plans one. | Trigger conditions for silent changes |
| 3. Replay | Parity, regression-records, breakcheck | Recording library calls without decorators, older Python versions, fitted models |
| 4. Workflow | pyupcheck's Action. Breakwise plans an Action and MCP server. | Little |
| 5. Benchmark | BBCBench | A benchmark for detection rather than repair |

## Not yet known

- How many of our 20 cases each tool catches (step 4).
- Whether pyupcheck's low-confidence mentions point at the right line for our cases.
- Whether AexPy still runs on current releases of these libraries.
- Whether Breakwise's maintainer would accept data-library notices. Its
  contributing guide says "Python libraries" and names no exclusion. We have not asked.

## Commits reviewed

| Repository | Commit |
|---|---|
| Astronomox/pyupcheck-Astronomox | `04d684a2be73` |
| breakwise/breakwise | `d92efc7156f7` |
| Elendil3703/BBCFixer | `4ec1f10e4823` |
| code-with-rashid/as-installed | `5d259b5077d9` |
| StardustDL/aexpy | `a8149ab7a8ce` |
| cs-au-dk/NoRegrets | `cf306522e372` |
| Tahiram32/breakguard | `393daf76a03e` |
| lovettsendit/breakcheck | `965c1844c1dd` |
| leighshepperson/parity | `2a1824e58b40` |
| ronaldBuddys/regression-records | `da448302966e` |
