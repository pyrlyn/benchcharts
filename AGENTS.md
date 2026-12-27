# AGENTS.md

If an AGENTS.md or CLAUDE.md exists higher in the tree, follow it too; on conflict, ask the creator.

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

Docs and specs are kept in Obsidian format. The repository root is the vault (`.obsidian/`);
notes live in `docs/` and start from `docs/Home.md`.

- Every note starts with YAML frontmatter: `title` and `tags` (the repository name plus the note
  type: `moc`, `overview`, `architecture`, `module`, `guide`, `reference`, `spec`, `research` or
  `adr`).
- Link notes with wiki-links (`[[Note]]`, `[[Note#Heading]]`, `[[Note|text]]`) and embed with
  `![[file]]`. Use Markdown links only for URLs and for source files and folders.
- Every new note is linked from `docs/Home.md` or from a note it links to. No orphan notes and no
  broken wiki-links.
- `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, the changelog and the plan files stay plain GitHub
  Markdown.
- A change that alters behavior a note describes updates that note in the same pull request.

## CI workflows

`.github/workflows/*.yml` are generated from the CUE package in `ci/cue`, which takes the shared
rules from [pyrlyn/ci](https://github.com/pyrlyn/ci). Edit the CUE, never the YAML:

```bash
bash ci/cue/gen.sh         # write the workflows
bash ci/cue/gen.sh check   # what CI checks
bash ci/cue/gen.sh update  # take the newest pyrlyn/ci, then write them
```
