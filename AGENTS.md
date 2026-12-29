# AGENTS.md

If an AGENTS.md or CLAUDE.md exists higher in the tree, follow it too; on conflict, ask the creator.

Before changes, read the current
[Pyrlyn organization policy](https://github.com/pyrlyn/.github/blob/main/docs/Home.md),
including the Markdown filename rule and the
[CUE-generated CI profile](https://github.com/pyrlyn/.github/blob/main/docs/profiles/ci-cue.md).
The more-specific local and nested instructions apply without silently waiving mandatory
organization safety or owner-approval rules. Clarify conflicts with the maintainer.

## What this repo is

`pyrlyn-charts` is a Python package that draws benchmark charts as deterministic SVG, using the
Python standard library only (Python 3.9 or newer, no dependencies). It can also read a zbmk JSON
report and build the charts from it, and export PNG through an external renderer when one is
installed. The tests run with `PYTHONPATH=src python3 -m unittest discover -s tests -v`.

| Path | Role |
| --- | --- |
| `src/pyrlyn_charts/` | The package: chart, panels, axis handling, theme, PNG export, zbmk loader, CLI. |
| `tests/` | `unittest` suites, zbmk fixtures and the golden demo SVGs. |
| `scripts/` | Release index builder and the zhttpd result converter. |
| `docs/` | Documentation vault, demo charts and published benchmark charts. |

## Documentation

The repository root is the Obsidian vault (`.obsidian/`); notes live in `docs/` and start
from `docs/Home.md` until migrated. This vault uses internal wiki-links and embeds; use
Markdown links for external URLs and source files.
Follow the organization-wide [Markdown vault rules](https://github.com/pyrlyn/.github/blob/main/docs/markdown-vault.md).

## CI workflows

The project-specific CUE definitions are in `ci/cue` and use [pyrlyn/ci](https://github.com/pyrlyn/ci).
Use these actual generator commands:

```bash
bash ci/cue/gen.sh         # write the workflows
bash ci/cue/gen.sh check   # what CI checks
bash ci/cue/gen.sh update  # take the newest pyrlyn/ci, then write them
```
