---
title: Roadmap and self-hosting
section: ROADMAP
---
# When Arnie compiles Arnie

**Start writing the compiler in Arnie at 0.15.0. Make it the default at 0.24.0. Keep the handwritten C compiler as a permanently supported fallback.** These are proposed version targets. Each transition has its own acceptance criteria.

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

Keep the independent path opt-in through 0.23.15. Compare it with the released compiler on successful and rejected programs. Prove the independent build works with the handwritten checker and emitter excluded. At the switch, require the default to report all four components as Arnie and verify both generated translations against the seed.

## 0.24.0 · Switch the default

Require the complete macOS ARM64 suite. Exercise allocation checks, sanitizers and the complete historical regression suite. Record compiler build time, peak memory, binary size and runtime on fixed fixtures. Investigate unexplained regressions before switching.

Check in a reproducible C translation of the Arnie compiler as a **seed**. Record its generating revision, compiler version, target assumptions, regeneration command and checksums. A clean offline checkout must build the seed using ordinary host tools, compile the current Arnie sources and verify the result. The old handwritten compiler remains available for recovery. Normal fixes and features now go into Arnie.

## 0.25.0 · Rehearse rollback

Ship a second consecutive self-hosted release. Build independently from the prior compiler and from the generated seed. Verify the fixed point and full macOS suite again. Run a recovery exercise in a disposable checkout using a known-good fallback tag. Preserve a report with exact revisions, commands, hashes, timing and results for both releases.

## 0.26.0 · Verify continued recovery

The handwritten C compiler stays in the active tree as a supported recovery path. This supersedes the retirement proposal in the original 0.26.0 brief. Build it explicitly with `make fallback` and verify `build/bootstrap --build-info` reports all four components as C. Exercise it on current compiler sources and compare diagnostics and native program behavior. Keep exact C comparisons within each emitter family. A failed default translation must surface its error without retrying under another compiler.

Keep the tagged fallback, generated seed, minimal native runtime and host C toolchain. If a released compiler fails, restore the last verified release in a clean checkout, regenerate the seed and repeat the comparison before resuming releases.

## Performance and reliability between features

The [full queue](https://github.com/kludw/arnie/tree/main/milestones) includes 24 original milestones, 26 engineering milestones and 14 additional compiler port releases through the recovery review. Each row has a predecessor, a failing test and an acceptance target. The middle version number still denotes a feature family. Before 1.0 the last number also orders follow-up features within that family.

| Sequence | Engineering work |
|---|---|
| 0.3.1–0.3.4 | Indexed lookup, emission-free checks, precise diagnostics, scalable declarations and formatter throughput |
| 0.4.1–0.7.3 | Compact variants, single dispatch, control-flow diagnostics, native testing and benchmarking |
| 0.8.1–0.12.1 | ARC accounting, string builders, binary64, storage reuse, map growth and interfaces |
| 0.13.1–0.14.3 | Bounded I/O, incremental builds, parallel builds and machine-readable API discovery |
| 0.16.1–0.23.1 | Parser recovery, differential conformance, checked optimisations, generated-code quality, reproducibility and self-hosted performance parity |

[Performance measurement and release checks](./performance.html) apply from the start. Keep the self-hosting gates above even if improvements change the expected delivery dates.
