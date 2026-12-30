---
title: Issue roadmap
section: ROADMAP
---
# After release candidate two

These 129 milestones cover [109 issue reports](https://github.com/kamilludw/arnie/issues) and sixteen engineering projects. Issue work runs through 0.99.113. Each version links to its planned acceptance tests. See [version history](./history.html) for shipped work.

Version 0.99.20 addresses short reads on live streams. Work previously numbered 0.99.20–92 moves to 0.99.21–93. The strict SQLite pool follow-up for #15 follows bulk byte construction. The original nine engineering projects move to 0.99.114–122.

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

## Parallel task correctness

| Version | Work | Issue |
|---|---|---|
| [0.99.16](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.16.md) | **Shared task projections**. Protect nested list storage borrowed through shared records during parallel append. | [#56](https://github.com/kamilludw/arnie/issues/56) |
| [0.99.17](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.17.md) | **Task stack safety**. Give recursive calls predictable stack behavior in task children. | [#57](https://github.com/kamilludw/arnie/issues/57) |
| [0.99.18](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.18.md) | **Concurrent trap reporting**. Preserve a complete source diagnostic when tasks fail together. | [#58](https://github.com/kamilludw/arnie/issues/58) |

## Collection types

| Version | Work | Issue |
|---|---|---|
| [0.99.19](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.19.md) | **Lists of maps**. Support existing map types as list elements with immutable ownership. | [#28](https://github.com/kamilludw/arnie/issues/28) |

## Stream correctness

| Version | Work | Issue |
|---|---|---|
| [0.99.20](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.20.md) | **Short reads on live streams**. Return available bytes promptly from ioReadSome while a writer remains open. | [#92](https://github.com/kamilludw/arnie/issues/92) |

## SQLite and child processes

| Version | Work | Issue |
|---|---|---|
| [0.99.21](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.21.md) | **Strict SQLite identifiers**. Provide strict handling of misspelled double-quoted identifiers without silently changing existing valid SQL. | [#15](https://github.com/kamilludw/arnie/issues/15) |
| [0.99.22](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.22.md) | **SQLite connection policies**. Expose explicit foreign key enforcement and bounded lock waiting. Document the legacy defaults. | [#16](https://github.com/kamilludw/arnie/issues/16) |
| [0.99.23](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.23.md) | **SQLite constraint reporting**. Expose constraint failure information without breaking existing IoError matches. | [#18](https://github.com/kamilludw/arnie/issues/18) |
| [0.99.24](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.24.md) | **SQLite typed values**. Expose column storage classes and exact REAL and BLOB reads. | [#19](https://github.com/kamilludw/arnie/issues/19) |
| [0.99.25](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.25.md) | **Child process input**. Add bounded standard input to normal and timed child execution using explicit effects. | [#20](https://github.com/kamilludw/arnie/issues/20) |

## HTTP reliability and concurrency

| Version | Work | Issue |
|---|---|---|
| [0.99.26](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.26.md) | **Repeated HTTP headers**. Expose all matching request headers in wire order while preserving the existing first-value lookup. | [#21](https://github.com/kamilludw/arnie/issues/21) |
| [0.99.27](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.27.md) | **Listener error recovery**. Recover from transient accept failures with a bounded retry policy for ioHttpServe. | [#13](https://github.com/kamilludw/arnie/issues/13) |
| [0.99.28](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.28.md) | **HTTP error responses**. Return bounded HTTP errors for malformed requests, oversized bodies and failed handlers when safe to reply. | [#14](https://github.com/kamilludw/arnie/issues/14) |
| [0.99.29](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.29.md) | **Configurable body limits**. Allow explicit request and response size limits while preserving the current default. | [#24](https://github.com/kamilludw/arnie/issues/24) |
| [0.99.30](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.30.md) | **Handler failure isolation**. Isolate handler traps so one bad request cannot terminate the listener. Preserve cleanup and existing effect rules. | [#23](https://github.com/kamilludw/arnie/issues/23) |
| [0.99.31](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.31.md) | **Bounded request concurrency**. Offer explicit bounded parallel service without sharing mutable handler state unsafely. Preserve sequential defaults. | [#22](https://github.com/kamilludw/arnie/issues/22) |

## Library-backed cryptography

| Version | Work | Issue |
|---|---|---|
| [0.99.32](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.32.md) | **SHA-256 digests**. Expose byte digests through a maintained platform implementation. No custom cryptographic implementation. | [#17](https://github.com/kamilludw/arnie/issues/17) |
| [0.99.33](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.33.md) | **HMAC authentication**. Expose HMAC-SHA-256 using a maintained platform library. | [#17](https://github.com/kamilludw/arnie/issues/17) |
| [0.99.34](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.34.md) | **Constant-time comparison**. Use a supported library comparison primitive for fixed-length secret bytes. Specify length handling. | [#17](https://github.com/kamilludw/arnie/issues/17) |
| [0.99.35](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.35.md) | **Password hashing and verification**. Integrate a maintained password hashing and verification API with explicit cost bounds and fresh salts. Never implement primitives locally. | [#17](https://github.com/kamilludw/arnie/issues/17) |

## Correctness and project behavior

| Version | Work | Issue |
|---|---|---|
| [0.99.36](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.36.md) | **File-local runtime diagnostics**. Locate arithmetic and bounds traps in the originating module. | [#48](https://github.com/kamilludw/arnie/issues/48) |
| [0.99.37](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.37.md) | **Directory reader errors**. Reject directory descriptors when opening a file reader. | [#46](https://github.com/kamilludw/arnie/issues/46) |
| [0.99.38](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.38.md) | **Recursion diagnostics**. Report exhausted native stack space before a non-tail call overruns it. | [#36](https://github.com/kamilludw/arnie/issues/36) |
| [0.99.39](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.39.md) | **Builtin call diagnostics**. Distinguish an unknown builtin or wrong result count from a misnamed identifier. | [#45](https://github.com/kamilludw/arnie/issues/45) |
| [0.99.40](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.40.md) | **Compound optional proofs**. Carry presence proofs along successful conjunctions and failed disjunctions. | [#52](https://github.com/kamilludw/arnie/issues/52) |
| [0.99.41](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.41.md) | **Unconditional true loops**. Recognize REPEAT AFFIRMATIVE as an endless loop unless a reachable break exits it. | [#54](https://github.com/kamilludw/arnie/issues/54) |
| [0.99.42](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.42.md) | **Pure interface implementations**. Permit a pure method to implement an effectful interface contract without hiding effects. | [#44](https://github.com/kamilludw/arnie/issues/44) |
| [0.99.43](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.43.md) | **Root project tests**. Allow dedicated test files next to a manifest entry without adding test declarations to production builds. | [#43](https://github.com/kamilludw/arnie/issues/43) |
| [0.99.44](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.44.md) | **UTC range handling**. Use zero offset for UTC across representable Unix milliseconds. | [#40](https://github.com/kamilludw/arnie/issues/40) |

## Compilation and ownership costs

| Version | Work | Issue |
|---|---|---|
| [0.99.45](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.45.md) | **Large literal compilation**. Reduce generated C and native compile cost for large scalar lists. | [#37](https://github.com/kamilludw/arnie/issues/37) |
| [0.99.46](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.46.md) | **Constant list reuse**. Avoid repeated allocation for constant lists in hot functions. | [#51](https://github.com/kamilludw/arnie/issues/51) |
| [0.99.47](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.47.md) | **Collection updates across calls**. Reduce copying when a function updates an exclusively owned list or map. | [#29](https://github.com/kamilludw/arnie/issues/29) |
| [0.99.48](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.48.md) | **Removing the last list item**. Provide immutable removal of the final item with efficient exclusive storage reuse. | [#30](https://github.com/kamilludw/arnie/issues/30) |
| [0.99.49](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.49.md) | **Owned byte buffers**. Reduce copying in concatenation and endian writes on unique buffers. | [#31](https://github.com/kamilludw/arnie/issues/31) |
| [0.99.50](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.50.md) | **Read-only record arguments**. Reduce unnecessary reference traffic on read-only record calls. | [#50](https://github.com/kamilludw/arnie/issues/50) |

## Numbers and text

| Version | Work | Issue |
|---|---|---|
| [0.99.51](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.51.md) | **Decimal float parsing**. Parse decimal text to binary64 with explicit failure and locale-independent syntax. | [#32](https://github.com/kamilludw/arnie/issues/32) |
| [0.99.52](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.52.md) | **Shortest float text**. Provide shortest round-trip decimal output while preserving existing documented formatting. | [#33](https://github.com/kamilludw/arnie/issues/33) |
| [0.99.53](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.53.md) | **Float bit conversion**. Convert binary64 to signed integer bits and back without numeric rounding. | [#39](https://github.com/kamilludw/arnie/issues/39) |
| [0.99.54](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.54.md) | **Float math functions**. Extend float math with inverse trigonometry, tangent, powers and cube roots. | [#38](https://github.com/kamilludw/arnie/issues/38) |
| [0.99.55](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.55.md) | **Unicode scalar encoding**. Build strings from validated lists of Unicode scalar values. | [#34](https://github.com/kamilludw/arnie/issues/34) |
| [0.99.56](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.56.md) | **String ordering**. Define deterministic string ordering for comparisons and sorting. | [#35](https://github.com/kamilludw/arnie/issues/35) |

## Collections, processes and images

| Version | Work | Issue |
|---|---|---|
| [0.99.57](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.57.md) | **Integer map keys**. Support integer keys while retaining existing string key behavior. | [#55](https://github.com/kamilludw/arnie/issues/55) |
| [0.99.58](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.58.md) | **Structural equality**. Compare compatible lists, records and sets by value. | [#53](https://github.com/kamilludw/arnie/issues/53) |
| [0.99.59](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.59.md) | **Immutable record updates**. Copy records with selected fields replaced in one expression. | [#41](https://github.com/kamilludw/arnie/issues/41) |
| [0.99.60](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.60.md) | **Partial variant inspection**. Provide explicit fallback handling for remaining variants while keeping ordinary matches exhaustive. | [#49](https://github.com/kamilludw/arnie/issues/49) |
| [0.99.61](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.61.md) | **Explicit child environments**. Offer opt-in environment inheritance for child processes while preserving existing defaults. | [#42](https://github.com/kamilludw/arnie/issues/42) |
| [0.99.62](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.62.md) | **PNG input compatibility**. Decode common RGB, indexed and grayscale PNG files with supported ancillary chunks. | [#47](https://github.com/kamilludw/arnie/issues/47) |


## Collection storage and lookup

| Version | Work | Issue |
|---|---|---|
| [0.99.63](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.63.md) | **Numeric string keys**. Reduce clustering in tables with decimal string keys. | [#59](https://github.com/kamilludw/arnie/issues/59) |
| [0.99.64](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.64.md) | **Small list growth**. Reduce allocation work for short lists. | [#60](https://github.com/kamilludw/arnie/issues/60) |
| [0.99.65](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.65.md) | **Append ownership traffic**. Reduce redundant retains during direct list append. | [#61](https://github.com/kamilludw/arnie/issues/61) |
| [0.99.66](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.66.md) | **Scalar list cleanup**. Skip per-element ownership walks for unmanaged list elements. | [#62](https://github.com/kamilludw/arnie/issues/62) |
| [0.99.67](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.67.md) | **List concatenation and filling**. Provide typed list concatenation and repeated element construction. | [#63](https://github.com/kamilludw/arnie/issues/63) |
| [0.99.68](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.68.md) | **Map insertion work**. Avoid redundant hash passes and growth copies on insertion. | [#64](https://github.com/kamilludw/arnie/issues/64) |
| [0.99.69](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.69.md) | **Integer set lookup**. Avoid temporary string allocation for integer membership tests. | [#65](https://github.com/kamilludw/arnie/issues/65) |
| [0.99.70](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.70.md) | **Constant table literals**. Reuse proven immutable map and set literals across evaluations. | [#66](https://github.com/kamilludw/arnie/issues/66) |
| [0.99.71](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.71.md) | **Repeated pure calls**. Eliminate repeated work for provably safe constant calls. | [#67](https://github.com/kamilludw/arnie/issues/67) |
| [0.99.72](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.72.md) | **Persistent list snapshots**. Reduce copying during append when earlier versions remain live. | [#68](https://github.com/kamilludw/arnie/issues/68) |
| [0.99.73](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.73.md) | **Nested collection updates**. Avoid redundant copies between consecutive updates of a temporary. | [#69](https://github.com/kamilludw/arnie/issues/69) |
| [0.99.74](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.74.md) | **Record field updates**. Reuse eligible list and priority storage through record updates. | [#70](https://github.com/kamilludw/arnie/issues/70) |
| [0.99.75](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.75.md) | **Table deletion and set union**. Reduce rebuilding for uniquely owned map and set operations. | [#71](https://github.com/kamilludw/arnie/issues/71) |
| [0.99.76](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.76.md) | **List front removal**. Reduce copying when repeatedly removing the first element. | [#72](https://github.com/kamilludw/arnie/issues/72) |
| [0.99.77](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.77.md) | **Slice iteration**. Iterate bounded list ranges without materializing the slice when safe. | [#73](https://github.com/kamilludw/arnie/issues/73) |

## Sorting, ownership and task scheduling

| Version | Work | Issue |
|---|---|---|
| [0.99.78](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.78.md) | **Adaptive sorting**. Reduce redundant comparisons and movement in key-based sorting. | [#74](https://github.com/kamilludw/arnie/issues/74) |
| [0.99.79](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.79.md) | **Stream cleanup scope**. Limit stream cleanup overhead to functions needing it. | [#75](https://github.com/kamilludw/arnie/issues/75) |
| [0.99.80](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.80.md) | **Record iteration ownership**. Avoid redundant ownership traffic for borrowed records in loops. | [#76](https://github.com/kamilludw/arnie/issues/76) |
| [0.99.81](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.81.md) | **Shared list reads**. Reduce contention among tasks reading the same immutable list. | [#77](https://github.com/kamilludw/arnie/issues/77) |
| [0.99.82](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.82.md) | **Bounded task scheduling**. Reduce thread creation and permit safe nested parallelism. | [#78](https://github.com/kamilludw/arnie/issues/78) |

## Arithmetic and text processing

| Version | Work | Issue |
|---|---|---|
| [0.99.83](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.83.md) | **Integer shifts and wrapping**. Add explicit integer shift and wrapping arithmetic operations. | [#79](https://github.com/kamilludw/arnie/issues/79) |
| [0.99.84](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.84.md) | **Unchanged text results**. Avoid copying text when replacement, trimming, joining or slicing returns the original value. | [#80](https://github.com/kamilludw/arnie/issues/80) |
| [0.99.85](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.85.md) | **Short string storage**. Reduce repeated allocation for empty and single-character results. | [#81](https://github.com/kamilludw/arnie/issues/81) |
| [0.99.86](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.86.md) | **Integer formatting**. Reduce conversion overhead for decimal integer output. | [#82](https://github.com/kamilludw/arnie/issues/82) |
| [0.99.87](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.87.md) | **Byte and text search**. Accelerate substring search while retaining existing offsets. | [#83](https://github.com/kamilludw/arnie/issues/83) |
| [0.99.88](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.88.md) | **Search from an offset**. Support continued search without copying the remaining input. | [#84](https://github.com/kamilludw/arnie/issues/84) |
| [0.99.89](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.89.md) | **Single regex match**. Reduce work for a single match relative to bounded multi-match search. | [#85](https://github.com/kamilludw/arnie/issues/85) |

## Buffered input and output

| Version | Work | Issue |
|---|---|---|
| [0.99.90](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.90.md) | **Buffered readers**. Reduce per-byte input overhead for line and structured readers. | [#86](https://github.com/kamilludw/arnie/issues/86) |
| [0.99.91](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.91.md) | **Buffered output fragments**. Provide explicit buffered output for partial lines. | [#87](https://github.com/kamilludw/arnie/issues/87) |
| [0.99.92](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.92.md) | **Stream write overhead**. Reduce repeated signal handling costs on stream writes. | [#88](https://github.com/kamilludw/arnie/issues/88) |
| [0.99.93](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.93.md) | **JSON encoding passes**. Remove redundant parsing of valid encoded JSON where correctness is proven. | [#89](https://github.com/kamilludw/arnie/issues/89) |

## Allocation and call costs

| Version | Work | Issue |
|---|---|---|
| [0.99.94](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.94.md) | **Small allocation costs**. Reduce measured allocator traffic for short-lived strings, lists and maps. | [#90](https://github.com/kamilludw/arnie/issues/90) |
| [0.99.95](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.95.md) | **Append and retain call overhead**. Reduce call overhead on frequently executed list append and ownership paths. | [#91](https://github.com/kamilludw/arnie/issues/91) |

## JSON and text processing

| Version | Work | Issue |
|---|---|---|
| [0.99.96](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.96.md) | **JSON record decoding**. Reduce temporary token storage during typed JSON decoding. | [#93](https://github.com/kamilludw/arnie/issues/93) |
| [0.99.97](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.97.md) | **Text case conversion**. Add string.lower and string.upper with explicit Unicode semantics. | [#94](https://github.com/kamilludw/arnie/issues/94) |
| [0.99.98](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.98.md) | **Constant string splitting**. Avoid repeated splitting of identical compile-time string inputs. | [#95](https://github.com/kamilludw/arnie/issues/95) |
| [0.99.99](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.99.md) | **Streaming character iteration**. Iterate over string characters without constructing a full intermediate list. | [#96](https://github.com/kamilludw/arnie/issues/96) |
| [0.99.100](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.100.md) | **Character slices**. Add string.slice over character positions without splitting the entire input. | [#97](https://github.com/kamilludw/arnie/issues/97) |

## Database and file efficiency

| Version | Work | Issue |
|---|---|---|
| [0.99.101](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.101.md) | **Reusable SQLite statements**. Reuse a prepared SQLite statement across multiple executions. | [#98](https://github.com/kamilludw/arnie/issues/98) |
| [0.99.102](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.102.md) | **File read memory usage**. Reduce peak memory for ioRead by avoiding redundant full-file copies. | [#99](https://github.com/kamilludw/arnie/issues/99) |

## Network and task costs

| Version | Work | Issue |
|---|---|---|
| [0.99.103](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.103.md) | **Listener burst capacity**. Handle bursts of simultaneous HTTP connections beyond the current TCP listen backlog of 16. | [#100](https://github.com/kamilludw/arnie/issues/100) |
| [0.99.104](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.104.md) | **Stack checks in nonrecursive helpers**. Reduce redundant guards on small calls in task programs where stack use is provably bounded. | [#101](https://github.com/kamilludw/arnie/issues/101) |
| [0.99.105](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.105.md) | **HTTPS connection reuse**. Allow bounded connection reuse for repeated requests to the same trusted origin. | [#102](https://github.com/kamilludw/arnie/issues/102) |
| [0.99.106](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.106.md) | **Shared field reads**. Avoid unnecessary reference count updates for read-only access to shared collection fields. | [#103](https://github.com/kamilludw/arnie/issues/103) |

## Collections and stream operations

| Version | Work | Issue |
|---|---|---|
| [0.99.107](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.107.md) | **Iteration over list literals**. Avoid temporary list allocation when iterating directly over a proven constant list. | [#104](https://github.com/kamilludw/arnie/issues/104) |
| [0.99.108](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.108.md) | **Zero-budget TCP reads**. Reduce system calls for immediate reads on idle TCP connections. | [#105](https://github.com/kamilludw/arnie/issues/105) |
| [0.99.109](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.109.md) | **Stream handle lookup**. Bound lookup work as open stream counts grow. | [#106](https://github.com/kamilludw/arnie/issues/106) |
| [0.99.110](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.110.md) | **Entropy call overhead**. Reduce host calls for repeated random.entropy requests while preserving the host entropy guarantee. | [#107](https://github.com/kamilludw/arnie/issues/107) |
| [0.99.111](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.111.md) | **Bounded append loops**. Reserve capacity once for loops with a proven append count. | [#108](https://github.com/kamilludw/arnie/issues/108) |
| [0.99.112](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.112.md) | **Bulk byte construction**. Add bytes.fromInts for converting an integer list to a byte sequence in one pass. | [#109](https://github.com/kamilludw/arnie/issues/109) |
| [0.99.113](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.113.md) | **Strict SQLite pools**. Give every pooled connection the same opt-in quoting rules as ioSqlOpenStrict. | [#15](https://github.com/kamilludw/arnie/issues/15) |

## Compiler diagnostics, performance and verification

| Version | Work | Issue |
|---|---|---|
| [0.99.114](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.114.md) | **Independent diagnostics**. Add version 2 JSON check diagnostics to the optional independent compiler without changing the production default. | — |
| [0.99.115](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.115.md) | **Diagnostic priority**. Specify and test source error priority when the output path is also invalid. Improve structured diagnostics for conflicting paths. | — |
| [0.99.116](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.116.md) | **Formatter stability at scale**. Fix a measured formatter scaling bottleneck using representative large import graphs. | — |
| [0.99.117](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.117.md) | **Incremental import invalidation**. Reduce unnecessary dependent rebuilds for private implementation changes. | — |
| [0.99.118](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.118.md) | **Checked IR constant folding**. Extend folding for a measured missing constant expression without changing traps. | — |
| [0.99.119](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.119.md) | **Redundant bounds checks**. Remove repeated bounds checks only where control flow proves safety. | — |
| [0.99.120](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.120.md) | **ARC lifetime verification**. Detect unbalanced ownership along error and early return paths in supported IR. | — |
| [0.99.121](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.121.md) | **Raster decode memory**. Reduce temporary pixel storage during PNG decoding by constructing the final packed representation directly. | — |
| [0.99.122](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.122.md) | **Conformance coverage expansion**. Add a separately versioned profile for import graphs, error guards and ownership while preserving suite 1. | — |
| [0.99.123](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.123.md) | **Prefixed map keys**. Reduce lookup probes for string keys with a common prefix and decimal suffixes. | — |
| [0.99.124](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.124.md) | **Shortest decimal conversion**. Reduce precision trials for values that require 17 significant digits. | — |
| [0.99.125](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.125.md) | **ASCII casing allocations**. Reduce temporary storage when changing the case of ASCII strings. | — |
| [0.99.126](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.126.md) | **Unicode table footprint**. Trim unused case mappings from generated programs that need only one casing direction. | — |
| [0.99.127](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.127.md) | **SQLite lease queue scaling**. Bound FIFO polling work when unrelated streams outnumber waiting leases. | — |
| [0.99.128](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.128.md) | **Deadline failure diagnostics**. Report the observed error and timing when process input or lease deadline assertions fail. | — |
| [0.99.129](https://github.com/kamilludw/arnie/blob/main/milestones/0.99.129.md) | **Literal iteration verification**. Compare optimized literal loops against an independent snapshot evaluator. | — |
