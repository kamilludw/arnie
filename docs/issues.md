---
title: Issue roadmap
section: ROADMAP
---
# After release candidate two

The next 40 milestones cover [28 issue reports](https://github.com/kamilludw/arnie/issues) and nine follow-up projects. Start with the seven reported bugs. Each version links to its acceptance tests. See [version history](./history.html) for shipped work.

The mixed compiler, handwritten C checker and emitter, and C bootstrap stay in production. The independent build remains optional. Version 1.0 requires a separate maintainer decision.

## Reported bugs

| Version | Work | Issue |
|---|---|---|
| [0.99.1](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.1.md) | **Loop discard bindings**. Accept _ in every existing REPEAT binding position without changing evaluation order. | [#7](https://github.com/kamilludw/arnie/issues/7) |
| [0.99.2](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.2.md) | **SQLite schema changes**. Allow valid ALTER TABLE ADD COLUMN on STRICT tables and columns with CHECK constraints. Preserve single-statement enforcement. | [#12](https://github.com/kamilludw/arnie/issues/12) |
| [0.99.3](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.3.md) | **TCP listener restart**. Allow prompt rebinding after closing a listener with completed connections. Preserve exclusive active binds. | [#2](https://github.com/kamilludw/arnie/issues/2) |
| [0.99.4](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.4.md) | **Formatting nested modules**. Resolve imports for a nested module using its owning project when formatting a file. | [#3](https://github.com/kamilludw/arnie/issues/3) |
| [0.99.5](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.5.md) | **Multiline expressions**. Implement documented newline handling in paired delimiters and leading-dot chains. | [#1](https://github.com/kamilludw/arnie/issues/1) |
| [0.99.6](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.6.md) | **Explicit exit statements**. Implement the documented HASTA LA VISTA, BABY exit form and enforce effect restrictions. | [#5](https://github.com/kamilludw/arnie/issues/5) |
| [0.99.7](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.7.md) | **Named constants**. Implement documented JUDGMENT DAY IS INEVITABLE declarations within the specified native subset. | [#6](https://github.com/kamilludw/arnie/issues/6) |

## Diagnostics and language rules

| Version | Work | Issue |
|---|---|---|
| [0.99.8](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.8.md) | **Escaping handle diagnostics**. Teach vet to flag returns of locally opened handles that close on return. | [#4](https://github.com/kamilludw/arnie/issues/4) |
| [0.99.9](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.9.md) | **Short-circuit error guards**. Recognize a proven successful error check before the right operand of a short-circuit assertion. | [#26](https://github.com/kamilludw/arnie/issues/26) |
| [0.99.10](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.10.md) | **Explicit result forwarding**. Forward exactly matching complete function result tuples in TAKE IT BACK. Preserve guards for callers. | [#27](https://github.com/kamilludw/arnie/issues/27) |
| [0.99.11](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.11.md) | **Stable error matching**. Provide an exhaustive IoError match form usable unchanged with and without timed or network imports. Preserve existing correct matches. | [#25](https://github.com/kamilludw/arnie/issues/25) |
| [0.99.12](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.12.md) | **Explicit failure messages**. Support explicit programmer-error traps with a message and source location. Keep recoverable errors checked. | [#8](https://github.com/kamilludw/arnie/issues/8) |

## Integers and collections

| Version | Work | Issue |
|---|---|---|
| [0.99.13](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.13.md) | **Integer bit operations**. Add AND, OR, XOR and complement for int using existing builtin conventions. | [#9](https://github.com/kamilludw/arnie/issues/9) |
| [0.99.14](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.14.md) | **Immutable list replacement**. Return a list with one element replaced, preserving shared inputs. | [#10](https://github.com/kamilludw/arnie/issues/10) |
| [0.99.15](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.15.md) | **Unique map replacement**. Avoid copying a uniquely owned map on an existing-key update when proven safe. | [#11](https://github.com/kamilludw/arnie/issues/11) |
| [0.99.16](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.16.md) | **Lists of maps**. Support existing map types as list elements with immutable ownership. | [#28](https://github.com/kamilludw/arnie/issues/28) |

## SQLite and child processes

| Version | Work | Issue |
|---|---|---|
| [0.99.17](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.17.md) | **Strict SQLite identifiers**. Provide strict handling of misspelled double-quoted identifiers without silently changing existing valid SQL. | [#15](https://github.com/kamilludw/arnie/issues/15) |
| [0.99.18](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.18.md) | **SQLite connection policies**. Expose explicit foreign key enforcement and bounded lock waiting. Document the legacy defaults. | [#16](https://github.com/kamilludw/arnie/issues/16) |
| [0.99.19](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.19.md) | **SQLite constraint reporting**. Expose constraint failure information without breaking existing IoError matches. | [#18](https://github.com/kamilludw/arnie/issues/18) |
| [0.99.20](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.20.md) | **SQLite typed values**. Expose column storage classes and exact REAL and BLOB reads. | [#19](https://github.com/kamilludw/arnie/issues/19) |
| [0.99.21](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.21.md) | **Child process input**. Add bounded standard input to normal and timed child execution using explicit effects. | [#20](https://github.com/kamilludw/arnie/issues/20) |

## HTTP reliability and concurrency

| Version | Work | Issue |
|---|---|---|
| [0.99.22](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.22.md) | **Repeated HTTP headers**. Expose all matching request headers in wire order while preserving the existing first-value lookup. | [#21](https://github.com/kamilludw/arnie/issues/21) |
| [0.99.23](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.23.md) | **Listener error recovery**. Recover from transient accept failures with a bounded retry policy for ioHttpServe. | [#13](https://github.com/kamilludw/arnie/issues/13) |
| [0.99.24](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.24.md) | **HTTP error responses**. Return bounded HTTP errors for malformed requests, oversized bodies and failed handlers when safe to reply. | [#14](https://github.com/kamilludw/arnie/issues/14) |
| [0.99.25](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.25.md) | **Configurable body limits**. Allow explicit request and response size limits while preserving the current default. | [#24](https://github.com/kamilludw/arnie/issues/24) |
| [0.99.26](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.26.md) | **Handler failure isolation**. Isolate handler traps so one bad request cannot terminate the listener. Preserve cleanup and existing effect rules. | [#23](https://github.com/kamilludw/arnie/issues/23) |
| [0.99.27](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.27.md) | **Bounded request concurrency**. Offer explicit bounded parallel service without sharing mutable handler state unsafely. Preserve sequential defaults. | [#22](https://github.com/kamilludw/arnie/issues/22) |

## Library-backed cryptography

| Version | Work | Issue |
|---|---|---|
| [0.99.28](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.28.md) | **SHA-256 digests**. Expose byte digests through a maintained platform implementation. No custom cryptographic implementation. | [#17](https://github.com/kamilludw/arnie/issues/17) |
| [0.99.29](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.29.md) | **HMAC authentication**. Expose HMAC-SHA-256 using a maintained platform library. | [#17](https://github.com/kamilludw/arnie/issues/17) |
| [0.99.30](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.30.md) | **Constant-time comparison**. Use a supported library comparison primitive for fixed-length secret bytes. Specify length handling. | [#17](https://github.com/kamilludw/arnie/issues/17) |
| [0.99.31](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.31.md) | **Password hashing and verification**. Integrate a maintained password hashing and verification API with explicit cost bounds and fresh salts. Never implement primitives locally. | [#17](https://github.com/kamilludw/arnie/issues/17) |

## Compiler diagnostics, performance and verification

| Version | Work | Issue |
|---|---|---|
| [0.99.32](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.32.md) | **Independent diagnostics**. Add version 2 JSON check diagnostics to the optional independent compiler without changing the production default. | — |
| [0.99.33](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.33.md) | **Diagnostic priority**. Specify and test source error priority when the output path is also invalid. Improve structured diagnostics for conflicting paths. | — |
| [0.99.34](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.34.md) | **Formatter stability at scale**. Fix a measured formatter scaling bottleneck using representative large import graphs. | — |
| [0.99.35](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.35.md) | **Incremental import invalidation**. Reduce unnecessary dependent rebuilds for private implementation changes. | — |
| [0.99.36](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.36.md) | **Checked IR constant folding**. Extend folding for a measured missing constant expression without changing traps. | — |
| [0.99.37](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.37.md) | **Redundant bounds checks**. Remove repeated bounds checks only where control flow proves safety. | — |
| [0.99.38](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.38.md) | **ARC lifetime verification**. Detect unbalanced ownership along error and early return paths in supported IR. | — |
| [0.99.39](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.39.md) | **Raster decode memory**. Reduce temporary pixel storage during PNG decoding by constructing the final packed representation directly. | — |
| [0.99.40](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.40.md) | **Conformance coverage expansion**. Add a separately versioned profile for import graphs, error guards and ownership while preserving suite 1. | — |
