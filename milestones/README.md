# Milestone queue

Each row is a single assignment. The next eligible row is the first unreleased version whose predecessor has shipped. Use the corresponding brief and [test-first policy](../AGENTS.md). The live state is [releases](https://github.com/kludw/arnie/releases), [branches](https://github.com/kludw/arnie/branches) and [CI](https://github.com/kludw/arnie/actions). Do not maintain a second progress checklist.

| Version | Deliverable | Requires |
|---|---|---|
| [0.3.0](0.3.0.md) | Immutable structs | 0.2.0 |
| [0.4.0](0.4.0.md) | Enums with payloads | 0.3.0 |
| [0.5.0](0.5.0.md) | Exhaustive matching | 0.4.0 |
| [0.6.0](0.6.0.md) | Optional values | 0.5.0 |
| [0.7.0](0.7.0.md) | Multiple returns and checked error pairs | 0.6.0 |

## Promotion

Use one branch named milestone/X.Y.Z. Test-only red commits and implementation commits travel together in one push. The CI release gate reads history, so preserve commits. A successful branch build allows a fast-forward of the same revision to main. Main rechecks before publishing the source release from that commit. An existing release is never replaced. If publication fails, inspect the failure and retry the main workflow on the same commit. Never queue another version while release or documentation checks are outstanding.

Local work depends on the Mac being awake and Codex available. GitHub continues running submitted jobs independently. A fresh agent resumes from Git files and test evidence if a run is interrupted. End the queue after the last approved brief. Do not add speculative work.
