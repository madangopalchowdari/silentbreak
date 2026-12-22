# Reproduction results

Phase 0, step 3. Run 2026-12-22 on macOS (Darwin 27.3.0, arm64).

**All 20 cases reproduced.** Each ran five times per version, with identical
results within a version and different results between versions. No snippet was
changed and no reserve was needed.

Full output, including every installed package version, is in
[reproduction.json](reproduction.json).

## Results

Long numbers are shortened here.

| Case | Old result | New result | Warning on the old version |
|---|---|---|---|
| `pd-cow-column-write` | `[99, 2, 3]` | `[1, 2, 3]` | None |
| `pd-string-dtype-check` | `["name"]` | `[]` | None |
| `pd-datetime-to-int` | `1711107360000000000` | `1711107360000000` | None |
| `pd-groupby-observed` | a: 3, b: 0 | a: 3 | Shown |
| `pd-read-csv-none` | 0 missing | 1 missing | None |
| `pd-merge-inner-order` | `[1, 1, 2]` | `[1, 2, 1]` | None |
| `pd-get-dummies-bool` | `uint8` | `bool` | None |
| `pd-read-csv-category` | `["02139", "10001"]` | `[2139, 10001]` | None |
| `np-float32-scalar-promotion` | `float32` | `float64` | None |
| `np-string-to-bool` | `[False, True]` | `[True, True]` | None |
| `np-solve-batched` | shape (2, 2) | shape (2, 2, 2) | None |
| `np-eig-complex` | `float64` | `complex128` | None |
| `np-clip-nan` | `[1, 2, 2]` | `[nan, nan, nan]` | Hidden by default |
| `np-genfromtxt-str` | `bytes` | `str` | Shown |
| `sk-kmeans-n-init` | inertia 503.79 | inertia 504.19 | Shown |
| `sk-tree-value-fraction` | `[50, 50, 50]` | `[0.33, 0.33, 0.33]` | None |
| `sk-pca-sign` | last component starts -0.315 | starts +0.315 | None |
| `sk-lda-covariance` | class 2: 0.7468 | class 2: 0.7509 | None |
| `sk-hgb-categorical-default` | 3.8, 3.8, 3.8, 4.2, 4.2, 4.2 | 3.7, 4.3, 3.7, 4.3, 3.7, 4.3 | Shown |
| `sk-log-loss-eps` | 34.54 | 36.04 | None |

## How silent were they?

- **15 of 20 gave no warning** on the old version, even with every warning
  filter turned on.
- **4 warned by default.** All four are changed defaults.
- **1 warned only if warnings are enabled** (`np-clip-nan`).

So upgrading one release at a time and reading warnings would have flagged 5 of
the 20 before they changed. This covers only the old version tested, which is
always from the release series just before the change. pandas also has an opt-in
mode that warns about Copy-on-Write, which we did not turn on.

## Is each difference caused by the documented change?

- **Changed defaults (6 cases):** setting the old default explicitly on the new
  version gave back the old result in all six.
- **LDA:** the log-odds between the two likely classes grew by a factor of
  1.0204. The documented rescaling predicts 150/147 = 1.0204.
- **Log loss:** 34.54 and 36.04 are the negative logs of 1e-15 and of float64
  epsilon, the old and new values of `eps`.
- **The other 13:** each result has the form the source describes. We checked
  these by reading them, not with a separate control.
- **Environments:** old and new differ only in the target library, apart from
  dependencies it dropped or added: `pytz` in four pandas cases and `narwhals`
  in the LDA case.

## Limits

- Tested on one machine. Linux and Windows may differ, most likely in
  `sk-kmeans-n-init` and `sk-pca-sign`.
- The effect is sometimes small. The KMeans inertia moved by less than 0.1%.
- The snippets are minimal. They show that the change is real, not how often it
  matters. Step 5 looks for it in public code.

## Reproduce

The first script takes about five minutes. If they are missing, `uv` downloads
Python 3.10, 3.11 and 3.12.

```sh
uv run --no-project --with pyyaml python docs/research/scripts/reproduce.py
uv run --no-project --with pyyaml python docs/research/scripts/check_attribution.py
```

The first script was also tested on four made-up cases that should fail: equal
results, random results, a crash, and a difference in the last digits. It
rejected all four.
