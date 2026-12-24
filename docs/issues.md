---
title: Issue roadmap
section: ROADMAP
---
# After release candidate two

These 67 milestones cover [55 issue reports](https://github.com/kamilludw/arnie/issues) and nine follow-up projects. Issue work runs through 0.99.58 before the nine compiler and verification projects resume. Each version links to its acceptance tests. See [version history](./history.html) for shipped work.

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

## Correctness and project behavior

| Version | Work | Issue |
|---|---|---|
| [0.99.32](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.32.md) | **File-local runtime diagnostics**. Locate arithmetic and bounds traps in the originating module. | [#48](https://github.com/kamilludw/arnie/issues/48) |
| [0.99.33](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.33.md) | **Directory reader errors**. Reject directory descriptors when opening a file reader. | [#46](https://github.com/kamilludw/arnie/issues/46) |
| [0.99.34](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.34.md) | **Recursion diagnostics**. Report exhausted native stack space before a non-tail call overruns it. | [#36](https://github.com/kamilludw/arnie/issues/36) |
| [0.99.35](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.35.md) | **Builtin call diagnostics**. Distinguish an unknown builtin or wrong result count from a misnamed identifier. | [#45](https://github.com/kamilludw/arnie/issues/45) |
| [0.99.36](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.36.md) | **Compound optional proofs**. Carry presence proofs along successful conjunctions and failed disjunctions. | [#52](https://github.com/kamilludw/arnie/issues/52) |
| [0.99.37](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.37.md) | **Unconditional true loops**. Recognize REPEAT AFFIRMATIVE as an endless loop unless a reachable break exits it. | [#54](https://github.com/kamilludw/arnie/issues/54) |
| [0.99.38](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.38.md) | **Pure interface implementations**. Permit a pure method to implement an effectful interface contract without hiding effects. | [#44](https://github.com/kamilludw/arnie/issues/44) |
| [0.99.39](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.39.md) | **Root project tests**. Allow dedicated test files next to a manifest entry without adding test declarations to production builds. | [#43](https://github.com/kamilludw/arnie/issues/43) |
| [0.99.40](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.40.md) | **UTC range handling**. Use zero offset for UTC across representable Unix milliseconds. | [#40](https://github.com/kamilludw/arnie/issues/40) |

## Compilation and ownership costs

| Version | Work | Issue |
|---|---|---|
| [0.99.41](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.41.md) | **Large literal compilation**. Reduce generated C and native compile cost for large scalar lists. | [#37](https://github.com/kamilludw/arnie/issues/37) |
| [0.99.42](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.42.md) | **Constant list reuse**. Avoid repeated allocation for constant lists in hot functions. | [#51](https://github.com/kamilludw/arnie/issues/51) |
| [0.99.43](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.43.md) | **Collection updates across calls**. Reduce copying when a function updates an exclusively owned list or map. | [#29](https://github.com/kamilludw/arnie/issues/29) |
| [0.99.44](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.44.md) | **Removing the last list item**. Provide immutable removal of the final item with efficient exclusive storage reuse. | [#30](https://github.com/kamilludw/arnie/issues/30) |
| [0.99.45](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.45.md) | **Owned byte buffers**. Reduce copying in concatenation and endian writes on unique buffers. | [#31](https://github.com/kamilludw/arnie/issues/31) |
| [0.99.46](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.46.md) | **Read-only record arguments**. Reduce unnecessary reference traffic on read-only record calls. | [#50](https://github.com/kamilludw/arnie/issues/50) |

## Numbers and text

| Version | Work | Issue |
|---|---|---|
| [0.99.47](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.47.md) | **Decimal float parsing**. Parse decimal text to binary64 with explicit failure and locale-independent syntax. | [#32](https://github.com/kamilludw/arnie/issues/32) |
| [0.99.48](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.48.md) | **Shortest float text**. Provide shortest round-trip decimal output while preserving existing documented formatting. | [#33](https://github.com/kamilludw/arnie/issues/33) |
| [0.99.49](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.49.md) | **Float bit conversion**. Convert binary64 to signed integer bits and back without numeric rounding. | [#39](https://github.com/kamilludw/arnie/issues/39) |
| [0.99.50](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.50.md) | **Float math functions**. Extend float math with inverse trigonometry, tangent, powers and cube roots. | [#38](https://github.com/kamilludw/arnie/issues/38) |
| [0.99.51](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.51.md) | **Unicode scalar encoding**. Build strings from validated lists of Unicode scalar values. | [#34](https://github.com/kamilludw/arnie/issues/34) |
| [0.99.52](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.52.md) | **String ordering**. Define deterministic string ordering for comparisons and sorting. | [#35](https://github.com/kamilludw/arnie/issues/35) |

## Collections, processes and images

| Version | Work | Issue |
|---|---|---|
| [0.99.53](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.53.md) | **Integer map keys**. Support integer keys while retaining existing string key behavior. | [#55](https://github.com/kamilludw/arnie/issues/55) |
| [0.99.54](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.54.md) | **Structural equality**. Compare compatible lists, records and sets by value. | [#53](https://github.com/kamilludw/arnie/issues/53) |
| [0.99.55](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.55.md) | **Immutable record updates**. Copy records with selected fields replaced in one expression. | [#41](https://github.com/kamilludw/arnie/issues/41) |
| [0.99.56](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.56.md) | **Partial variant inspection**. Provide explicit fallback handling for remaining variants while keeping ordinary matches exhaustive. | [#49](https://github.com/kamilludw/arnie/issues/49) |
| [0.99.57](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.57.md) | **Explicit child environments**. Offer opt-in environment inheritance for child processes while preserving existing defaults. | [#42](https://github.com/kamilludw/arnie/issues/42) |
| [0.99.58](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.58.md) | **PNG input compatibility**. Decode common RGB, indexed and grayscale PNG files with supported ancillary chunks. | [#47](https://github.com/kamilludw/arnie/issues/47) |

## Compiler diagnostics, performance and verification

| Version | Work | Issue |
|---|---|---|
| [0.99.59](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.59.md) | **Independent diagnostics**. Add version 2 JSON check diagnostics to the optional independent compiler without changing the production default. | — |
| [0.99.60](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.60.md) | **Diagnostic priority**. Specify and test source error priority when the output path is also invalid. Improve structured diagnostics for conflicting paths. | — |
| [0.99.61](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.61.md) | **Formatter stability at scale**. Fix a measured formatter scaling bottleneck using representative large import graphs. | — |
| [0.99.62](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.62.md) | **Incremental import invalidation**. Reduce unnecessary dependent rebuilds for private implementation changes. | — |
| [0.99.63](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.63.md) | **Checked IR constant folding**. Extend folding for a measured missing constant expression without changing traps. | — |
| [0.99.64](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.64.md) | **Redundant bounds checks**. Remove repeated bounds checks only where control flow proves safety. | — |
| [0.99.65](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.65.md) | **ARC lifetime verification**. Detect unbalanced ownership along error and early return paths in supported IR. | — |
| [0.99.66](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.66.md) | **Raster decode memory**. Reduce temporary pixel storage during PNG decoding by constructing the final packed representation directly. | — |
| [0.99.67](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.67.md) | **Conformance coverage expansion**. Add a separately versioned profile for import graphs, error guards and ownership while preserving suite 1. | — |
