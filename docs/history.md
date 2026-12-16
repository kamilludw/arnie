---
title: Version history
section: RELEASES
---
# Version history

[Download source releases](https://github.com/kludw/arnie/releases). Arnie is experimental. Minor releases may change syntax before 1.0. Patch releases are for compatible fixes.

## 0.2.0 · Functions and formatting

Typed single-result functions, explicit returns, effect checking, direct tail recursion and a single-file formatter. Try `make && ./build/arnie run examples/functions.arn`. The formatter checks the entire program before replacing a file. Multiple results and user-defined types remain unavailable.

This historical release predates the test-first policy. Its original tests passed on Linux x86-64, Linux ARM64 and a local ARM64 Mac.

## 0.1.0 · Native bootstrap

First C17 bootstrap. Build, run, check and emit C for a single entry block. Includes checked integer operations, booleans, strings, branches and loops. Try `make && ./build/arnie run examples/countdown.arn`. Functions are absent in this version.

This historical release predates the test-first policy. Its original tests passed on Linux x86-64, Linux ARM64 and a local ARM64 Mac.
