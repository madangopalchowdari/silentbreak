# Case selection

Phase 0, step 2. Written 2026-12-22, before running any tool on these cases.

The 20 cases and 9 reserves are in [cases.yaml](cases.yaml). They were chosen
before being reproduced; see [reproduction.md](reproduction.md) for the results.
The `change` text says what the official source leads us to
expect, not what we measured.

## What counts as a case

1. An official source says the behaviour or default changed.
2. The same code should run on both versions without an exception. Warnings are
   allowed, and step 3 records them.
3. The value, dtype, shape, order or labels change. A different `repr` or a
   difference in the last few digits is not enough.
4. It uses public API in a way people plausibly write.
5. Both versions install from prebuilt packages on Apple Silicon.

We chose for variety and likely use, and preferred recent releases. The list is
a judgement, not a random sample, so results on it will not tell us how often
tools miss silent changes in general.

## The 20 cases

| Case | Versions | What changes |
|---|---|---|
| `pd-cow-column-write` | pandas 2.3.3 → 3.0.6 | Writing to a column no longer changes its DataFrame |
| `pd-string-dtype-check` | pandas 2.3.3 → 3.0.6 | Checks for `object` miss string columns |
| `pd-datetime-to-int` | pandas 2.3.3 → 3.0.6 | Integer timestamps are 1000 times smaller |
| `pd-groupby-observed` | pandas 2.3.3 → 3.0.6 | Unused categories get no row (default) |
| `pd-read-csv-none` | pandas 1.5.3 → 2.0.3 | The text `None` is read as missing |
| `pd-merge-inner-order` | pandas 2.1.4 → 2.2.3 | Row order of inner joins |
| `pd-get-dummies-bool` | pandas 1.5.3 → 2.0.3 | `bool` instead of `uint8` (default) |
| `pd-read-csv-category` | pandas 3.0.6 → 3.1.2 | Zip codes read as categories lose leading zeros |
| `np-float32-scalar-promotion` | NumPy 1.26.4 → 2.0.2 | float32 array becomes float64 |
| `np-string-to-bool` | NumPy 1.26.4 → 2.0.2 | `"0"` converts to `True` |
| `np-solve-batched` | NumPy 1.26.4 → 2.0.2 | Stack of vectors treated as a matrix |
| `np-eig-complex` | NumPy 2.4.6 → 2.5.5 | Real eigenvalues returned as complex |
| `np-clip-nan` | NumPy 1.24.4 → 1.25.2 | NaN bound is no longer ignored |
| `np-genfromtxt-str` | NumPy 1.26.4 → 2.0.2 | `str` instead of `bytes` (default) |
| `sk-kmeans-n-init` | scikit-learn 1.3.2 → 1.4.2 | One start instead of ten (default) |
| `sk-tree-value-fraction` | scikit-learn 1.3.2 → 1.4.2 | `tree_.value` holds fractions, not counts |
| `sk-pca-sign` | scikit-learn 1.4.2 → 1.5.2 | Component signs can flip |
| `sk-lda-covariance` | scikit-learn 1.8.0 → 1.9.1 | Predicted probabilities shift |
| `sk-hgb-categorical-default` | scikit-learn 1.5.2 → 1.6.1 | Category columns no longer treated as numbers (default) |
| `sk-log-loss-eps` | scikit-learn 1.1.3 → 1.2.2 | Different penalty for certain, wrong predictions (default) |

Six are changed defaults. The other 14 are changes in meaning, dtype or order.

**Overlap with BBCBench.** It also covers Copy-on-Write, NumPy 2 promotion and
complex `eig` results. We reuse none of its code. Any public benchmark we
publish later must keep these cases separate.

## Rules fixed now

**Reproduction (step 3)**

- A case passes if both versions finish without an exception and `result`
  differs in every one of five runs per version.
- We may change a snippet's data or setup if it fails to show the documented
  change, but not its `flag` line's API call or its trigger. Every change is logged.
- If a case still fails, the next reserve from the same library replaces it.
  The failure stays in the log.
- No snippet changes once step 4 starts.

The data-dependent cases are the most likely to need this: `sk-kmeans-n-init`,
`sk-pca-sign` and `sk-hgb-categorical-default`.

**Tool runs (step 4)**

- A tool catches a case if it reports the `flag` line and gives the right
  reason: the changed behaviour, or the changed default.
- Naming the line for another reason, or listing it as plain usage of the
  library, is a miss. Borderline output is quoted in full for you to judge.
- AexPy reports on libraries rather than user code, so its results are listed
  separately and don't count towards the gate.
- Warnings printed by the old version are recorded but are not a tool catch. They
  matter all the same: a change that warned first is less silent.

**Gate**

- Existing tools together must miss at least 12 of the 20.
- If breakcheck alone catches more than 8 without hand-written fixtures, we stop.

## Reserves, in order

- **pandas:** `pd-value-counts-name`, `pd-np-sum-axis`, `pd-day-offset-dst`
- **NumPy:** `np-unique-inverse-shape`, `np-pad-wrap`, `np-floor-int`
- **scikit-learn:** `sk-lrcv-attributes`, `sk-quantile-transformer`,
  `sk-gradient-boosting-impurity`

## Considered and left out

| Change | Reason |
|---|---|
| pandas 3.0 integer keys on a Series always treated as labels | Usually raises `KeyError`, so not silent |
| NumPy 2.0 default integer on Windows | Depends on the platform |
| NumPy 2.0 order of ties in unstable sorts | Depends on the processor |
| NumPy 2.0 scalar `repr` | Changes display, not the value |
| pandas 3.1 faster `groupby` sums | Only the last digits differ |
| scikit-learn 1.2 `Ridge(tol=)` default | Matters only for iterative solvers |
| scikit-learn 1.9 `MDS(n_init=)` default | Announced in the 1.7 notes, but we did not find it in the 1.9 notes |

## Checking the list

`scripts/check_cases.py` confirms that every quote appears at its cited lines in
a tagged release, that every snippet compiles, and that 20 cases are selected.

```sh
uv run --no-project --with pyyaml python docs/research/scripts/check_cases.py
```
