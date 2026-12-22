# silentbreak

Some library upgrades don't crash your code. They quietly change its results.
silentbreak aims to find that code in projects using pandas, NumPy and
scikit-learn, and prove each finding by running both versions.

**Status: early research. There is no tool to install yet.** We are first
checking whether existing tools already solve this. If they do, we will stop
and contribute to one of them.

## Example

`"0"` in a NumPy string array, converted to a boolean:

```python
np.array(["0", "1"]).astype(bool)
```

NumPy 2.0 [changed this](https://github.com/numpy/numpy/blob/v2.5.5/doc/source/release/2.0.0-notes.rst#L1293-L1293):
`"0"` used to become `False` and now becomes `True`. Neither version raises an error.

## Research so far

- [Existing tools review](docs/research/tool-review.md)
- [How the 20 test cases were chosen](docs/research/case-selection.md)
- [The cases](docs/research/cases.yaml)
- [Reproduction results](docs/research/reproduction.md): all 20 cases confirmed
- [Existing tools on the 20 cases](docs/research/tool-results.md): none caught under our rule
- [The changes in real code](docs/research/real-code.md): 11 of 20 confirmed

## Contributing

Contributions are welcome, above all corrections and new examples of silent
changes. There is no tool to write code for yet. Read
[CONTRIBUTING.md](CONTRIBUTING.md) for the steps and rules.

## Licence

Code and documentation: [Apache-2.0](LICENSE). Case data in
`docs/research/cases.yaml`: [CC BY 4.0](LICENSE-CC-BY-4.0). Short quotes from
library release notes remain under their projects' licences.

The project name may change.
