# Milestone queue

Each row is a single assignment. The next eligible row is the first unreleased version whose predecessor has shipped. Use the corresponding brief and [test-first policy](../AGENTS.md). The live state is [releases](https://github.com/kludw/arnie/releases), [branches](https://github.com/kludw/arnie/branches) and [CI](https://github.com/kludw/arnie/actions). Do not maintain a second progress checklist.

| Version | Deliverable | Requires |
|---|---|---|
| [0.3.0](0.3.0.md) | Immutable structs | 0.2.0 |
| [0.3.1](0.3.1.md) | Indexed locals and emission-free checks | 0.3.0 |
| [0.3.2](0.3.2.md) | Deterministic diagnostics and source spans | 0.3.1 |
| [0.3.3](0.3.3.md) | Scalable declaration storage | 0.3.2 |
| [0.3.4](0.3.4.md) | No-copy validation and formatter stability | 0.3.3 |
| [0.4.0](0.4.0.md) | Enums with payloads | 0.3.4 |
| [0.4.1](0.4.1.md) | Compact variant layout | 0.4.0 |
| [0.5.0](0.5.0.md) | Exhaustive matching | 0.4.1 |
| [0.5.1](0.5.1.md) | Match dispatch and evaluation counts | 0.5.0 |
| [0.6.0](0.6.0.md) | Optional values | 0.5.1 |
| [0.6.1](0.6.1.md) | Optional flow diagnostics | 0.6.0 |
| [0.7.0](0.7.0.md) | Multiple returns and checked error pairs | 0.6.1 |
| [0.7.1](0.7.1.md) | Checked error provenance | 0.7.0 |
| [0.7.2](0.7.2.md) | Native test and assertion runner | 0.7.1 |
| [0.7.3](0.7.3.md) | Native benchmarking | 0.7.2 |
| [0.8.0](0.8.0.md) | Owned strings and ARC | 0.7.3 |
| [0.8.1](0.8.1.md) | ARC accounting and lifetime checks | 0.8.0 |
| [0.8.2](0.8.2.md) | String builders and interpolation | 0.8.1 |
| [0.9.0](0.9.0.md) | Bytes and UTF-8 | 0.8.2 |
| [0.9.1](0.9.1.md) | Checked binary64 arithmetic | 0.9.0 |
| [0.10.0](0.10.0.md) | Lists and iteration | 0.9.1 |
| [0.10.1](0.10.1.md) | Unique list storage reuse | 0.10.0 |
| [0.11.0](0.11.0.md) | Maps and symbol lookup | 0.10.1 |
| [0.11.1](0.11.1.md) | Map growth and deletion | 0.11.0 |
| [0.12.0](0.12.0.md) | Nested data and compiler records | 0.11.1 |
| [0.12.1](0.12.1.md) | Explicit interface dispatch | 0.12.0 |
| [0.13.0](0.13.0.md) | File and command-line I/O | 0.12.1 |
| [0.13.1](0.13.1.md) | Buffered I/O and close errors | 0.13.0 |
| [0.14.0](0.14.0.md) | Modules and imports | 0.13.1 |
| [0.14.1](0.14.1.md) | Incremental module cache | 0.14.0 |
| [0.14.2](0.14.2.md) | Bounded parallel builds | 0.14.1 |
| [0.14.3](0.14.3.md) | Compact API and project context | 0.14.2 |
| [0.15.0](0.15.0.md) | Lexer in Arnie | 0.14.3 |
| [0.16.0](0.16.0.md) | Parser in Arnie | 0.15.0 |
| [0.16.1](0.16.1.md) | Parser recovery at scale | 0.16.0 |
| [0.17.0](0.17.0.md) | Name resolution in Arnie | 0.16.1 |
| [0.18.0](0.18.0.md) | Type and effect checks in Arnie | 0.17.0 |
| [0.18.1](0.18.1.md) | Differential compiler conformance | 0.18.0 |
| [0.19.0](0.19.0.md) | Typed IR and ownership in Arnie | 0.18.1 |
| [0.19.1](0.19.1.md) | Verified IR optimisation | 0.19.0 |
| [0.20.0](0.20.0.md) | C emitter in Arnie | 0.19.1 |
| [0.20.1](0.20.1.md) | Generated code quality | 0.20.0 |
| [0.21.0](0.21.0.md) | Native driver in Arnie | 0.20.1 |
| [0.22.0](0.22.0.md) | Formatter and diagnostics parity | 0.21.0 |
| [0.22.1](0.22.1.md) | Reproducible build manifests | 0.22.0 |
| [0.23.0](0.23.0.md) | Self-compilation proof | 0.22.1 |
| [0.23.1](0.23.1.md) | Self-hosted performance parity | 0.23.0 |
| [0.23.2](0.23.2.md) | Compiler component identity | 0.23.1 |
| [0.23.3](0.23.3.md) | Private driver calls | 0.23.2 |
| [0.23.4](0.23.4.md) | Module graphs in Arnie | 0.23.3 |
| [0.23.5](0.23.5.md) | Record and enum lowering | 0.23.4 |
| [0.23.6](0.23.6.md) | Multiple results and errors | 0.23.5 |
| [0.23.7](0.23.7.md) | Lists and iteration | 0.23.6 |
| [0.23.8](0.23.8.md) | Maps and lookup | 0.23.7 |
| [0.23.9](0.23.9.md) | Byte and string operations | 0.23.8 |
| [0.23.10](0.23.10.md) | Runtime library and tooling | 0.23.9 |
| [0.23.11](0.23.11.md) | Independent Arnie checker | 0.23.10 |
| [0.23.12](0.23.12.md) | Scanner translation | 0.23.11 |
| [0.23.13](0.23.13.md) | Driver translation | 0.23.12 |
| [0.23.14](0.23.14.md) | Independent compiler build | 0.23.13 |
| [0.23.15](0.23.15.md) | Independent fixed point | 0.23.14 |
| [0.24.0](0.24.0.md) | Uppercase identifiers in the C compiler | 0.23.15 |
| [0.25.0](0.25.0.md) | Independent rebuild and rollback | 0.24.0 |
| [0.26.0](0.26.0.md) | Retire the handwritten compiler | 0.25.0 |
| [0.27.0](0.27.0.md) | First-class functions | 0.26.0 |
| [0.28.0](0.28.0.md) | Immutable closures | 0.27.0 |
| [0.29.0](0.29.0.md) | Collection chaining | 0.28.0 |
| [0.30.0](0.30.0.md) | Loop fusion | 0.29.0 |
| [0.31.0](0.31.0.md) | Ordered sets | 0.30.0 |
| [0.32.0](0.32.0.md) | Stable sorting and search | 0.31.0 |
| [0.33.0](0.33.0.md) | Numeric library | 0.32.0 |
| [0.34.0](0.34.0.md) | Decimal arithmetic | 0.33.0 |
| [0.35.0](0.35.0.md) | Unicode text | 0.34.0 |
| [0.36.0](0.36.0.md) | String operations | 0.35.0 |
| [0.37.0](0.37.0.md) | Pattern matching library | 0.36.0 |
| [0.38.0](0.38.0.md) | Binary codecs | 0.37.0 |
| [0.39.0](0.39.0.md) | Base encodings | 0.38.0 |
| [0.40.0](0.40.0.md) | Time and duration | 0.39.0 |
| [0.41.0](0.41.0.md) | Time zones | 0.40.0 |
| [0.42.0](0.42.0.md) | Random sources | 0.41.0 |
| [0.43.0](0.43.0.md) | Filesystem and paths | 0.42.0 |
| [0.44.0](0.44.0.md) | Streams and buffering | 0.43.0 |
| [0.45.0](0.45.0.md) | Processes and environment | 0.44.0 |
| [0.46.0](0.46.0.md) | CLI options | 0.45.0 |
| [0.47.0](0.47.0.md) | Structured logging | 0.46.0 |
| [0.48.0](0.48.0.md) | JSON values | 0.47.0 |
| [0.49.0](0.49.0.md) | Typed JSON | 0.48.0 |
| [0.50.0](0.50.0.md) | CSV streaming | 0.49.0 |
| [0.51.0](0.51.0.md) | Configuration files | 0.50.0 |
| [0.52.0](0.52.0.md) | Compression | 0.51.0 |
| [0.53.0](0.53.0.md) | Archives | 0.52.0 |
| [0.54.0](0.54.0.md) | Resource lifetimes | 0.53.0 |
| [0.55.0](0.55.0.md) | Task scopes | 0.54.0 |
| [0.56.0](0.56.0.md) | Cancellation and deadlines | 0.55.0 |
| [0.57.0](0.57.0.md) | Bounded workers | 0.56.0 |
| [0.58.0](0.58.0.md) | Task communication | 0.57.0 |
| [0.59.0](0.59.0.md) | Parallel memory safety | 0.58.0 |
| [0.60.0](0.60.0.md) | Scheduler observability | 0.59.0 |
| [0.61.0](0.61.0.md) | Network streams | 0.60.0 |
| [0.62.0](0.62.0.md) | URLs and queries | 0.61.0 |
| [0.63.0](0.63.0.md) | HTTP client | 0.62.0 |
| [0.64.0](0.64.0.md) | HTTP server | 0.63.0 |
| [0.65.0](0.65.0.md) | TLS integration | 0.64.0 |
| [0.66.0](0.66.0.md) | Routing and middleware | 0.65.0 |
| [0.67.0](0.67.0.md) | HTML templates | 0.66.0 |
| [0.68.0](0.68.0.md) | Database interfaces | 0.67.0 |
| [0.69.0](0.69.0.md) | Connection pooling | 0.68.0 |
| [0.70.0](0.70.0.md) | Service lifecycle | 0.69.0 |
| [0.71.0](0.71.0.md) | Module manifests | 0.70.0 |
| [0.72.0](0.72.0.md) | Version resolution | 0.71.0 |
| [0.73.0](0.73.0.md) | Dependency lockfiles | 0.72.0 |
| [0.74.0](0.74.0.md) | Vendoring and offline builds | 0.73.0 |
| [0.75.0](0.75.0.md) | Documentation generator | 0.74.0 |
| [0.76.0](0.76.0.md) | Language server core | 0.75.0 |
| [0.77.0](0.77.0.md) | Semantic navigation | 0.76.0 |
| [0.78.0](0.78.0.md) | Safe fixes | 0.77.0 |
| [0.79.0](0.79.0.md) | Static analysis | 0.78.0 |
| [0.80.0](0.80.0.md) | Property testing | 0.79.0 |
| [0.81.0](0.81.0.md) | Coverage reporting | 0.80.0 |
| [0.82.0](0.82.0.md) | Deterministic test environments | 0.81.0 |
| [0.83.0](0.83.0.md) | Profiling | 0.82.0 |
| [0.84.0](0.84.0.md) | Execution tracing | 0.83.0 |
| [0.85.0](0.85.0.md) | Build cache resilience | 0.84.0 |
| [0.86.0](0.86.0.md) | Apple silicon deployment | 0.85.0 |
| [0.87.0](0.87.0.md) | Restricted native bindings | 0.86.0 |
| [0.88.0](0.88.0.md) | Portable runtime contract | 0.87.0 |
| [0.89.0](0.89.0.md) | Optimised release builds | 0.88.0 |
| [0.90.0](0.90.0.md) | Large project scaling | 0.89.0 |
| [0.91.0](0.91.0.md) | Long-running reliability | 0.90.0 |
| [0.92.0](0.92.0.md) | Independent reference workloads | 0.91.0 |
| [0.93.0](0.93.0.md) | Compatibility tooling | 0.92.0 |
| [0.94.0](0.94.0.md) | Migration assistant | 0.93.0 |
| [0.95.0](0.95.0.md) | Distribution artifacts | 0.94.0 |
| [0.96.0](0.96.0.md) | Release provenance | 0.95.0 |
| [0.97.0](0.97.0.md) | Conformance suite | 0.96.0 |
| [0.98.0](0.98.0.md) | Release candidate one | 0.97.0 |
| [0.99.0](0.99.0.md) | Release candidate two | 0.98.0 |
| [1.0.0](1.0.0.md) | Stable language decision | 0.99.0 |

The post-retirement backlog is a plan, not authority to ship 1.0.0. Review scope and compatibility before starting this phase.

See [the migration plan](../docs/roadmap.md) for the compiler transition. Version 0.26.0 requires explicit retirement approval.

## Promotion

Use one branch named milestone/X.Y.Z. The 0.25.0 rollback and 0.26.0 retirement briefs are deferred pending a separate decision. Use milestone/0.24.0-c for naming. Preserve both earlier self-hosting branches as historical evidence. Test-only red commits and implementation commits travel together in one push. The CI release gate reads history, so preserve commits. A successful branch build allows a fast-forward of the same revision to main. The local coordinator verifies GitHub commit statuses and the exact main SHA before publishing. An existing release is never replaced. If publication fails, inspect the failure and retry the local checks on the same commit. Never queue another version while release or documentation checks are outstanding.

Local work depends on the Mac being awake and Codex available. GitHub hosts public PR checks and Pages. A fresh agent resumes from Git files and test evidence if a run is interrupted. End the queue after the last approved brief. Do not add speculative work.
