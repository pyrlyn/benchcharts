---
title: Remaining work
tags:
  - benchcharts
  - reference
---

# Remaining work

As of 2026-12-31, `pyrlyn-charts` has everything planned for 0.1.0 and other repositories already
use it, but no tag or release exists, so the only install path is `main` (see [[Status]]). CI on
`main` is green. No task files exist in this repository; this note is the list.

## P1: blocks the first release

- [ ] **Release 0.1.0.** Done when the changelog has a date, tag `v0.1.0` exists, the GitHub Release
  has the wheel, the source archive and `SHA256SUMS`, and README, [[Status]] and [[Usage]] show the
  release install. Source: [CHANGELOG](../CHANGELOG.md), [[Build]].

## P2: planned scope

- [ ] **One Pages site for the package index and the documentation.** The release workflow and the
  website workflow both deploy the repository's only Pages site, so with the index turned on each
  would replace the other. Done when both come from one deployment, or the index job is removed.
  Source: [`release.yml`](../.github/workflows/release.yml),
  [`website.yml`](../.github/workflows/website.yml).
- [ ] **Clear behaviour for failed cases and incomplete data.** The zbmk loader ignores a case's
  status and expects `throughput_per_s`; the zhttpd converter stops with an `IndexError` when a
  server lacks a scenario. Done when failed cases are drawn as n/a and missing data gives a readable
  message, with tests. Source: [`zbmk.py`](../src/pyrlyn_charts/zbmk.py),
  [`zhttpd_results_to_zbmk.py`](../scripts/zhttpd_results_to_zbmk.py),
  [[2026-12-27-review-notes|review notes (Dec 27)]].

## P3: polish

- [ ] **Read all release pages in the index script.** It asks for one page of 100 releases. Done
  when it follows the next pages. Source: [`build_index.py`](../scripts/build_index.py).
- [ ] **Test PNG export.** Done when at least one converter is covered or the gap is accepted.
  Source: [[Overview]].
- [ ] **Bring [[Build]] and [[Overview]] up to date.** The first says that CI has two jobs, and it
  has more; the second says that the package is distributed through GitHub Releases, which do not
  exist yet. Done when both match the repository. Source:
  [`ci.yml`](../.github/workflows/ci.yml).

## In progress

No open pull requests. Dependency updates are listed in
[#7](https://github.com/pyrlyn/benchcharts/issues/7).
