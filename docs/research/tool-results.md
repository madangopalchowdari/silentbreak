# Do existing tools catch the 20 cases?

Phase 0, step 4. Run 2026-12-22 and 2026-12-23 on macOS (Darwin 27.3.0, arm64).

**No tool caught any of the 20 cases under the rule set beforehand.** On a
generous reading, pyupcheck gets one (`np-clip-nan`). The gate needed at least
12 misses.

The rule, from [case-selection.md](case-selection.md): a tool catches a case if
it reports the `flag` line and gives the right reason.

| Tool | Version | Caught | Generous reading |
|---|---|---|---|
| pyupcheck, normal and `--deep` | 0.30.1 | 0 of 20 | 1 of 20 |
| Pyright, strict | 1.1.414 | 0 of 20 | 0 of 20 |
| Ruff, all rules and preview | 0.17.8 | 0 of 20 | 0 of 20 |
| breakcheck, no fixtures | 2.0.1 | 0 of 20 | 0 of 20 |

Two other results are not part of that score but matter for the decision:

- breakcheck showed the change in **18 of 20** cases once we wrote fixtures for
  it, already knowing the answers.
- AexPy, which compares libraries and not user code, reported the changed
  default in **all 4** default cases it could run.

Raw output: [tool-output.json](tool-output.json),
[breakcheck-fixtures.json](breakcheck-fixtures.json),
[aexpy-output.json](aexpy-output.json).

## Were the tools set up correctly?

Two control cases say yes:

- `np.float_`, removed in NumPy 2.0: reported by pyupcheck, Pyright and Ruff.
- A changed `np.array_repr` text, NumPy 2.1.3 to 2.2.6: reported by breakcheck.

## pyupcheck

Its default output says "✓ OK" for all 20 cases. For 10 of them it adds that
some lines are "named in release notes without a stated change (-v to list)".
`--deep` gave the same findings as the normal mode. Its timing output confirms
that it compared both APIs in all 20 cases.

With `-v` those lines come with a low-confidence release note. In 9 of the 10
cases the note is about a different change. For example, `pd-read-csv-none`
gets "Note that this affects `read_csv` as well", which comes from a section on
date parsing.

### The borderline case: `np-clip-nan`

```python
1  import numpy as np
2
3  low = np.nan
4  result = np.clip(np.array([1.0, 2.0, 3.0]), low, 2.0)
```

Default output:

```text
numpy 1.24.4 → 1.25.2   ✓ OK  1 usage safe
  2 more lines named in release notes without a stated change (-v to list)
```

With `-v`, all three notes at low confidence:

- Line 3, `numpy.nan`: "`np.clip` will now propagate `np.nan` values passed as
  `min` or `max`. Previously, a scalar NaN was usually ignored. This was
  deprecated in NumPy 1.17."
- Line 4, `numpy.clip`: "`np.clip` now defaults to same-kind casting. Falling
  back to unsafe casting was deprecated in NumPy 1.17."
- Line 4, `numpy.array`: "`==` and `!=` warnings have been finalized. The `==`
  and `!=` operators on arrays now always: raise errors that occur during
  comparisons such as when the arrays have incompatible shapes
  (`np.array([1, 2]) == np.array([1, 2, 3])`)."

The first note is the right reason, but on line 3 and not on the `flag` line.
Under the rule this is a miss. It is still useful to someone who runs `-v`.

## Pyright and Ruff

Neither is built to find changed behaviour, so this is expected.

- Pyright reported the same rules on the same lines for the old and new version
  in every case. Nearly all say that a type is unknown or that type
  stubs are missing. The one exception is a tuple-size complaint about
  `make_blobs` in `sk-kmeans-n-init`, which is unrelated to the change.
- In four cases the wording differed, because the message prints a type
  signature that had changed. In `sk-log-loss-eps` that signature includes the
  changed default: `eps: float = 1e-15` became `eps: str = "auto"`. We count it
  as a miss. The complaint is about unknown types, it is on the import line,
  and a user would have to compare two runs to notice.
- Ruff's only library-specific hit was PD015 on `pd-merge-inner-order`, which
  is style advice to use the `.merge` method.

## breakcheck

**Without fixtures** it ran both versions but compared nothing in the 20 cases.
It reported the calls as not exercised, because the arguments were not literals
or because it refuses to compare arrays, DataFrames and fitted models. This is
honest behaviour: it did not call them safe.

For `sk-lda-covariance` and `sk-hgb-categorical-default` it found no calls at
all. It uses `top_level.txt` to find a package's import name, and the
scikit-learn wheels checked from 1.5.2 on do not include that file.

**With fixtures** all 18 cases we tried showed the change, and the old and new
values match the [reproduction results](reproduction.md). This is an upper
bound, not a fair score:

- Each fixture rebuilt the inputs and picked out the value that changes. A user
  would need to suspect the change already.
- In five cases the change is in a method or operator, which breakcheck cannot
  bind to. We attached the check to the call that creates the object, so the
  report points there and not at the line that breaks. These are
  `pd-cow-column-write`, `pd-string-dtype-check`, `pd-groupby-observed`,
  `np-float32-scalar-promotion` and `np-string-to-bool`.
- breakcheck compares numbers exactly. In `sk-pca-sign` the sign does flip, but
  last-digit differences alone would also have been reported as a change.

The other two are the scikit-learn cases above, where it found no calls to
attach a fixture to.

So breakcheck already does the replay part for nearly all of these cases. What
it lacks here is knowing where to look and comparing these libraries' types.

## AexPy (listed separately, not part of the gate)

AexPy never reads user code, so it cannot flag a line.

| Cases | Run | Relevant change reported |
|---|---|---|
| Changed defaults | 4 of 6 | 4 |
| All other kinds | 12 of 14 | 0 |

The four are `pd-groupby-observed`, `np-genfromtxt-str`, `sk-kmeans-n-init` and
`sk-hgb-categorical-default`. Each sits in a diff of 1,155 to 6,126 entries.

The other four cases were **not run**: `pd-read-csv-none`,
`pd-get-dummies-bool`, `np-clip-nan` and `sk-log-loss-eps`. AexPy needs Python
3.12 and those library versions have no 3.12 wheels. They are not misses.

Suppose AexPy counted, found both default cases it could not run, and we used
the generous reading for pyupcheck. The tools would still miss 13 of 20.

## Setup problems we hit

These were ours to solve and are not counted against the tools.

- breakcheck refuses an output path that goes through a symlink, which includes
  the macOS temp folder. We pass the resolved path.
- breakcheck could not build its environments with our Python 3.10, so the
  three Python 3.10 cases ran on 3.11.
- AexPy's own download step failed, so we downloaded the wheels first. Its
  `extract` command also needs `-j`, although the help calls that the default.

## Limits

- The 20 cases were chosen by judgement, from documented changes. They are not
  a random sample, so "0 of 20" is not a detection rate for these tools.
- The snippets are small. Larger programs could behave differently.
- One person's setup, one operating system, and one version of each tool.
- This shows a gap. It does not show that anyone needs it filled. That is what
  steps 5 and 6 are for.
