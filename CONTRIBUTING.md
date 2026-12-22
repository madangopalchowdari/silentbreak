# Contributing

Contributions are welcome. silentbreak is in early research and **there is no
tool to write code for yet**. We are checking whether one is needed. What helps
now is evidence, including evidence that we are wrong.

## What you can help with

| Contribution | How |
|---|---|
| A mistake in our results | Open an issue. This is the most useful one |
| A tool we missed that already does this | Open an issue with a link |
| A silent change in pandas, NumPy or scikit-learn | Pull request, see [Add a case](#add-a-case) |
| Public code affected by one of the 20 cases | Pull request, see [Add a real-code match](#add-a-real-code-match) |
| Unclear or wrong documentation | Pull request |
| A fix to a research script | Pull request |

Please don't send code for the tool itself yet. If the research says to
continue, the design will be discussed in the open first.

## Steps

You need [Git](https://git-scm.com) and [uv](https://docs.astral.sh/uv/).

1. For anything bigger than a small fix, open an issue first so we can agree on it.
2. Fork the repository, then clone your fork and make a branch:

   ```sh
   git clone https://github.com/YOUR-USERNAME/silentbreak.git
   cd silentbreak
   git switch -c short-description
   ```

3. Make one focused change.
4. Run the checks for what you changed, from the repository root:

   | Changed | Run |
   |---|---|
   | `cases.yaml` | `uv run --no-project --with pyyaml python docs/research/scripts/check_cases.py` |
   | A case's snippet | `uv run --no-project --with pyyaml python docs/research/scripts/reproduce.py CASE-ID` |
   | `usage.yaml` | `uv run --no-project --with pyyaml python docs/research/scripts/check_usage.py --quotes` |

5. Commit, push to your fork and open a pull request against `main`. Say what
   changed, why, and which checks you ran with their result.

Nobody else can push to `main`. The maintainer reviews every pull request and may
ask for changes or decline it.
This is a part-time project, so replies can take a while.

## Rules

1. **Never invent facts, results or benchmarks.** Link to a source or show how to
   reproduce it. If you are unsure, say so.
2. **Report what you ran.** Include failures and results that weaken our case.
3. **The 20 selected cases are frozen** until the research decision is made. Don't
   change their snippets or swap them. If one is wrong, open an issue.
4. **No private data.** Don't post code, data or names from your employer or
   clients, or any passwords or keys. Everything here is public.
5. **Be fair to other projects.** Link to public code only, at a fixed commit.
   Say what a line does, not that a project is bad. Don't open issues on
   projects just because they are listed here.
6. **Don't run code from projects you find.** Write a short snippet of your own.
7. **You are responsible for what you submit**, including anything written with
   AI tools. Understand it and check it before you send it.
8. **Keep it small and plain.** One topic per pull request, short sentences, no
   new dependencies without asking.
9. **Be respectful.** Criticise the work, not the person. The maintainer may
   remove comments or block people who don't.

## Add a case

A case is a documented change that gives a different result without an error.
The full definition is in
[case-selection.md](docs/research/case-selection.md#what-counts-as-a-case).

1. Find the official source, such as the release notes, at a tagged version.
2. Add an entry at the end of [cases.yaml](docs/research/cases.yaml). Copy the
   fields from an existing case and set `status: proposed`.
3. Write a short snippet that stores the value to compare in `result`. Put the
   affected line in `flag`.
4. Run both `cases.yaml` commands above. `reproduce.py` must print `pass`: both
   versions run without an error and give different results.

Proposed cases don't count towards the current decision.

## Add a real-code match

1. Check that the line meets the case's `trigger`, and that the changed value is
   used afterwards. The rules are in [real-code.md](docs/research/real-code.md#what-counted).
2. Add an entry to [usage.yaml](docs/research/usage.yaml) with the full commit
   hash, the exact lines and the reason. Leave out `pattern` if the case already
   has one.
3. Use `status: possible` if the code alone doesn't settle it.

## Licence

By contributing, you agree that your work is released under the repository's
licences: [Apache-2.0](LICENSE) for code and documentation, and
[CC BY 4.0](LICENSE-CC-BY-4.0) for case data in `cases.yaml`. Only submit work
you have the right to share.
