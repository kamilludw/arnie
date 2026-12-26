---
title: From self-hosting to production
section: ROADMAP
---
# What earns Arnie 1.0?

The compiler must build itself, developers must be able to ship real applications and upgrades must be predictable. The [full milestone queue](https://github.com/kludw/arnie/tree/main/milestones) contains 299 briefs, starting with records. These are proposed release targets. See [history](./history.html) for shipped features.

Follow the [C-led roadmap](./roadmap.html) with the mixed compiler, handwritten C checker and emitter, and C bootstrap throughout. Independent builds remain optional. Each feature builds on its predecessor. The final compatibility decision is separate.

## Go as a reference

Go's [library catalogue](https://pkg.go.dev/std) provides a checklist for common applications. Its [toolchain](https://pkg.go.dev/cmd/go), [dependency management](https://go.dev/doc/modules/managing-dependencies) and [diagnostics](https://go.dev/doc/diagnostics) inform the developer workflow. Arnie retains explicit effects and errors, immutable values, automatic reference counting, compiler-supported collections and structured concurrency.

Explore the [40 standard library milestones](./stdlib.html) interleaved with tooling and production work from 0.76.1 through 0.95.2.

## Delivery sequence

| Releases | Demonstration required |
|---|---|
| 0.25–0.28 | Named function values in 0.25.0, effect-aware callbacks and composition in 0.26.0, explicit typed lambdas in 0.27.0, then immutable closures in 0.28.0. |
| 0.29–0.32 | A typed collection pipeline that preserves evaluation order and failure semantics under optimisation. |
| 0.33–0.42 | A multilingual data converter with decimal rounding, time zones, byte codecs and reproducible fixtures. |
| 0.43–0.54 | A CLI that streams a large CSV input, converts records to JSON and closes files correctly on failure. |
| 0.55–0.60 | A bounded parallel worker pool that handles cancellation, backpressure and resource cleanup under load. |
| 0.61–0.70 | A local HTTP service with typed configuration, TLS, transactions, pooling, graceful shutdown and measured tail latency. |
| 0.71–0.79 | A multi-module project that builds offline, documents its public API and supports safe editor refactoring. |
| 0.80–0.85 | Test replay and shrinking, coverage, controlled time, profiling, execution traces and resilient caches. |
| 0.86–0.92 | Native distribution on Apple silicon, restricted C bindings, a 10,000-module workload, sustained service tests and application comparisons with Go and C. |
| 0.93–0.99 | Compatibility reports, migration tools, verified packages, an independent conformance suite and two release candidates. |
| 0.99.1–0.99.121 | [Issue fixes and follow-up work](./issues.html) covering language rules, services, standard libraries and performance. |
| 1.0.0 | An explicit maintainer decision after clean builds, upgrades, rollback drills and a published support policy. |

## Evidence before expansion

Each release starts with a failing test. Keep negative cases and end-to-end outputs. Run the [paired benchmarks](./performance.html) on the same host and publish raw samples with compiler flags. Performance work must identify a measured cause and demonstrate the effect on representative programs. Record regressions and remaining limits alongside improvements.

Before new work starts, review the most recent release tests and fix reproducible regressions. A missed prerequisite changes the plan. No version number overrides a failed check.
