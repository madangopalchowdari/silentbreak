# Do the changed behaviours appear in real code?

Phase 0, step 5. Searched public GitHub code on 2026-12-23.

**11 of the 20 cases appear in public code where the change can alter a result.**
The gate needed 10, so this passes by one. Four more cases are possible but not
counted, and five were not found in a form we could confirm.

Being listed here does not mean a project has a bug. Many pin an older library
version. We did not run any project or contact anyone.

## What counted

1. The line meets the case's trigger in [cases.yaml](cases.yaml).
2. Reading the code around it, the changed value is saved, returned, displayed
   or used in a later step.
3. We found no sign in that file that the new version would crash first. We
   checked by reading and by searching for a list of removed functions.

If any of these could not be settled from the code, the match is "possible" and
is not counted. We added rules 2 and 3 while reading, and they only removed
matches.

## Confirmed: 11 cases

Links go to the exact commit. All 17 matches, with quoted lines, are in
[usage.yaml](usage.yaml).

| Case | Example | What would change |
|---|---|---|
| `pd-cow-column-write` | [LakePy](https://github.com/ESIPFed/LakePy/blob/39dafc23f38fbf984538511b04d6493b8b0819ff/lakepy/main.py#L444) | A gap meant to be filled with 0 stays missing |
| `pd-string-dtype-check` | [DCPerf](https://github.com/facebookresearch/DCPerf/blob/5e9f6ee744a1a761f8d37aabcd2a596c0ba94544/perfpub/utils.py#L205) | Numbers written like `1,234` drop out of a summary |
| `pd-datetime-to-int` | [SARN](https://github.com/changyanchuan/SARN/blob/f4c9198765169f5ae0d0a08464659ff610d90ad6/utils/traj_preprocess_tdrive.py#L30) | Timestamps are 1,000 times too small |
| `pd-read-csv-none` | [durga_project](https://github.com/bharani303/durga_project/blob/511029d9a5b79293f38c0480d405d681765e573c/app.py#L69) | "None" is replaced by the most common category |
| `pd-get-dummies-bool` | [self-distilled-swin](https://github.com/IMSY-DKFZ/self-distilled-swin/blob/58de09b497dfe6ad178c94f5607a9f0f7998a76a/parse.py#L187) | A saved CSV has True/False, not 1/0 |
| `np-string-to-bool` | [pyCEPS](https://github.com/medunigraz/pyCEPS/blob/4c96cbe4bd7c48dcbe6297b1045e4305a3e85bf1/pyceps/fileio/cartoio.py#L238) | Every flag becomes true |
| `np-clip-nan` | [lbs-tools](https://github.com/labstructbioinf/lbs-tools/blob/40cc1b292f89cc84064ad61e92fe566d37725b4c/lbs/md/tools.py#L67) | A computed size becomes NaN |
| `np-eig-complex` | [pca-magic](https://github.com/allentran/pca-magic/blob/7eef1c02194c718c10fb7e33aa31eafca3b8fa74/ppca/_ppca.py#L98) | Transformed data becomes complex |
| `sk-tree-value-fraction` | [toad](https://github.com/amphibian-dev/toad/blob/4317ecef972d68b82db15a17ed0c031cf10fdcca/toad/commands/tree/tree.py#L36) | A reported rate is divided by the sample count twice |
| `sk-lda-covariance` | [libemg](https://github.com/LibEMG/libemg/blob/c9b0bdc5ceadb2b36bcb2f006877e5ba1b4b974b/libemg/_discrete_models/MVLDA.py#L37) | Predicted probabilities shift slightly |
| `sk-log-loss-eps` | [distributed-learning-contributivity](https://github.com/LabeliaLabs/distributed-learning-contributivity/blob/170ed8a660f7d7b4972c140f27782e085c4d63db/mplc/models.py#L49) | A recorded loss changes |

For each case we wrote a short snippet of the same shape and ran it on the
case's two versions. All 11 gave different results
([usage-patterns.json](usage-patterns.json)). This tests the pattern, not the
project.

## One example on real data

One listed project publishes its data file and pins pandas 2.2.3, which is
after the change. We ran only its fill step on that file (2,919 houses). `None`
means the house has no masonry veneer.

| Veneer type after the fill | pandas 1.5.3 | pandas 2.0.3 |
|---|---|---|
| None | 1,766 | 0 |
| BrkFace | 879 | 2,645 |
| Stone | 249 | 249 |
| BrkCmn | 25 | 25 |

There is no error or warning. The column is then used to train the model. We did
not measure the effect on its predictions.

## Not counted

| Case | Why |
|---|---|
| `np-float32-scalar-promotion` | Possible. Common, but the effects we saw were rounding, or the result was converted back |
| `np-genfromtxt-str` | Possible. The one silent match is never called in its repository; others would fail loudly |
| `sk-kmeans-n-init` | Possible. Many calls leave `n_init` unset, but whether results differ depends on the data |
| `np-solve-batched` | Possible. NumPy 2 raises an error for most sizes, so it is usually loud |
| `pd-groupby-observed` | Depends on whether the data has empty categories |
| `pd-merge-inner-order` | No match where row order clearly mattered |
| `pd-read-csv-category` | Candidates found, effect not shown |
| `sk-pca-sign` | Most code corrects the sign itself. The rest depends on the data |
| `sk-hgb-categorical-default` | No match found |

## What this means for the gate

- **The margin is thin.** One wrong call would leave exactly 10. Two would fail
  the gate.
- **One counted case is not fully silent.** pandas 3 prints a
  `ChainedAssignmentError` warning for the LakePy pattern, and pandas 2.3 warns
  too. Without this case the count is exactly 10.
- **Some projects cannot be affected yet.** pyCEPS, for example, excludes
  NumPy 2. The change would matter when that limit is lifted.
- **Some matches are small or old projects.** That shows the pattern exists, not
  that it matters to many people. The interviews have to answer that.

## Limits

- This is not an estimate of how common the changes are. We chose the search
  terms to find matches, saw at most the first 100 results per search, and
  stopped looking once a case was settled.
- One reader judged the matches. Nobody has checked them independently.
- "Not found" means not found by these searches.
- 73 searches returned 6,403 files after removing forks. Scripts narrowed these
  down and only the shortlisted ones were read. The searches are in
  [usage-queries.json](usage-queries.json). GitHub's results change over time,
  so rerunning them will not give the same list.

## Reproduce

```sh
uv run --no-project --with pyyaml python docs/research/scripts/check_usage.py
```

This checks that each quoted line and version requirement is at its commit, then
runs the 11 snippets on both versions. The real data example is
[none_in_real_data.py](scripts/none_in_real_data.py).
