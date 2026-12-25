---
title: Roadmap and self-hosting
section: ROADMAP
---
# When Arnie compiles Arnie

The mixed compiler remains the default throughout the roadmap. Keep the handwritten C checker, emitter and bootstrap in production indefinitely. The independent compiler is an opt-in experiment. For an [independent rebuild](./guide.html#rebuild-the-independent-compiler), use a separate executable. For rollback, select `build/arnie` again or run `make clean && make` in a clean checkout of the last known-good release tag.

See the [111 milestones after release candidate two](./issues.html), starting with loop discards, SQLite schema changes and TCP listener restarts.

Explore the [40 standard library milestones](./stdlib.html) interleaved with tooling and production work from 0.76.1 through 0.95.2.

## C-led development through 1.0

| Version | Prerequisite | Delivery |
|---|---|---|
| 0.25.0 | Uppercase identifiers | Named function values |
| 0.26.0 | Named function values | Effect-aware callbacks and function composition |
| 0.27.0 | Explicit callback effects | Explicit typed lambdas |
| 0.28.0 | Typed lambdas | Immutable closures |
| 0.29.0 | Immutable closures | Collection chaining |

Continue with the [production sequence](./production.html) through the second release candidate in 0.99.0. Preserve each predecessor in the milestone queue. Version 1.0.0 requires a separate stability and support decision by the maintainer.

[Milestone briefs](https://github.com/kludw/arnie/tree/main/milestones) · [What has shipped](./history.html) · [Build results](https://github.com/kludw/arnie/actions)

## What the compiler needs

| Versions | What becomes possible |
|---|---|
| 0.3–0.7 | Represent tokens with records and enums, match them exhaustively and return parse errors explicitly. |
| 0.8–0.9 | Own dynamic strings, decode UTF-8 and work with exact byte offsets. |
| 0.10–0.12 | Store token streams, symbol tables and indexed syntax trees without user-facing pointers or reference cycles. |
| 0.13–0.14 | Read source files, report failures, use command-line arguments and split the compiler into modules. |
| 0.15–0.18 | Write the scanner, parser, resolver and checker in Arnie. Compare each phase with the bootstrap on a shared corpus. |
| 0.19–0.22 | Port the typed intermediate representation, ownership decisions, C emitter, native driver, formatter and diagnostics. |

At 0.15.0, begin with an independently testable scanner. It must read its own source. Keep the old compiler available as a reference throughout the port. Use only features available in the previous release to implement each new phase. Fix missing prerequisites before moving on. The compiler can use indexed records, ordinary functions and explicit loops while higher-order functions, parallelism and the wider standard library develop separately.

## 0.23.0 · Prove self-compilation

Freeze one compiler source revision, target, runtime and set of flags. Build in clean directories with no installed Arnie executable.

1. Stage 0 is the last known-good handwritten compiler built by the host C toolchain.
2. Stage 1 is the Arnie compiler source compiled by stage 0.
3. Stage 2 is the same source compiled by stage 1.
4. Stage 3 is the same source compiled by stage 2.

Require **identical generated C from stage 2 and stage 3** for the compiler itself and the deterministic corpus. Include the C emitted during the successive rebuilds in the comparison. Check semantics separately using accepted and rejected programs, outputs, statuses, diagnostic locations, formatting and real compiler workloads. Comparing generated code avoids depending on host linker timestamps. A fixed point alone cannot detect a bug shared by both compilers.

## 0.23.2–0.23.15 · Complete the compiler port

The 0.23.0 fixed point covered a mixed build. The Arnie driver and scanner still relied on the handwritten checker and emitter. The scanner imports the syntax module. The driver needs private host calls such as `driverMark`. The port must handle both without exposing private calls to user programs.

| Release | Required result |
|---|---|
| [0.23.2](https://github.com/kludw/arnie/blob/main/milestones/0.23.2.md) | Compiler component identity |
| [0.23.3](https://github.com/kludw/arnie/blob/main/milestones/0.23.3.md) | Private driver calls |
| [0.23.4](https://github.com/kludw/arnie/blob/main/milestones/0.23.4.md) | Module graphs in Arnie |
| [0.23.5](https://github.com/kludw/arnie/blob/main/milestones/0.23.5.md) | Record and enum lowering |
| [0.23.6](https://github.com/kludw/arnie/blob/main/milestones/0.23.6.md) | Multiple results and errors |
| [0.23.7](https://github.com/kludw/arnie/blob/main/milestones/0.23.7.md) | Lists and iteration |
| [0.23.8](https://github.com/kludw/arnie/blob/main/milestones/0.23.8.md) | Maps and lookup |
| [0.23.9](https://github.com/kludw/arnie/blob/main/milestones/0.23.9.md) | Byte and string operations |
| [0.23.10](https://github.com/kludw/arnie/blob/main/milestones/0.23.10.md) | Runtime library and tooling |
| [0.23.11](https://github.com/kludw/arnie/blob/main/milestones/0.23.11.md) | Independent Arnie checker |
| [0.23.12](https://github.com/kludw/arnie/blob/main/milestones/0.23.12.md) | Scanner translation |
| [0.23.13](https://github.com/kludw/arnie/blob/main/milestones/0.23.13.md) | Driver translation |
| [0.23.14](https://github.com/kludw/arnie/blob/main/milestones/0.23.14.md) | Independent compiler build |
| [0.23.15](https://github.com/kludw/arnie/blob/main/milestones/0.23.15.md) | Independent fixed point |

## 0.24.0 · Uppercase identifiers

Keep the independent compiler opt-in. Add checked uppercase identifiers to the C compiler and preview existing projects before migration. Preserve historical fixtures, both boot paths, and cache isolation. Use strict naming for current examples and explicit compatibility for historical tests. See the [guide](./guide.html#uppercase-identifiers).

## Performance and reliability between features

The [full queue](https://github.com/kludw/arnie/tree/main/milestones) covers compiler work and application features through 1.0.0. Each row has a predecessor, a failing test and an acceptance target. The middle version number still denotes a feature family. Before 1.0 the last number also orders follow-up features within that family or interleaved library work.

| Sequence | Engineering work |
|---|---|
| 0.3.1–0.3.4 | Indexed lookup, emission-free checks, precise diagnostics, scalable declarations and formatter throughput |
| 0.4.1–0.7.3 | Compact variants, single dispatch, control-flow diagnostics, native testing and benchmarking |
| 0.8.1–0.12.1 | ARC accounting, string builders, binary64, storage reuse, map growth and interfaces |
| 0.13.1–0.14.3 | Bounded I/O, incremental builds, parallel builds and machine-readable API discovery |
| 0.16.1–0.23.1 | Parser recovery, differential conformance, checked optimisations, generated-code quality, reproducibility and self-hosted performance parity |

[Performance measurement and release checks](./performance.html) apply from the start. Keep the self-hosting gates above even if improvements change the expected delivery dates.
