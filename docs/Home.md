---
title: benchcharts documentation
tags:
  - benchcharts
  - moc
---

# benchcharts documentation

`pyrlyn-charts` draws benchmark charts as deterministic SVG with the Python standard library only.
This page is the map of the vault.

## Start here

- [[Status]]: availability and current installation path.
- [[Overview]]: what the package is, who uses it and what state it is in.
- [[Usage]]: installing it, the Python API, the command line and zbmk reports.
- [[remaining-work|Remaining work]]: what is left before and after the first release.

## How it works

- [[Architecture]]: the layers of the package and how a chart becomes SVG and PNG.
- [[Modules]]: one section per module and script, with entry points.

## Working on it

- [[Build]]: toolchain, tests, packaging, continuous integration and releasing.

## Benchmark reports

- [[docs/zhttpd-vs-nginx/README|zhttpd vs nginx on infra-test]]: charts drawn from a converted
  zbmk report, with the commands that produced them.

## Root files

- [README](../README.md): the package reference (install, building blocks, design, releasing).
- [CHANGELOG](../CHANGELOG.md)
- [AGENTS](../AGENTS.md): repository rules, including the documentation rule.

## Review notes

- [[2026-12-27-review-notes]]: findings of the Dec 27 review that are not bugs
