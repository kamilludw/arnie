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
| [0.24.0](0.24.0.md) | Self-hosted default | 0.23.1 |
| [0.25.0](0.25.0.md) | Independent rebuild and rollback | 0.24.0 |
| [0.26.0](0.26.0.md) | Retire the handwritten compiler | 0.25.0 |

See [the migration plan](../docs/roadmap.md) for the compiler transition. Version 0.26.0 requires explicit retirement approval.

## Promotion

Use one branch named milestone/X.Y.Z. Test-only red commits and implementation commits travel together in one push. The CI release gate reads history, so preserve commits. A successful branch build allows a fast-forward of the same revision to main. Main rechecks before publishing the source release from that commit. An existing release is never replaced. If publication fails, inspect the failure and retry the main workflow on the same commit. Never queue another version while release or documentation checks are outstanding.

Local work depends on the Mac being awake and Codex available. GitHub continues running submitted jobs independently. A fresh agent resumes from Git files and test evidence if a run is interrupted. End the queue after the last approved brief. Do not add speculative work.
