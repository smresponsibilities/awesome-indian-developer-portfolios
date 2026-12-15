# Contributing

Suggest an entry using the issue form or edit data/entries.json and run `python3 scripts/generate.py`. Include public evidence, an original description and affiliation disclosure. Inspect live site at 1440px desktop and 390px mobile using a browser; record actual behavior. No scores without measured tests. Do not include private contact information. Maintainers must apply the same criteria to their own projects. No automatic publication; a second reviewer should confirm evidence.

Run `python3 scripts/validate.py`, `python3 scripts/generate.py --check` and `python3 -m unittest discover -s tests` before submitting.

For the full submission flow, error codes and conflict recovery, see [contributor review](docs/contributor-review.md).
