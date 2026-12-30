---
title: Language specification
section: REFERENCE
---
# Arnie 0.1 draft

This document defines the intended language. The [bootstrap profile](./guide.html) lists the subset available today. The [EBNF grammar](./grammar.ebnf) defines syntax. The rules here decide which syntactically valid programs are well typed. A program that violates a static rule must be rejected before execution.

## Release candidate two

0.99.0 retains the [proposed source and CLI contracts](#release-candidate-one) with one output restriction. On macOS ARM64, native `build` rejects a destination naming the running compiler, including hard links and symbolic links to it. Return 2 with an invalid output path diagnostic on stderr before invoking cc. A separate regular file containing identical bytes remains eligible. Require stable paths and exclusive access throughout the build. Other installed versions are separate files and receive no protection from this check.

## Native build diagnostic priority

On the mixed compiler and bootstrap, `build FILE [-o PATH] --json` requests structured diagnostics. Use the final flag by itself after the operands. A literal `-o --json` still names an output. Other combinations with this flag are usage errors. The default output is a.out.

With or without the flag, validate the source graph before testing the destination. A source rejection takes priority even for an alias of the running compiler. Return 1 with the usual source diagnostic, including the version 2 code and byte ranges in JSON mode. After successful translation, reject protected destinations with status 2. Neither failure invokes cc or modifies the destination. Both leave stdout empty.

For a rejected destination in JSON mode, write one LF-terminated object on stderr. Its fields are `version` (2), `code` (`InvalidOutput`), `output` (the destination spelling, or null for invalid UTF-8), `reason` and `suggestion` (human advice). Reason `compiler` identifies the running executable, `input` a protected project file and `invalid` a failed identity check, including a symbolic link loop. There is no source span for a path error.

Success is silent with status 0. Usage, input opening, temporary storage and host compiler failures can still report plain text and status 2. The guard does not test general writability or prevent concurrent replacement. Existing stable-path requirements apply.

## Release candidate one

For compatibility testing, 0.98.0 freezes the following proposal for the mixed compiler and C bootstrap on macOS ARM64. Use the default name policy and the implemented native subset of this specification and the [grammar](./grammar.ebnf). A freeze applies to documented behavior within the stated limits. Record any subsequent incompatible change explicitly in the version history.

* Source compatibility covers accepted programs and their observable semantics, including declaration spelling and visibility, evaluation order, checked arithmetic, purity, guarded errors, ownership and documented native library results. Programs violating static rules must still fail before execution.
* CLI compatibility covers documented public command forms on each driver, operand order, exit status, stream selection and structured output schemas. This includes version 2 check diagnostics with primary codes and half-open byte spans, canonical formatting, native build and argument forwarding after `run FILE --`. [Frozen suite 1](#frozen-conformance) pins ten observations independently of release numbering.
* Version strings, paths, toolchain identity, artifact hashes, timing, human diagnostic wording and generated C bytes can vary unless a command explicitly fixes them. Experimental IR and independent builds, internal generator switches and legacy name overrides are outside this proposal. No final stability decision is implied.

For `fmt FILE --stdout` and `fmt FILE --check`, FILE may start with two hyphens. Both flags also work before FILE. If the first operand is exactly `--check` or `--stdout`, it selects the mode. Prefix a literal filename matching either flag with `./` to put it first.

## Native built-in call diagnostics

Under the default naming policy, the mixed compiler and bootstrap report E019 for an unresolved direct `io` call with an uppercase letter immediately after the prefix or an unknown lowercase-initial operation on `map`, `list`, `set`, `string`, `bytes`, `int`, `float`, `time`, `random` or `priority`. Require a call parenthesis. Ordinary user identifiers keep their spelling rules and E004. A well-spelled unknown user function still receives E019 with declaration advice.

For these calls mark the callee, including the qualifier through the end of the member, excluding the parenthesis. Report E021 for the wrong argument count or number of binding targets. Distinguish the two in the suggestion. One list or optional value is one result. A standalone single-result qualified call gives E020. In a host call ending in a callback parameter, a final bare handler in an earlier argument position gives E021 before scalar lookup. Earlier syntax, type and effect checks may still fail first. See the [compatibility change](./history.html#09939--builtin-call-diagnostics).

## Restricted native bindings

On the mixed compiler and bootstrap the following effectful host calls return `(int, IoError?)`. Ordinary guarded result and discard rules apply even for sign. Evaluate inputs once in source order. An int passes by value. A bytes argument remains owned by the caller and live until the synchronous call returns. C receives a read-only address with an explicit byte length, including any zeros. A binding cannot keep, modify, free or return the address. Only a copied scalar can leave the wrapper.

* `ioNativeSign(value)` accepts every int and returns -1, 0 or 1 according to its sign.
* `ioNativeCount(data, byte)` counts exact matches in bytes. Require an int from 0 through 255 and a length that fits int. Empty input returns zero.
* `ioNativeAt(data, index)` reads an unsigned octet from bytes. Require a zero-based int index below the length. Empty input has no valid index.

Invalid ranges produce IoError.Argument. Count takes linear time. Sign and indexed reads take constant time. All three use constant extra space. Only the built-in fixture is supported. There is no declaration syntax, dynamic loading, pointer type or callback. Independent compilation and public IR omit these calls.

## Native deployment

Compiler executables and native programs target ARM64 Mach-O with macOS minimum 15.0. The driver passes `-target arm64-apple-macos15.0` to cc for native links, including temporary executables. There is no source option to change this target. Emitted C alone carries no deployment setting.

## Release provenance

On the mixed compiler and bootstrap, `arnie provenance ROOT` stages a trusted source release and runs a fresh `make -s CC=clang "CFLAGS=-O2 -Wall -Wextra -Wpedantic" build/arnie`. Both rebuilt compilers must report the source VERSION and invoking deployment target. Require a stable trusted source directory, tools and environment. The operation executes code from ROOT and discards the temporary build after hashing.

Success writes a compact ASCII JSON object with sorted keys and one final LF. Schema 1 has these fields.

* `schema` is the integer 1. `version` is the trimmed VERSION. `target` is the deployment triple.
* `toolchain.cc` is the first line of clang --version. `toolchain.flags` lists the common CFLAGS followed by -target, the triple and -std=c17. Makefile specifies individual object and link options.
* `inputs` maps relative names to lowercase SHA-256 hex digests of exact file bytes. Include Makefile, VERSION, tools/migrate_names.py and all .arn, .c, .h, .awk and .py files recursively under src. Exclude enclosing archive bytes, directory names above ROOT, file metadata and preexisting build products.
* `artifacts` uses the same digest format for build/bootstrap, build/arnie, build/scanner.c and build/driver.c.

With `--verify JSON` after ROOT, compare the report to the canonical bytes. Success returns 0 silently. A mismatch returns 1 and names the differing field or format on stderr. Invalid arguments, unreadable files, malformed JSON or build failures return 2. Reject unquoted `NaN`, `Infinity` and `-Infinity` as malformed JSON at any nesting depth. Verification never reads input paths or commands from the report. Hosts may differ in SDK or linker even with identical clang version lines. This checks a rebuild, provides no signature and excludes binary distribution archives, performance data and source files outside the stated set. The independent compiler omits the command.

## Native packages

On the mixed compiler and bootstrap, `arnie --version` prints `arnie VERSION arm64-apple-macos15.0` with the embedded release number and one trailing LF. Success returns 0. Extra operands report usage with status 2. A detected output failure returns 2.

`make package` builds the mixed compiler and writes arnie-VERSION-macos-arm64.tar.gz and .zip with matching .sha256 files under build/dist by default. Each expands into a versioned directory. Run `python3 -I manage.py install BIN_DIRECTORY` from that directory to create one hard link named arnie in an existing directory on the same filesystem. Installation fails on any existing destination. Each extracted package permits one active installation recorded in .installed. The remove operation requires the original destination path and directory identity and only unlinks a directory entry for the same regular file with unchanged content in a separate directory. Both operations require stable, trusted private directories and exclusive access. Neither changes the shell environment.

## Compiler identity

`arnie --build-info` takes no operands. Success returns 0 with empty stderr and a single LF-terminated ASCII line on stdout. Each field has the form `name=value`. Names in order are `driver`, `scanner`, `checker` and `emitter`. Values are `arnie` or `c`. Separate fields with one space. Extra operands yield usage on stderr, empty stdout and status 2. A detected output failure returns 2.

## Advisory checks

The mixed compiler and bootstrap accept `arnie vet FILE` with the same file or project directory as `check`. Check the full project first. Reject invalid source with the ordinary diagnostic on stderr and status 1, suppressing all findings. Usage, input and detected output failures return 2. On success return 0, including when advisories are present. Write one LF-terminated `file:line:column: Vnnn: message` per finding on stdout in checker encounter order, using one-based file lines and byte columns. A clean project produces no output. No flags, edits, linking or execution.

- V001 identifies a host `ioClose` result discarded directly with `STAY HERE _ =`. Parentheses are transparent. No tracking through aliases or other calls, and no proof that handles are closed.
- V002 marks each conditional with at least three enclosing conditionals. Both arms count equally. Other blocks do not increase this count.
- V003 marks each `string.concat` with a direct empty string literal on either side. No constant propagation or removal of parentheses around the literal.
- V004 marks each `TAKE IT BACK` result expression that may return a handle opened in this invocation. The first result of ioReader, ioWriter, ioTcpListen, ioTcpConnect, ioTcpAccept, ioSqlOpen, ioSqlOpenStrict, ioSqlOpenWith, ioSqlPrepare, ioSqlPool, ioSqlPoolStrict, ioSqlRequest and ioSqlCheckout starts a local handle. Parameters and other integer results start unmarked. Parentheses, local copies and optional wrapping or unwrapping preserve the mark. Assignment replaces it. After a conditional or match, keep a mark from any continuing arm, including an implicit alternative. Check loop bodies once and combine possible exits, including entry when zero iterations are possible. Do not infer propagation through later iterations, calls, aggregates or arithmetic. Explicit close leaves the ID marked because the caller would still get an invalid handle.

These checks add no obligations to other commands. They do not change the independent compiler, public IR, grammar, effect checks or ownership rules.

## Independent compiler

`make independent` adds `build/independent`. Its identity line is `driver=arnie scanner=arnie checker=arnie emitter=arnie`. The mixed compiler's `independent-host` takes no operands and writes the complete C17 host source to stdout. The host uses POSIX services. The default executable and source grammar are unchanged.

From the source root, `build/independent rebuild-c` takes no operands. It writes a C17 conditional with the exact scanner-ir translation of src/scanner.arn under `#ifdef ARNIE_SCANNER` and the driver-project-ir translation of src/driver.arn under `#else`. It closes with `#endif`. Each directive ends in LF. Translation occurs in this order and neither unit is published until both succeed. Invalid source returns 1 with its original diagnostic. Bad arguments or detected host I/O failures return 2. The bundle excludes the host and private header.

Use `check FILE` for experimental project checking. Add `--json` after FILE to request one LF-terminated version 2 object. Success writes `{"version":2,"errors":[]}` on stdout and returns 0. A rejection writes only the first diagnostic on stderr and returns 1. Usage and host I/O failures retain status 2 and text on stderr.

Failures include `version`, `code`, `file`, `message`, one-based `line` and byte `column`, and zero-based half-open byte offsets `start` and `end` in the original file. CRLF counts as two bytes. Inventory failures use a point at the start of the input. The `related` array can identify an annotated binding, a guarding error and its call, or an unchecked error's call. Annotated initializer mismatches include independent type strings in `expected` and `received`. Other types and `suggestion` are null. Structured checks prioritize a bad initializer over an unused binding. Plain diagnostics retain their existing order and format. The [frozen suite](#frozen-conformance) fixes primary codes and spans for its six rejections. Other messages, locations and accepted programs can differ from native checking. Unsupported names yield E007 at the unresolved identifier.

Use `emit-c FILE`, `build FILE [-o PATH]` or `run FILE [-- ARG...]` for scanner-ir checking and verified C emission. Directories and imports follow the same 128-file inventory rules. Rejected source yields status 1 with a text diagnostic and no published translation. Usage and host failures yield 2. Successful run forwards program status. Interface implementations can pass checking but fail lowering. No command retries with the bootstrap.

The independent compiler also accepts tokens, parse, typecheck, resolve, check-arnie, check-driver, ir, ir-opt, emit-ir, scanner-ir, driver-ir and driver-project-ir with one operand. Formatter support covers read-only `fmt FILE --stdout`, `fmt FILE --check` and `fmt-driver FILE` for regular files. It checks formatted bytes through a temporary descriptor, so a diagnostic can name /dev/fd. Use the mixed build for in-place or stdin formatting, counters, case runners, cache, jobs, manifests, inspection, parity and profiling.

## 1. Source and layout

Source is UTF-8 in files ending in `.arn`. An ASCII hash outside strings starts a comment ending at the physical newline. Blank and comment-only lines do not change indentation. LF and CRLF are equivalent. Insert a final newline at EOF if absent.

A suite starts exactly four spaces deeper than its header. Tabs are forbidden as indentation. Emit one INDENT on entry and one DEDENT per exited level, including at EOF. Reject a jump over a level or an empty suite. Inside paired delimiters, physical newlines are whitespace. A line beginning with a member-access dot continues the preceding expression. No semicolons or trailing block colons.

Inside `()`, `[]` and `{}`, continuation spaces do not affect suite indentation. A single dot after optional spaces on the immediately following line continues member access. A range marker `..` does not start a continuation. A hash comment can follow the receiver. Strings, including interpolations, must fit on one physical line. Delimiters in strings and comments do not affect layout. Source ranges retain physical line numbers, byte columns and original byte offsets including CRLF.

The production checker limits a physical line to 65,536 bytes and a logical line to 64 MiB including line endings. Each continued physical line adds a byte offset to a reusable table within the declaration storage budget. Formatting retains comment text and expression line breaks. It indents a leading dot one level beyond the statement, adds one level per open delimiter and aligns leading closers with their openers.

Match [keyword phrases](./keywords.html) at token boundaries with exactly one ASCII space between words. Preserve case and punctuation. No alias spellings. Lowercase primitive names, void, self, in and for are reserved. A lone underscore discards a binding and cannot be read.

### Identifiers

The C checker requires SCREAMING_SNAKE_CASE by default. An explicit `--strict-names` before the command selects the same rule. Require `[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*` (1–63 bytes) on every user-defined name, including import components, nominal types, variants, interface methods, fields and bindings. A malformed declaration produces E004. Single-token keywords `REPEAT`, `AFFIRMATIVE` and `NEGATIVE` are reserved. A keyword prefix may start a name. Host APIs, primitive types and Arnold phrases retain their spelling. References use exact spelling, including in interpolation. Types, functions, imports and lexical bindings must remain distinguishable. Constructors and qualified calls resolve through declarations.

Place `--legacy-names` before the command to check older source. In legacy mode use lowerCamelCase for functions, methods, parameters, fields and local bindings, PascalCase for records, enums, variants and interfaces, and lowercase for module components. The historical suite sets `ARNIE_NAMES=compat` only for subprocesses that exercise mixed generations. An explicit command-line selector takes priority. The independent compiler and experimental IR tools retain their own checks. Native constant declarations use the same name policy as functions.

### Migration assistant

`arnie migrate SOURCE [--output DIR]` accepts a source file or module directory in mixed or bootstrap builds. Read legacy and current names together. Split before capitals after lowercase letters or digits and at the last capital of an acronym before lowercase text. Uppercase the result and retain existing upperName spellings. Convert import directories with their references. Preserve filenames, comments, literal text, discard, host calls and keyword spelling.

Print a unified diff and directory changes to stdout by default. A current graph produces empty output. Export the same checked source graph only with explicit --output to a new directory. Never replace existing destinations. Reject overlapping names, reserved results, expansions beyond 63 bytes and manifest roots for manual review. Source and safety failures return 1, usage and filesystem failures 2. Keep the input and destination parent stable. Only reachable sources are exported. A failed copy can leave a partial new directory. Other files and metadata are outside the migration contract.

### Scanner output

`arnie tokens FILE` emits one ASCII row per token, with kind, start and end separated by single spaces and terminated by LF. Spans are zero-based half-open original byte ranges. KEYWORD includes the selected phrases and reserved words. NAME covers other identifiers. INT and FLOAT exclude signs. STRING includes quotes and interpolation. OP includes punctuation, operators and the discard underscore. Use the source slice to distinguish spellings.

SPACE and COMMENT retain runs of spaces and hash comments. BREAK marks physical newlines on blank and comment lines, inside paired delimiters and immediately before a member continuation. NL terminates a logical line. A missing final NL on code, INDENT and DEDENT occupy zero bytes. Place layout changes at the next code token or EOF. Finish with a zero-width EOF. Empty input yields only EOF.

Status 1 indicates a lexical error. Stderr reports a category and byte offset. UTF-8 and raw zero checks refer to the whole file at offset zero. Delimiter mismatches refer to the outer opening delimiter, string errors to the opening quote. Status 2 indicates usage or input failure. Only consume the stream after success.

### Syntax dump

`arnie parse FILE` reads one compilation unit without following imports. A successful dump has one LF-terminated ASCII row per node, with five space-separated fields `index kind start end first`. Indices begin at zero in source-order postorder. The subtree occupies indices first through index inclusive. To enumerate children from right to left, begin at index minus one and jump to each child's first minus one until below first. Leaves have first equal to index.

Use the half-open source byte range to recover spellings. Simple statements exclude NL. Suite-bearing nodes include their final zero-width DEDENT up to the next code token or EOF. The last row is module and covers the full file including trivia. Even an empty file has a module node.

This syntax pass follows the bootstrap profile with the [documented limits](./guide.html). It treats a STRING as one leaf and permits unresolved names. Lexical errors follow tokens. For syntax errors print an expectation and zero-based byte offset on stderr, preserve the first diagnostic and exit 1. Resume after the damaged logical line and any attached indented suite. If an expected indent is missing, retry at the current sibling. Stop parsing immediately after the sixteenth diagnostic, without a summary line. Failed dumps may contain incomplete subtrees. Usage and input errors exit 2.

## Name listing

`arnie resolve FILE` accepts a file or module directory with the bootstrap import rules. File IDs start at zero in discovery order. Each location is `fileID:byte` at the identifier’s first UTF-8 byte, counting from zero. The command writes LF-terminated rows, first headers across the graph and then lexical declarations and references in file order.

- `file ID module path` gives the root module as a dot and other modules as slash-separated components. The path occupies the remainder of the line. Use paths without line breaks.
- `kind location name type` lists import paths, function signatures, nominal declarations, parameters (`param`) and locals (`local`). Function signatures concatenate source tokens from the opening parenthesis through the result, prefixed by `effect` for DO IT. Nominal types repeat their kind. An unannotated binding uses `inferred`.
- `ref location name definition` links a lexical use to a declaration location. Qualified references include both qualifier and exported name. A plain assignment target links to its declaration without counting as a read.

The listing includes interpolation expressions. It excludes individual field and variant symbols, method dispatch, built-ins and implicit self. Member and type checks remain with the bootstrap. There is no requirement to have an entry for name inspection. Stop at the first name error or a failed syntax pass (up to 16 parser diagnostics). Exit 1 on source errors and 2 on usage or input failure. Discard partial output on failure.

## Frozen conformance

`arnie conformance --frozen COMPILER` on the mixed compiler and bootstrap runs suite 1 against one trusted executable. The suite in src/frozen.py fixes the inputs, order, phases and expected observations. A changed contract needs a new suite number. The existing differential command retains its original corpus and output.

Each case starts with `check FILE --json`. Six rejections fix the primary diagnostic code and half-open byte span. They cover a trailing semicolon, a wrong initializer type, an unknown local, an oversized integer, a pure function printing and a result read outside its guard. The remaining four cases also run `fmt FILE --stdout` and `run FILE` on the original bytes regardless of check outcome. They print the maximum int, fail on division by zero, fail on addition overflow and test arithmetic spacing and precedence, respectively.

A successful check requires a version 2 JSON object with an empty errors array on stdout. A rejection requires status 1 and a version 2 diagnostic on stderr. Compare only code, start and end within that diagnostic. Ignore JSON object order and whitespace. A nonfinite token anywhere in a diagnostic makes the entire diagnostic malformed. Retain unrecognized output and compare other streams byte for byte. Runtime failures require status 1 and the specified line and message. Successful formatting and execution require status 0.

Stdout is JSON with suite number, case count and ordered divergences. Each divergence has case, phase and differences. Changed fields hold expected and observed values in that order. A missing diagnostic is null. A valid success record is implicit in a successful check status. Exit 0 means agreement and 1 means differences. Missing executables, child timeouts over 30 seconds, signals, status 2 and statuses at least 128 abort with stderr and status 2. The suite covers single files only.

## Differential conformance

`arnie conformance [COMPILER]` compares this driver's bootstrap check with the chosen driver's typecheck. The candidate defaults to this driver. For successful checks the bootstrap JSON success record counts as silence. For failures compare primary code and half-open byte span, retaining unrecognized diagnostics as stderr. For each reference-accepted case also compare `fmt FILE --stdout` and `run FILE`. Compare status and both streams separately in every phase.

Stdout is JSON with a case count and ordered divergences. Each record names the case and phase and includes the source, generator seed (null for curated cases), and changed fields as reference/candidate pairs. Status 0 means agreement and 1 means differences. Usage errors, missing tools, a 30-second child timeout, signals and child statuses 2 or 128 and above abort with status 2.

The corpus pins calls, an incorrect annotation, runtime overflow, a guarded read outside its branch, a valid optional proof, a pure function calling an effectful one and an incomplete enum match. Seeds 17, 31, 41 and 53 generate arithmetic expressions, the last with a boolean operand. This profile excludes modules and full diagnostic text comparison between checkers. Both paths within one build share the same formatter and runtime.

## Experimental project check

`arnie check-arnie FILE` checks one root file or a directory plus its imports. `arnie check-driver FILE` enables private driver calls for checking the compiler driver. Both return 0 silently on success, 1 on a source error and 2 on usage or input failure. They never emit code or run a program. Body diagnostics include a code and a zero-based, half-open byte range on stderr followed by the path. Resolution errors use a path and byte position. Scanner and parser diagnostics remain textual.

Keep using `check` for release builds. The experimental path retains its 128-file inventory limit and limits recursive expression checking to 128 levels. The project checker does not guarantee identical diagnostics, declaration ordering, layout size checks, constant evaluation, interface method resolution or flow analysis for every program. It targets the executable bootstrap language. Draft features such as closures and parallel suites remain outside the checked subset.

## Comparison check

`arnie typecheck FILE` runs the experimental Arnie checker on a parsed file. Success is silent with status 0. On the first semantic error return 1 and write one LF-terminated JSON object to stderr, for example `{"code":"E010","start":255,"end":260}`. Compare those fields to the primary diagnostic from `arnie check FILE --json`. Offsets count original bytes from zero, end exclusive. Scanning and parsing keep their existing text diagnostics. Usage and input failures return 2.

Compare direct scalar calls, parameter types, ordinary returns, print effects, direct optional tests and guarded results, continuing branches and enum arm coverage. Use `check` as the authority. The comparison pass does not perform complete name resolution, declaration validation, import traversal, constant or test checking, builtin typing, member dispatch, interpolation analysis or collection checks. It may accept an unchecked member or reject a valid program. Qualified expressions use their leading name. Payload constructors, pattern arity, compound assignments, mutable proofs across loops, error reassignment, multi-result tail calls, operator precedence and nested optional expressions are incomplete. It limits recursive expression checks to 128 steps.

In 0.18.0 the bootstrap accepted all 40 top-level example files. The Arnie pass accepted 26. The remaining primary errors are listed below. The spellings and byte ranges below refer to the 0.18.0 sources. Reproduce from that release with `for f in examples/*.arn; do echo "$f"; build/arnie check "$f" && build/arnie typecheck "$f"; done`. Host calls, collection literals, record and interface declarations, qualified imports and conversion results account for these differences.

| Example | Code | Byte range | Source |
|---|---|---|---|
| arguments | E007 | [40,50) | `ioArgument` |
| bytes | E010 | [280,289) | `NO CHANCE` |
| declarations | E010 | [55,66) | `batch.first` |
| deletion | E007 | [39,40) | `{` |
| floats | E010 | [219,228) | `NO CHANCE` |
| growth | E007 | [43,44) | `[` |
| interfaces | E007 | [57,71) | `WHAT'S IN THIS` |
| lists | E007 | [76,77) | `[` |
| maps | E007 | [38,39) | `{` |
| parallel | E010 | [64,78) | `maths.twice(8)` |
| records | E007 | [140,146) | `Ticket` |
| stream | E007 | [96,104) | `ioReader` |
| strings | E007 | [151,156) | `Label` |
| tree | E007 | [191,195) | `Node` |

## 2. Programs and scopes

The bootstrap shares 64 MiB of storage among declaration tables, indexes, call graph data, argument slots, result lists, binding targets, optional flow facts and coverage tables for active matches. Exceeding this budget or failing to allocate that storage produces E008 with the message `declaration storage exhausted`. There are no separate count limits for locals, functions, parameters, records, fields, enums, variants or payloads. A name can be reused after its scope ends. The command `arnie check FILE [--json|--stats]` performs semantic checks without emitting C. On success `--stats` writes one JSON object with integer counts for local name comparisons (`name_probes`), generated C bytes (`emitted_bytes`, always zero for checks), static enum matches (`match_dispatches`) and their total explicit arms (`match_branches`, including nested matches and excluding generated defaults). Failure retains the default text diagnostic with this flag.

The bootstrap command `arnie test FILE [--json]` requires at least one top-level `COME OVER AND FIND OUT` declaration with a string name and a nonempty effectful block. Each declaration is a separate case, even with repeated names. Check the whole file before executing cases in declaration order. Check, format and test accept a test file without an entry. Test skips the entry. Ordinary builds and runs omit tests after validation.

Only a test block may contain `NO FEAR`. Evaluate its bool expression once using ordinary short circuit rules. False stops that case with expected AFFIRMATIVE and actual NEGATIVE. Checked arithmetic traps also fail just that case. Text reports PASS or FAIL with the name, any failure and captured output. JSON writes a `tests` array of `name`, `passed` and `output` plus integer `passed` and `failed` counts. Failures include `message`. Assertions also include boolean `expected` and `actual`. Assertions and arithmetic traps identify the failing expression by one-based line and byte column and zero-based half-open byte offsets `start` and `end`. An abnormal process termination can lack a location. Exit 0 for all passing, 1 for failed cases or source errors and 2 for setup errors. Source diagnostics go to stderr before a summary can be produced.

The mixed compiler and bootstrap accept `arnie test FILE --deterministic` alone, with ordinary text reports and exit codes. Each case starts in a fresh empty temporary working directory whose absolute path is available as TMPDIR. The parent removes it after success, failure or child termination. Cleanup skips symlink targets and descends at most 128 directories below the root. Setup or cleanup errors return 2. Forced termination of the runner or cleanup failure can leave files. Directory names vary. Paths outside this directory remain accessible and receive no cleanup.

Each case starts `time.wall()` and `time.monotonic()` at zero. Both read the same signed millisecond counter. Only `task.wait` advances it, jumping without sleep to the earlier future cutoff or expiry. Immediate outcomes and invalid waits leave time unchanged. Cancellation still wins ties. Polling alone never advances time. Host I/O deadlines including `ioRunTimed` remain real.

Task calls and worker stripes execute inline in launch order, including nested calls. Queues pull one item per receive. The runner unsets ARNIE_TASK_TRACE for these cases. Ordinary checking, ownership, effects, guarded errors and argument order apply. Other environmental inputs and external processes remain uncontrolled. This mode is unavailable to independent compilation and IR runners.

The mixed compiler and bootstrap accept `arnie test FILE --coverage` as a separate native test mode. It retains the JSON test fields and exit codes above and adds a `coverage` object with integer `version` 1, `statements` and `branches` (each with integer `covered` and `total`, including zero) and an ordered `points` array. Every point has `file`, `function`, one-based file-local `line` and byte `column`, zero-based half-open file byte offsets `start` and `end`, `kind` and boolean `hit`. Order follows function emission and source order within each function. A point is hit if any case reached it, including failed cases.

Count each source statement in named functions and methods across the checked graph once, including uncalled bodies. A `statement` spans its logical line from first non-space byte through the last byte before the final line ending. Count it on entry, even when evaluation traps. After each WHAT IF THIS IS A DREAM header or REPEAT header with a condition or collection, record `true` and `false` points at the same span for the two decision results, including an implicit else or ordinary exhaustion. Early exits do not imply exhaustion. Count each explicit match `arm` at its variant name and a fallback once at the full `I GUESS NOT` phrase. Exclude unconditional loop back edges, expression-level branching, test, entry and benchmark suites and synthetic code. The point table shares the 64 MiB declaration budget. This mode takes no other flags.

The mixed compiler and bootstrap also accept `arnie test FILE --property NAME --seed INT`. Supply a signed 64-bit decimal seed with optional leading minus. NAME selects a root function with one int parameter, one bool result and no effects. Check the whole project. Only this function runs as a property, even if ordinary tests or an entry are present. Neither is required. This mode has text output only. Existing test exit codes apply.

Run up to 100 isolated trials. For indices 0 through 94 use `random.at(seed, index) % 2001 - 1000`, then use 0, 1, −1, 1000 and −1000. Stop on false, a checked trap or abnormal termination. Report the seed, one-based trial, original input and a fixture call. For nonzero input try zero, then bisect toward the last matching failure from zero, rounding toward zero. Keep a candidate only for the same failure kind and source span when available. Stop when the endpoints are adjacent or zero fails the same way. This finds a reproducible example without guaranteeing global minimality for nonmonotonic predicates. No timeout or exhaustive coverage is implied. The independent and IR runners have no property mode.

The command `arnie bench FILE [--json]` requires at least one top-level `LET'S KICK SOME ICE` with a string name. Each block follows the rules for a pure parameterless function returning int. Validate the whole file, then run only benchmarks in declaration order. Check, format and bench accept benchmark files without an entry. Other commands skip benchmarks after validation.

One operation calls the block once. Discard two warmup batches, then time nine batches of 64 operations each on a monotonic clock. JSON lists `benchmarks` with integer `passed` and `failed` totals. Successful entries contain `name`, the last returned `checksum`, `warmups` in batches, `operations_per_sample`, total measured `operations`, ordered batch durations `samples_ns`, their median `median_ns` and median absolute deviation from that median `mad_ns`. The additional `allocations` field counts direct malloc, calloc and realloc requests in generated C during the measured operations, including joined tasks. Each request counts once regardless of size or address reuse. Exclude warmups, stack storage, allocator internals and allocations inside linked libraries. The experimental bench-ir runner uses the same field. Failures and exit codes follow test conventions.

For checked integer overflow, zero divisors and byte or list bounds failures in multi-file programs, the mixed compiler and bootstrap report `FILE:LINE:COLUMN: MESSAGE`. Use the root basename or the project-relative import path with a leading `./`. A locked dependency uses its logical module directory for both registry and vendored copies. Coordinates identify the failing expression's first byte, counting lines and byte columns from one in that file. Run and built programs (including debug builds) write one line to stderr and exit 1 outside live HTTP handlers. Single-file programs retain `line N: MESSAGE`. Text test and benchmark reports identify the source file. JSON retains the existing schema with file-local line, column and half-open byte offsets and no file field.

The mixed compiler and bootstrap accept `trap(EXPR)` as a statement in pure and effectful suites. A legacy user function named trap takes precedence. Require exactly one string (E021 for an argument count mismatch, E010 for the wrong type). Evaluate the expression once in ordinary source order under the current effect rules. Check pending errors as on return (E020). The path terminates and a following statement in the same suite is unreachable (E015).

Outside [live HTTP handlers](#serving-loopback-http), write `FILE:LINE:COLUMN: trap: ` followed by the complete message bytes and LF to stderr and exit with status 1. Use the root file name or a project-relative import path starting with `./`, and the one-based file-local line and byte column of `trap`. Ordinary traps have no catch or stack unwinding. It can terminate all tasks. Recoverable errors remain checked. Independent compilation and public IR omit this statement.

Outside live HTTP handlers, when tasks in a parallel suite or worker stripes trap concurrently, report exactly one complete failure. The selected failure is unspecified. Its location, message and status follow the same rules as a lone failure, including for checked arithmetic, byte and list bounds and task stack exhaustion. Other tasks need not complete. Test and benchmark processes reserve stderr for failure metadata and message bytes and omit scheduler trace records even with `ARNIE_TASK_TRACE=1`.

In tests and benchmarks fail only the current case. Report `trap: ` and the message with the location of the four-byte name. Text reports use the source path. JSON retains the existing failure schema with file-local coordinates and half-open byte offsets. Property shrinking distinguishes an explicit trap from other failures at the same location.

On the mixed compiler and bootstrap, `HASTA LA VISTA, BABY EXPR` requires effects (E018) and one int expression (E010 for a type mismatch). Check pending error obligations as on return. The path terminates, so a following statement in the same suite is unreachable (E015). Calling a DO IT function can still fall through. Evaluate the expression once in ordinary left-to-right order. A value from 0 through 255 inclusive overrides ioStatus and ends the program. Otherwise print `line N: exit code out of range` on stderr at runtime and select 1. Never truncate or wrap the value.

An explicit exit releases temporaries, locals and parameters across the active call chain and performs normal scope cleanup, including queues, streams and scoped temporary paths. No further Arnie statements or callbacks run. Cleanup errors do not replace the chosen status. Test cases exit independently. Zero passes that case and any nonzero status, including a range failure, reports a nonzero explicit exit at the statement in the test report. Benchmarks are pure. This contract excludes independent compilation and public IR.

An executable has exactly one top-level IT'S SHOWTIME suite. It is effectful and falls through with status zero unless ioStatus selects another status. A library has no entry. A directory is a module. Imports precede declarations, name a module explicitly and cannot form cycles or execute code. References to imported symbols use the module name. Public declarations start with TURN IT ON and require a preceding documentation comment. Definitions are private by default.

Outside manifest projects a bootstrap file operand selects only that root file. A directory operand selects all regular .arn files directly inside it. Each import names a nonempty directory relative to that root, even inside dependencies. Legacy dot-separated components use lowercase letters and optional trailing digits or further lowercase letters, obey the 63-byte name bound and exclude reserved names, list and map. The last component binds the qualifier throughout the importing module. Declare it once, before declarations in its file. Cycles, ambiguous or unused imports and imported entries are errors.

For a library file, the mixed and bootstrap formatters keep private siblings in the same module and resolve imports from the nearest parent of the module directory containing a regular main.arn. Search from the physical source location, independently of the working directory. A nonregular main.arn stops the search. Without a project marker use the module directory. A project manifest governs local module identities and dependencies. The formatter validates the candidate, its siblings and their imports within the 128-file limit. It does not check unrelated project sources. Entry, test and benchmark files keep their file-relative base. Missing imports prevent preview and replacement.

### Native embedded assets

After the module line, only the root arnie.mod may interleave `asset PATH` lines with requirements. Use one space and LF. PATH is a unique project-relative name of 1 to 255 ASCII bytes. Separate nonempty components with slash. Allow letters, digits, underscore, hyphen and dot except for the components `.` and `..`. Each intermediate component must be a real directory and the leaf a regular file. Reject symlinks at any component. Check all files during project loading, including unused ones. Allow 64 files and 1,048,576 bytes total, including empty files. The manifest size and compiler storage limits still apply. Invalid paths, duplicates and missing files give E007. Exceeding the count, path or byte limit gives E008.

In the mixed compiler and bootstrap, `bytes.asset(string)` evaluates its argument once and returns optional immutable bytes. Match the exact listed name by byte equality from any module. A miss returns `NO CHANCE`, including outside projects. Empty files are present. Lookup is pure and performs no runtime I/O. Guard the result before use. The independent compiler and public IR omit this operation.

Keep the tree stable throughout compilation. Protect the listed files from output aliases, include them in build reports and invalidate all cached bodies on path, order or content changes. Identical inputs across roots give identical normal generated C. Native executable reproducibility also depends on the host toolchain.

### Module manifests

The mixed compiler and bootstrap accept `arnie new [DIR [NAME]]`. Defaults are the current directory and APP. The parent must exist. The target must be empty or absent. Create arnie.mod and main.arn with exclusive writes. A write failure can leave a partial project. The command returns 2 on invalid arguments or filesystem errors.

An arnie.mod at the operand root selects project rules during graph loading. Require a regular main.arn. The only additional root sources allowed are regular files ending in `_test.arn`. Require a regular manifest starting with `module NAME` followed by LF. NAME begins with A through Z, uses uppercase ASCII letters, digits and single interior underscores and has at most 63 bytes. Each reachable imported directory must declare the root identity followed by a dot and its exact dotted import path. The full identity fits 255 bytes. Intermediate directories need manifests only if imported. Unreachable local directories are ignored. Local module manifests contain just the identity line.

In the mixed compiler and bootstrap, `test DIR` and `test DIR/main.arn` select main.arn followed by all root `*_test.arn` files in bytewise filename order. A direct `test`, `check` or `fmt` on a root test selects that file first, then main.arn. The direct test command also runs any inline cases in main.arn. The files share the root module, including private names and the usual import rules. Keep IT'S SHOWTIME in main.arn. An entry in a selected test file gives E009. Test declarations use ordinary case semantics. Formatting validates project identities, dependencies and assets and rewrites only the requested source. The 128-file test and format limit includes the selected root sources and imports.

A combined test can succeed when main.arn refers to a helper declared only in a test file. Check the production graph separately. Checking the directory or main.arn, running and building exclude dedicated test files and their imports. A test file cannot serve as a build or run operand. Omitted sources stay outside generated C, cache keys and build reports. Existing root test files are protected from output aliases. A path explicitly listed as an asset remains an input. Discovery applies only to the manifest root. Imported directories retain their existing source selection rules.

### Local version resolution

Root and registry manifests may append lines of the form `require MATHS >=1.0.0 <2.0.0`. Use single spaces and LF. Names obey root identity rules. Each version has three decimal components between 0 and 999999 with no redundant leading zeros. Require a nonempty interval including its lower endpoint and excluding its upper endpoint. A release lives under registry/NAME/X.Y.Z relative to the project root and declares `module NAME`. Ignore non-version entries. Every attempted release needs a valid manifest, even when another release would work.

Resolve all requirements before loading imports. Assign one version per name in order of first mention, starting with the root requirements and appending each selected manifest's requirements in file order. Try releases in descending numeric order and return the first complete acyclic assignment satisfying every range. Backtrack on dependency cycles, missing releases and incompatible ranges. On exhaustion report a conflict from the last failed branch or a cycle edge. Invalid manifests stop the search. A requirement on the root forms a cycle.

An exact one-component import of any selected package reads its release directory instead of the local directory of that name. Other imports remain root-relative. Only imported source files enter the compiler. All selected manifests enter the build report and output protection. Keep registry contents stable during a build. Resolution requires no network access.

Limits are 16384 bytes per manifest, 64 package names excluding the root, 256 active requirements, 128 releases per searched package and 4096 candidate attempts per resolution. The existing compiler storage budget also applies.

### Dependency lockfiles

In a manifest project the mixed compiler and bootstrap accept `lock PROJECT` and `upgrade PROJECT`, where PROJECT is the directory or its main.arn. With no arnie.lock, regular commands retain version search and write nothing. The lock command checks the project and creates arnie.lock if absent. If present, lock and ordinary project loading verify it without modification. Use each pinned release as the only candidate, enforce the manifest constraints and reject missing, changed, extra or reordered records. Missing artifacts and digest mismatches are errors even when newer releases are available. Include the lock in build reports and protect it as an input.

Upgrade ignores the old selection and digests, resolves against the current registry, checks the resulting program and atomically replaces arnie.lock on success. Both writers require a regular lockfile if one exists. Keep inputs stable and serialize writers. The independent host verifies locks but cannot create them.

Store SHA-256 of the exact root arnie.mod bytes followed by one name, release and SHA-256 per selected package in first-mention order, including transitive and unimported selections. Each package digest covers its arnie.mod and all direct source files (names longer than four bytes ending in .arn). Sort filenames by raw byte order. For each, hash the filename bytes, a zero byte and the 32 raw SHA-256 bytes of its contents into one running SHA-256. Exclude absolute paths, timestamps, local sources and unrelated files. Limit the lockfile to 16384 bytes and each hashed release to 128 source files. Use single spaces, lowercase hexadecimal digests and LF as in the grammar.

### Vendored dependencies

The mixed compiler and bootstrap accept `vendor PROJECT` with either project operand. Require a checked, locked project. Copy only the files covered by each package digest into arnie.vendor/NAME/X.Y.Z at the root. This includes all selected packages, even unimported ones. Publish the complete tree by renaming a temporary sibling. Serialize writers and keep inputs stable. An I/O failure can leave a hidden staging directory. Repeating the command verifies the existing selection without writing.

The presence of arnie.vendor selects vendored loading for the shared graph loader. Require real directories at the store, selected package and version levels and regular files for all locked inputs. Require both arnie.mod and arnie.lock. Reject upgrade, missing releases and stale digests without consulting registry or the body cache for replacements. Ignore unselected releases and unrelated files. Moving the entire store away restores registry resolution. Existing lock and graph limits apply, including 64 packages and 128 direct sources per package. Build reports identify the store through relative input paths. Protect every hashed source from output aliases even when unimported. Reproducibility covers generated C for identical program inputs and compiler settings. Native artifacts depend on the host toolchain.

Source formatting remains file based. A root arnie.lock without arnie.mod is an error. Without either file or arnie.vendor existing graph rules apply. Source counts exclude manifests. In the mixed compiler and bootstrap, check, run, build, emit-c and explain allow up to 10,000 reachable source files and 10,000 modules including the root. Reject the first excess with E008. Other graph commands and the independent compiler retain the 128-file limit. Package hashing retains its own 128-source limit per release. The build report includes the bytes of every loaded manifest. Output paths must avoid all these inputs.

The mixed compiler and bootstrap accept `doc FILE` for a checked file or directory. Write one UTF-8 HTML page to stdout in source discovery order. Include each reachable public declaration with its immediate `##` comment, module-qualified heading for imports, source signature or type members, function and interface method effects and all variants of a guarded final optional enum on multiple returns. Omit implementation bodies and private declarations. Escape HTML text and omit blank and comment-only lines from displayed code.

Use zero or more root test suites as verified examples. Display their source and execute each with the native test runner. Exclude the entry, benchmarks, imported tests and captured output. A check error or failing example reports on stderr and returns 1 without a page. Usage and tool failures return 2. Success returns 0. Existing input limits apply, including 128 files. The independent compiler has no documentation command. Examples run with the caller’s permissions and have no timeout.

The commands `describe FILE` and `context FILE` check the same file or directory graph as check. Describe selects public declarations across all reachable modules. Context includes private ones too. Both return one newline-terminated JSON object with integer version 1, a symbols array and a boolean truncated. Normal source errors produce diagnostics without a report.

Each symbol has a module (root `.` or slash-separated root-relative import path), name, public boolean and kind. Declaration table order is records and enums together, interfaces, functions and finally constants, in discovery order within each group. A constant has kind `constant` and a type of `int` or `bool`. Its value is omitted. Records have fields with name and type. Enums have variants with name and payload type array. Interfaces have methods with name and signature, omitting implicit self. Function and method signatures include an effect boolean for DO IT, ordered params with name and type, results as an array including void for a void result, and error. Error names the guarded final optional enum of a multiple return without its question mark, otherwise null. Type strings qualify imported declarations with their module path and a dot. Implementation bodies, built-ins, tests, entries and locals have no individual symbols.

Supply each of `--name NAME`, `--module PATH` and `--bytes N` at most once in any order after FILE. Filters intersect and compare exact case-sensitive top-level names and module paths. The default output is unlimited. N is decimal, from 64 to SIZE_MAX. Include the longest filtered prefix of whole symbols that fits with the envelope, reserving space for false and the final newline. Set truncated when any matching symbol was omitted. Invalid options exit 2.

**Release compatibility.**

The mixed compiler and bootstrap accept `compat OLD NEW` with two describe operands. Check both graphs using the current compiler, with up to 128 files each. Print one change per line to stdout. Exit 1 if any line begins with breaking, otherwise 0. Identical surfaces give empty output. On invalid arguments, source or tool failure return 2 and diagnose on stderr. Source failures produce no partial comparison.

Compare root module identity first (absence shown as a dash). A change is breaking. Report metadata for changes to declared asset paths, requirement ranges by owner and target, and selected dependency versions. These lines alone do not change the exit status. Ignore manifest ordering, lock digests and asset contents.

Compare all reachable public symbols by dotted module path and name in lexical order, including imported dependencies. A new declaration is additive. Removal, a kind change, a constant type change or any change to declared effect or ordered argument and result types is breaking. Include callback types. Parameter names are positional details. Compare members by name, ignoring declaration order. Adding or removing a required field, interface method or enum case is breaking, as are field type, method signature and ordered payload changes. Adding a case can invalidate an exhaustive match. Report a new or removed declaration once without listing its members.

This conservative source comparison uses describe types. It omits implementations, private declarations, documentation, binary layout and runtime behavior. A clean comparison cannot establish behavioral compatibility.

The optional build arguments `--cache DIR` enable reuse of checked module bodies. `--rebuild DIR` forces replacement for the current inputs. Without either flag the compiler ignores cached results. `explain FILE --cache DIR` reports hit or miss in discovery order after checking declarations. Source changes invalidate the containing module. Dependency interface changes invalidate importers. The bootstrap can also invalidate other modules when shared declaration text, language features or compilation-wide line bases change. All inputs must remain stable throughout a build.

Use a trusted directory dedicated to Arnie on one host with a shared process ID namespace. Concurrent builds must use separate outputs. Evict complete entries by unlinking individual `.body` files. Missing and truncated entries count as misses. Do not modify files in place during a build. Both cache build modes attempt to delete abandoned regular files named `pending-arnie-PID-XXXXXX` with a decimal process ID and six alphanumeric suffix characters. The directory and this naming pattern are reserved for the compiler. Explanation is read-only. There is no size cap or automatic eviction of complete entries.

Append `--jobs N` to build (after output and cache options) or emit-c. N is a decimal integer from 1 through 32. The default is one. Only body checks and emission run concurrently. The compiler reports the first error in serial order. Build accepts a further `--stats` to print peak outstanding body jobs as JSON on stderr after successful checking. Serial mode counts one body pass even for a warm cache.

The mixed compiler and bootstrap accept one optional `--debug` or `--release` after output, cache and job options (including stats) and before any manifest option. Debug selects `-O0`. Release and omitted selection use `-O2`. Each selects only the native optimization level. Preserve arithmetic and bounds checks, trap lines and generated C. The mixed driver's manifest records the selected compiler flag. Repeating or combining selectors, including with instrumentation (`--trace` or `--profile`), is a usage error. Option operands may still be named like selectors. Independent compilation omits these selectors. Reproducibility covers flag selection and generated C. Executable bytes depend on the host linker, and even repeat debug builds can differ in Mach-O UUID and signature bytes.

The installed driver accepts one final build option, `--manifest` or `--verify-manifest JSON`. After successful linking, --manifest writes one compact ASCII JSON object with sorted keys and a final LF to stdout. Schema 1 records target (the explicit deployment triple), toolchain (Arnie version, first cc --version line and compilation flags), inputs (paths relative to the entry directory or directory root) and artifacts (c and executable). Each input and artifact value is a lowercase SHA-256 digest of the original bytes. Output paths and timestamps are omitted.

Verification regenerates C and reads the existing executable without linking or running it. Require byte equality with the canonical report. Success is silent. Differences return 1 and malformed JSON or host failures return 2. Neither mode authenticates the report. Inputs must remain unchanged throughout compilation and hashing.

A nonempty top-level `##` comment must immediately precede TURN IT ON. Functions, constants, records, enums and interfaces can be public. Use qualified names for external constants, types, constructors and calls. Resolve unqualified names locally to the module. Libraries with a public declaration can be checked without an entry. Build and run require exactly one entry. Imported test and benchmark bodies are checked but never scheduled by the root runners.

Top-level names are resolved before function bodies. No overloading or shadowing. Local scope starts after the initializer and ends at the enclosing DEDENT. Reject duplicate declarations, unused bindings and imports, unread parameters and unreachable statements. A write alone does not count as reading a binding. Compound assignment reads the previous value. STAY HERE binds an immutable value. LIQUID METAL permits local reassignment with the same type. Constants must be computed at compile time. Mutable globals are forbidden.

### Named constants

The mixed compiler and C bootstrap accept `JUDGMENT DAY IS INEVITABLE NAME = expression` at module scope. Infer int or bool from literals, references to constants, grouping, unary minus and !, integer arithmetic, comparisons and logical operators. Use ordinary precedence and checked arithmetic. Check both operands for static faults even when a logical result is already known. Reject calls, interpolation, other types and runtime data. There is no runtime initializer.

Resolve names throughout the module, including later declarations and siblings. Imported constants require a qualifier and public visibility. As with functions, unused private declarations are allowed. Check every initializer before bodies. A dependency cycle or shadowed name is E009. Reassignment is E013. The 128 active expression limit includes nested initializers reached through references. Already evaluated constants require no additional recursion. Exceeding this limit or the shared 64 MiB declaration budget gives E008.

## 3. Values and expressions

| Type | Contract |
|---|---|
| int | Signed 64-bit, no wraparound |
| float | IEEE 754 binary64, round to nearest, ties to even |
| bool | Exactly AFFIRMATIVE or NEGATIVE |
| string | Immutable valid UTF-8, length in Unicode code points |
| bytes | Immutable sequence of octets |
| T? | A T or NO CHANCE |
| [T], {K: V}, {T} | Homogeneous list, insertion-ordered map, insertion-ordered set |

A native list literal evaluates each element once from left to right. Every evaluation creates a list value with the usual snapshot semantics. The mixed compiler and bootstrap may copy an array of homogeneous scalar literals into fresh storage in one operation or share immutable storage across calls. Updating a shared list must preserve the values seen through aliases, active iterations, parallel readers and later calls. Integer range checks and floating-point conversion match those for individual literals. The emitted C representation and allocation count may vary.

In the bootstrap, one `?` is permitted on int, float, bool, string, bytes or a declared record or enum in fields, parameters, results and local annotations. An initializer, assignment, argument or return expecting T? accepts T, T? or `NO CHANCE`. Inference preserves optional types. A bare absence has no inferred type. The operators `==` and `!=` accept absence on either side of an optional and test presence alone. Other reads as T require proof. Optional values have no implicit truth value.

The pure expression `string.concat(LEFT, RIGHT)` evaluates exactly two string arguments once each, left to right. Its result contains their UTF-8 bytes in order, without normalisation. Empty inputs are valid. Comparison uses content. Neither operand changes.

The following pure calls evaluate arguments once from left to right. Bytes support content equality and inequality, including embedded zeros. Decode before printing or interpolating. No operation normalises text.

| Call | Result |
|---|---|
| `bytes.encode(S)` | UTF-8 bytes of string S |
| `string.decode(B)` | string? containing the decoded bytes, or NO CHANCE for malformed, truncated, overlong, surrogate or out-of-range input |
| `string.length(S)` | int count of Unicode code points, including U+0000 |
| `string.lower(S)` | string with the full default lowercase mapping of string S |
| `string.upper(S)` | string with the full default uppercase mapping of string S |
| `string.codePoints(S)` | [int] of Unicode scalar values of string S, in order from the first code point to the last |
| `string.fromCodePoints(XS)` | string? containing the UTF-8 encoding of the Unicode scalar values in [int] XS, or NO CHANCE for an invalid value |
| `string.hasPrefix(S, Q)` | bool indicating whether string S begins with string Q |
| `string.hasSuffix(S, Q)` | bool indicating whether string S ends with string Q |
| `bytes.search(B, Q)` | int? first byte offset of bytes Q in bytes B |
| `bytes.searchFrom(B, Q, FROM)` | int? absolute byte offset of the first Q starting at or after int FROM in bytes B |
| `bytes.searchLast(B, Q)` | int? last byte offset of bytes Q in bytes B |
| `bytes.split(B, Q)` | [bytes] fields of bytes B separated by bytes Q |
| `bytes.hasPrefix(B, Q)` | bool indicating whether bytes B begin with bytes Q |
| `bytes.hasSuffix(B, Q)` | bool indicating whether bytes B end with bytes Q |
| `string.search(S, Q)` | int? index of the first occurrence of Q in S, counting code points from zero. Empty Q gives 0. Absence gives NO CHANCE |
| `string.fields(S)` | [string] of maximal nonempty runs of scalars outside Unicode 17.0.0 White_Space, in order |
| `string.cut(S, Q)` | [string] before and after the first Q, or [] if absent |
| `string.cutLast(S, Q)` | [string] before and after the last Q, or [] if absent |
| `string.slice(S, LO, HI)` | string of Unicode scalars at zero-based positions from LO inclusive to HI exclusive |
| `string.split(S, Q)` | [string] fields separated by Q, retaining empty fields. Empty Q gives one string per code point, hence no fields for empty S |
| `string.replace(S, Q, R)` | string with all occurrences of Q replaced by R. Empty Q inserts R at every code-point boundary including both ends, once for empty S |
| `string.trim(S)` | string with leading and trailing U+0009 through U+000D and U+0020 removed |
| `string.regexAll(S, P, N)` | [int] with up to N sets of [match and capture offsets](#regular-expressions), or a single negative error code |
| `string.regex(S, P)` | [int] with whole match and capture offsets, empty for no match or a single negative error code. See [regular expressions](#regular-expressions) |
| `string.join(PARTS, Q)` | string containing the elements of [string] PARTS in order with Q between adjacent elements. Empty list gives the empty string. PARTS supplies context for an empty list literal |
| `string.graphemes(S)` | [string] of extended grapheme clusters of string S in source order |
| `bytes.length(B)` | int count of octets |
| `bytes.at(B, I)` | int from 0 through 255 at zero-based int index I |
| `bytes.slice(B, LO, HI)` | bytes in the half-open interval from LO to HI, allowing empty slices and split UTF-8 sequences |
| `bytes.fromInt(N)` | one octet with int value N |
| `bytes.fromInts(XS)` | bytes containing one octet per element of the integer list XS |
| `bytes.concat(A, B)` | bytes of A followed by bytes of B |
| `string.fromInt(N)` | signed decimal string in interpolation format |
| `int.parse(S)` | int? from an optional minus and one or more ASCII decimal digits, allowing leading zeros. Return NO CHANCE for other text or overflow |

**Integer formatting.** On the mixed compiler and bootstrap, pure `string.fromInt`, integer interpolation and direct integer printing spell every signed 64-bit value in ASCII decimal. Write zero as `0` and prefix only negative values with `-`. Omit leading zeros, padding and separators. The longest spelling occupies 20 bytes, including the sign. Only the print statement appends a newline. Conversion cannot fail for a valid int. Evaluate each expression once in source order with the usual effect and arithmetic checks.

**Character slices.** On the mixed compiler and bootstrap, pure `string.slice` evaluates string S, int LO and int HI once each in that order. Require `0 <= LO <= HI <= string.length(S)`. A negative, reversed or past-end range traps with a checked character range error, including equal positions beyond the end. Equal valid positions yield an empty string. Count the same scalars as `string.codePoints`, including U+0000 and each combining mark. Preserve their UTF-8 bytes without normalization.

The result can outlive S. The full range shares S. Partial slices use static storage for zero or one byte and copy longer results. The scan takes time linear in the prefix through HI and constant extra space apart from the result. Public IR and the independent compiler omit this call.

**Short string storage.** On the mixed compiler and bootstrap, a partial `bytes.slice` of zero or one byte and every valid `bytes.fromInt` can use immutable static storage. The same applies to new empty and one-byte fields, trimmed text, joins, replacements and JSON tokens. A single zero byte remains distinct from the empty value. A non-ASCII scalar requires more than one UTF-8 byte. Byte range checks, optional decoding and independent value semantics still apply.

**Unchanged text results.** On the mixed compiler and bootstrap, `string.replace` shares S when Q is absent or Q and R have identical bytes, including two empty strings. `string.trim` shares S when neither end changes. A one-element `string.join` shares that element. After checking the bounds, `bytes.slice` shares B for the full range, including an empty B. A partial range of two or more bytes still copies its bytes. These pure calls evaluate all arguments once in source order, including an unused separator. Each result has independent value semantics and can outlive the source. Sharing is internal and does not make reference identity observable.

**Aligned tables.** The mixed compiler and bootstrap provide pure `string.table(CELLS, COUNTS, PAD, LIMIT)` returning string?. Independent compilation and public IR omit it. Evaluate [string], [int], int and int once left to right. Each count takes that many successive cells for one row. Require nonnegative counts consuming exactly all cells. Rows may have different lengths, including zero. An empty table produces a present empty string.

Preserve each cell verbatim. Width is string.length in Unicode scalars. Find the maximum width of each column over the entire table, including cells ending a row. After each nonfinal cell insert ASCII spaces equal to the column maximum minus the cell width plus PAD. Add no padding after a row's final cell. Join rows with one LF between adjacent rows. A final empty cell can leave visible trailing spaces and a final blank row can leave a trailing LF.

Return NO CHANCE for invalid counts, negative PAD or LIMIT, C0 controls (U+0000–001F), DEL, C1 controls (U+0080–009F), U+2028 or U+2029 in cells, or output exceeding either LIMIT bytes or 16 MiB. Count UTF-8 bytes including separators and padding. Never return partial output.

[Go text/tabwriter](https://pkg.go.dev/text/tabwriter) also assumes equal widths for code points. It consumes tab-delimited text and aligns contiguous blocks of tab-terminated cells. Arnie takes explicit cell and row lists, aligns across blank rows and returns one bounded value. It offers only left alignment with spaces. Neither scalar counting nor a monospace font guarantees terminal alignment for combining marks, wide text or emoji.

The mixed compiler and bootstrap support two pure calls on a single string evaluated once. Independent compilation and public IR omit these calls.

- `string.quote(S)` returns a double-quoted string. Escape U+0000, LF, CR and tab as `\0`, `\n`, `\r` and `\t`. Prefix each double quote, backslash and brace with a backslash. Keep all other UTF-8 bytes unchanged. For N input bytes the result has at most 2N + 2 bytes. The usual source line limit still applies when pasting the result into a program.
- `string.unquote(S)` returns string?. Require one double-quoted value spanning the entire input. Decode only the escapes above. Treat even unescaped braces as data and never evaluate interpolation. Return NO CHANCE on missing delimiters, raw interior quotes, raw NUL, LF or CR, unknown or incomplete escapes or any surrounding text.

[Go strconv.Unquote](https://pkg.go.dev/strconv#Unquote) also accepts backquoted strings and single-quoted runes and reports an error separately. Arnie accepts only double quotes and uses its own escapes, including braces and single-digit zero. It has no octal, hex or Unicode escape sequences.

The mixed compiler and bootstrap support two pure conversions with an explicit int base B from 2 through 36. Both evaluate their arguments once from left to right and return `NO CHANCE` for an invalid base. Public IR and the independent compiler exclude these calls.

- `int.parseBase(S, B)` returns int?. Read an optional ASCII minus and one or more ASCII digits. Values 0 through 9 use 0–9 and values 10 through 35 use a–z or A–Z. Each value must be below B. Ignore leading zeros and accept negative zero as zero. Reject other bytes including plus, spaces and underscores. No prefix receives special treatment. Return `NO CHANCE` for malformed input or signed 64-bit overflow.
- `string.fromIntBase(N, B)` returns string? for an int N. Write the shortest lowercase representation of the magnitude with a minus only for negative values. Zero is `0`. Base 10 matches `int.parse` and `string.fromInt` for parsing and formatting respectively.

The mixed compiler and bootstrap match bytes exactly, including zeros and malformed UTF-8. The independent compiler and public IR omit the byte search and split calls. All byte searches consider overlapping matches, count from zero and return NO CHANCE on a miss. An empty pattern matches first at zero and last at the input byte length. As with [Go Index and LastIndex](https://pkg.go.dev/bytes#Index), a match may start inside a UTF-8 sequence. Go signals absence with -1.

For `bytes.searchFrom`, evaluate bytes B, bytes Q and int FROM once in that order. The call is pure. FROM is a zero-based byte offset. If FROM is negative or exceeds the byte length of B, return NO CHANCE even for empty Q. At any valid FROM an empty Q matches at FROM. At the byte length of B every nonempty Q misses. Positions and results can fall inside a UTF-8 sequence. Use `bytes.encode` once to continue searching encoded text. The call borrows both buffers and skips the input prefix without copying the suffix. Time is linear in the remaining bytes plus the pattern length. Each call builds its own table only when Q exceeds 16 bytes and fits in the remaining input.

For a nonempty separator, bytes.split consumes nonoverlapping matches from left to right, preserving every empty field. No match yields one field containing the entire input, even for empty input. With an empty separator, [Go Split](https://pkg.go.dev/bytes#Split) splits after each UTF-8 sequence. Arnie returns one field per octet and an empty list for empty input. Fields may share immutable storage for the complete input or a single byte. Time is linear in the combined operand lengths. Temporary storage is bounded by one size_t per separator byte, excluding the result list and payloads.

Search, cuts, fields, split, replace, trim and join are pure mixed-compiler and bootstrap calls. The independent compiler and public IR exclude them. S, Q and R are strings. Evaluate arguments once from left to right. Match exact UTF-8 bytes including U+0000, with case sensitivity and no normalization. For nonempty Q, split and replace resume after each match in S, skipping overlaps and never rescanning replacement text.

On the mixed compiler and bootstrap, a direct iteration header ending in `string.codePoints(S)` or `string.split(S, "")` with a literal empty separator traverses the string without constructing a list. Evaluate S once. Observe the same zero-based indices and values as iteration over the stored result, even if the body reassigns S. Empty input runs no iterations. U+0000, combining marks and supplementary scalars each occupy one position. A string element may outlive the loop. Traversal requires constant extra space excluding the input and retained results, and visits only the prefix reached before a break or return. Other uses retain ordinary list semantics.

The mixed compiler and bootstrap may precompute `string.split` in functions and loops when both arguments are plain string literals, optionally parenthesized. Each evaluation observes the same list value. Updating a list must preserve all previous results and future evaluations, including concurrent calls. This optimization adds no constant initializer syntax and leaves dynamic argument evaluation unchanged.

First searches in text and bytes take linear time in the combined byte lengths, including code-point counting for a successful text search. Matching for split, cuts and replacement has the same bound, excluding result construction. Matching needs at most one temporary size_t per pattern byte. A first search with a pattern of 16 bytes or fewer needs no prefix table.

Cuts remove exactly one matching separator and preserve the remaining bytes in two fields, including empty fields. Choose the smallest or largest starting byte offset among all matches, including overlaps. For `"ababa"` and `"aba"`, the first cut gives `["", "ba"]` and the last gives `["ab", ""]`. Empty Q always matches at offset zero for cut and at the byte length of S for cutLast.

The first match follows [Go strings.Cut](https://pkg.go.dev/strings#Cut). Go returns two strings and a boolean, with the original input, an empty string and false on a miss. Arnie signals absence by list length zero and requires valid UTF-8. The last cut uses the position of [Go strings.LastIndex](https://pkg.go.dev/strings#LastIndex) and returns the fields directly.

Both case conversions are pure native calls with one string argument. Apply [Unicode 17.0.0](https://www.unicode.org/Public/17.0.0/ucd/) full default mappings from UnicodeData and SpecialCasing to the original scalar sequence. Ignore locale tailoring and perform no normalization or case folding. Preserve unmapped scalars, including U+0000. Empty input yields empty output. Expansions include ß to SS and İ to i followed by U+0307 on lowercasing.

For lowercase Σ, skip Case_Ignorable scalars on either side, including those also marked Cased. Use final ς when the nearest remaining preceding scalar is Cased and the nearest remaining following scalar is absent or uncased. Otherwise use σ. Properties come from DerivedCoreProperties. The mixed compiler and bootstrap support these operations. The independent compiler and public IR omit them.

Fields returns an empty list for empty or all-whitespace input. Use the [Unicode 17.0.0 White_Space property](https://www.unicode.org/Public/17.0.0/ucd/PropList.txt), including nonbreaking spaces and both halves of CRLF. Preserve all other bytes, including combining marks, U+200B and U+FEFF. This matches [Go strings.Fields](https://pkg.go.dev/strings#Fields) on valid UTF-8 with the same whitespace set. Go strings can also hold malformed bytes. Arnie requires successful decoding of byte input and returns a list in place of a Go slice.

The four pure prefix and suffix calls evaluate both arguments once, left to right. Compare exact bytes at the requested end, including zeroes, without normalization or case folding. An empty needle always matches. A needle longer than the input never matches. These semantics follow Go's [strings](https://pkg.go.dev/strings#HasPrefix) and [bytes](https://pkg.go.dev/bytes#HasSuffix) operations within each Arnie type's domain. Arnie strings must be valid UTF-8. Use bytes for arbitrary octets.

On the mixed compiler and bootstrap, pure `string.fromCodePoints(XS: [int])` returns `string?`. Evaluate XS once and leave it unchanged. Each integer must be in 0 through 0x10FFFF inclusive, excluding 0xD800 through 0xDFFF. A single invalid integer yields NO CHANCE for the whole list. Otherwise return an owned string in input order without normalization, preserving noncharacters and U+0000. An empty list yields a present empty string. Encoding takes linear time. The independent compiler and public IR omit this call.

The mixed compiler and bootstrap use the [Unicode 17.0.0 default extended grapheme cluster rules](https://www.unicode.org/reports/tr29/tr29-47.html#Grapheme_Cluster_Boundaries) without tailoring. Both traversal calls return empty lists for empty input. Scalar values range from 0 through 0x10FFFF excluding 0xD800 through 0xDFFF. Each grapheme element contains the exact bytes between successive boundaries, including embedded U+0000 where present. The independent compiler and public IR do not implement `string.codePoints` or `string.graphemes`.

<a id="regular-expressions"></a>
**Regular expressions.** The mixed compiler and bootstrap provide pure `string.regex(S, P)` on two strings, evaluated once left to right. The independent compiler and public IR exclude this call. Choose the leftmost start, then longest match. Break ties by consuming as much as possible at earlier quantifiers. Return zero-based half-open code-point offsets in pairs, whole match first, then one pair per group in opening order. Empty matches have equal endpoints. Return an empty list on a miss.

Match Unicode scalars exactly, including NUL, without normalization or case folding. Dot matches any scalar including newline. Concatenate atoms directly. A single suffix `*`, `+` or `?` on a literal or dot means zero or more, one or more or zero or one. Parentheses capture and may nest or be empty. Only an initial caret and final dollar anchor to the absolute beginning and end. An empty pattern matches at zero. Backslash quotes exactly one of `\.^$()*+?[]{}|` in the pattern. Apply Arnie string escaping separately.

Check pattern length first, returning `[-2]` above 128 code points including metacharacters. Parse left to right, returning `[-3]` at a ninth opening group or `[-1]` on malformed or unsupported syntax. Reject unbalanced parentheses, misplaced anchors, dangling or unknown escapes, quantified groups, stacked quantifiers, unescaped brackets, braces and vertical bars. This excludes classes, counted repetition, alternation, lookaround and backreferences.

`string.regex(S, P)` gives the same list as `string.regexAll(S, P, 1)`, including pattern errors. The native scan can stop once it resolves the earliest start and the longest match there. It may still examine the entire input.

The mixed compiler and bootstrap also provide pure `string.regexAll(S, P, N)`. Evaluate the two strings and int once from left to right. Parse P first, even when N is zero. Return the same pattern errors as above, then reject a negative limit with `[-4]`. Zero returns an empty list for a valid pattern. Flatten up to N successive nonoverlapping matches into one [int], appending each whole pair and its capture pairs in the same order as `string.regex`. A miss yields an empty list.

Resume at the previous end. Ignore an empty match immediately following a nonempty match at that boundary. After any empty match advance one scalar or stop at end of input. Anchors and code-point offsets always refer to the original string. All groups participate because the dialect has neither optional groups nor alternatives. For example, `(a?)` can capture an empty range, while `(a)?` is malformed.

Like [Go FindAllStringSubmatchIndex](https://pkg.go.dev/regexp#Regexp.FindAllStringSubmatchIndex), this skips adjacent empty matches after nonempty ones. Go returns nested byte indices, uses negative limits for all matches and can return −1 for absent captures. Arnie uses the smaller dialect above with leftmost-longest selection, flat code-point indices and explicit nonnegative limits. The independent compiler and public IR omit both calls.

Require `0 <= I < bytes.length(B)`, `0 <= LO <= HI <= bytes.length(B)` and `0 <= N <= 255` for octet construction. Outside live HTTP handlers, violations terminate at runtime with exit 1 and the message `byte range out of bounds` with the [runtime location](#2-programs-and-scopes). The test and benchmark runners report the call span. Empty text and bytes round-trip. Lengths cannot exceed the positive int limit.

**Bulk byte construction.** On the mixed compiler and C bootstrap, `bytes.fromInts(XS)` is pure. Evaluate XS once with expected type `[int]`, then convert its values in order in one pass. Return `bytes` of the same length, preserving all zeros. An empty list yields empty bytes. The input remains unchanged and the result can outlive it. Check each signed value against 0 through 255 inclusive before narrowing. On the first invalid value use the same checked failure as `bytes.fromInt` at the bulk call site. No partial result escapes. This call uses linear time and constant extra space beyond the output. Public IR and the optional independent compiler omit it.

**Raster images.** The mixed compiler and bootstrap evaluate these pure calls once from left to right. Image and raw pixel arguments are bytes. Dimensions, strides and offsets are int. Invalid input returns NO CHANCE. Guard each optional before reading it. Public IR and the independent compiler omit these calls.

A raster is immutable bytes containing width and height in that order as unsigned big-endian 16-bit integers followed by exactly four bytes per pixel in row-major order from top left. Each side spans 1 through 4,096 pixels (at most 64 MiB of pixels). Channels are red, green, blue and straight alpha from 0 through 255. Alpha zero is transparent and preserves RGB. Alpha 255 is opaque.

* `bytes.raster(B, W, H, STRIDE)` returns `bytes?` from raw pixels. STRIDE counts bytes between row starts from 4 × W through 67,108,864. Require at least (H − 1) × STRIDE + 4 × W bytes. Skip padding and ignore trailing bytes.
* `bytes.rasterWidth(I)` and `bytes.rasterHeight(I)` validate the packed image and return `int?` dimensions.
* `bytes.rasterRow(I, Y)` returns `bytes?` with exactly one raw row, indexed from zero.
* `bytes.rasterCrop(I, X, Y, W, H)` returns `bytes?` containing the packed rectangle starting at zero-based X and Y with positive width and height. Require full containment and reset the origin to zero.
* `bytes.rasterOver(D, S, X, Y)` returns `bytes?` with the dimensions of D. Place the top left of S at signed coordinates X and Y in D. Validate both rasters even for a disjoint placement. Composite only their intersection. All other destination bytes stay unchanged. Read both inputs as originally supplied, including when they are the same value.

For source alpha A and destination alpha B in byte units, let P = 255 × A, Q = (255 − A) × B and T = P + Q. Zero source alpha preserves the entire destination pixel including any hidden RGB. Otherwise output alpha is T / 255. For each RGB pair s and d, output (P × s + Q × d) / T. Round each final quotient to nearest integer with exact halves upward. Use the original T throughout. Opaque source pixels replace the destination exactly.

[Go image/draw](https://pkg.go.dev/image/draw) supports mutable destinations, explicit rectangles, source points, masks and a choice of operators. Arnie places the whole source using only source-over. Use a crop to select a smaller rectangle. Its straight byte arithmetic need not match Go conversions byte for byte.

The channel model matches [Go image.NRGBA](https://pkg.go.dev/image#NRGBA). Go exposes mutable pixels and a stride, and SubImage intersects bounds and shares pixels. Arnie packs rows, rejects partially out-of-bounds crops and copies partial crops. A whole-frame crop can share immutable storage.

**IP addresses and networks.** The mixed compiler and bootstrap support five pure operations without DNS. Evaluate arguments once from left to right. Invalid input returns `NO CHANCE`. The independent compiler and public IR omit these calls.

* `bytes.parseIP(string)` returns `bytes?` containing four IPv4 or sixteen IPv6 octets in network order. Accept four unsigned decimal octets from 0 to 255 without leading zeros, or eight one-to-four-digit hexadecimal groups separated by colons. IPv6 allows either hex case, one `::` replacing at least one zero group and a dotted IPv4 tail replacing the last two groups. Limit input to 45 ASCII bytes. Reject names, ports, whitespace, NUL, brackets and zones.
* `bytes.parseCIDR(string)` returns `bytes?` for an address followed by slash and an unsigned decimal width without leading zeros, 0–32 for IPv4 or 0–128 for IPv6. Append one width byte to the address and preserve host bits. Limit input to 49 ASCII bytes.
* `string.formatIP(bytes)` and `string.formatCIDR(bytes)` return `string?` for those respective layouts. Use dotted decimal for IPv4, lowercase shortest hex groups for IPv6 and compress the first longest run of at least two zero groups. Render IPv4-mapped addresses as `::ffff:` followed by dotted decimal. Include slash and decimal width only for CIDR.
* `bytes.ipContains(P, A)` takes a packed prefix and packed address and returns `bool?`. Validate both lengths and the width. Return `AFFIRMATIVE` exactly when the family and the first width bits agree. Zero matches the entire family and full width requires equality. Mapped IPv6 belongs only to IPv6.

As in [Go net/netip](https://pkg.go.dev/net/netip#Prefix.Contains), membership keeps the families separate and prefix parsing retains host bits. Arnie exposes ordinary bytes and optional results in place of dedicated address and prefix types and parse errors. Go's [ParseAddr](https://pkg.go.dev/net/netip#ParseAddr) also accepts IPv6 zones.

The mixed compiler and bootstrap provide four pure field operations. `bytes.readBE(B, O, W)` and `bytes.readLE(B, O, W)` return `int?`. `bytes.writeBE(B, O, W, V)` and `bytes.writeLE(B, O, W, V)` return `bytes?` with only that field replaced and the original length preserved. BE places the most significant octet first and LE the least significant. B is bytes and the remaining inputs are int. Evaluate arguments once in source order.

Require width W from 1 through 8 and zero-based offset O from 0 through `bytes.length(B) - W`. Values are unsigned and must fit both W octets and a nonnegative int. Invalid fields, truncated ranges and unrepresentable values return `NO CHANCE`. Other bytes are ignored on read. The caller tracks O for a field error, uses the buffer length for the first missing byte and compares the final cursor with that length to detect trailing data. The independent compiler and public IR exclude these four operations.

Bytes retain value semantics. On both native drivers, assigning `bytes.concat(B, X)` directly to B can reuse exclusive storage, including when X is B. The result uses both original operands. A direct binding of a write result followed immediately by a presence check and assignment back to B as the first success statement can reuse exclusive storage after validation. Failed writes leave B unchanged. Other reads before assignment, shared values and decoded strings keep their original contents. These optimizations carry no guarantee of allocation size or reuse.

The mixed compiler and bootstrap support the pure call `bytes.readScalar(B, O, FINAL)`. Evaluate bytes B, int O and bool FINAL once each from left to right. Bind directly to two targets of types `int?` and `int`. Start at zero-based byte offset O without looking behind it. The second result counts consumed bytes.

| Input at O | Scalar | Consumed |
|---|---|---|
| One complete UTF-8 scalar followed by any bytes | Present scalar value | 1–4 |
| Proper prefix of a valid scalar and FINAL is NEGATIVE | NO CHANCE | 0 |
| Malformed prefix, or nonempty truncated sequence and FINAL is AFFIRMATIVE | NO CHANCE | 1 |
| O negative, at end or beyond end | NO CHANCE | 0 |

Reject invalid leading and continuation bytes, overlong forms, surrogates and values above U+10FFFF as soon as the prefix rules them out. Encoded U+FFFD succeeds with 65533 and width 3. Guard the optional result before use. The caller supplies the end-of-input flag and preserves at most three undecoded bytes across chunks. Independent compilation and public IR omit this call.

[Go unicode/utf8](https://pkg.go.dev/unicode/utf8) offers FullRune to test readiness, counting malformed input as ready. DecodeRune returns RuneError with width one for invalid or truncated input and width zero for empty input. Arnie combines readiness and decoding using FINAL and represents failure by absence.

The mixed compiler and bootstrap provide two pure signed varint operations. Evaluate each argument once from left to right. `bytes.writeVarint(N)` returns fresh `bytes` for any signed int N. ZigZag maps nonnegative N to 2N and negative N to −2N−1 in mathematical integers. Emit the shortest sequence of low seven-bit groups first, setting bit 7 on each group except the last. Zero is one zero byte.

Bind `bytes.readVarint(B, O)` directly to two targets of types `int?` and `int`. At zero-based int offset O in bytes B, decode one canonical value and return its consumed length (1–10), ignoring any following data. Return `NO CHANCE` and 0 for negative or past-end offsets, end of input, truncation, redundant high zero groups or a tenth byte other than 0x01. The independent compiler and public IR exclude these calls.

The wire format matches [Go encoding/binary](https://pkg.go.dev/encoding/binary#Varint) for canonical values. Arnie allocates the encoded bytes and accepts a read offset. Go reads from the start of a slice, reports truncation with count zero and overflow with a negative count, and [accepts redundant terminal zero groups](https://go.dev/src/encoding/binary/varint.go) within the width limit.

The mixed compiler and bootstrap evaluate password arguments once from left to right without changing either input. Password P must contain 1–1,024 bytes, including any embedded zeros, with no normalization. Accept only 600,000 through 1,000,000 rounds inclusive. Both calls return NO CHANCE on invalid inputs or platform errors. Check lengths and cost before key derivation. The independent compiler and public IR exclude these operations.

* Effectful `bytes.passwordHash(P, N)` takes bytes and an int round count and returns `bytes?`. Each success yields a fresh 56-byte record. Concatenate ASCII AP01, N as four unsigned big-endian bytes, a fresh 16-byte system random salt and 32 bytes derived by PBKDF2-HMAC-SHA256 from P, the salt and N.
* Pure `bytes.passwordVerify(P, R)` takes two bytes values and returns `bool?`. Require the exact record length, AP01 prefix and permitted cost. Derive with the recorded salt and cost. Compare all 32 derived bytes with the stored value using macOS `timingsafe_bcmp`. Return AFFIRMATIVE for equality and NEGATIVE for mismatch. Only this fixed-size comparison has a content-independent timing guarantee.

The mixed compiler and bootstrap support the pure call `bytes.equalConstantTime(A, B)`. Evaluate both bytes arguments exactly once, A then B, leaving both unchanged. Return a bool. Lengths are public. Unequal lengths return NEGATIVE immediately and two empty buffers return AFFIRMATIVE. For equal positive lengths compare every byte, including embedded zeros, with macOS `timingsafe_bcmp`. Return AFFIRMATIVE exactly when the contents match. For a fixed length the library comparison time is independent of the byte values. This guarantee excludes argument evaluation and subsequent use of the result. The independent compiler and public IR exclude this operation.

The mixed compiler and bootstrap support the pure call `bytes.hmacSha256(K, M)`. Evaluate the key K and then the message M exactly once. Both must have type `bytes`. Use each complete buffer, including embedded zero bytes. Either buffer may be empty. Return a fresh `bytes` value containing the 32 raw HMAC-SHA-256 tag bytes. Both inputs remain unchanged. Type diagnostics omit the argument values. The independent compiler and public IR exclude this operation.

The mixed compiler and bootstrap support the pure call `bytes.sha256(B)`. Evaluate B of type `bytes` once. Hash every byte in order, including embedded zeros, with no text conversion. Empty input is valid. Return a fresh `bytes` value containing exactly the 32 raw SHA-256 digest bytes. The input stays unchanged. The independent compiler and public IR exclude this operation.

The mixed compiler and bootstrap support four pure RFC 4648 calls. Evaluate arguments once in source order. `bytes.baseEncode(B, M)` takes bytes and returns `string?`. `bytes.baseDecode(S, M)` takes a string and returns `bytes?`. The corresponding `bytes.baseEncodeChunks` and `bytes.baseDecodeChunks` accept [bytes] and [string] respectively as the first argument. Process chunks as one continuous input, including empty chunks. Empty input or an empty list yields a present empty result for a valid mode. The independent compiler and public IR exclude these operations.

M is a case-sensitive string. Mode `hex` encodes lowercase and accepts pairs of ASCII hex digits in either case. Modes `base64` and `base64url` require exactly the trailing equals signs needed to complete a quartet. Modes `base64raw` and `base64urlraw` forbid padding. The URL alphabet substitutes minus and underscore for plus and slash. Return `NO CHANCE` for an unknown mode, nonalphabet characters including whitespace, invalid padding, incomplete octets or nonzero unused bits. No partial output escapes.

The mixed compiler and bootstrap may reuse storage after the final release of a string, list or map. A new value has its own ownership and initialization, even if its storage came from another value. ARC counts each new heap string or bytes object and stops counting its bytes on final release. Unused storage held for reuse has no live owners. Allocation addresses and reuse are private. See [small allocations](./architecture.html#small-allocations).

Compile emitted C with `-DARNIE_ARC_STATS` to enable ARC reporting. Normal entry completion writes a summary to stderr with heap string and bytes allocations, live objects, live bytes, retains and releases. Live bytes include instrumented headers and terminating zeros. Initial ownership counts as allocation only. Releases include the final decrement. Literals contribute nothing. Each surviving object adds a preceding leak line with its allocating call's one-based line and byte column, zero-based half-open byte range in the input, remaining references and allocated bytes. Any survivors cause exit status 1. Accounting is disabled by default.

The mixed compiler and bootstrap may borrow managed fields while an enclosing owner remains live. A REPEAT item sees the original iteration snapshot even after reassignment. An immutable record binding from an immutable list subscript may share the list's ownership. HOW DO I LOOK keeps the selected payload alive through the arm, including when the arm replaces the subject. Values that escape through an assignment, return, callback capture or tail call must survive the enclosing scope. These choices can change instrumented retain and release counts.

Literals live forever. Each concatenation allocates a new immutable string. Copies share storage through automatic reference counting, including present optionals, record fields and active enum payloads. Assignment secures the replacement before releasing the previous value. Scope exits release bindings in reverse order, including returns, direct tail jumps, breaks and continues. Returned values survive cleanup. The bootstrap aborts on allocation failure or size or reference count overflow. Runtime storage is separate from the declaration budget.

There are no implicit numeric conversions or user-defined generic types. Decimal integers are base ten. Permit the magnitude 2^63 only under direct unary minus. String escapes are backslash, double quote, 0, n, r, t and escaped braces, each preceded by a backslash. In string expressions `\0` consumes exactly one digit and produces U+0000. Following digits are ordinary characters. Raw source NUL remains invalid. Test and benchmark titles exclude `\0`. In string expressions, each unescaped brace pair encloses one nonempty expression. Evaluate these expressions once each from left to right. Insert string bytes unchanged, int as signed decimal without leading zeros, float as in `string.fromFloat` and bool as AFFIRMATIVE or NEGATIVE. Apply ordinary optional proof rules and reject other types. Nested string expressions are permitted. Reject unmatched braces and interpolation in test or benchmark names. Each interpolated string allocates one immutable result, including when empty. No implicit Unicode normalisation.

Operands and arguments evaluate left to right. Binary arithmetic is left associative. The grammar orders precedence from range through logical OR, AND, comparison, sum, product, unary and postfix. Comparisons cannot chain. Logical operators require bool and short-circuit. Equality requires compatible types. Ordered comparisons require two operands of the same type, either int, float or string. For strings, `<`, `<=`, `>` and `>=` use lexicographic order on unsigned UTF-8 bytes. Compare the first differing byte, including embedded zero. A proper prefix precedes its extension. Equal bytes and lengths give equal order. Apply no normalization, case folding or locale rules. Arithmetic requires identical numeric types. Remainder is integer only. Integer division truncates toward zero and the remainder has the dividend's sign. Integer division or remainder by zero, minimum integer divided by minus one, and signed overflow are errors. Reject provable constant faults. Otherwise stop with a source diagnostic. Float arithmetic follows IEEE 754. Round each operation separately to binary64. Signed zeros compare equal. Division by zero gives signed infinity for finite nonzero numerators and NaN for zero over zero. NaN compares unequal to every value and all ordered comparisons with it are false.

### Structural equality

On the mixed compiler and bootstrap, `==` and `!=` accept two lists, records or sets of exactly the same type when every component supports equality. The operation is pure. Evaluate each operand once, left to right, before testing for differences. Return a bool. Inequality negates equality. These types do not support ordering.

* Lists must have the same visible length and equal elements at each index.
* Records must have the same declaration and equal corresponding fields. Compare optional fields by presence and compare their payloads only when both are present. Two absent fields match. Direct reads of optional values still require proof of presence.
* Sets must have the same members. Insertion order affects iteration only.

Apply these rules recursively. Compare strings and bytes by content and enums by tag and active payloads. Signed zeros match and NaN is unequal even inside a value compared with itself. Reject comparisons involving maps, including lists of maps or records containing maps at any depth. Interfaces and callbacks remain unsupported. Public IR and independent compilation omit these new comparisons.

### Float parsing

The mixed compiler and bootstrap provide pure `float.parse(S)` returning `float?`. Evaluate the string once. Consume all bytes as ASCII, with an optional `+` or `-`, one or more decimal digits with an optional point anywhere among or beside them, then an optional `e` or `E`, optional exponent sign and one or more exponent digits when the exponent is present. Leading zeros are valid. Locale has no effect. Round to nearest binary64 with ties to even, allowing subnormals and preserving the sign of zero even on underflow. Return `NO CHANCE` for overflow or malformed input, including whitespace, embedded NUL, nonfinite names and trailing bytes. Public IR and independent compilation omit this call.

Float literals require decimal digits on each side of the point and allow no exponent. Round to nearest with ties to even, allowing subnormals and underflow to zero. Reject literal overflow with E011. The pure call `float.fromInt(N)` rounds an int using the same rule. The pure call `int.fromFloat(X)` returns int? truncated toward zero for −2⁶³ ≤ X < 2⁶³ and NO CHANCE otherwise, including infinities and NaN.

### Integer bit operations

The mixed compiler and bootstrap accept the following pure calls. All arguments and results are int. Evaluate arguments once from left to right. Interpret X and Y as 64-bit two’s complement patterns, including the sign bit. Only shift counts have a restricted range.

| Call | Result |
|---|---|
| `int.wrappingAdd(X, Y)` | Low 64 bits of X + Y |
| `int.wrappingSub(X, Y)` | Low 64 bits of X − Y |
| `int.wrappingMul(X, Y)` | Low 64 bits of X × Y |
| `int.shiftLeft(X, K)` | Discard the high K bits and fill the low K bits with zeros |
| `int.shiftRight(X, K)` | Discard the low K bits and fill the high K bits with zeros, even for negative X |
| `int.bitAnd(X, Y)` | Set each result bit when both input bits are set |
| `int.bitOr(X, Y)` | Set each result bit when at least one input bit is set |
| `int.bitXor(X, Y)` | Set each result bit when exactly one input bit is set |
| `int.bitNot(X)` | Flip every bit of X |
| `int.onesCount(X)` | Number of set bits, from 0 through 64 |
| `int.leadingZeros(X)` | Number of consecutive zeros starting at the most significant bit, 64 for zero |
| `int.trailingZeros(X)` | Number of consecutive zeros starting at the least significant bit, 64 for zero |
| `int.rotateLeft(X, K)` | Rotate left by K modulo 64, wrapping high bits into low positions. Negative K rotates right by its magnitude. Interpret the resulting pattern as signed. |

For both shifts require 0 ≤ K ≤ 63. Zero preserves X. Reject a statically known invalid count with E011 on the count expression. Otherwise an invalid count raises a checked failure at the call site with the message `shift count must be in 0..63`. The usual test and live handler recovery rules apply. A right shift is logical, so `int.shiftRight(-1, 1)` returns 9223372036854775807. The independent compiler and public IR omit these five new calls.

Wrapping arithmetic computes modulo 2⁶⁴. Interpret each wrapping, shift and mask result as a signed pattern. In particular, `int.bitNot(0)` is −1 and complementing the smallest int gives the largest.

The counts and rotation match OnesCount64, LeadingZeros64, TrailingZeros64 and RotateLeft64 in [Go math/bits](https://pkg.go.dev/math/bits). Go uses uint64 for these operands and the rotated result, and machine-sized int for counts. Arnie has one signed width and makes no timing guarantee. Ordinary checked arithmetic rules are unchanged.

### Decimal arithmetic

The native compiler and C bootstrap provide three pure calls returning `int?`. A coefficient N at scale S represents N × 10⁻ˢ. The caller tracks scale separately. Each scale must be an int from 0 through 18. Invalid scales and results outside signed 64-bit range give `NO CHANCE`.

| Call | Result |
|---|---|
| `int.parseDecimal(TEXT, S)` | Exact coefficient at scale S. Accept a string of ASCII digits with an optional leading minus and optional point followed by one or more digits. Require digits before the point. Permit leading zeros and excess fractional zeros. Reject whitespace, plus, exponents, malformed text and any loss of precision with `NO CHANCE`. |
| `int.rescaleExact(N, FROM, TO)` | Convert an int coefficient between scales. Return `NO CHANCE` if division leaves a nonzero remainder. |
| `int.roundDecimal(N, FROM, TO)` | Convert an int coefficient, rounding to nearest with ties away from zero when reducing scale. Increasing scale is exact or fails. |

Zero has no sign. No binary float conversion occurs. Ordinary integer operators retain their existing overflow behavior. Add coefficients at a common scale and add the scales for multiplication. The independent compiler and public IR do not implement these calls.

### Float bit conversion

On the mixed compiler and bootstrap, `float.toBits(X)` takes one float and returns its IEEE 754 binary64 encoding as a signed two’s complement int. Bit 63 holds the sign, bits 62 through 52 the biased exponent and bits 51 through 0 the fraction. Positive zero yields 0 and negative zero yields −2⁶³. The inverse `float.fromBits(N)` takes one int and returns the float with those bits.

Both calls are pure and evaluate their argument once. Every pattern is valid. They return scalars without rounding or optional results. Preserve subnormals, infinities and all NaN bits, including sign, signaling state and payload. Subsequent arithmetic can change those bits. Public IR and the independent build omit both calls.

### Checked numeric operations

In the mixed compiler and bootstrap these built-ins are pure. Arguments must have the indicated types. Each optional result is `NO CHANCE` on failure and requires the ordinary presence check.

| Call | Result | Rule |
|---|---|---|
| `float.fromIntExact(N)` | float? | Require an int exactly representable in binary64. This includes some values beyond ±2⁵³. |
| `int.fromFloatExact(X)` | int? | Require a finite integral float in [−2⁶³, 2⁶³). Both zeros convert to 0. |
| `float.abs(X)` | float | Magnitude, including positive zero for either zero. |
| `float.floor(X)`, `float.ceil(X)`, `float.trunc(X)`, `float.round(X)` | float | Round down, up, toward zero or to nearest with halfway cases away from zero, respectively. Zero results retain the input sign. |
| `float.sqrt(X)` | float? | Nonnegative input. Preserve negative zero. |
| `float.log(X)`, `float.exp(X)` | float? | Natural logarithm requires positive input. Exponential accepts any finite input. |
| `float.sin(X)`, `float.cos(X)` | float? | Radians. Sine preserves signed zero. |
| `float.asin(X)`, `float.acos(X)` | float? | Require −1 ≤ X ≤ 1. Return radians in [−π/2, π/2] and [0, π], respectively. Arcsine preserves signed zero. |
| `float.atan(X)` | float? | Principal arctangent in radians, from −π/2 to π/2. Preserve signed zero. |
| `float.atan2(Y, X)` | float? | Angle of (X, Y) in [−π, π] radians. For Y equal to ±0, return ±π when X has a negative sign, including −0, and ±0 otherwise. |
| `float.tan(X)` | float? | Tangent of X radians. Preserve signed zero. Use the represented angle even near odd multiples of π/2. |
| `float.pow(X, Y)` | float? | X raised to Y. Reject negative bases with nonintegral exponents and either zero with a negative exponent. Any finite base to either zero gives 1. A negative zero base retains its sign for positive odd integer exponents. |
| `float.cbrt(X)` | float? | Real cube root, including negative values. Preserve signed zero. |
| `float.hypot(X, Y)` | float? | Euclidean length, positive zero at the origin. |

X and Y are floats. Absolute value and rounding propagate NaN and accept infinities. All float? math calls reject nonfinite inputs and nonfinite results, including overflow. Finite underflow results, including zero, are valid. Tests compare exact conversions, rounding and signed zeros exactly. For nontrivial roots, powers and trigonometric, logarithmic and exponential reference vectors the tolerance is relative error at most 2e−15 with no absolute allowance. The host C math library determines the last bits. Public IR and the independent compiler omit these new calls.

Printing and the pure call `string.fromFloat(X)` use C-locale `%.17g` for finite values, preserving negative zero as `-0`. Special values print as `inf`, `-inf` or `nan`. Output can include an exponent or omit the decimal point.

On the mixed compiler and bootstrap, the pure call `string.fromFloatShortest(X)` evaluates its float argument once and returns an owned string. For a finite nonzero value, use the fewest significant decimal digits that round to the original binary64 value under `float.parse`. Among such decimals choose the nearest to X and break ties with an even last digit. Use fixed notation for decimal exponents −4 through 15 inclusive, with no trailing fractional zeros or empty point. Otherwise write one leading digit, an optional fraction and lowercase `e` with an explicit sign and at least two exponent digits. The radix is always a period. Preserve zeros as `0` and `-0`. Use `inf`, `-inf` and `nan` for special values, which `float.parse` rejects. Public IR and the independent compiler omit this call.

In a whole-record assignment such as `R = ROW(R, XS = list.put(R.XS, I, X), N = R.N + 1)`, the mixed compiler and bootstrap may reuse unique storage for list.put, priority.push or priority.pop on the same direct field. Evaluate the base and each replacement once in source order. Every reference to R in the replacements denotes the value before assignment, including references inside string interpolation. Preserve all aliases and report the first failure at its original span. No allocation bound is guaranteed.

On the mixed compiler and bootstrap, nested calls to `list.append`, `list.put`, `map.put`, `set.add`, `priority.push` and `priority.pop` may reuse the preceding result when it supplies the next first argument. A chain assigned back to its input may also reuse that input after its final read. Each call evaluates its arguments once from left to right and finishes before evaluation of the next argument of the enclosing call. Later reads of the destination, including interpolations, see its pre-assignment value. Preserve every retained version and the first fault at its original source span. No allocation bound is guaranteed.

Collections have value semantics. Infer the element type from homogeneous contents or an annotation. Empty literals need a type context. A missing map key produces an optional. Replacing a map entry preserves its position. Iteration follows insertion order, including for sets. Indices start at zero. Ranges and slices exclude the upper endpoint. Out-of-bounds access traps. Text has no integer subscript. Use explicit byte or character operations.

The mixed compiler and bootstrap accept `{T}` for T equal to int, bool, string or bytes. In a nonempty brace literal, a colon after the first expression selects map entries. Otherwise infer a set from the first element. Require exactly matching types and ordinary scalar equality. Evaluate every element once from left to right, including duplicates. Keep the first occurrence. An empty `{}` requires a set or map type from context. Sets cannot be optional, nested, indexed or printed directly.

Native integer and boolean sets store and probe numeric keys without temporary strings. This includes literal construction, addition, deletion and membership tests. All signed 64-bit values are valid members of an integer set, including zero. Booleans remain a separate type. Updates may allocate table storage.

The following calls are pure. Evaluate arguments once from left to right. An imported module named `set` takes precedence. For S of type {T} and X of type T, `set.length(S)` returns the distinct count as int and `set.contains(S, X)` returns bool. Both `set.add(S, X)` and `set.delete(S, X)` return {T}. Adding an existing member and deleting a missing one leave the order unchanged. Removal preserves survivor order and reinsertion appends. A loop snapshots the set once and binds an immutable member, optionally preceded by its zero-based index.

For A and B of the same set type, `set.union(A, B)` keeps A followed by members unique to B in B order. `set.intersection(A, B)` keeps members of A present in B and `set.difference(A, B)` keeps members of A absent from B, both in A order. The right operand receives type context from the left. All three return the operand type and leave both inputs unchanged.

The mixed compiler and bootstrap accept `{string: T}` and `{int: T}` for a non-optional scalar or record T. Map literals evaluate each key then its value once in source order. Infer the key and value types from the first pair. Require exact matches for all entries and operations. Never convert between string and int keys. An empty `{}` requires map context from an annotation, assignment, parameter or return. Strings compare by exact UTF-8 bytes. In both maps and sets, `"7"` and `"007"` are distinct even if their buckets coincide. Decimal text has no integer range restriction. Integer keys compare by numeric equality across the full signed 64-bit range, including zero. Duplicate keys use the last value at the first position.

The mixed compiler and bootstrap may share an immutable map or set across evaluations of a nonempty literal in a function or loop. Eligible entries use direct integer, boolean, decimal float or noninterpolated string literals where their types are permitted. Escapes retain their decoded byte values. Calls, references and interpolations within entries follow ordinary evaluation on every visit. Tasks see only fully initialized tables. Updating a result leaves later evaluations unchanged. Each site may retain one table for the process lifetime.

Map and set storage may cache hashes and grow uniquely owned arrays. A hash match alone never makes two keys equal. Growth preserves every visible prefix, including a shorter map left after discarding an extension. Capacity and the number of hash evaluations are private.

The mixed compiler and bootstrap may reuse a fully visible, uniquely owned table for `map.delete` or `set.delete` when the input dies in an assignment. A union may extend a private left prefix. Removed positions never count toward length or iteration indices and never appear in lookup, equality or set algebra. A retained version, active loop or task continues to observe its own snapshot. Compaction and shared updates may copy entries.

Pure `map.put(M, KEY, VALUE)` evaluates arguments once from left to right and returns an updated map. A new key goes last. Replacing a value preserves the key position, map length, earlier versions and active iteration snapshots. The mixed compiler and bootstrap may reuse unique storage for a direct assignment back to M or a direct return of map.put on a dying parameter. Pure `map.delete(M, KEY)` evaluates the map then the key once and returns the same map type without that entry. An absent key leaves the contents unchanged. Survivors retain their order and reinsertion goes last. Pure `map.length(M)` counts distinct keys as an int. Evaluate the map then the key for `M[KEY]`. Return T? with the stored value or `NO CHANCE`. A loop traverses one snapshot, binding either the value alone or the key and value as immutable locals. Whole maps cannot be printed or compared.

**Stable priority queues.** The mixed compiler and bootstrap provide five pure calls. Evaluate arguments once from left to right. The queue Q has type [int]. Treat the representation as private. Use only queues returned by these calls. Arbitrary lists need not obey heap order.

* `priority.new(C)` creates an empty queue with int capacity C in 1–65,536. Otherwise return the invalid value [].
* `priority.length(Q)` returns the number of entries as an int, or -1 for [].
* `priority.push(Q, ID, P)` adds one int ID with signed int priority P. Duplicate IDs are separate entries. Return Q unchanged if full or after 2^63 − 1 successful pushes since the queue was last empty. A successful push increases length by one.
* `priority.peek(Q)` returns int?, the ID with least priority, choosing the earliest insertion on ties. Return NO CHANCE for empty or invalid queues.
* `priority.pop(Q)` removes that entry, returning an empty queue unchanged. Draining the queue resets the insertion count.

Both updates return a new queue value and preserve any earlier values. Both propagate []. The independent compiler and public IR omit these calls.

The mixed compiler and bootstrap accept `[T]` for a non-optional scalar, record, enum or map T. List elements evaluate once from left to right and must have the same type. For `[]`, supply a list context through a declaration, assignment, parameter or return type. Pure `list.length(XS)` returns an int. Pure `list.append(XS, X)` returns the original sequence followed by one element of exactly the element type. Old values remain unchanged.

The mixed compiler and bootstrap also provide two pure constructors. `list.concat(XS, YS)` returns the items of XS followed by those of YS. Both arguments must have exactly the same list type. A result context can type either empty list. A typed left list supplies the right context. A bare `[]` on the left can also take its type from the right list. Two empty lists require an outer list context. `list.fill(N, X)` takes an int N and a supported element X of type T and returns a [T] of length N containing N copies of that value. An expected list of maps supplies the type of an empty map used for X.

Evaluate both arguments once from left to right, including X when N is zero. Then check that the result length and its element storage in bytes fit nonnegative signed 64-bit values. A negative count or overflow has the same checked failure as a list subscript outside its bounds. Test and benchmark runners identify the entire call. Existing values remain unchanged, including when both inputs refer to the same list. The independent compiler and public IR omit these constructors.

For a complete assignment `XS = list.append(XS, X)`, the mixed compiler and bootstrap may transfer the destination's ownership to the result. Evaluate the list and the item once, in order, before the transfer. The item can read XS. Preserve the original sequence for aliases, active loop snapshots and parallel readers. The result owns its new item even when it came from the old list.

When a list iteration contains only that assignment, the mixed compiler and bootstrap may reserve space using the captured item count. A zero-trip loop does no append work. Evaluate the first item before requesting extra storage. Each successful iteration publishes exactly one new element. Later items observe prior appends and can fail at their usual source locations. Declining a reservation, including when the projected length or byte count overflows, is not a language error. Continue with ordinary checked appends.

The native runtime may write a spare slot directly when it can reserve the next uninitialized position. Visible elements remain immutable. The same signed length and storage byte limits apply to reuse and growth. Reference counts remain atomic in parallel programs. Final release drops every initialized managed item, including any hidden suffix. No particular capacity, allocation count or inlining decision is guaranteed.

A list value retains its own visible length. Implementations may share backing storage across versions and append into unoccupied space beyond the longest initialized prefix. A branch must never overwrite a slot visible to another version. Concurrent appends from the same version each produce the original prefix followed by their own item. A shorter snapshot can keep the initialized suffix alive until the last owner releases that storage.

For `[{K: V}]`, require the same key type K (string or int) and scalar or record value type V in every map. An empty map element takes its type from the list context or a preceding element. In `list.append` and `list.put` the input list supplies the map type. Reject `[{}]` without context. A subscript returns a map and a second subscript with a key of type K returns V?. Slices, iteration snapshots and aliases preserve the original entries across updates. Nested lists, sets as elements and optional elements remain unsupported. The independent compiler and public IR omit lists of maps.

On the mixed compiler and bootstrap, pure `list.put(XS, I, X)` takes a list [T], an int and a value of exactly T. Evaluate each argument once from left to right, then require `0 <= I < list.length(XS)`. Every index into an empty list fails. Use the same status and message as an invalid subscript below. Test and benchmark runners identify the full call span. Return [T] with the same length and order, replacing only position I with X. All prior values, including iteration snapshots, keep their elements.

For scalar T, U and A, the mixed compiler and bootstrap accept three pure operations on a receiver of type [T]. `XS.filter(P)` requires (T) => bool and returns [T] containing the items for which P returns AFFIRMATIVE. `XS.map(F)` requires (T) => U and returns [U]. `XS.fold(SEED, F)` requires a scalar seed A and (A, T) => A. Start with the seed and replace the accumulator with F(accumulator, item) for each item. The result is the final accumulator. The ordinary callback rules apply, including E018 for effect mismatches.

Evaluate the receiver and arguments once, left to right. Invoke the callback once per input item in ascending index order. Observable behavior must match finishing the entire stage before evaluating the next stage's arguments. Adjacent stages may share a traversal only when this preserves evaluation effects, termination, the first fault and ownership. In particular, a fault on a later input of an earlier stage takes precedence over any fault in the following stage. A runtime fault stops the chain. Empty inputs make no callback invocations and yield empty lists or the original seed. All stages leave the receiver unchanged. Supply an explicit list type for an empty source binding.

For scalar T, the bootstrap and mixed compiler accept `XS.sortby(KEY)` returning [T] and `XS.lowerbound(TARGET, KEY)` returning int. KEY must be a pure (T) => K callback with K either int or string. TARGET must have type K. Evaluate the receiver and arguments once from left to right before invoking KEY. Keep the input unchanged. Compare keys in ascending order using signed integer or unsigned UTF-8 string order as for `<`. Sort evaluates KEY exactly once per element in source order, preserving original order among equal keys. Empty input produces an empty result without calls.

The mixed compiler and bootstrap may share list storage when the keys are nondecreasing. Subsequent updates preserve both logical values through ordinary copy on write. A strictly decreasing key sequence can be reversed directly. Neither case skips key evaluation. Sorting uses linear auxiliary storage plus the keys and at most O(n log n) key comparisons for n items.

Search requires nondecreasing keys under KEY. The caller ensures this precondition. Unsorted input has no guaranteed insertion point. Return the first zero-based index whose key is at least TARGET, or the length if none. Begin with [0, length). While the interval is nonempty, evaluate KEY once at lo + floor((hi − lo) / 2). If the key is less than TARGET, advance lo past that midpoint. Otherwise set hi to the midpoint. Return lo. This takes at most ceil(log2(length + 1)) key comparisons, including zero for an empty input. A callback fault stops either operation immediately.

The mixed compiler and bootstrap may reserve extra space for short lists and grow uniquely owned storage geometrically. The first append to shared storage copies the visible prefix into new storage that supports shared tail growth. Later appends to that storage can use spare capacity while earlier versions remain live. An initialized suffix beyond the visible prefix always forces a copy. Only initialized elements own references. On the mixed compiler and bootstrap, integers, booleans, floats and records or enums without managed contents require no per-element ownership operations during copying, replacement, truncation or release. Strings, bytes, maps and aggregates containing managed values retain their ordinary ownership rules. Storage identity, capacity and allocation counts are private.

Evaluate the sequence and then each int bound once in order. For `XS[I]` require `0 <= I < list.length(XS)`. For `XS[LO..HI]` require `0 <= LO <= HI <= list.length(XS)`. Outside live HTTP handlers, violations exit with status 1 and the message `list range out of bounds` with the [runtime location](#2-programs-and-scopes). Runners identify the subscript span. A REPEAT item and its optional preceding int index are immutable locals scoped to the loop body. Reassigning the source does not change the sequence being traversed.

For direct slice iteration such as `REPEAT I, X in XS[LO..HI]`, check the entire range before entering the body, even if it immediately exits. Visit exactly the selected snapshot in order unless control leaves the loop. I starts at zero and X comes from the original position LO + I. Changing XS, LO or HI in the body cannot change that selection. The mixed compiler and bootstrap may retain the entire original list instead of copying the range.

For a nonempty list, `XS = XS[0..list.length(XS) - 1]` removes exactly the final element. A singleton becomes empty. On an empty list the negative upper bound fails the ordinary slice check. The mixed compiler and bootstrap may reuse storage for a shorter prefix assigned directly to its source local when the local owns the entire initialized buffer exclusively. Existing aliases and slices keep their values.

For a nonempty list, `XS = XS[1..list.length(XS)]` removes the first element and preserves the order of the rest. A singleton becomes empty. On an empty list the lower bound exceeds the upper bound and the ordinary slice check fails. The same exclusive ownership rule permits reuse for a shorter suffix. Removed slots release their managed contents. Any other owners of those values remain valid.

### Random sources

The mixed compiler and bootstrap evaluate the two int arguments of pure `random.at(S, I)` once from left to right. The seed and index each span the full signed int range. Index zero gives the first SplitMix64 draw. Compute X = S + (I + 1) × 0x9e3779b97f4a7c15 modulo 2⁶⁴. Replace X by (X xor (X >> 30)) × 0xbf58476d1ce4e5b9, then by (X xor (X >> 27)) × 0x94d049bb133111eb, both modulo 2⁶⁴. Return (X xor (X >> 31)) >> 1 as int. Shifts are logical. This reproducible sequence is unsuitable for secrets.

Effectful `random.entropy()` returns `int?`. Each success yields the upper 63 bits of a separate native unsigned 64-bit word supplied by macOS getentropy. Equal results are possible. No word is reused or expanded into a sequence. Each thread reads up to 32 words at once. A buffered draw does not test current host availability. An unsupported host, failed fork protection setup or failed read yields NO CHANCE without substitution. A failed read supplies no words, and the next request retries the read.

Unused words can survive across calls and jobs on one thread. They expire on thread exit, including cancellation. An ordinary fork leaves the parent’s buffer intact. The child discards inherited words before returning a draw. There is no guarantee of memory erasure on thread exit. `random.at` neither reads nor changes the buffer. Imported modules and legacy locals named random take precedence. The independent compiler and public IR omit these calls.

### Time and duration

In the mixed compiler and bootstrap, `time.wall()` returns Unix milliseconds and `time.monotonic()` returns milliseconds from a host-defined origin. Both are effectful `int?` calls. They truncate submillisecond fractions and return NO CHANCE on clock failure or overflow. Readings may repeat. Use two monotonic readings from the same clock to measure a duration. Wall time can jump in either direction. Tests can supply integer readings directly. The language does not track clock origin or units.

The following calls are pure. Evaluate arguments once from left to right. An imported module or legacy local named time takes precedence. The independent compiler and public IR exclude these calls and clock reads.

- `time.elapsed(START, END)` takes two ints and returns `int?`, the difference END − START in milliseconds. Reversal and signed overflow yield NO CHANCE.
- `time.parseDuration(S)` takes a string and returns milliseconds as `int?`. After one optional + or − (ASCII hyphen), accept either a single 0 or one or more adjacent parts. Each part has ASCII digits, optionally a dot and one or more further digits, then a case-sensitive unit h, m, s or ms. Allow repeated units in any order. Apply the sign to the sum. Return NO CHANCE for other input (including whitespace), a nonintegral millisecond in any part or a total outside −9223372036854775808 through 9223372036854775807.
- `time.formatDuration(N)` takes any int in milliseconds and returns a string. Spell zero `0s`. Prefix negative values with a hyphen. Use integer ms for magnitudes below one second. Otherwise emit hours, minutes and seconds in descending order, omitting zero parts. Seconds include any remaining milliseconds as three fractional digits with trailing zeros removed. Use no leading zeros except the zero before a decimal point and padding within a fraction.
- `time.parse(S)` takes a string and returns Unix milliseconds as `int?`. Require ASCII `YYYY-MM-DDThh:mm:ss`, optional exactly three fractional digits preceded by a dot, then Z or a signed HH:MM offset. Require Gregorian years 0001 through 9999, valid calendar dates, hours 00–23 and minutes and seconds 00–59. Offset hours and minutes have the same limits. Subtract the signed offset, treating either zero as UTC. Reject leap seconds, missing zones, trailing bytes and dates outside the year range before or after normalization with NO CHANCE.
- `time.format(N)` takes integer Unix milliseconds and returns a UTC `string?` with exactly three fractional digits and Z. Values outside −62135596800000 through 253402300799999 yield NO CHANCE.
- `time.offsetSeconds(N, Z)` takes Unix milliseconds as an int and a zone name as a string. Return signed seconds east of UTC as `int?`. The new offset applies at the instant of a transition.
- `time.parseLocal(S, Z)` takes two strings. Parse S using the calendar and fractional precision of `time.parse` but forbid a suffix, including Z or an explicit offset. Return Unix milliseconds as `int?` only when exactly one instant in zone Z has those local fields. Return NO CHANCE for invalid input, a skipped time (gap) or a repeated time (overlap).

Both named-zone calls use the 597 case-sensitive names and links in the [pinned table](https://github.com/kludw/arnie/blob/v0.41.0/src/zone_data.h) from IANA 2026f. Unknown names yield NO CHANCE. Host settings do not affect these calls.

* For `UTC`, `UCT`, `Universal`, `Zulu`, `Etc/UTC`, `Etc/UCT`, `Etc/Universal` and `Etc/Zulu`, `time.offsetSeconds` returns a present zero for every signed 64-bit millisecond value. For these names `time.parseLocal` treats valid local fields in years 0001 through 9999 as UTC.
* For every other name, including GMT and Etc/GMT, require years 1970 through 2037 for the supplied local date and the UTC instant (0 through 2145916799999 ms), otherwise return NO CHANCE.

### Command arguments

Effectful `ioOptions(string, [string])` returns `([string], [bool], string, string, string, IoError?)` in the native and bootstrap compilers. Evaluate the program label and declarations once in order. User functions take precedence. Read the same user arguments as ioArgument from the beginning on each call. No automatic printing or exit. Independent compilation and public IR omit this call.

Require a nonempty program label without zero bytes and at most 256 declarations. A name starts with an ASCII letter, followed by ASCII letters, digits, underscores or hyphens. Use `NAME` for a required positional argument, `--name` for a boolean switch and `--name=VALUE` for an optional flag taking one value. Both sides of the equals sign use the name rule after removing the leading dashes. Compare case sensitively. Reject repeated positional names, repeated flag keys regardless of placeholder and reserved `--help`. Invalid declarations or program labels yield IoError.Argument. Then validate all arguments as UTF-8 or yield IoError.Encoding. Check this final error for absence before reading any preceding result.

Scan left to right. Recognize only double-dash flags, including after positionals. A standalone `--` ends option recognition. Consume values attached with `=` (including empty strings) or the next argument unless it starts with `--`. Fill positionals in declaration order, including empty arguments. Stop on the first failure or `--help`. Only after scanning check for unfilled positionals.

1. Values and presence lists match declaration order on success. Values are empty for switches and absent flags. Presence is true for every supplied argument, including a switch or an explicitly empty value. Both lists are empty for any other outcome.
2. Usage is `Usage: ` followed by the program label, each declaration preceded by one space, then ` [--help]`, without a trailing newline. Enclose flag declarations in square brackets.
3. Kind and subject are separate strings. Kinds `ok` and `help` have empty subjects. Kind `missing` identifies the flag key needing a value or the first absent positional name. Kinds `unknown`, `duplicate` and `unexpected` identify an undeclared flag, a repeated flag or a switch given a value, respectively, using the key without the equals sign or value. Check duplication before value syntax. Kind `extra` carries the first surplus positional argument.

### JSON values

The mixed compiler and bootstrap implement three pure calls. Evaluate each argument once. The public IR and independent compiler exclude them.

* `string.jsonParse(S)` accepts a string. Return a nonempty [string] token list for one complete JSON value or an empty list on failure. Each brace, bracket, comma and colon is one token. Use the exact source spelling for numbers, true, false and null. For keys and string values prefix the decoded content with `s:`. Thus the string "null" becomes `s:null`. No whitespace tokens.
* `string.jsonError(S)` checks the same input and returns NO CHANCE on success or a string of the form `byte N: reason`. Count UTF-8 bytes from zero, including whitespace. Use input length for missing input at EOF. Point at the second opening quote of a duplicate key and the opening delimiter of an excessive container.
* `string.jsonEncode(TOKENS)` accepts [string] and returns string?. Require exactly one valid value with the token boundaries above. Validate as tokens are written without parsing the resulting text. Each literal or number must occupy one entire token with no surrounding whitespace. Return NO CHANCE for any invalid token list. Emit compact UTF-8 preserving array and member order and number spelling. Escape quotes and backslashes with a backslash and control characters below 32 with lowercase four-digit Unicode escapes. Leave all other scalars unchanged.

Allow only space, tab, LF and CR between tokens. Numbers allow an optional minus, zero or a nonzero ASCII digit followed by digits, optional fraction and optional exponent. Require digits after a decimal point or exponent marker (e or E with optional sign). No numeric conversion or magnitude limit. Reject raw controls in strings. Accept escapes for quote, backslash, slash, b, f, n, r, t and u followed by four hexadecimal digits. Require paired surrogate escapes. Allow up to 64 simultaneously open containers. Reject repeated keys within an object by decoded byte equality without normalization. No comments, BOM, trailing commas or extra values.

### PNG files

The mixed compiler and bootstrap evaluate these effectful calls once from left to right. `ioPngRead(R, LIMIT)` returns packed raster bytes guarded by an absent error. `ioPngWrite(W, IMAGE, LIMIT)` takes the same immutable format. Both borrow an open file stream at its current position. LIMIT counts wire bytes including framing and checksums. If the next block would exceed the remaining budget, the operation stops before transferring that block. A read probes for EOF after IEND even at the exact limit, without consuming trailing data. Check ioClose separately and discard output on any failure.

Require the PNG signature, a 13-byte IHDR, one or more consecutive IDAT chunks and an empty IEND through EOF. Validate all CRCs and one complete zlib stream including Adler-32. Require compression and filter methods zero, no interlace and sides 1 through 4,096 pixels. Each decompressed row starts with filter 0 through 4 and contains exactly the encoded pixels rounded up to whole bytes. Reverse filters before unpacking samples, using the encoded bytes per pixel rounded up. Read packed samples most significant first and ignore final row padding bits on each row.

| Color type | Bits per sample | Conversion to straight RGBA8 |
|---|---|---|
| 0 grayscale | 1, 2, 4, 8 | Scale the full sample range to 0 through 255 and repeat on RGB. |
| 2 RGB | 8 | Preserve all three channels. |
| 3 indexed | 1, 2, 4, 8 | Look up each sample in PLTE. Reject missing entries. |
| 4 grayscale with alpha | 8 | Repeat gray on RGB and copy alpha. |
| 6 RGBA | 8 | Preserve all four channels. |

Allow one PLTE before IDAT, required for indexed images, optional for RGB and RGBA, forbidden for grayscale with or without alpha. Require 1 through 256 RGB triples, at most 2 raised to the bit depth for indexed images. Allow one tRNS after any palette and before IDAT. For indexed images it supplies one alpha byte per entry starting at zero, covering at least one and at most all entries. For grayscale or RGB require one or three big-endian 16-bit samples respectively, within the input range. Exact matches before scaling get alpha zero. Forbid tRNS with explicit alpha. Unspecified alpha defaults to 255. Preserve RGB even at alpha zero.

Require four ASCII letters per chunk name with an uppercase third letter and length at most 2,147,483,647 bytes. Skip other ancillary chunks (lowercase initial) before or after the IDAT sequence, checking framing, budget and CRC only. Ignore their contents and metadata-specific ordering. Apply no color management or animation. Write only noninterlaced RGBA8 with filter zero and default zlib compression.

Wrong or stale handles, invalid rasters, negative or exhausted budgets yield Argument. Malformed or unsupported data, including unknown critical chunks, interrupted IDAT sequences, oversized dimensions, truncation within budget, trailing data or excess decompressed bytes yield Encoding. Transfer failures latch Read or Write. Codec initialization failure yields Open. Public IR and the independent compiler omit these calls. Link emitted C with `-lz`.

[Go image/png](https://pkg.go.dev/image/png) exposes generic readers and writers, DecodeConfig for header inspection and selectable compression levels. Arnie uses file handles, an explicit limit and a single raster format, with no header-only call or encoder settings.

### Streaming XML

On the native mixed compiler and bootstrap, evaluate the file reader argument once. Both effectful calls require the usual error guards. Stale handles, writers and invalid readers yield Argument. A transfer failure yields Read. On syntax, encoding or limit failure, `ioXmlRead(R)` latches Encoding without a partial token. `ioXmlIssue(R)` returns an empty string before such failure and otherwise `byte N: reason`. N is a zero-based absolute byte position. Report mismatches at the closing name, duplicate attributes at the second name, invalid entities at the ampersand, invalid UTF-8 in values at the leading byte, depth at the opening bracket, size at the first excess byte and truncation at EOF. The stream may have advanced past N.

Consume one document from the current cursor. Avoid interleaving other reads. Skip XML whitespace outside the single root. Return lists in these forms, preserving source order.

* `["start", NAME, KEY, VALUE, ...]` includes zero or more attribute pairs.
* `["text", VALUE]` contains one uninterrupted text run.
* `["end", NAME]` closes the latest open name exactly. Empty elements produce a start then an end without another byte read.
* `[]` indicates clean EOF. Continue to EOF to detect trailing input.

Require UTF-8 without BOM and XML 1.0 characters. Allow one or two ASCII name parts separated by a colon. Start each with a letter or underscore, then allow letters, digits, underscore, period and hyphen. Compare qualified names literally, including namespace attributes. Limit each name to 255 bytes, nesting to 64 elements, attributes to 64 distinct names per element and each raw tag or text run to 65,536 bytes inclusive. Require single or double quotes. Normalize literal CRLF and CR to LF and literal attribute whitespace to spaces. Decode the five predefined entities and decimal or lowercase-x hexadecimal character references. Reject raw `]]>` in text and raw `<` in attributes. Reject processing instructions, declarations, comments, CDATA, DTDs and other entities. No external resources are loaded.

Like [Go encoding/xml.Decoder.Token](https://pkg.go.dev/encoding/xml#Decoder.Token), the reader checks nesting and expands empty elements. Go translates known namespace prefixes and can return comments, directives and processing instructions. Arnie preserves prefixes, accepts the restricted token set above and uses explicit byte, attribute and depth limits.

### Streaming JSON

In the native mixed compiler and bootstrap, evaluate `ioJsonRead(R, LIMIT)` once left to right. Both results require proof that the error is absent. Use a file reader and an inclusive limit of 1–65,536 bytes. Wrong or stale handles, writers and invalid limits yield Argument without consuming input. Transfer failures yield Read. Skip JSON whitespace before the value. At clean EOF return an empty list and NEGATIVE. Otherwise return the jsonParse tokens for one value and AFFIRMATIVE, including for null.

Count bytes from the first nonspace through the end of the value, including internal whitespace. Apply the JSON rules above, including the maximum of 64 open containers. Require valid UTF-8. Adjacent values are allowed. Separate numbers with whitespace to avoid merging digits or triggering a leading zero error. A number may require one byte of lookahead. Successful reads leave subsequent bytes, including whitespace, available to all stream operations.

Malformed input and excessive size or depth yield Encoding. Stop decoding after failure, with no guarantee of resynchronization. `ioJsonIssue(R)` returns a string using the jsonError format with an absolute zero-based byte offset from file start. For size overflow report the first excess byte with reason `size`. Before reading and after a successful read or EOF the issue is empty. Invalid readers yield Argument.

Like [Go encoding/json.Decoder](https://pkg.go.dev/encoding/json#Decoder), these calls consume successive values. Go’s decoder can buffer data beyond a value and Decode signals EOF with io.EOF. Arnie keeps the file cursor shared, returns a presence flag and exposes exact number tokens with explicit byte and nesting limits. Arnie rejects duplicate keys, invalid UTF-8 and unpaired surrogate escapes that Go’s default decoding can accept.

### Typed JSON

The native checker and bootstrap derive pure codecs for a concrete record or enum T. The second argument of `string.jsonDecode(S, T)` and `string.jsonIssue(S, T)` names a type, optionally module-qualified. Evaluate string S once. Decode returns T? with NO CHANCE on failure. Issue returns string? with NO CHANCE on success. Reject bytes, interfaces and collections anywhere in the schema at compile time (E017).

Use the JSON values grammar and limits above. Records are objects with exactly the declared keys, case sensitive and in any order. Every field is required. Only optional fields accept null, yielding NO CHANCE. Arrays represent enums, starting with the exact variant name as a string followed by the declared positional payloads. A unit variant uses a one-element array. Require JSON strings for string, booleans for bool, integral number spellings without exponent in signed 64-bit range for int and numbers converting to finite binary64 for float. Float conversion may round or underflow.

Typed decoding validates the entire input before reporting a schema mismatch. The native decoder may read numeric spellings directly from the source and keep decoded keys and string values without building the public token list. Successful results remain valid after the source is released.

Syntax errors use jsonError diagnostics. Otherwise report the first mismatch in input order with a path rooted at `$`, dot field names and zero-based array indices. Report unknown keys at the containing object. At object close report the first missing field in declaration order. For example, `$.STATE[1]: expected int` names the first payload.

`string.jsonWrite(V)` evaluates a T once and returns string?. Emit compact JSON with declaration-order fields, explicit nulls, decimal integers and 17 significant digits for floats using C %g. Return NO CHANCE on nonfinite floats or depth over 64. Existing token operations remain available for exact number spelling.

### Project TOML

The mixed compiler and bootstrap provide pure calls that evaluate the value argument once. For a string S and a concrete record type T, `string.tomlDecode(S, T)` returns T? with NO CHANCE on failure. `string.tomlIssue(S, T)` returns string? with NO CHANCE on success. `string.tomlWrite(V)` accepts a T and returns a present string?. Require every field to be string, int or bool (E017). Independent compilation and public IR exclude the calls. File I/O and UTF-8 validation remain explicit. Builds do not consume this file automatically.

The supported TOML subset is a flat UTF-8 document. Each line is blank or contains one bare key, equals sign and value. Allow spaces and tabs around these tokens and an optional trailing # comment, including on blank lines. Comments exclude ASCII controls except tab. Accept LF or CRLF and an unterminated last line. Require every field exactly once in any order using its ASCII lowercase spelling. Reject unknown keys, tables, quoted or dotted keys, arrays, dates and floats.

* Use single-line double-quoted strings with no raw ASCII controls, including tab and DEL. Allow backslash escapes for quote, backslash, b, t, n, f, r and u with four hex digits denoting a Unicode scalar. No surrogate pairs or escaped slash.
* Use signed 64-bit decimal integers with optional minus, no separators and no leading zeros except zero itself. Use lowercase true and false for bool.
* Write declaration order, one space on either side of = and LF after every assignment. Use decimal integers and lowercase booleans. Escape quote and backslash with a backslash and ASCII controls including DEL with lowercase four-digit Unicode escapes. Discard comments and original formatting.

Report the first error as `bytes START..END: reason` using zero-based, half-open UTF-8 offsets in S. Count CRLF as two bytes. A repeated key points at its entire second spelling, before checking its value. Missing fields point at EOF in declaration order with the declared field name. Input, record and output must fit in memory.

### Structured logging

The mixed compiler and bootstrap provide the effectful host call `ioLog(MINIMUM, LEVEL, CLOCK, SINK, MESSAGE, ...)` returning `IoError?`. MINIMUM, LEVEL and MESSAGE are strings. CLOCK has type `DO IT() => int` and supplies signed Unix milliseconds. SINK has type `DO IT(string) => bool`. Supply zero through 32 trailing pairs, each a string key followed by an int, finite float, bool or string. These pairs are specific to ioLog. User functions still have fixed signatures.

Evaluate all arguments once from left to right. Order the exact level strings `debug`, `info`, `warn`, `error` from lowest to highest. Invalid levels return IoError.Argument. Below the minimum, return NO CHANCE without validating field contents, reading the clock, serializing or invoking the sink. Otherwise reject duplicate keys (byte equality) and nonfinite floats with IoError.Argument before invoking either callback.

Read the clock once and call the sink once with compact UTF-8 JSON followed by LF. Emit members in order `time`, `level`, `message`, `fields`. The fields object preserves pair order and JSON types. Format floats with 17 significant digits using C %g. Escape quotes and backslashes with a backslash and ASCII control bytes below 32 as lowercase four-digit Unicode escapes. Return NO CHANCE for AFFIRMATIVE or IoError.Write for NEGATIVE. There is no retry, partial-write recovery or separate clock error channel.

### Host I/O

The pure call `ioJoin(string, string)` returns a string. An absolute second path or empty first path selects the second. An empty second path selects the first. Otherwise insert a slash unless the first ends in one. Keep repeated slashes, dot components and embedded zeros unchanged.

All four lexical calls are pure. Evaluate arguments once, left to right. Compare exact bytes, including embedded zeros. Slash is the only separator. No filesystem or working directory lookup occurs.

- `ioClean(string)` returns a string. Collapse separators, remove dots and cancel each parent against a preceding ordinary component. Drop excess parents at a root and preserve them on relative paths. Drop trailing separators except at the root. Return `.` for an empty relative result and `/` for the root.
- `ioBase(string)` returns the final component after trimming trailing separators, without cleaning. Return `.` for empty input and `/` for all slashes.
- `ioExt(string)` returns the suffix starting at the last dot in the final component without trimming or cleaning. Return the empty string when absent or after a trailing slash. The extension of `.env` is `.env`.
- `ioRel(base, target)` takes two strings and returns a string guarded by `IoError?`. Clean both paths and remove their common component prefix. Treat a cleaned dot as zero components. Different root kinds or an unmatched leading parent in the remaining base produce `IoError.Path`. Otherwise return a parent for each remaining base component followed by the remaining target components, separated by slashes. Equal paths give `.`.

These rules follow [Go path/filepath](https://pkg.go.dev/path/filepath) on Unix for Clean, Base, Ext and Rel. Arnie always uses slash, has no Windows volume rules and reports relative failures through a guarded enum. Unlike Go’s variadic Join, ioJoin accepts two strings, selects an absolute second path and never cleans.

The built-in enum IoError normally has six unit variants in order, Argument, Encoding, Path, Open, Read and Write. Its name is reserved as a type. It is excluded from layout reports. User functions take precedence over the following effectful calls. Ordinary argument evaluation, purity and result rules apply.

On the native mixed compiler and bootstrap, an IoError match may always list all six variants and Timeout once each in any order. If no timed process, networking or SQL pool call enables Timeout in the program, its arm is optional and unreachable. The arm still undergoes ordinary pattern, type, effect and control flow checks. It does not enable the constructor `IoError.Timeout`. When Timeout is enabled it must be named or covered by a fallback throughout the import graph. An optional Timeout alone cannot justify a fallback. Missing required arms and unknown variants give E024. Duplicate arms give E009.

| Call | Result | Semantics |
|---|---|---|
| ioHttpTestLimited(bytes, bool, int, int, DO IT(string, int) => bytes) | (bytes, IoError?) | Record a request with separate request and response body limits. |
| ioHttpServeLimited(int, int, int, int, int, int, DO IT(string, int) => bytes) | (int, IoError?) | Serve with separate request and response body limits. |
| ioHttpTest(bytes, bool, DO IT(string, int) => bytes) | (bytes, IoError?) | Record one complete HTTP response in memory with a fixed cancellation flag. |
| ioHttpServeParallel(int, int, int, int, DO IT(string, int) => bytes) | (int, IoError?) | Run at most one handler per occupied slot. Return the number of fully submitted handler responses. |
| ioHttpServe(int, int, int, int, DO IT(string, int) => bytes) | (int, IoError?) | Borrow a loopback listener, limit concurrent exchanges and total accepts, set a millisecond budget and invoke a handler. Return the count of fully submitted handler responses. |
| ioHttpMethod(int) | (string, IoError?) | Read the request method. |
| ioHttpHeaderValues(int, string) | ([string], IoError?) | Read every matching request field in wire order. A missing name returns an empty list. |
| ioHttpHeader(int, string) | (string, IoError?) | Read the first matching request field by case-insensitive name. Trim outer spaces and tabs. Missing fields return an empty string. |
| ioHttpBody(int) | (bytes, IoError?) | Copy the complete binary request body. Reads are repeatable. |
| ioHttpStatus(int, int) | (int, IoError?) | Set and return the response status. |
| ioHttpAddHeader(int, string, string) | (int, IoError?) | Append a response name and value and return one. |
| ioHttpCancelled(int) | (int, IoError?) | Poll the current request for expiry or peer closure. |
| ioHttpUnavailable(int) | (int, IoError?) | Mark the active response as temporarily unavailable and return 503. |
| ioHttpStop(int) | (int, IoError?) | Request graceful shutdown from the active handler and return one. |
| ioHttpGet(int, string, int) | (int, IoError?) | Send a GET on a loopback connection and return the HTTP status after headers. |
| ioHttpLocation(int) | (string, IoError?) | Return the trimmed Location field of the current response or an empty string if absent. |
| ioHttpRead(int, int) | (bytes, IoError?) | Read a body prefix with a requested maximum of 1–65,536 bytes. Empty bytes mean EOF. |
| ioTcpListen(int) | (int, IoError?) | Bind a listener to 127.0.0.1 on port 0–65535. Zero selects an ephemeral port. |
| ioTcpPort(int) | (int, IoError?) | Return the listener’s assigned port. |
| ioTcpConnect(int, int) | (int, IoError?) | Connect to 127.0.0.1 on port 1–65535 within a millisecond budget. |
| ioTcpAccept(int, int) | (int, IoError?) | Accept one connection from a listener within a millisecond budget. |
| ioTcpRead(int, int, int) | (bytes, IoError?) | Receive up to 0–65,536 bytes from a connection within a millisecond budget. |
| ioTcpWrite(int, bytes, int) | (int, IoError?) | Submit up to 65,536 bytes to a connection within a millisecond budget. Return the accepted byte count. |
| ioHttpsRequest(string, string, [string], bytes, string, int, int) | (int, bytes, IoError?) | Send a bounded HTTPS request and return the response status and body. |
| ioHttpsGet(int, string, string, int) | (bytes, IoError?) | Fetch a loopback target using a PEM CA file and a millisecond budget. |
| ioRunInherit([string], [string], int) | (int, bytes, bool, IoError?) | Inherit the parent environment and apply explicit overrides for this child. |
| ioRunTimedInherit([string], [string], int, int) | (int, bytes, bool, IoError?) | Apply the same overrides with a millisecond deadline. |
| ioRunInput([string], [string], bytes, int) | (int, bytes, bool, IoError?) | Feed bounded standard input while draining merged output. |
| ioRunTimedInput([string], [string], bytes, int, int) | (int, bytes, bool, IoError?) | Apply a shared deadline in milliseconds to input, capture and child execution. |
| ioRunTimed([string], [string], int, int) | (int, bytes, bool, IoError?) | Apply a millisecond budget to child execution and merged capture. |
| ioRun([string], [string], int) | (int, bytes, bool, IoError?) | Run a child synchronously and return status, merged output prefix and truncation flag. |
| ioLookupEnv(string) | (string, bool, IoError?) | Look up one case-sensitive process environment name. Check the error before reading either result. |
| ioArgument(int) | (string, IoError?) | Zero-based user argument. Argument for missing or negative index, Encoding for invalid UTF-8. |
| ioRead(string) | (bytes, IoError?) | Return owned bytes through EOF, including zeros. A size hint does not bound the result. Retry positive short reads until EOF or error. Input or close failure yields Read without partial data. |
| ioWrite(string, bytes) | IoError? | Open in binary truncate mode and close after writing. |
| ioDirectory(string) | ([string], IoError?) | Immediate UTF-8 entry names in unsigned byte order, including hidden names but omitting `.` and `..`. Invalid names yield Encoding. Enumeration or close failures yield Read. No partial result. |
| ioGlob(string, string, int, int) | ([string], IoError?) | Match paths relative to a root within depth and visit limits. |
| ioWalk(string, int, int, DO IT(string, string) => int) | (int, IoError?) | Visit descendants in depth-first order with depth and visit limits. Return the visit count on success. |
| ioKind(string) | (string, IoError?) | Use lstat to return file, directory, link or other. Failed lookups yield Open. |
| ioSize(string) | (int, IoError?) | Return lstat st_size in bytes. Failed lookups yield Open. |
| ioReplace(string, bytes) | IoError? | Create a private temporary file in the same directory, write, close and rename over the destination. Empty or slash-terminated paths yield Path. Creation failures yield Open. Transfer, close or rename failures yield Write. |
| ioTar([string], [bytes], [int], int, int), ioZip([string], [bytes], [int], int, int) | bytes, IoError? | Pack names, payloads and Unix permission modes in order. |
| ioUntar(bytes, int, int), ioUnzip(bytes, int, int) | [string], [bytes], [int], IoError? | Validate a complete archive and return parallel entry lists. |
| ioQuotedEncode(int, int, int, int) | IoError? | Encode a binary MIME body as quoted-printable. |
| ioQuotedDecode(int, int, int, int) | IoError? | Decode a quoted-printable MIME body. |
| ioPngRead(int, int) | (bytes, IoError?) | Decode one PNG from a file reader within a wire byte budget. |
| ioPngWrite(int, bytes, int) | IoError? | Encode a packed raster to a file writer within a wire byte budget. |
| ioZlib(int, int, int, int) | IoError? | Encode one zlib stream using default compression without a dictionary. |
| ioUnzlib(int, int, int, int) | IoError? | Decode one zlib stream, checking its header and Adler-32 trailer. |
| ioGzip(int, int, int, int), ioDeflate(int, int, int, int) | IoError? | Encode one gzip member or one raw DEFLATE stream. |
| ioGunzip(int, int, int, int), ioInflate(int, int, int, int) | IoError? | Decode one gzip member or one raw DEFLATE stream. |
| ioJsonRead(int, int) | ([string], bool, IoError?) | Read one bounded JSON value and indicate presence. |
| ioJsonIssue(int) | (string, IoError?) | Retrieve the most recent JSON syntax or limit diagnostic. |
| ioXmlRead(int) | ([string], IoError?) | Read one XML token or an empty list at document EOF. |
| ioXmlIssue(int) | (string, IoError?) | Retrieve the first XML encoding diagnostic on this reader. |
| ioCsvRead(int) | ([string], IoError?) | Read one UTF-8 record. Empty success indicates EOF. |
| ioCsvIssue(int) | (string, IoError?) | Describe the latest CSV read failure on this reader, or return an empty string after success or before the first read. |
| ioCsvWrite(int, [string]) | IoError? | Write a nonempty row with every field quoted and CRLF termination. |
| ioWithTempFile(string, DO IT(string) => int) | (int, IoError?, IoError?) | Callback status, cleanup error and guarding creation error. |
| ioWithTempDir(string, DO IT(string) => int) | (int, IoError?, IoError?) | Same contract for a directory and its contents. |
| ioWithStream(string, bool, DO IT(int) => int) | (int, IoError?, IoError?) | Callback status, close error and guarding open error. |
| ioMultipart(int, string, int, int, int, DO IT(string, string, bytes, bool) => int) | (int, IoError?) | Visit [multipart forms](#multipart-forms) in wire order. |
| ioReader(string), ioWriter(string) | (int, IoError?) | Open binary input or create/truncate binary output. |
| ioReadExact(int, int) | (bytes, bool, IoError?) | Request a complete 0–65,536 byte record. The bool indicates presence. |
| ioCopy(int, int, int) | (int, IoError?) | Copy from reader to writer up to a nonnegative byte limit. Return bytes accepted. |
| ioReadLine(int, int) | (bytes, bool, IoError?) | Read one binary line with a payload limit of 0–65,536 bytes. The bool indicates whether a line was present. |
| ioReadSome(int, int) | (bytes, IoError?) | Request 0–65,536 bytes. Accept positive short reads without error. Zero consumes nothing. Empty success for a positive request means EOF. |
| ioWriteSome(int, bytes) | (int, IoError?) | Submit at most the first 65,536 bytes and return the count accepted. Empty input succeeds with zero. A positive short write without error succeeds. |
| ioOffset(int) | (int, IoError?) | Count bytes read or accepted since opening, including progress on a failed transfer. Valid until close. |
| ioReadChunk(int, int) | (bytes, IoError?) | Read up to the requested 0–65,536 bytes. Zero consumes nothing. For a positive request, empty success means EOF. |
| ioWriteChunk(int, bytes) | IoError? | Submit all bytes to the buffered writer. Short writes yield Write. Empty input is allowed. |
| ioClose(int) | IoError? | Flush output and close, invalidating the handle even on failure. Report Read for input and Write for output, including prior transfer errors. |
| ioStdout(bytes), ioStderr(bytes) | IoError? | Write exact bytes without a newline and flush the stream. |
| ioStdoutFragment(bytes) | IoError? | Append exact bytes to buffered standard output. |
| ioStdoutFlush() | IoError? | Drain pending fragments and flush stdout, even when empty. |
| ioStatus(int) | void | Select status on normal program completion. Default zero, last call wins, values outside 0 through 255 select 1. Execution continues. |

### Buffered stdout

The mixed compiler and bootstrap support both effectful calls. Evaluate the bytes argument once. Copy its contents in order without retaining the value or adding a newline. Empty input is allowed. NUL and LF are ordinary bytes. Each full 8,192-byte block goes to stdout immediately and any remainder stays buffered. The buffer is shared across tasks and handlers. Each call holds the stdout lock, so calls from other producers can intervene between fragments.

`ioStdout` drains earlier fragments before its immediate write. `TALK TO THE HAND` drains them before printing and flushes its line once fragment output is active. `ioStderr` continues to flush stderr independently. A short write, broken pipe or flush failure gives `IoError.Write` on the checked operation. A failed print after fragment output starts is reported at the next drain. A prefix may have escaped. Discard the attempted block and any unaccepted suffix without retry.

Normal entry completion, explicit exit and successful test completion drain outstanding output. An unreported failure there changes a successful status to 1 and preserves a nonzero status. Handle errors directly with `ioStdoutFlush` when delivery matters. Traps and abnormal termination do not guarantee a drain. Public IR and the independent compiler omit these calls.

### TCP

TCP is available in the native mixed compiler and bootstrap. Evaluate each argument once from left to right. Guard the first result by checking the error for absence. Using a TCP builtin adds Timeout after Write to IoError throughout the program, including imported modules. Matches without a fallback must include this variant. Comments and literal text alone leave the six original variants unchanged.

Use a relative wait budget from 0 through 2,147,483,647 milliseconds. Zero probes readiness without waiting. Each call uses one monotonic deadline across interrupted waits. Invalid arguments, stale handles and wrong handle kinds yield Argument. Setup, bind, port lookup, connect and accept failures yield Open. Transport failures yield Read or Write. An expired wait yields Timeout. Failed setup releases the descriptor. Failed operations on existing handles leave them open. Empty transfers succeed immediately after validation. A positive read may return any available prefix or empty bytes for orderly EOF. A nonempty successful write reports positive progress and may be short. No message framing or automatic retries of unsent suffixes.

On both native drivers, `ioTcpRead(connection, count, 0)` validates the connection and count before probing. A zero count succeeds with empty bytes without inspecting the stream. For counts from 1 through 65,536, try one nonblocking receive. An interruption or lack of available data yields Timeout. An orderly close returns empty bytes without error once buffered data is exhausted. Other receive failures yield Read. A positive budget retains its original deadline across retries.

On both native drivers ioTcpListen requests SOMAXCONN pending connections for each loopback listener, including listeners borrowed by HTTP servers. The effective backlog depends on the host. There is no guaranteed minimum burst size. Queueing a connection consumes no HTTP slot until acceptance and does not change handler or total accept limits.

After completed connections and listener closure, ioTcpListen can immediately bind the same loopback port despite TCP TIME_WAIT. A second listener on the same active address and port fails with Open. Closing a listener neither reserves the port for a future call nor closes separately accepted connections.

Listeners and connections share ordinary stream handle lifetimes and ioClose. Explicit socket close invalidates the handle and reports Read on close failure. Earlier transport errors are reported at the operation only. File operations, offsets, CSV and compression reject socket handles. Public IR and the independent compiler omit TCP.

HTTP uses the native TCP profile including guarded results, left-to-right argument evaluation and the same Timeout variant. A program using either network API has seven IoError variants. Local functions shadow HTTP builtins. Independent compilation and public IR omit HTTP.

Pass a connected socket, a target and a budget of 0–2,147,483,647 milliseconds. Use 1–4,096 visible ASCII bytes beginning with a single slash. Include the query if needed. Fragments and backslashes are forbidden. The client sends an HTTP/1.1 GET with the loopback Host and peer port. The monotonic deadline starts at request submission, covers sending, response headers and all body reads, and expires at equality. Zero expires immediately. Connect separately. No implicit retry, redirect, TLS, proxy or content decoding. To follow a redirect, inspect the status and Location and issue a fresh request with an explicit budget.

Accept HTTP/1.1 statuses 200–599 with CRLF lines and at most 8,192 header bytes including the status and final blank line. Use visible ASCII, spaces and horizontal tabs. Reject duplicate Location, Content-Length or Transfer-Encoding, conflicting framing, and transfer codings other than chunked. Lengths and chunk sizes fit signed 64 bits. Each chunk size line with preceding separator and any final empty line fits 128 bytes. Chunk extensions and trailers are unsupported. Status 204 or 304 has no body. Otherwise use Content-Length, chunked framing or EOF on a closing connection. Reads can be short and preserve binary bytes. Premature EOF in a framed response and malformed data yield Read.

The first submitted request dedicates the handle to HTTP. To cancel between calls use ioClose, which discards pending data and invalidates the handle. No interruption during a call. Read through EOF before reuse. A completed fixed-length or chunked response allows another GET on the same connection unless Connection differs from keep-alive, surplus buffered bytes remain or an error occurred. An absent Connection permits reuse. Close-delimited bodies require a new connection. Invalid handles, state or bounds yield Argument. Setup failures yield Open, submission failures Write and deadline expiry Timeout. After a transport, framing or deadline error close the handle.

ioHttpsGet is an effectful native mixed compiler and bootstrap call with the TCP Timeout variant, guarded result and left-to-right argument rules. The independent compiler and public IR omit it. Pass port 1–65,535, a target following the HTTP client rules, a nonempty CA file path without NUL and 0–2,147,483,647 milliseconds. Invalid inputs yield Argument. Zero expires immediately. The budget covers connection, handshake and transfer through libcurl. Use a regular local PEM file as trust input. File access may block.

Use 127.0.0.1 with TLS 1.2 or later and HTTP/1.1. Verify the chain against the supplied CA bundle, certificate dates and IP identity. No verification override, proxy or redirect following. Return the complete 2xx response body up to 65,536 bytes. Deadline expiry yields Timeout. Excess body size, partial file, receive failure and non-2xx status yield Read. Other failures including TLS, connection and CA setup yield Open. No partial result. The [outbound reuse rules](#outbound-https) apply to this GET as well.

### Outbound HTTPS

ioHttpsRequest takes a method, URL, list of header lines, binary body, CA path, deadline in milliseconds and response body limit in bytes. It follows the same effect, guard, evaluation and compiler rules as ioHttpsGet. A local function shadows the builtin. Use GET or HEAD with an empty body, or POST, PUT, PATCH, DELETE or OPTIONS with up to 65,536 bytes. Supply a visible ASCII URL starting with `https://` and a nonempty authority, at most 4,096 bytes total. Omit credentials, fragments and backslashes. libcurl parses the host and port.

Use HTTP token field names followed by a colon and a nonblank printable ASCII value. Allow horizontal tabs in values. The combined request fields supplied by the caller must fit 8,192 bytes including two bytes per line ending. Reserve Host, Content-Length, Transfer-Encoding, Connection, Trailer, Upgrade and Expect without regard to case.

Pass an empty CA path for platform trust or a NUL-free local PEM file path for an explicit CA. Verify the chain and URL hostname or IP using libcurl, TLS 1.2 or later and HTTP/1.1. Disable proxies and redirects. Use the same millisecond range and zero behavior as ioHttpsGet. The libcurl transfer budget includes resolution, connection, handshake, upload and download. Synchronous DNS and CA file access can block. Limit the response body to 0–65,536 bytes and received header lines to 8,192 bytes in total including status lines and trailers.

A complete response returns the status (200–599) and binary body, including redirects and error statuses. Argument covers invalid method, bounds, URL or headers. Timeout covers deadline expiry. Read covers excess response data, receive errors and partial transfers. Other transport and TLS failures yield Open. No partial result is usable. As with [Go net/http Client.Do](https://pkg.go.dev/net/http#Client.Do), a 404 is a response. Go normally follows redirects and returns a body stream to close. Arnie returns a complete bounded result with no caller-owned socket.

The main thread may retain one HTTP/1.1 connection across up to eight consecutive successful transfers, including ioHttpsGet. Only GET and HEAD without caller headers qualify. Match the exact URL authority (including any port), CA path of up to 4,096 bytes and contents of a regular local PEM file of 1–65,536 bytes. Supply a stable file during each call. Each eligible call reads the file again. A replacement at the same path with different contents requires a fresh handshake. A live connection uses its original peer verification. libcurl checks a 30-second maximum connection age when selecting a connection for reuse. An idle socket may remain open until another call or process exit.

Platform trust, larger bundles, worker calls, custom headers including authentication or cookies, and other methods use fresh handles. No cookie jar, automatic redirect or implicit retry of a write. libcurl may reconnect a stale socket for an eligible read. Each call has its own response and deadline. Zero milliseconds cancels before submission. Cancellation, transfer failure, changed trust or an ineligible transfer on the main thread drops the slot. No asynchronous cancellation handle is exposed.

Archive calls are effectful on the macOS mixed compiler and bootstrap. The last two arguments bound entry count and aggregate payload bytes, inclusively. Zero permits an empty archive or empty payloads respectively. Negative or exceeded limits, more than 65,534 entries, encoded length above 256 MiB, unequal list lengths or unsupported writer metadata yield Argument. Check the error before using any result. Readers reject malformed, partial and unsupported archives with Encoding and expose no partial entries. A limit may fail before full validation.

The canonical profile preserves input order and duplicates. Each regular file has a 1–100 byte printable ASCII name excluding slash, backslash, colon and the names . and .., plus a Unix mode from 0 to 511. USTAR uses type 0 (ASCII digit), zero uid, gid and modification time, empty owner and group names, zero-filled extension fields, NUL-terminated octal numbers and standard six-digit checksum followed by NUL and space. Data padding is zero. Writers finish with two zero blocks and readers allow further whole zero blocks. Only headers carry checksums in tar.

ZIP uses stored entries with CRC-32, DOS date 1980-01-01 at midnight, Unix creator version 2.0, extractor version 2.0, regular file mode in the upper external attribute bits and zero remaining attributes and flags. Require matching consecutive local records and central directory in the same order, then a single-disk end record. No extra fields, descriptors, comments, compression, ZIP64 or trailing data. Readers accept only the specified metadata in both formats. Neither call accesses the filesystem. Generated archive C requires `-lz`, supplied automatically by native builds. Independent compilation and public IR omit these calls.

Native line, CSV, JSON, XML and byte reads on one handle share a cursor. Refills may split any delimiter, escape or UTF-8 sequence. Buffering alone must neither advance the reported offset nor require another transfer after the parser has enough input. Returned data remains valid across refills and close. Each format retains its own lookahead and error rules.

On the mixed compiler and bootstrap, `ioReadLine(R, LIMIT)` removes LF and one immediately preceding CR. It preserves all other bytes including a final CR at EOF. Blank lines return empty bytes and true. A nonempty unterminated final line returns true once. EOF without data returns empty bytes and false. Check the error before using either result.

Invalid limits, writers and unknown handles return Argument without consuming input. An oversized line returns Argument without a prefix after draining through LF or EOF. Subsequent reads start at the next line. Offsets count every consumed byte including delimiters and discarded data. Each LF advances the CSV line number. Transfer failure takes precedence over overflow and latches Read through close. Waiting for the terminator or EOF can block even after the limit is exceeded.

Quoted-printable calls are effectful on the mixed compiler and bootstrap. Pass a reader, a separate writer and nonnegative input and output byte budgets from their current offsets. Empty input and exact fits succeed. Read through EOF, probing at the input limit without consuming the next byte. Invalid handles, reversed roles, negative limits and exceeded budgets return Argument. Withhold an entire output line fragment if it would exceed the budget. Offsets count bytes consumed and written. Read and Write failures latch through close. Check both closes and discard output after any error.

Encode bytes 33 through 126 except equals literally. Encode everything else, including space, tab, CR and LF, as equals followed by two uppercase hex digits. Before a complete token would take a line past 75 bytes, append equals and CRLF. Add no final newline.

Decode at most 76 bytes per physical line excluding CRLF. Accept literal ASCII 32 through 126 and tab. Equals introduces two hex digits of either case or, immediately before CRLF, a soft break that contributes no bytes. Preserve other CRLF pairs. Strip raw trailing spaces and tabs before hard breaks and EOF. Accept a final line without CRLF. Return Encoding for any invalid byte, malformed or incomplete escape, bare CR or LF, or excessive line length.

Go's [mime/quotedprintable](https://pkg.go.dev/mime/quotedprintable) exposes a reader and a writer with an optional Binary mode. Arnie always treats line endings as binary input and transfers the body in one budgeted call. The caller retains both streams.

Compression calls are effectful on the macOS mixed compiler and bootstrap. Pass a reader, a writer, a nonnegative input byte limit and a nonnegative output byte limit, in that order. Use distinct files. Both limits apply from the current offsets, including headers and trailers. Zero is valid. Exact fits succeed. The reader must reach EOF and can block waiting for it. At the input limit, a one-byte EOF probe pushes back any extra byte. Wrong handles, negative limits and exceeded budgets yield Argument. Invalid arguments transfer nothing. On failure offsets include whole input blocks already read and any output accepted. A block exceeding the output budget is withheld.

Require codec completion, including the gzip CRC and length checks. Reject missing or malformed data, truncation, trailing input and concatenated members with Encoding. ioUnzlib also rejects preset dictionaries and incorrect Adler-32 checksums with Encoding. It accepts only a zlib wrapper. Raw DEFLATE has no checksum or zlib wrapper. Initialization failure yields Open. Read and Write errors latch through close. Codec and budget errors alone do not. The caller retains both handles and must check ioClose separately. Discard output after any failure, even if all expected bytes arrived. Working space consists of two 32 KiB buffers, fixed zlib state and ordinary stream buffering. Native builds link system zlib when enabled and include `-lz` in manifest flags. Supply `-lz` when linking that emitted C manually. Independent compilation and public IR omit these calls.

CSV calls are effectful on the mixed compiler and bootstrap only. Read from the current byte offset. Commas separate fields. LF and CRLF end records outside quotes. Accept a final record without a terminator. Empty fields, spaces, embedded zeros and quoted CR and LF are preserved. A blank line has one empty field. A quote may only start a field, double a quote inside one or close it immediately before a separator, terminator or EOF. No header handling or fixed column count applies.

Malformed syntax and invalid UTF-8 yield Encoding without a partial row. Read failures yield Read. Before the next CSV read or close, `ioCsvIssue` returns `line L, field F: reason` with one-based physical line (count each LF since opening) and field within the record. Parsing stops at detection, with no guarantee of resynchronization. Transfer failures latch through close. Encoding errors alone do not. A reader needs space for one record and field scratch within host allocation limits.

Writing doubles embedded quotes and preserves field bytes. An empty list yields Argument. A failed write can leave a prefix. Use separate handles for input and output and check close for buffered failures. Existing offset, direction, lifetime and error checks apply.

The mixed compiler and bootstrap evaluate the name in effectful `ioLookupEnv(NAME)` once. Empty names and names containing equals or a zero byte yield Argument. Absence returns an empty string and false without error. Presence returns a copy of the complete UTF-8 value and true, including for an empty value. Invalid UTF-8 yields Encoding. No diagnostic includes the value. The host limits environment size. This call cannot enumerate or mutate the environment and leaves ioRun's explicit child environment unchanged. Independent compilation and public IR omit it.

On macOS the mixed compiler and bootstrap support `ioRun` as a guarded effect. Supply a nonempty argument list with the executable path at index zero. Resolve relative paths from the working directory. Perform no PATH search or implicit shell evaluation. Pass all strings literally, including empty trailing arguments. Supply the entire environment as up to 256 NAME=value strings, with unique nonempty case-sensitive names ending at the first equals sign. An empty list passes no variables. Standard input reads from /dev/null. Standard output and standard error share a single pipe.

Keep the first 0–65,536 bytes as requested, including any binary data. Set the flag only if another byte arrived. Drain through EOF and reap the direct child. Report its exit code or 128 plus the terminating signal number. Nonzero status is a successful call. There is no timeout, and descendants holding the pipe can delay completion. Empty or zero-containing paths yield Path. Empty argument lists, embedded zeros in other strings, malformed environments and invalid limits yield Argument. Setup or spawn failures including host argument size limits yield Open. Read or wait failures yield Read. Independent and public IR interfaces omit this call.

`ioRunTimed(COMMAND, ENVIRONMENT, LIMIT, MS)` has the same literal arguments, explicit effects, left-to-right evaluation, guarded results and capture limits as ioRun. Only the mixed compiler and bootstrap support it. MS must be 0–2,147,483,647 or the call yields Argument. After validation zero cancels without spawning. Positive budgets set one monotonic millisecond deadline before setup. Expiry at equality yields IoError.Timeout and discards any data. A real timed call adds Timeout to exhaustive IoError matches, including when a function forwards all four results directly with `TAKE IT BACK`. Comments, literals and shadowed calls leave the set unchanged.

On the mixed compiler and bootstrap, `ioRunInherit(COMMAND, OVERRIDES, LIMIT)` and `ioRunTimedInherit(COMMAND, OVERRIDES, LIMIT, MS)` follow ioRun and ioRunTimed respectively, including literal paths, left-to-right evaluation once per argument, effects, guarded results, errors, capture limits and Timeout availability. The only difference is environment construction. Start with the calling process environment. Pass inherited entries as host bytes without UTF-8 conversion. An empty list inherits everything. Each explicit entry adds a name or replaces every inherited occurrence of that exact name in the child alone. There is no removal operation. Environment order is unspecified.

The 256-entry limit applies to overrides alone. Split at the first equals sign. An empty value is valid. A missing equals sign, empty name, embedded zero, repeated case-sensitive override name or excessive count yields Argument before spawning or applying a zero timeout. Host size limits on combined arguments and environment still apply and can cause Open. The parent environment must remain stable during launch. The timed budget includes environment assembly. Expiry during assembly returns Timeout without spawning. The other process calls continue to take a complete environment. Independent compilation and public IR omit both inheritance calls.

On the mixed compiler and bootstrap, `ioRunInput(COMMAND, ENVIRONMENT, DATA, LIMIT)` and `ioRunTimedInput(COMMAND, ENVIRONMENT, DATA, LIMIT, MS)` extend ioRun and ioRunTimed with a standard input pipe. The same effects, guarded results, literal argument rules and capture limits apply. Evaluate each argument once from left to right. DATA contains 0–1,048,576 bytes inclusive. Reject larger values with Argument before spawning or applying a zero deadline. Independent builds and public IR omit both calls.

Offer the bytes in order while draining output, including after truncation. Close the input pipe after the last byte or immediately for empty DATA. If the child closes its end early, discard the unsent suffix and continue collecting output and status. Success does not guarantee consumption. Other input write failures yield Write. The timed form enables Timeout and covers both directions under the same deadline. Close both parent pipe ends on cancellation. A descendant retaining either pipe can delay completion.

Completion requires pipe EOF and the direct child's status. A descendant holding the pipe open can cause Timeout even after the child exits. Cancellation closes the reader, sends SIGKILL to the direct child if still running and waits for it. Descendants receive no explicit signal. Clock and wait failures yield Read. Setup, scheduling and reaping can delay return beyond the deadline. There is no asynchronous cancellation handle.

The three partial transfer and progress calls require effects and guarded results on the mixed compiler and bootstrap. They are outside the independent compiler and public IR. For a positive ioReadSome request on a pipe, wait only until data, EOF or a read error is available. Return a positive prefix up to the requested count without waiting for the writer to fill the request or close. Consume buffered bytes in order before waiting for new input. A short result does not imply EOF. Chunk and exact reads can still wait to fill the request. Offsets include chunk calls and exclude internal read-ahead. Accepted output can still fail at flush. Transfer errors, zero progress on a nonempty request without EOF, and requests whose maximum transfer would overflow the signed offset latch Read or Write through close. Overflow stops before transfer. Invalid arguments leave progress unchanged.

On the mixed compiler and bootstrap, ioWithTempFile and ioWithTempDir evaluate the parent and callback once from left to right. Require effects. An empty parent or embedded zero yields Path. Exclusively create a new empty file (0600) or directory (0700) under that parent, subject to umask. Creation or initial open failure yields Open and skips the callback. If opening a newly created directory fails, attempt to remove it immediately. A failed rollback can leave an empty directory and is covered by the same Open error. The last result guards both earlier results.

On success pass the new path to the callback once. Preserve its signed status, even on failure. On normal return remove the file or recursively remove the directory, unlinking symlinks as leaves. Return Write in the middle result on incomplete cleanup, including close failure or a missing or replaced root. Otherwise return NO CHANCE there. Keep the parent stable and trusted, including any symlinks in its path. Leave the root in place and finish all work inside it before returning. Cleanup descends at most 128 directories below the root and can leave partial contents on failure. Host path and descriptor limits apply. No protection against concurrent tree mutation, external termination or traps. Public IR and independent compilation omit both operations.

Go's [os.CreateTemp](https://pkg.go.dev/os#CreateTemp) returns an open file and [os.MkdirTemp](https://pkg.go.dev/os#MkdirTemp) returns a path. Both allow a pattern and an empty parent for the system default, with removal left to the caller. Arnie requires an explicit parent, chooses the name and scopes a path to a callback.

On the mixed compiler and bootstrap, ioReader follows symbolic links. A directory at the opened descriptor yields IoError.Open. Close the descriptor without issuing a handle. A missing file also yields Open. An empty regular file opens successfully. Non-directory streams such as pipes remain eligible. This rule concerns stream opening only. The separate whole-file ioRead call keeps its existing error behavior.

The native mixed compiler and bootstrap evaluate ioWithStream arguments once left to right. Open as ioWriter for AFFIRMATIVE or ioReader for NEGATIVE. Failure returns the open error without invoking the callback or closing anything. Require proof of absent open error before reading either earlier result. On success invoke the callback once with a borrowed stream. Any ioClose on this handle during the callback returns Argument without invalidation. On every normal callback return, including early return, close exactly once and return both the unchanged signed integer and the ioClose result, including latched failures. Stale IDs yield Argument. Nested scopes finish inside out. Ordinary streams opened separately retain their existing cleanup rules.

Cancellation is cooperative by callback return with an application-defined status. An explicit exit still closes the stream. There is no preemption or trap unwinding. The callback must check its own operations and select its status. Independent compilation and public IR omit ioWithStream.

The mixed compiler and bootstrap evaluate ioReadExact and ioCopy arguments once from left to right. Both borrow file streams, retry positive short transfers and leave handles open. Validate directions and counts even at zero. On healthy handles zero transfers nothing and succeeds. A zero-length exact record is present. For positive counts initial EOF gives empty bytes and NEGATIVE. EOF after a partial record gives Read without latching a device failure. The partial bytes are consumed. A complete record gives AFFIRMATIVE.

ioCopy stops successfully at EOF or the limit without consuming the next byte. A failed write may leave the reader ahead by up to one 65,536-byte block. Inspect both offsets for actual progress. Device errors and stalls without EOF latch Read or Write through close. The error guards all earlier results. Neither operation is available in public IR or independent compilation.

On the mixed compiler and bootstrap, a direct handle acquisition belongs to the invocation that performs it, including a multi-result return that forwards the open. Calling another function or using an existing handle creates no cleanup obligation in the caller. The native emitter can omit the stream mark and cleanup in such bodies. ioWithStream manages its own borrowed stream.

#### Stream handle lookup

The mixed compiler and C bootstrap resolve a stream ID with at most 64 ID comparisons. The bound applies to lookup alone. SQL pool queue and dependency checks can still inspect other live streams. Storage for the index is proportional to live handles, independent of the highest ID issued. Host resource limits still apply. If allocation of the stream record fails during ioReader or ioWriter, close the file and return Open. Creation or truncation may already have occurred.

A stream handle is a positive process-local int. Unknown or closed handles, wrong directions and invalid counts yield Argument. Handles are never reused. Opening after exhausting the positive int range yields Open. Except for the borrowed handle above, a callee can use or close a caller's handle. Return (including a direct tail jump) closes remaining handles opened in that invocation, newest first. Entry and test completion also release streams. Automatic cleanup discards close errors. Check ioClose explicitly for successful completion.

### Stream writers

On macOS ARM64, the mixed compiler and bootstrap protect a file stream against broken pipes when opening it for output. Failure to configure the writer closes the file and returns Open. Creation or truncation can already have occurred. Writing to the stream and closing it leave the process SIGPIPE action unchanged, including on failure. Duplicates of the same open file description, including a writer opened through `/dev/fd/N`, share broken-pipe suppression while any duplicate remains open.

A buffered write can succeed before the reader closes its pipe. A failed transfer or flush yields Write. Inspect the offset for accepted bytes after a transfer error and check the explicit close separately. A positive short transfer without a device error succeeds for ioWriteSome and fails for ioWriteChunk. An interrupted submission with no progress on nonempty input latches Write. Immediate stdout and stderr still flush on each call.

### In-memory file tests

The native mixed compiler and bootstrap accept effectful `ioFixture(path, data, chunk, failure, closeError)` only in a test block. Evaluate string, bytes, int, int and bool once from left to right and return IoError?. The first attempt, even if invalid, switches file lookups to a fresh read-only tree through test completion. Library functions see the same tree. A new test process starts with ordinary disk access.

Register one regular file at a canonical relative slash-separated path of 1–128 components. Reject empty components, dot, dot-dot, embedded zero, duplicates and conflicts with Path. Create missing parent directories. Use "." to look up the root. Missing or noncanonical lookup names yield Open, embedded zero yields Path. File sizes count bytes and directory sizes are zero. Directory listings, walks and globs use the existing byte order, callbacks and bounds. No links or explicit empty directories.

Use chunk 0–65,536. A positive value caps each partial transfer for ioReadSome and the retries of ioReadExact and ioCopy. Use failure −1 for normal EOF or a nonnegative offset for Read when a transfer tries to consume that byte, including at EOF. Larger offsets have no effect. Invalid settings return Argument. Each reader starts independently at zero. A true closeError causes Read on close and invalidates the handle. Whole-file ioRead includes close errors. The usual guards, offsets, error latching and automatic cleanup apply.

File readers, metadata and traversal never fall back to disk while active. Writer opens, ioWrite, ioReplace, temporary scopes and SQLite opens fail with Open. Previously opened resources, subprocesses and network calls remain separate. This feature provides no process sandbox. Public IR and independent compilation omit it.

Like [Go testing/fstest.MapFS](https://pkg.go.dev/testing/fstest#MapFS), paths imply directories. Go supplies a filesystem value with optional metadata and a separate TestFS checker. Arnie redirects ordinary file calls for one test, adds transfer and close faults and omits user-defined modes, timestamps and a conformance checker.

### Filesystem patterns

The mixed compiler and bootstrap provide pure `ioMatch(PATTERN, PATH)` on two strings returning `(bool, IoError?)` and effectful `ioGlob(ROOT, PATTERN, DEPTH, LIMIT)`. Both evaluate arguments once from left to right and guard the first result with the second. Public IR and independent compilation omit both.

Match the entire path literally by Unicode scalar, case sensitively without cleaning or normalization. Backslash quotes the next scalar. A question mark consumes one scalar and a star consumes zero or more. Repeated stars have the same meaning as one. Brackets enclose one or more single scalars or inclusive ascending ranges separated internally by a hyphen. An initial caret complements the class. Escape literal hyphens and closing brackets inside classes. Wildcards and classes never consume slash. Hidden names match normally. Empty patterns match only empty paths. Validate the entire pattern before matching or opening the root. A trailing escape, incomplete or empty class, invalid range or pattern exceeding 4,096 bytes yields Argument.

Use the same traversal, limits and errors as ioWalk with a visitor that always continues. Match every visited relative path, including directories and links. Return matching paths sorted in unsigned byte order, an empty list on no matches and no partial list on error. Neither the depth nor the visit cutoff signals an error. Even unmatched subtrees can cause an error.

Compared with [Go path/filepath](https://pkg.go.dev/path/filepath), Arnie fixes the separator to slash on all hosts, excludes slash from classes, rejects descending ranges and caps pattern bytes. Go Glob ignores directory read errors. Arnie requires a separate root and explicit bounds, never descends through links and returns traversal errors to the caller.

The mixed compiler and bootstrap evaluate `ioWalk(ROOT, DEPTH, LIMIT, VISITOR)` once in argument order. Require depth from 0 through 128 and a nonnegative visit limit, else Argument. Reject an empty root or embedded zero with Path. Open the directory even at zero limits. Never follow a symlink, including any root component. The root is depth zero and receives no visit. Stop successfully before exceeding either limit. A depth cutoff prunes only that subtree.

Read each entered directory in full and sort its immediate names as in ioDirectory. Visit each entry before its children, passing its slash-separated path relative to ROOT and its ioKind spelling. Count each invocation. A return of 0 continues, 1 suppresses descent for that entry (no effect on leaves), and 2 ends the entire walk successfully. Any other return yields Argument. On the first failure stop, unwind and return a guarded error. Open covers lookup and directory open failures, Encoding covers invalid UTF-8 names, and Read covers enumeration and close failures. Prior callback effects persist. Concurrent changes can affect results. Public IR and independent compilation omit ioWalk.

Compared with Go [io/fs.WalkDir](https://pkg.go.dev/io/fs#WalkDir), this operation uses a host directory, omits the root visit, rejects a symlink root, takes explicit limits and returns traversal errors directly. It does not send errors to the visitor or skip remaining siblings when a leaf returns 1.

Success uses NO CHANCE. Paths pass unchanged to the host. Embedded zeros yield Path and failed opens yield Open. Write covers output, flush and output close failures. Only ioReplace guarantees atomic publication on a local filesystem with a stable trusted parent. Rename replaces a final symlink itself and leaves existing open handles on the old file. Failures attempt to remove the temporary file. Abrupt termination may leave it behind. No metadata preservation or crash durability is promised. The test runner supplies no program arguments and controls its own status.

## 4. Functions and data

Signatures specify every input and result, including void. Parameters are immutable. An underscore parameter consumes one typed argument without binding a name. Calls are positional. No defaults, implicit returns or variadic arguments. All reachable function paths must return explicitly or terminate. A returned direct call to the same function must run in constant stack space. Parentheses surrounding the call preserve tail position. A void function uses bare TAKE IT BACK. Closures capture immutable values. Pure functions may use local mutation but cannot perform I/O, access time, invoke effectful code or mutate external state. DO IT marks an effectful signature. Entry and test suites allow effects. Reject a redundant DO IT when the compiler can prove there is no reachable effect.

### Repeated pure calls

The mixed compiler and bootstrap may reuse a successful result of a parameterless pure function containing a loop and returning a single int, bool, [int] or {int: int}. Each function has its own result. The first reached call evaluates the body normally. A skipped call performs no work. Traps and nontermination cannot publish a result. Each caller receives an immutable snapshot, including across tasks. Updating a returned collection leaves future calls unchanged.

This optimization excludes recursive and other user calls within the body, callbacks, task operations, multiple results and optional results. Native stack checks still run per call. Reuse does not change evaluation order, error guards or effect checking. The compiler may retain one result per reached function for the life of the process.

### Named function values

In native builds an ordinary top-level function parameter or single result can declare `(T, U) => R`, with zero or more comma-separated inputs and exactly one result. Each type must be int, bool, float, string or bytes. The declaration storage budget applies. Methods cannot declare these parameters.

Pass an unqualified name of a function from the caller’s module, including a forward declaration, or an in-scope callback parameter. Require the same arity (E021), ordered input and result types (E010) and effects (E018). The default is pure. Prefix the type with `DO IT` for an effectful callback, as in `DO IT(int) => int`. Only invocation counts as an effect. Calling an effectful parameter requires an effectful context and counts as reachable I/O for E023.

In a callback argument, `A => B => C` composes named functions from the caller’s module. Callback parameters may be forwarded individually but cannot be stages. The first function accepts the declared inputs. Every later function must take exactly one argument matching the previous scalar result. The final result must match the callback result. The chain requires an effectful callback type if and only if any stage declares DO IT. Invoke each stage once from left to right on each callback invocation. No conversions apply. Call through the immutable parameter with ordinary argument checks, evaluating each argument exactly once from left to right. Indirect calls have no tail recursion guarantee.

A callback argument or return value may also be a lambda such as `(N: int) int => N + 1`. Declare each parameter (including `_`) and one result with explicit scalar types (E017). The same arity, type and effect checks apply as for a named function. The single expression after `=>` must produce the declared type (E022). Evaluate it once per invocation in a fresh parameter scope. The body can call visible module functions and read surrounding immutable locals and parameters. Resolve lambda parameters first, then search enclosing scopes from the inside out. Duplicate and unused parameter rules match named functions. Prefix the parameter list with `DO IT` for an effectful body. A pure body cannot invoke an effectful function (E018). An unnecessary marker produces E023. A lambda cannot be a composition stage.

Capture each referenced outer binding once by value at lambda creation. A nested reference also captures through intervening lambdas. Reject mutable bindings, callbacks, optionals, guarded results and interface values as captures (E010). Bind a concrete checked snapshot first. Excluding callback captures prevents cycles. The declaration budget includes capture tables.

Use a typed lambda in a callback argument or a callback return. Bind a returned callback or copy an existing one with an inferred immutable local. Aliases share the environment until the last reference is released. Invoke or forward them like callback parameters. Function values cannot be compared, placed in collections or reassigned. Exclude qualified references, methods, host functions, optional and multiple results, void and nested signatures. The independent compiler and experimental IR retain their earlier subset.

### Multiple results

A parenthesized result list declares two or more non-void types. For separate expressions, return one per position in source order, evaluating each once with its declared context. On the mixed compiler and C bootstrap, `TAKE IT BACK` may instead contain one direct call returning the entire list. Parentheses around the call are allowed. Evaluate the call once with the usual argument order and effect checks. Require equal counts (E021) and exactly equal ordered result types (E022), including optionality and nominal identity. No conversions, partial drops or mixing with additional expressions. A final optional enum still guards the preceding results at the caller. Forwarding does not discharge checks on earlier bindings. Otherwise multiple results are consumed only by a binding with one target per position and a direct call on the right. Evaluate the call once before introducing any names. Each annotation must match exactly. Both binding forms accept positional discards in lists. Multiple results are not first-class tuples.

Records are nominal types. Two declarations with identical fields define distinct types. Resolve record names before function signatures. Construct a record from scratch using each named field exactly once, evaluating initializers in written order. A dot selects a field of a local or temporary value. Bindings, arguments and results copy records by value. Fields are immutable.

On the mixed compiler and bootstrap, `TYPE(BASE, FIELD = VALUE, ...)` copies a record with one or more replacements. The first positional expression must yield a readable record of the exact named type (E010). Require a presence proof for an optional base and check guarded errors before reading a result. Evaluate the base once even when replacing every field. Then evaluate each replacement once in written order, applying ordinary field type contexts and effect checks. Reject unknown, duplicate or missing replacement names (E024). Omitted fields keep their original values. The original and all aliases remain unchanged. Public IR and independent compilation omit this form.

Fields accept all parameter types except interfaces, including later concrete declarations. A field initializer supplies type context for empty collections and absence. Reject direct and indirect cycles through any field, including optional values, list elements and map values (E017). Reject host size overflow (E008). A field selection requires a declared field of the current record. Bind an optional projection to a name and prove presence before reading the payload. Whole-record arithmetic, ordering and output remain unsupported. See [structural equality](#structural-equality) for field comparisons.

Enums share the nominal type namespace with records. Declare at least one variant per enum. Use distinct SCREAMING_SNAKE_CASE names for the variants. Variant names are local to the enum. Write `DELIVERY.PENDING` for a unit value and `SIGNAL.READY(42)` for a variant with one payload. Multiple positional payloads require comma-separated values of exactly the declared types, evaluated once from left to right. The bootstrap accepts int, float, bool, string and bytes payloads. Bindings, arguments and results copy enum values. Equality requires the same enum type and compares the variant and all its active payloads, comparing strings by content. Inequality negates equality. Ordering, field selection and direct output are invalid.

`arnie layout FILE` validates the whole file and reports enums in declaration order, one per line. Each line gives the name followed by byte counts for total size (`size`), required alignment (`align`), tag width (`tag`), shared union size (`payload`) and payload start (`offset`). For unit-only enums the payload size is zero and the offset equals the tag width. Files without enums produce no output. Errors suppress the report. Layout arithmetic exceeding the host size_t range produces E008. These host-specific details are internal and may change between compiler versions.

`HOW DO I LOOK` evaluates one enum expression once. Without a fallback, list every variant exactly once by its unqualified name. A unit arm takes no parentheses. For other arms supply one target per positional payload. Use `_` to discard one payload or bind an immutable name, optionally annotated with its exact type. Names follow local use and shadowing rules and expire at the end of the arm. Arms may reuse names from sibling arms. Only the selected block executes, without fallthrough. The match ends control flow only when every arm does. Loop transfers target the enclosing loop.

The mixed compiler and bootstrap allow one final `I GUESS NOT` block after one or more distinct named arms. It covers all remaining variants and takes no payload targets. At least one required variant must remain. Report E024 for a misplaced or redundant fallback or a missing required variant, and E009 for a duplicate named arm. Check the fallback under the same scope, effect, error and control flow rules as a named arm. Count it once in `match_branches`. The independent compiler and public IR omit this form.

`TRUST ME` introduces a nominal interface with one or more method signatures. Use SCREAMING_SNAKE_CASE for the interface and method names. YOU ARE JOHN CONNOR names the interface and, after for, one record or enum. Declarations may appear in any order. Reject duplicate types, implementation pairs and method names within a block. Require exactly the declared methods, with identical ordered parameter types and result type. A pure requirement forbids an effectful implementation (E017). A DO IT requirement accepts a pure or effectful implementation. Parameter names may differ. The bootstrap supports one result or void per method.

A concrete value converts to an interface in a typed local initializer, assignment, argument or return only when the pair has an explicit implementation. Interface values cannot be fields, optional or collection elements. A receiver call such as `CURRENT_METER.READ(2)` requires a unique method on the static type. `READER.READ(CURRENT_METER, 2)` selects the named interface. Evaluate the receiver once before the remaining arguments, from left to right. Calls on interface values select the implementation of the stored concrete type. A void call statement uses a local receiver name or a qualified call.

Use the static receiver type for both call forms. A concrete call uses the implementation's effect. An interface call uses the requirement's effect, even when all known implementations are pure. A call to a DO IT requirement needs an effectful context (E018) and counts as a reachable effect for E023. Check each implementation body against its own marker. A pure method cannot perform I/O and an unnecessary DO IT still produces E023.

An implementation receives its immutable receiver as self and may leave it unused. Chaining passes the preceding value as receiver. User-visible pointers, inheritance, macros and implicit interface implementations are excluded.

## 5. Control and failure

Conditions must be bool. REPEAT without a header runs until interrupted. With a condition, test it before every iteration. With `in`, evaluate the collection once and iterate over that snapshot. A single target receives the item for a list or set and the value for a map. Two targets receive the zero-based index and item for a list or set, or the key and value for a map. On the mixed compiler and bootstrap, each target can independently be `_`. A discard introduces no name. Even with all targets discarded, keep every evaluation and visit in order. Named targets are immutable locals and unused ones still produce E014. GO ON starts the next iteration and ABORT MISSION leaves the innermost loop. Neither is legal outside a loop.

<a id="direct-list-iteration"></a>

**Direct list iteration.** In `REPEAT I, X in [A, B, A]`, evaluate the three expressions once each, left to right, before the first body statement. Keep duplicate positions. A break, return or reassignment in the body cannot skip an element evaluation or change the snapshot. An untyped empty literal still lacks element context and lists of lists remain unsupported.

The mixed compiler and C bootstrap may iterate homogeneous int, float or bool literals directly from static storage. Computed values of these types and plain string literals can use fixed arrays with up to 16 elements per loop and 64 slots per top-level body (512 bytes total on ARM64). These limits select an implementation. Larger computed literals, managed expressions, stored collections and expressions with a following slice or list operation retain ordinary collection semantics. Element expressions can allocate independently.

On the mixed compiler and C bootstrap, treat `REPEAT AFFIRMATIVE` like bare `REPEAT` for control flow. Only a reachable `ABORT MISSION` targeting that loop permits fallthrough. Count breaks inside conditional branches and match arms without evaluating those conditions statically. A nested loop has its own exits. A return, a trap or `GO ON` gives no path to the next statement after the loop. Reject that statement with E015 if the loop cannot fall through. Keep both coverage outcomes for the explicit literal, with the false outcome always unhit. This rule requires a single ungrouped literal. Other test expressions may skip the body.

A direct comparison of a named optional against absence proves presence on the unequal path. Negation reverses the paths. For ordinary optionals on the mixed compiler and bootstrap, a true `&&` carries the true-path proofs of both operands. A false `||` carries the false-path proofs of both operands. In a chain, each operand can use the proofs carried by the preceding operands on the path that reaches it. A false conjunction or true disjunction contributes no new proof. Apply these rules recursively to grouped and mixed conditions. Stored booleans convey no proof.

Apply the corresponding proofs to each branch. Intersect facts across continuing branches and exhaustive arms, excluding terminated paths. Reassignment clears the target fact. Clear mutable facts at loop entry and exit. A loop test may prove presence in its body. Compound presence proofs exclude bound errors. The direct comparison rules for errors, including their use in a short-circuit right operand, remain in force.

When an assignment or loop clears a presence proof, E010 on a subsequent unguarded read relates the assignment target or REPEAT keyword. A new proof clears this history. At joins use the first continuing arm in source order with a recorded loss. If no loss was recorded, a named read relates its declaration.

A fallible operation returns a final optional error alongside its results. The bootstrap conservatively treats every final optional enum in a multiple-result signature as an error. Single results and other final types carry no such obligation. Test the original error directly against absence in a branch or return it as the final optional result. Checking a copy or discarding a bound error does not discharge the obligation. Each path leaving the binding scope must satisfy it. Overwriting the error requires a prior check and breaks the association with preceding values. A mutable error must also be checked before entering a loop, which conservatively breaks the association. Each result must be bound or explicitly discarded. Access a success-only result only on paths proving the error absent. A join keeps only facts true on all incoming paths. A non-empty error must be handled or returned. Discarding the error while retaining a success-only result is invalid. Discarding all outputs is explicit and valid.

On the mixed compiler and bootstrap, `NO FEAR ERR == NO CHANCE && EXPR` also checks the original error. The leading direct comparison must prove absence when true. Swapping the comparison operands, negating inequality and grouping with parentheses preserve the proof. The proof covers the right operand and successive operands of the same `&&` chain. A present error fails the assertion before any of those operands execute. Only this leading guard discharges an obligation. A disjunction, a stored boolean or a check in a potentially skipped operand cannot discharge it. No new proof survives the assertion. Other statements retain the ordinary direct comparison rules.

The [multiple-result example](./guide.html#multiple-results) checks `ERR` before reading `DATA`.

```text
WHAT THE HELL ARE YOU PROBLEM
    MISSING

LEARN IT WELL FETCH(OK: bool) (int, PROBLEM?)
    WHAT IF THIS IS A DREAM OK
        TAKE IT BACK 42, NO CHANCE
    TAKE IT BACK 0, PROBLEM.MISSING

LEARN IT WELL ANSWER(OK: bool) int
    STAY HERE DATA, ERR = FETCH(OK)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK DATA

IT'S SHOWTIME
    TALK TO THE HAND ANSWER(AFFIRMATIVE)
    TALK TO THE HAND ANSWER(NEGATIVE)
```

A parallel suite launches independent calls, then joins all children before the following statement. Bindings become visible after the join. Children cannot share mutable locals or consume sibling results. A failed child never implicitly cancels siblings. No detached tasks.

The mixed compiler and bootstrap accept one to 32 bindings under `HE HAD TO SPLIT`. Each initializer must call a named pure function in the current module directly. Parameters may include immutable reference-counted data such as strings, bytes, collections and records containing them. Callback parameters remain excluded. Results must require no reference counting. Arguments stay live through every join, including early return after a cancellation check. Child updates to local copies preserve the parent value. This includes maps read from a shared list and list, map and set fields reached through shared records inside collections. Each child observes the original field and its own updates, whether calls run on separate threads or inline. Updating a shared field can require a copy proportional to its size. Ordinary restrictions on mutable captures and handle escape still apply.

The mixed compiler and bootstrap may borrow a projected collection while its enclosing value remains live. This includes direct list and map subscripts, list, map and set lengths, and set membership through nested records. Preserve evaluation order, bounds checks and optional lookup results. A stored, returned or captured item must survive its original owner. An update inside a read must preserve every other reader’s snapshot. Reference counts and worker scaling are implementation details.

Evaluate arguments once on the parent, left to right in source order, before launching any child. A mutable input contributes a value snapshot. Install bindings in declaration order in the enclosing block after every join. Both STAY HERE and LIQUID METAL follow ordinary result and error rules. A final optional enum guards only that call’s preceding results. Execution may be serial. No ordering of child completion is guaranteed. Runtime traps terminate the process outside live HTTP handlers. Independent compilation, experimental project checking and public IR exclude this suite.

For native calls on the mixed compiler and bootstrap, the caller may keep a nonoptional list argument alive on behalf of its readers. An immutable string or bytes binding indexed from an immutable list can share that lifetime. A direct self tail call may preserve an unchanged list parameter. Secure replacement arguments before dropping any earlier owners. Returning, storing or capturing a borrowed value must preserve it independently. Concurrent growth must leave every existing reader’s items valid. These choices can change instrumented reference counts. Inline fallback observes the same input values as threaded execution.

### Native task stacks

The stack check also applies to serial native programs.

On macOS ARM64 the mixed compiler and bootstrap share a process limit of 32 task threads across parallel suites and worker stripes. Each thread requests an 8 MiB stack and can serve multiple jobs. Queue producers and HTTP server slots are separate. A nested group with multiple calls or stripes can use spare workers. A nested singleton runs inline. At capacity or on launch failure, execute the child inline on the current stack without waiting for a worker. Deterministic runs and live handlers remain inline. Argument evaluation, explicit errors, cancellation snapshots and joins are unchanged.

Earlier versions ran all nested calls and stripes inline. The [scheduling change](./history.html#09982--bounded-task-scheduling) can change trace modes, interleaving and available stack space. Programs must tolerate serial execution.

In a task program the mixed compiler and bootstrap may omit the entry check for a pure helper with one to eight int parameters and a single int result. Its body must be an arithmetic return, optionally preceded by a single comparison and conditional return. No calls or aggregate values are allowed. The current limit is 128 bytes in total after the condition and return keywords, including spaces. Programs with callback signatures, cached builds, native profiling and execution tracing retain the checks. This exception changes neither checked arithmetic nor evaluation order.

On entry to every other named native function, including through a callback, check the current thread’s remaining stack. Reserve 256 KiB plus an estimate for another frame of the current size. On exhaustion fail the current live HTTP handler. Test and benchmark cases report a trap at the function name. Otherwise write one diagnostic to stderr and exit 1 without unwinding. For serial programs report `line N: stack exhausted` at the declaration, or `FILE:LINE:COLUMN: stack exhausted` at the declared name in multi-file programs, with checked arithmetic’s file and byte column conventions. Programs using parallel suites, worker stripes or parallel HTTP service retain `line N: task stack exhausted` and the corresponding task message in cases.

There is no fixed recursion count. Returned direct self-calls still use constant space. The estimate cannot cover every larger next frame, argument copy or host operation that crosses the boundary before the next check. The independent compiler and public IR do not gain a guard.

### Scheduler traces

Native programs built by the mixed compiler and bootstrap enable tracing only when the environment variable `ARNIE_TASK_TRACE` equals `1` at the first task launch or queue open. Each record occupies one space-separated line on stderr. Decimal IDs are unique within the process, with 0 reserved for the initial caller. Match records by ID. Siblings can interleave.

- `task start ID PARENT KIND MODE` begins a call, worker stripe or queue producer. KIND is `call`, `stripe` or `producer`. MODE is `thread` for a new or reused pthread, `inline` for a synchronous call or stripe, `pull` for on-demand queue delivery after a failed launch or `empty` for an empty input queue.
- `task finish ID` marks completion. A pull producer finishes at close. An empty producer finishes immediately.
- `task join ID PARENT NS` reports elapsed time in the parent's join, zero without a native thread.
- `task queue ID CAPACITY SENT RECEIVED PEAK FULL_COUNT FULL_NS EMPTY_COUNT EMPTY_NS` follows the producer join once. SENT counts enqueued or directly delivered items. SENT minus RECEIVED counts discarded items. PEAK is maximum buffered occupancy. FULL and EMPTY count condition waits for space and data respectively, including retries, and sum their durations through lock reacquisition.

Durations use monotonic nanoseconds. An unavailable reading contributes zero. Records carry no argument or result values. Tracing adds no source operations, changes no checking rules and gives no ordering guarantee between independent tasks.

### Bounded queues

The mixed compiler and bootstrap accept `STAY HERE Q = task.queue(XS, K)`. Evaluate the list XS and capacity K once in that order. Require unmanaged element type T and an int known at compile time from 1 through 1024. A single producer feeds the original list in order and waits when K unread items are buffered. The list remains live and later assignments cannot change the input. An empty list terminates immediately.

The declaring thread is the sole receiver. `task.receive(Q)` waits for the next item and returns T? exactly once per item. After draining, it returns NO CHANCE indefinitely. The statement `task.close(Q)` stops the producer, discards any remaining items and joins before returning. It is idempotent and all subsequent receives return NO CHANCE. All normal scope exits close the handle, including jumps and returns.

Use one immutable, unannotated local per handle. Handles cannot escape, be copied or be used as values. The operations are local and pure. A legacy local or imported module named task takes precedence. No manual sends, shared receivers, independent compilation or public IR support.

### Bounded workers

The mixed compiler and bootstrap accept `task.workers(XS, K, F)` as a pure list operation. Evaluate XS once, then K once. Require a list of T (including managed data), an int known at compile time from 1 through 32 and a named pure function F in the current module taking exactly T and returning one unmanaged enum E. Use distinct variants of E for success and each item failure. Existing checked multi-result calls must still be checked inside F before converting to an outcome. A local or imported task takes precedence.

Return a fresh [E] with one call per item, preserving indices. Never run more than K calls at once in this invocation. Empty input launches nothing. Completion order is unspecified. Wait for all calls before publishing results. Error variants do not cancel other calls. Runtime traps terminate the program outside live HTTP handlers. Existing exhaustive matching rules apply. Independent compilation, experimental project checking and public IR exclude this operation.

### Scoped cancellation and deadlines

In the mixed compiler and bootstrap, `STAY HERE H = task.deadline(AT)` creates a block-local handle with a signed int cutoff. `STAY HERE C = task.child(H, AT)` derives a handle from an existing one. Evaluate each cutoff once at declaration. Use a single unannotated name. The handle cannot be copied, reassigned, captured, passed, returned or used as a value. An imported module or legacy local named task takes precedence.

`YOU'RE FIRED H` permanently cancels H and its descendants, including future descendants. Repeating the statement is harmless. It never cancels an ancestor or a sibling. `task.snapshot(H)` returns an int equal to the earliest cutoff along the path to the root, or the minimum signed int on cancellation. A snapshot remains valid after scope exit and never changes. The operations are local and pure.

The effectful call `task.wait(H, MS)` returns bool? in the mixed compiler and bootstrap. Supply a live cancellation handle and an int delay in milliseconds. Resolve H and evaluate MS once, in order, even for a cancelled scope. A negative delay gives NO CHANCE. Otherwise a minimum signed cutoff (including inherited cancellation) immediately gives NEGATIVE without a clock read.

Use the earliest inherited cutoff as an absolute monotonic millisecond reading. Add MS to the first monotonic reading to obtain expiry. Overflow, clock failure or a non-interruption sleep error gives NO CHANCE. At each reading, including the first, return NEGATIVE if the cutoff has been reached, then AFFIRMATIVE if expiry has been reached. Zero can therefore succeed immediately. Cancellation wins on a tie or a late wake that crosses both times. Retry interruptions against the original targets.

The caller blocks with one stack-local timer. Returning discards all wait state. There is no registration to close, detached work or cross-thread handle mutation. Scheduler delays can extend the wait. A pure function may still create and poll a scope but cannot wait.

Poll with `NOW >= LIMIT` before each unit of work, using the same clock and units for both values. Equality expires the deadline. The caller supplies readings, handles any clock failure and chooses how to report cancellation. A pure child can advance a logical clock but cannot read the host clock. Taking a snapshot as a task argument happens before launch. No later request changes that snapshot, interrupts execution, bypasses cleanup or changes checked error obligations. The independent compiler, experimental project checker and public IR exclude these operations.

## 6. Runtime and tooling

The mixed compiler and bootstrap may borrow an immutable record argument, including a present optional, while the caller keeps its fields alive. This lifetime extends through task joins. Returned values, stored copies and captures must survive the call independently. A direct tail jump must secure all replacement arguments before releasing the current frame’s owners. Aliases must observe the original fields, including when an update could otherwise reuse collection storage.

For a complete assignment such as `XS = EXTEND(XS, X)`, the mixed compiler and bootstrap may transfer the destination's ownership to a named function's first parameter when its type matches the single result. This applies to lists, maps and records with managed fields. Evaluate all arguments once in source order before the transfer. A second argument can still read XS. All aliases, including duplicate arguments and active iteration snapshots, must preserve their original values. This optimization changes neither purity nor the obligation to check errors. Shared values, static lists and growth beyond capacity can still require copies.

Heap storage uses automatic reference counting. The language must prevent ownership cycles. An implementation may reuse storage when no observer can see a mutation. Resource cleanup that can fail must surface the failure separately from memory reclamation.

Use arnie.toml, arnie.lock, src/, tests/ and build/ for packages. One canonical formatter must preserve comments and meaning and be idempotent. In `fmt FILE --stdout` and `fmt --stdout FILE`, the operand `-` reads standard input and uses the diagnostic label `<stdin>`. Preview never replaces the source. It writes the formatted program to standard output only after semantic validation without C emission. Semantic locations refer to the formatted candidate. Diagnostics carry a stable code and source location. Human and JSON renderings describe the same error. Complexity findings start as advice.

### Runtime ABI 1.0

For an ordinary program from `emit-c` on the mixed compiler or bootstrap, define `ARNIE_EXTERNAL_RUNTIME` when compiling the C client to request external linkage. Otherwise use the embedded implementation. The sole target is macOS ARM64 with minimum version 15.0. C17 signatures use the platform calling convention and exact-width integers.

* `uint32_t arnie_runtime_version(void)` returns the major in the high 16 bits and minor in the low 16. Before executing user code, require equal majors and a provider minor at least as large as the required minor. A mismatch writes the required and actual versions and a relink instruction to standard error and exits 1. Missing required symbols fail at link time.
* `int32_t arnie_runtime_checked(int32_t op, int64_t a, int64_t b, int64_t *out)` takes the ASCII code of +, -, *, / or %. Return 0 after storing the signed result, 1 on overflow or 2 for a zero divisor. Both division and remainder reject the minimum integer paired with -1. Division truncates toward zero. Borrow one writable output slot for this call only. Ignore its contents on error.
* `int64_t arnie_runtime_next(int64_t previous)` returns the successor for 0 through 2^63 − 2 and zero for negative input or exhaustion. The caller starts at zero, reserves only positive IDs and rejects exhaustion before assigning an ID. IDs are process-local and never reused. Only the caller manages handle validity, borrowing, explicit close errors and scope cleanup.

These operations require a trusted provider and preserve no caller data between calls. No compiler version comparison, user-selectable foreign functions, handle pointers or storage layouts are part of this ABI.

## 7. Unresolved contracts

Before stabilisation, define the error-enum marker, general checked resource cleanup, restrictions for general C bindings and the cycle-prevention analysis. The full grammar reserves their vocabulary. No runtime guarantees for these features are claimed by the bootstrap.

For `check --json`, version 2 retains `version`, `code`, `file`, `line`, `column` and `message` on failure. Line and byte column start at one. The half-open interval [`start`, `end`) counts bytes from zero in the original file, including both bytes of CRLF. Equal offsets mark a point. The `related` array contains up to two locations in the same file using the same four coordinates. E010 on an unsafe result read, including a compound assignment, identifies the guarding error binding first and the full call expression second. E020 on an unchecked bound error or an illegal error discard marks the error target and relates the call. Other diagnostics retain zero or one location (declaration or optional proof loss). The strings `expected` and `received` name the types in a concrete mismatch and are null otherwise. A stable `suggestion` string gives guidance when available and is null otherwise. Success writes `{"version":2,"errors":[]}`.

## Typed IR

`arnie ir FILE` accepts a bootstrap-validated file or directory and its imports under the IR limit of 128 files. The root keeps unqualified function names. Other functions use their slash-separated module path followed by a dot and the declared name. Only public functions are callable through an import. Files within one module share private declarations.

In a multi-file graph, each function header follows a `source fileID:start:end module` row. File IDs match resolve discovery order and start at zero. The half-open byte range covers the declared name or the entry keyword in the original file. The root module is a dot. Single-file dumps omit source rows.

The experimental dump covers scalar parameters and locals, scalar or void results, direct calls, arithmetic, comparisons, short circuits, conditional branches, simple loops with break and continue, assignments, print and return. Scalars here are int, bool, float, string and bytes. Public IR supports the original string and bytes calls and int.parse. The join instruction consumes alternating string fragments and printable scalar expressions, beginning and ending with a fragment, and produces one owned string. Empty fragments are allowed. Escapes, evaluation order, nested interpolation and byte bounds follow the ordinary rules. Direct self returns, including parenthesized calls, transfer control to the same function with fresh arguments.

Record and enum types keep their module-qualified identity in slots, parameters and results. Record fields may contain scalars, records and enums. The record instruction lists field names in evaluation order. A field instruction projects one member, including from a temporary. The variant instruction consumes positional scalar payloads. Equality compares the tag and active payloads by value. A match binds its owner once and lists one case edge per variant in source order. Each target receives the payload in declaration order. Matches may nest.

Public IR supports optional fields, locals, parameters and results for supported scalars and nominal types. Compare directly against NO CHANCE. A multiple return packs expressions in source order. Destructuring evaluates one call and consumes every position, including explicit discards. The bootstrap enforces the same error checks, continuing-path proofs and diagnostics as ordinary builds.

Public IR accepts lists of nonoptional scalars, records and enums in fields, signatures and locals. The list instruction creates an empty or singleton sequence. Further literal elements lower to append in source order. Length, index and slice use the ordinary list bounds and evaluation rules. REPEAT over a list binds the source once and releases the current item before continue, break or return.

Public IR accepts only string-keyed maps in fields, signatures and locals. The map instruction creates an empty or singleton map. Further pairs use map.put in source order. The map.get instruction consumes a map and string key and produces an optional value. Length, deletion and snapshot iteration follow the ordinary map rules, including insertion order after replacement and reinsertion.

Public IR includes float.fromInt, int.fromFloat and the full Host I/O table above. An unqualified user function takes precedence over a host call. Ordinary IR commands validate test and benchmark declarations and omit their bodies from the executable graph.

`arnie test-ir FILE [--json]` and `arnie bench-ir FILE [--json]` validate the project, lower functions and matching root cases, and run each selected case in isolation. The ordinary test and benchmark rules govern ordering, captured output, status, timing and JSON. A NO FEAR assertion consumes a bool. Checked operations report their source span to the runner. Neither command falls back to native code generation on a lowering failure.

The pass excludes interfaces, sets and library calls outside the listed operations. Unsupported record fields prevent lowering even in unused declarations. Expressions allow up to 128 recursive lowering steps. Unsupported bodies or failed verification return an error without a partial graph. The internal format may change. Native builds continue to use the bootstrap.

`arnie ir-opt FILE` accepts the same input as `ir` and verifies both the original and rewritten graphs before printing only the latter. Within one block it may erase an entire discarded expression built from scalar literals, slot reads, comparisons and boolean negation. It may also erase a managed slot assignment from the same slot. These changes preserve stack and slot state at block boundaries. Calls, checked arithmetic, control flow and visible effects retain their original order. Neither dump changes native execution.

### C from typed IR

`arnie emit-ir FILE` emits a standalone C17 translation unit from the original verified graph for an executable module graph. The same type and library restrictions as `ir` apply. Source errors use bootstrap diagnostics. A failed verification or unsupported body produces no C. Generated names depend on declaration and instruction order, independent of the source path. Checked arithmetic reports the operator line. The optional ARNIE_ARC_STATS macro includes reference counts at normal exit.

`arnie scanner-ir FILE` experimentally checks an executable project with the Arnie project checker and emits C17 from the same parsed units after IR verification. It accepts the scanner and its syntax imports. Both the experimental project check limits and public IR restrictions apply. A source rejection returns 1 with diagnostics on stderr and no C. Usage and input errors return 2. Success returns 0. The generated scanner accepts one source path and follows the scanner output contract above.

The host compiler must support the runtime's overflow builtins and binary64 requirements. The command does not change emit-c, build or run.

The emitter may select runtime helpers by operation and print directly from an adjacent slot read. These decisions do not change source evaluation order, arithmetic traps or reference accounting. The selection covers the whole verified graph, including uncalled functions. It does not perform call graph pruning. Generated C sizes and temporary names are implementation details.

## Native driver

`run FILE [-- ARG...]` accepts zero or more arguments after a literal double dash. Without it, FILE must be last. The driver passes the argument bytes unchanged as separate entries following the executable name. The ordinary ioArgument encoding rules apply. Neither compiler options nor shell syntax are interpreted after the delimiter.

Check and emit-c require no external compiler. Build and run send generated C to cc on standard input with -std=c17 and -O2 by default. A source rejection returns 1. Invalid usage, compiler failures and driver errors return 2. Run propagates the program exit status or 128 plus its terminating signal. Cleanup failures after a successful run return 2. An earlier child failure takes precedence.

## Compiler comparison and frozen bootstrap subset

`arnie parity COMPILER FILE...` compares each regular file in argument order. Run check, check --json, emit-c, fmt --stdout and fmt --check under each compiler. Compare exit status, stdout and stderr byte for byte, including LF endings and paths. Count each differing field once and identify the command and field. A matching pair of source rejections is agreement. Exit 0 for agreement, 1 for differences and 2 for usage, unavailable inputs, launch failure, timeout (60 seconds per command), signal termination or child status outside 0 and 1. No native executable is produced.

The 0.22.0 stage-zero contract is the subset exercised by src/scanner.arn, src/syntax/*.arn and src/driver.arn at this release. Keep these sources buildable using the 0.22.0 C bootstrap. They use indentation and single-line expressions, imports, scalar and nominal values, optional and multiple results, immutable collections, functions with explicit effects, loops, branches, pattern matching and the built-in libraries as accepted by this revision. Draft-only grammar productions are outside the contract. Future compiler sources must also build with this frozen bootstrap until the stage protocol changes. The private host operations in src/native.h accept zero arguments or one int and return int. Private names are available to driver-c, driver-ir, driver-project-ir, check-driver and the read-only fmt-driver preview. Ordinary programs retain the existing vocabulary and limits.

## Self-check

`driver-ir FILE` is an experimental one-file compiler command. It checks a program using the Arnie parser and comparison checker and emits C from verified scalar IR on stdout. Calls to DRIVER_CALLS names require zero arguments. DRIVER_INDEXED names require one int. All return int and require an effectful context. A user function with the same name takes precedence. Wrong argument counts report E021 at the name, wrong types E010 at the argument and pure calls E018 at the call. Semantic errors return 1 with byte offsets on stderr and no C output. Compile with `-include src/native.h` and provide definitions at link time. The comparison checker and IR limits apply. Imports and the full compiler driver remain outside this subset.

`driver-project-ir FILE` accepts an executable project under the scanner-ir rules and enables the private signatures above for checking and lowering. It supports the full src/driver.arn including interpolation, enums, collections, I/O and guarded results. A declared function overrides a private signature and its effect annotation. On success the command writes C17 to stdout and returns 0. Source failures return 1 with diagnostics on stderr and no C. Usage or input errors return 2. Compile with `-include src/native.h -Dmain=arnie_driver` and link with the host and scanner. Public scanner-ir and emit-ir keep private functions unavailable.

`driver-c FILE` emits C for the compiler driver with private host declarations enabled. It accepts one file operand. The resulting unit requires the host declarations and implementation to link. Ordinary emit-c and check keep rejecting private calls.

`make self-check` uses a single snapshot of tracked working files. Stages 2 and 3 must emit identical C for the scanner (including syntax imports), driver and top-level examples. Each stage must reproduce the compiler C used to build it. For two rejected programs compare the complete JSON diagnostic after sorting object keys and serialising with the same whitespace. File names are relative and identical. Any difference or failing verify run fails the command. Native executable bytes are outside the comparison.

## Serial translation profile

`emit-c FILE --profile` and `driver-c FILE --profile` accept a single trailing flag with no other options. Standard output retains the generated C. Source failures keep their normal diagnostic. After successful checking, standard error receives one JSON object with files, source_bytes and phases. Input counts and byte sizes cover the opened regular files, including imports. Use stable files for the duration of translation.

The collect and bodies objects each report elapsed_ns from the monotonic clock, allocations (successful nonzero requests to the declaration storage allocator), requested_bytes (full requested capacities including resizes) and peak_rss_bytes (process high-water mark through that phase on macOS). Counts exclude allocations outside this allocator. The 64 MiB live capacity limit remains in force even when cumulative requests exceed it.

## URL references

The mixed compiler and bootstrap provide six pure calls with ordinary left-to-right argument evaluation. Independent compilation and public IR omit them.

* `string.urlParse(string)` returns a five-element string list or an empty list on invalid structure. Fields in order are scheme including trailing colon, authority including leading `//`, path, query including `?` and fragment including `#`. Absent fields are empty strings. Even the empty relative reference has five fields. Retain spelling, escape case, repeated keys and order.
* `string.urlResolve(string, string)` takes a base with a scheme and a reference. Return `string?` with `NO CHANCE` for invalid input or a missing base scheme. Follow RFC 3986 section 5.2 including strict scheme handling and removal of literal dot segments. Preserve escaped dots, repeated slashes and query or fragment text. Inherit the base query only when the reference omits scheme, authority and query and has an empty path. Never inherit the base fragment.
* `string.queryEncode(string)` returns a string. Encode one key or value as UTF-8 bytes. Keep ASCII letters, digits, hyphen, period, underscore and tilde. Use uppercase percent triplets for everything else including space and plus.
* `string.queryDecode(string)` returns `string?`. Decode percent triplets once, accepting either hex case and retaining literal plus. Malformed escapes or invalid resulting UTF-8 give `NO CHANCE`.
* `string.formDecode(string)` returns `[string]`. Consume one optional leading `?` and store it or `""` in slot zero. Split on literal `&`, skipping empty segments. Split each segment at its first literal `=`, treating omitted values as empty strings. Append key then value in input order, including empty keys and duplicates. Translate raw plus to space before decoding escapes once. A raw semicolon, malformed escape or invalid decoded UTF-8 in any field fails the entire call with `[]`.
* `string.formEncode([string])` returns `string?`. Require a leading `""` or `"?"` and zero or more key/value pairs. Return `NO CHANCE` on any other shape. Emit the prefix followed by fields joined with `&`, always placing `=` between key and value. Apply queryEncode rules to each component except that space becomes `+`.

[Go ParseQuery](https://pkg.go.dev/net/url#ParseQuery) groups values by key and can return valid fields alongside an error. [Go Values.Encode](https://pkg.go.dev/net/url#Values.Encode) sorts keys. Arnie preserves interleaving, recognizes the query delimiter, checks UTF-8 and rejects the whole form on error. Encode a literal initial question mark as `%3F`. Normal list and string allocation limits apply.

References accept ASCII unreserved characters, RFC 3986 sub-delimiters, slash, colon, at sign, well-formed percent escapes and component delimiters. Allow one fragment delimiter. A colon in the first relative path segment introduces a required scheme starting with a letter followed by letters, digits, plus, hyphen or period. Authority accepts at most one userinfo separator and an optional port of zero or more digits. Brackets may only enclose a nonempty host. Host contents are opaque within these constraints. No address, DNS, scheme-specific or port range checks are performed. Empty authorities are allowed. Normal string allocation limits apply.

## HTTP cookie fields

The mixed compiler and bootstrap support two pure calls. Each evaluates one string argument once and returns `[string]`. A successful result contains 1–2,048 alternating name/value pairs in input order, including duplicates and original case. Return `[]` on any error. No jar, defaults, policy enforcement, decoding of percent escapes or automatic header processing. Public IR and the independent compiler omit these calls.

* `string.parseCookie(string)` parses one request Cookie field value as cookie pairs.
* `string.parseSetCookie(string)` parses one response Set-Cookie field value as a single cookie pair followed by zero or more attributes. Each attribute contributes another pair. Never combine multiple response fields.

Limit input to 16,384 printable ASCII bytes (32–126). Split on semicolons and trim outer spaces from each part. Reject empty parts. A cookie pair has a nonempty HTTP token name, an equals sign and a possibly empty value. Values may contain additional equals signs. Remove one optional enclosing pair of double quotes. Inside, forbid spaces, commas, double quotes and backslashes. There are no escapes.

Recognize only the following attributes, comparing names and SameSite choices without ASCII case distinctions. Require an equals sign and a nonempty value except for flags.

* Secure, HttpOnly and Partitioned must be bare flags. Return an empty string as the value.
* SameSite accepts Strict, Lax or None.
* Path accepts any remaining printable bytes except commas.
* Domain accepts an optional leading dot followed by at most 253 bytes of dot-separated labels. Labels contain 1–63 letters, digits or interior hyphens.
* Max-Age accepts an optional minus sign and one or more decimal digits. Keep the text without integer conversion.
* Expires requires the exact English GMT form `Wed, 09 Jun 2021 10:18:14 GMT` with fixed widths and case. Check calendar dates from 1601 through 9999 and times through 23:59:59. Validate the weekday abbreviation without matching it against the date. This date contains the only permitted comma.

Go’s [net/http.ParseCookie](https://pkg.go.dev/net/http#ParseCookie) also preserves duplicate names. [ParseSetCookie](https://pkg.go.dev/net/http#ParseSetCookie) produces a structured cookie, converts dates and ages and can retain unrecognized attributes in Unparsed. Arnie returns ordered strings with explicit attributes only and rejects unknown attributes, alternate dates, spaces or commas in cookie values and any malformed suffix.

## Mailbox lists

The mixed compiler and bootstrap evaluate each pure call’s argument once. List elements evaluate in source order. Public IR and the independent compiler omit these operations.

* `string.parseAddressList(string)` returns `[string]` in alternating display name and bare address pairs, using an empty name when absent. Preserve order, duplicates and case. Return `[]` on any error, including an empty input or any invalid suffix.
* `string.formatAddressList([string])` returns `string?`. Require complete pairs with decoded names. Return `NO CHANCE` on any error. Join mailboxes with a comma and one space. Write a bare address for an empty name. Otherwise write the double-quoted name, one space and the address in angle brackets. Escape double quotes and backslashes with a backslash.

Accept 1–2,048 comma-separated mailboxes. Bound both input text and canonical output to 16,384 bytes each. Permit only printable ASCII, excluding all controls including tab, CR, LF and NUL. Ignore spaces around mailboxes and between name and opening angle bracket. A mailbox is a bare address or an address enclosed in angle brackets with an optional preceding display name. No spaces inside the brackets. An unquoted name contains only letters, digits, spaces, hyphens and apostrophes. A double-quoted name must be nonempty and can contain printable ASCII including commas. Require the formatter’s two escapes for quotes and backslashes and reject other escapes. Reject the sequence `=?` anywhere in a decoded name.

A bare address has at most 254 bytes. Before the single @ require a local part of at most 64 bytes made of nonempty atoms separated by dots. Atom characters are letters, digits and ``!#$%&'*+-/=?^_`{|}~``. After @ require one or more dot-separated labels, each 1–63 letters, digits or interior hyphens. No DNS or deliverability checks.

Go’s [net/mail.ParseAddressList](https://pkg.go.dev/net/mail#ParseAddressList) returns address objects and an error. Its [parser](https://go.dev/src/net/mail/message.go) handles groups, comments, quoted local parts and encoded words. Arnie rejects those forms, including empty groups, plus domain literals, folded lines and non-ASCII input. Formatting here validates a whole list and never folds lines.

## MIME media types

The mixed compiler and bootstrap provide two pure calls. Each evaluates its argument once. Public IR and the independent compiler omit them.

* `string.parseMediaType(string)` returns a `[string]` containing type/subtype followed by alternating names and decoded values. Return `[]` on any error. Permit spaces and horizontal tabs around the whole input, semicolons and equals signs. Require a parameter after every semicolon. A value is a token or a double-quoted string of printable ASCII. Inside quotes, escape double quotes and backslashes with a backslash. Reject all other escapes. Preserve case in values and leave percent sequences literal.
* `string.formatMediaType([string])` returns `string?` and accepts the same layout, in any parameter order. Require a bare type/subtype and decoded printable ASCII values. Return `NO CHANCE` on any error. Write a semicolon and one space before each name, then an equals sign and the value. Quote empty and non-token values and escape quotes and backslashes inside them.

Both calls lowercase type, subtype and parameter names and sort parameters by ascending ASCII name. Require each type, subtype and name to be a nonempty token. Tokens use ASCII letters, digits and the punctuation `!#$%&'*+-.^_|` plus grave accent and tilde. Reject stars anywhere in parameter names and reject duplicate names ignoring case, including identical pairs. Reject controls in values, line breaks anywhere, more than 64 parameters, input text over 16,384 bytes or canonical text over 16,384 bytes.

[Go mime](https://pkg.go.dev/mime) also handles dispositions without a subtype and RFC 2231 extended parameters. Its [parser](https://go.dev/src/mime/mediatype.go) accepts repeated identical parameters. Arnie requires the slash and rejects extended or continued names, with no partial result on failure.

## Serving loopback HTTP

On the mixed compiler and bootstrap, `ioHttpServeLimited(listener, slots, accepts, ms, requestLimit, responseLimit, handler)` and `ioHttpTestLimited(request, cancelled, requestLimit, responseLimit, handler)` use independent inclusive body limits in bytes. Each must be 0 through 1,048,576. Invalid limits yield Argument before accepting a connection or invoking the handler. Zero permits only an empty body in that direction. Headers and framing do not count. The response limit applies to the entire returned body even when the status or method suppresses transmission. The recorder yields Argument for either excess. Evaluate arguments once from left to right. The original ioHttpServe and ioHttpTest use 65,536 bytes for both limits. All other serving and recording rules below apply to both forms.

On both native drivers, `ioHttpServeParallel(listener, slots, accepts, ms, handler)` follows ioHttpServe with the following differences. Each complete request may run its callback on a separate thread. At most one callback runs per slot. No order is guaranteed. The server stops accepting at capacity until a slot closes. Slots bound admitted work. The OS may delay, refuse or reset connections waiting in the separate TCP backlog. Each body limit is 65,536 bytes.

The handler sees only its current request and handles opened within its invocation. Captures are immutable. Handle numbers and request IDs remain unique across threads. Each invocation starts with its own zero ioStatus, discarded on return. External effects including filesystem and standard output writes may interleave. Ordinary handler cleanup and trap recovery apply. A stop takes effect when the server collects the callback result, before sending that response. On explicit exit, propagate the first exit collected after joining outstanding handlers and discard pending responses. A failed thread launch ends admission, closes the affected socket, drains other slots and yields Open. Deadline expiry prevents further writes but never forcibly releases a running handler. Nontermination can occupy a slot indefinitely and prevent shutdown.

Use a native TCP listener, 1–32 slots, a positive total accept limit and 1–2,147,483,647 milliseconds. Invalid arguments and recursive serving yield Argument. The server borrows the listener until return. Closing or accepting through it during the call yields Argument. A stop or the final accept ends admission for this call. Drain all accepted sockets under their original deadlines, return the count of handler responses fully submitted and leave listener closure to the caller. Queued connections have no guarantee. Waiting with no active work for one budget yields Timeout. Setup and terminal accept failures yield Open, polling failures Read.

Both native drivers retry accept on ECONNABORTED, EINTR, EAGAIN or EWOULDBLOCK, EMFILE, ENFILE, ENOBUFS and ENOMEM. Allow three consecutive retries with minimum delays of 10, 20 and 40 milliseconds. After EMFILE or ENFILE with active work also wait for at least one slot to close. Keep serving active slots under their original deadlines. An idle budget includes retry delays. If it expires first, return Timeout. Only a successful accept consumes the accept limit and resets the retry count. A stop cancels any pending retry. On a fourth consecutive failure or another accept error, end admission and drain as above. Raw ioTcpAccept is unchanged.

Each accepted socket consumes one accept and one slot. Its monotonic deadline runs from acceptance through the final write. Serve one HTTP/1.1 request per connection. Accept GET, HEAD, POST, PUT, PATCH, DELETE and OPTIONS with the client target rules, CRLF, a single nonempty Host without whitespace or commas and no Transfer-Encoding. Allow 8,192 ASCII bytes including request line and final blank line. Accept at most one Content-Length with decimal digits after optional leading spaces or tabs, from 0 through the request limit. Absence means zero. GET and HEAD require zero. Reject surplus buffered bytes. Only after receiving the full body, pass the unchanged target including query and a fresh integer ID to the handler. On both native drivers, each serving call can send one automatic error before any response has started and while the deadline permits. Use these HTTP/1.1 statuses.

* `400 Bad Request` for malformed input, including invalid header bytes, a prefix missing its terminator at 8,192 bytes, invalid framing or surplus buffered bytes.
* `413 Content Too Large` for an otherwise valid request declaring more bytes than the request limit. Validate the entire prefix, even for arbitrarily long decimal lengths within the prefix limit. Do not wait for the body. Invalid method or framing rules take precedence and yield 400.
* `500 Internal Server Error` if the handler traps, produces no result or exceeds the response limit, including for HEAD.

All three serving calls contain explicit traps, checked integer failures, byte and list bounds failures and task stack guard failures in the handler and its callees. End that invocation without a trap diagnostic. Run ordinary scope cleanup, discard staged response fields, status and stop and restore the previous ioStatus. Invalidate the ID. Parallel suites and worker stripes within a live handler execute inline and a failure skips remaining work. Previous external effects persist. An explicit program exit still ends the program. This rule excludes process faults, resource exhaustion, nontermination and both ioHttpTest recorders.

Send the status line followed by `Connection: close`, `Content-Length: 0` and an empty line, each terminated by CRLF. Include no payload, request data, handler fields or diagnostic details. Automatic replies consume the accept but contribute zero to the returned count. A fully submitted handler response counts even with a 4xx or 5xx status. On incomplete input at EOF, deadline expiry or transport failure, close without starting another reply. Delivery can be partial. Keep serving other accepted sockets.

Request access and response changes require the current ID. Invalid IDs, names, values, field budgets and statuses yield Argument without changing the response. Field names are nonempty HTTP tokens up to 8,192 bytes. Values allow printable ASCII and horizontal tabs. Append up to 8,064 bytes of response fields including colon, space and CRLF for each. Reserve Content-Length, Transfer-Encoding, Connection, Trailer and Upgrade in any case.

On the mixed compiler and bootstrap, ioHttpHeaderValues is effectful. Evaluate the ID and name once each, left to right. As with ioHttpHeader, compare names ignoring ASCII case and trim only outer spaces and horizontal tabs from each value. Return owned strings, one per matching field line, including duplicates and empty strings. Preserve internal whitespace and commas. A valid name with no matches succeeds. The 8,192-byte request prefix limit still applies. Neither lookup interprets forwarding fields or establishes proxy trust. Public IR and the independent compiler omit both calls.

Default to 200 OK. The last successful ioHttpStatus (200–599) or ioHttpUnavailable (503) wins. Send Connection close and calculate Content-Length from the returned bytes within the response limit. HEAD omits payload bytes. Status 204 or 304 omits both length and payload, and 205 sends length zero without a payload.

Unlike [Go net/http](https://pkg.go.dev/net/http), which provides a readable Request.Body, MaxBytesReader and a ResponseWriter, Arnie buffers the entire bounded request before dispatch and sends one buffered response after return. It exposes first-value and all-values header lookups and explicit response additions. There is no streaming, chunked request decoding, connection reuse or automatic content type detection.

The native mixed compiler and bootstrap evaluate `ioHttpTest(request, cancelled, handler)` once from left to right. Supply one complete HTTP/1.1 request under the server limits above. The result contains the exact status line, framing, appended fields in order including duplicates, blank line and any payload. A handler can report an HTTP error using the usual status and body. Failed setter calls return their own errors and leave prior settings intact.

The recorder opens no socket and enforces no deadline. The handler retains its ordinary effects. Each call starts with a fresh ID and default response. Cancellation queries return the supplied flag as zero or one throughout the callback. Stop succeeds only for the current ID and has no effect on later calls. Malformed, incomplete or surplus input, nested recording and an oversized returned body yield Argument. Invalid input never invokes the handler. Slot allocation failure or exhausted IDs yield Open. As with serving, the call selects the IoError set including Timeout.

[Go httptest](https://pkg.go.dev/net/http/httptest) offers a request constructor, a mutable ResponseRecorder and test servers. Arnie accepts and returns wire bytes, so tests can compare repeated fields and exact framing. It provides no recorder object, streaming writes, context or TLS test server.

With ioHttpServe and ioHttpServeLimited, handlers execute serially on the caller thread. A slow callback can delay other requests. No serving call preempts a handler. Only the current ID is valid for stop or cancellation queries. Other IDs yield Argument. Repeated stop succeeds and never cancels accepted work. Cancellation returns one on deadline expiry, peer EOF (including write shutdown) or receive failure, otherwise zero. An early return may still send a response while time remains. ioHttpUnavailable accepts only the active ID and otherwise yields Argument. Repeating the call succeeds. The status applies only to this response, preserves the returned body and counts toward completed responses on full submission. It leaves admission and shutdown unchanged. All server calls follow existing TCP effect, evaluation, guarded result and Timeout rules. Local declarations shadow them. Comments and literals alone leave exhaustive matches unchanged. Public IR and independent compilation omit the server.

## Routing and middleware

In the mixed compiler and bootstrap, pure `string.route(string, [string])` returns `[string]`. Evaluate target and pattern list once in order. Independent compilation and public IR omit this call.

Require a URL reference accepted by `string.urlParse` beginning with a single slash, without scheme, authority or fragment. Validate but ignore the query. Split the path on literal slashes, then percent decode each segment once as UTF-8 with the query decoder. Keep plus, decoded slashes, dot segments and embedded zero unchanged. Match case sensitively without normalization.

Each pattern begins with a slash. Segments are literals of ASCII letters, digits, hyphen, dot, underscore or tilde, or exactly `:int` or `:string`. Compare literals against decoded values. Integer segments must pass `int.parse`. String segments accept any decoded segment. Root `/` has zero segments. Otherwise forbid empty segments including a trailing slash in both patterns and paths. Allow 32 segments each, 4,096 bytes per pattern and per original target including query, and 128 patterns.

Reject the entire call with an empty list for invalid input, exceeded limits or any duplicate pattern, even when an earlier rule matches. A valid miss, including an empty table, returns `[""]`. Require an exact segment count. Among complete matches choose by the first differing segment kind, preferring literal, then integer, then string. Table order has no effect. Equal ranks among matches imply duplicate definitions.

Return the winning pattern followed by decoded parameter strings in order, preserving leading zeros. Use guarded `int.parse` to supply a typed int argument. Middleware uses ordinary explicit calls and typed callback parameters. Existing effect, capture and result checks apply. The server protocol and response status are unchanged.

## HTML templates

The mixed compiler and bootstrap provide the pure call `string.html(string, [string], [int])` returning `string?`. Evaluate the arguments once from left to right. Compile the trusted template at runtime and substitute values without reparsing them. Each `%s` consumes one string and each `%d` consumes one signed decimal integer from its respective list in order. Write `%%` for a percent sign. Return `NO CHANCE` for invalid templates, missing or surplus inputs. The empty template with empty lists succeeds. No raw slot exists.

* Accept text and balanced, case-sensitive pairs of `a`, `p`, `span`, `div`, `strong` and `em`. Require exact closing tags. Reject NUL in the template. Each literal less-than sign begins a tag. Limit nesting to 32 and percent directives to 256 including `%%`.
* A start tag may have one title and an anchor may also have one href, in either order. Precede each attribute with one ASCII space. Use lowercase names, an adjacent equals sign and matching single or double quotes. Titles exclude literal less-than and the delimiting quote.
* An href must begin with a single slash. Follow it with zero or more URL unreserved ASCII characters or slashes, then a question mark, a key starting with an ASCII letter and continuing with unreserved characters, an equals sign and one `%s` or `%d`. Encode the value as with `string.queryEncode`. No dynamic scheme, authority, path or key is allowed.
* In text and titles replace input ampersand, less-than and greater-than with `&amp;`, `&lt;` and `&gt;`. Titles additionally replace single and double quotes with `&#39;` and `&quot;`. Preserve all other bytes. Template literals are trusted and copied as written. The result is an HTML fragment for a normal HTML text context.

Independent compilation and public IR omit this operation.

## Local SQLite

These native host calls require an effectful context. Evaluate arguments once from left to right. Each pair below includes a guarding IoError? as its second result. Check it for absence before reading the first result. Single results are IoError? with the usual error obligations. Existing variants and grammar are unchanged.

| Call | Result | Contract |
|---|---|---|
| ioSqlOpen(string) | int pair | Open or create a local read/write database, or use `:memory:` for a private in-memory database. |
| ioSqlOpenStrict(string) | int pair | Open as with ioSqlOpen and disable double-quoted string literals for queries, writes and schema definitions on this connection. |
| ioSqlOpenWith(string, bool, int, bool) | int pair | Open with a path, foreign key enforcement switch, busy timeout in milliseconds and strict quoting switch, in that order. |
| ioSqlExec(int, string) | single | Execute one statement on the database without parameters or result columns. This includes `begin`, `commit` and `rollback` on the same connection. |
| ioSqlPrepare(int, string) | int pair | Prepare one statement on the database. The first result is a statement handle. |
| ioSqlBindInt(int, int, int), ioSqlBindText(int, int, string) | single | Bind a signed 64-bit integer or copied UTF-8 text by statement and one-based parameter index. |
| ioSqlBindNull(int, int) | single | Bind SQL NULL at the given parameter index. |
| ioSqlStep(int) | int pair | Advance a statement. Return 1 for a row and 0 for completion. |
| ioSqlReset(int) | single | Rewind a live statement and clear all bindings for another execution on the same handle. |
| ioSqlConstraint(int) | string pair | Read the last execution's constraint kind on a database or statement handle. |
| ioSqlNull(int, int) | int pair | Test the current row at a zero-based column index. Return 1 for NULL, 0 otherwise. |
| ioSqlType(int, int) | string pair | Return the current row's storage class at a zero-based column index as `"null"`, `"integer"`, `"real"`, `"text"` or `"blob"`. |
| ioSqlReal(int, int) | float pair | Read a REAL as its SQLite binary64 value without converting through text. |
| ioSqlBlob(int, int) | bytes pair | Copy a BLOB byte for byte, preserving embedded zeros and empty blobs. |
| ioSqlInt(int, int), ioSqlText(int, int) | int or string pair | Copy a column of the exact SQLite storage class INTEGER or TEXT. |

ioSqlOpen and ioSqlPool retain SQLite's system defaults, which may allow an unresolved double-quoted identifier to become a string literal. Choose ioSqlOpenStrict for individual connections or ioSqlPoolStrict for all connections in a pool to disable that fallback. SQLite still resolves quoted identifiers and accepts single-quoted data. An unresolved column such as `"naem"` in `SELECT "naem" FROM people` yields Open during statement compilation when people has only a name column. Failure to configure either strict setting also yields Open and closes the new connection. The settings do not persist in the database file or change other connections.

ioSqlOpenWith sets foreign key enforcement on for AFFIRMATIVE and off for NEGATIVE. The final switch selects ioSqlOpenStrict quoting for AFFIRMATIVE or system quoting for NEGATIVE. These are initial connection settings. They do not change other connections or validate existing rows retroactively. A failure to apply a setting closes the new connection and yields Open without publishing a handle.

The busy timeout must be 0–2,147,483,647 milliseconds. Other values yield Argument before opening the path. Zero disables busy waiting. A positive value asks SQLite to retry a busy lock until it has slept for the requested time. SQLite can decline a retry to avoid deadlock. Each lock conflict can wait separately and scheduling can extend elapsed time. This is no deadline for the entire statement. A remaining busy error follows ordinary error rules (Open during preparation, Read or Write during execution). Foreign key violations during writes yield Write.

ioSqlOpen, ioSqlOpenStrict and fresh connections from ioSqlPool or ioSqlPoolStrict inherit the system SQLite foreign key default, commonly disabled, and start with no busy handler. SQL can change session settings. Reopening starts fresh.

ioSqlConstraint reads the most recent ioSqlExec attempt on a live database or the most recent ioSqlStep attempt on a live statement. These histories are independent even on one connection. A new handle, including a fresh lease, starts empty. Repeated reads preserve the detail. Each corresponding attempt replaces it, including a rejected call, and closing the handle discards it. A wrong or stale handle yields Argument.

Return `"unique"`, `"foreign_key"` or `"check"` for SQLite's UNIQUE, FOREIGNKEY or CHECK extended constraint code, respectively. Other SQLITE_CONSTRAINT results, including PRIMARYKEY and NOTNULL, give `"other"`. Return `""` before execution, on success or for any other failure. Only constraint codes reported by SQLite during stepping qualify. SQL text and error messages do not determine the kind. The original IoError and close rules still apply. Both Read and Write can carry a constraint detail. In particular, a deferred foreign key violation at COMMIT can yield Read and `"foreign_key"`.

A valid `ALTER TABLE ADD COLUMN` has no application result columns, including on STRICT tables and when the new column has a CHECK constraint. SQLite validates existing rows. A failed check during execution yields Write and leaves the original schema intact. Parameters and statements with result columns, including writes with `RETURNING` even when no rows match, yield Argument from ioSqlExec before stepping.

Use trusted SQL with `?` slots for data. SQLite assigns the slot numbers. Bind all indices from 1 through the highest, at most 64, before stepping. Replacement is allowed before execution. After the first SQLite step, only a row allows further stepping and column access. Completion and execution errors block further binding and stepping until an explicit ioSqlReset.

ioSqlReset accepts a live statement before stepping, during row iteration, after completion or after failure. Wrong and stale handles yield Argument. Reset discards the current row and remaining results, clears all bindings and requires every slot to be bound again. Previously copied values remain valid. Reset preserves the last ioSqlStep constraint detail until the next step attempt or close. It neither executes the statement again nor closes it.

Check the reset result. SQLite can report the previous execution error again or a new completion failure, even after a row from a write with `RETURNING`. Use Read for a read-only statement and Write otherwise. The statement has rewound even when reporting that error. A failure clearing bindings yields Write unless an execution error takes precedence. All slots still require fresh bindings.

A transaction follows SQLite semantics. Check the commit result and explicitly roll back when abandoning a transaction on a connection that stays open.

Column reads require a current row and a zero-based index. The storage class describes the value in that row and may change on each step. ioSqlType accepts NULL. Returned strings and bytes remain valid after stepping or closing the statement. Blob reads copy the entire value up to SQLite's length limit. Bindings still cover only INTEGER, TEXT and NULL.

Connections and statements share stream IDs, cleanup on return and ioClose. Closing a connection with live statements yields Argument and keeps the connection open. Closing a statement always invalidates it and can report the last execution failure again. Closing the connection rolls back pending work. Automatic cleanup discards close errors.

* Path covers empty paths, embedded NUL and the `file:` prefix. Open covers failures to open a database, allocate a handle or compile SQL, including syntax errors.
* Argument covers wrong or stale handles, invalid state or index, missing bindings, excess slots, an empty statement, embedded SQL NUL and non-whitespace after the first complete statement. SQL and bound text byte counts must fit signed 32-bit lengths. SQLite may impose lower limits.
* Encoding covers NULL or a mismatched storage class on a typed read, and invalid UTF-8. No typed read coerces between storage classes. Read covers a failure to retrieve column data. Read or Write covers execution and finalization failures according to SQLite's read-only classification. Binding failures inside SQLite yield Write.

Mixed and bootstrap builds use system SQLite. Link emitted C with `-lsqlite3` when enabled. The independent compiler and public IR omit these calls. Arnie never replays a failed statement or resets it automatically.

### SQLite connection pools

The same effect, argument order, error checks and native targets apply. Each call below returns an int guarded by IoError?. Using a pool builtin adds IoError.Timeout after Write, as for TCP. Literals and comments alone do not add this variant.

| Call | Contract |
|---|---|
| ioSqlPool(path, capacity) | Open 1–32 connections eagerly with ioSqlOpen semantics. Each `:memory:` connection has its own database. A failed open closes every connection opened so far. |
| ioSqlPoolStrict(path, capacity) | Take a string path and an int capacity of 1–32. Open eagerly as with ioSqlPool, applying ioSqlOpenStrict quoting to every connection before first checkout. The settings survive release and reuse. If an open or configuration fails, close all connections created by this call and return the opener error without a pool handle. |
| ioSqlRequest(pool, milliseconds) | Enqueue one request. The budget of 0–2,147,483,647 ms starts now on the monotonic clock. Zero expires immediately. |
| ioSqlCheckout(request) | Poll without blocking. Return 0 while the pool is full or an older unexpired request is ahead. Success consumes the request and gives a fresh database handle. At or beyond the deadline, consume the request and return Timeout. |

The I/O owner may hold multiple leases. Service pending work explicitly on that thread. Calls never start worker threads. Close a request with ioClose to cancel it. Expired requests lose priority automatically but still need polling or closing. Wrong kinds, stale handles and invalid bounds yield Argument. A pool with outstanding requests or leases rejects close with Argument.

Close all statements before releasing a lease with ioClose. A live statement yields Argument and retains the lease. Otherwise release rolls back any open transaction and returns the connection, reporting Timeout if the original deadline has passed. A failed rollback discards that connection and reports Write. If no connections remain, checkout consumes the request and returns Open. Session settings, attachments and temporary tables can survive reuse. Only pool callers with compatible session state. Deadlines never interrupt SQL or revoke a live handle. Automatic return cleanup follows the same rules and discards close errors.

## Editor protocol

`arnie lsp` exchanges Content-Length framed UTF-8 JSON-RPC 2.0 messages over standard input and output. Use initialize, initialized, textDocument/didOpen, didChange, hover, completion, definition, references, prepareCallHierarchy, rename, codeAction and didClose, followed by shutdown and exit. Initialize advertises incremental sync (2), UTF-16 positions, hover, completion, definition, references, call hierarchy, rename and quick fixes. A frame body may contain up to 16 MiB.

Each URI identifies an independent standalone document. Open supplies text and an integer version. Changes must increase the version. Apply full replacements or half-open ranges in order against the preceding intermediate text. Lines and UTF-16 code units start at zero. LF and CRLF end a line. Reject an entire change batch on a reversed range, an out-of-bounds position or a split surrogate. Each replacement must be a string, including intermediate full replacements. Reject a malformed replacement batch without publishing diagnostics or advancing the version. Ignore stale changes. Invalid query positions return -32602.

On open and accepted changes, publishDiagnostics includes the version and either the first compiler error or an empty array. Diagnostic and hover bounds convert UTF-8 byte offsets into UTF-16 positions. Close forgets the buffer and clears diagnostics. Only successfully checked revisions supply symbols. Completion filters top-level names by the case-sensitive identifier prefix before the cursor. Hover returns a plain-text signature and identifier range at compiler name sites matching a top-level symbol, otherwise null. Hover requires a resolved top-level declaration. No local signatures are shown.

For `textDocument/codeAction`, return an array with at most one quickfix. Require the published E003 diagnostic including its data.version in context.diagnostics, a request range covering the diagnostic point and a compatible context.only filter. Only unexpected text after a statement consisting of one semicolon followed by optional spaces before LF, CRLF or EOF qualifies. Return an empty array for stale diagnostics and failed candidate checks. The WorkspaceEdit contains one versioned documentChanges entry deleting that semicolon. Clients must reject edits against any other revision. Preview leaves the buffer and disk unchanged.

Within a checked snapshot the declaration offset identifies a symbol. Positions inside the half-open identifier range select it. Support named functions, parameters, locals, types, record fields and enum variants. `textDocument/definition` returns one Location. `textDocument/references` returns source-ordered Locations and honors context.includeDeclaration. Missing targets return null. Comments, string text outside interpolations and host routines have no target.

For a top-level function, `textDocument/prepareCallHierarchy` returns one item with the name range as its selection. `callHierarchy/incomingCalls` groups direct call ranges by enclosing function or executable body. Calls inside lambdas belong to the enclosing body. Callback values do not imply direct calls. Outgoing calls and dynamic dispatch analysis are unsupported.

`textDocument/rename` returns a WorkspaceEdit with changes keyed by the open URI. Replace the declaration and all its resolved uses. Reject invalid upperName spellings, names longer than 63 bytes, failed checks and changes to binding identity with -32602. Methods and executable body headings cannot be renamed. Preview leaves the document version, contents and disk untouched. Apply edits in the client and report the new revision via didChange. No workspace imports, local completions or cross-document resolution.

## Native execution profile

The mixed compiler and bootstrap accept `build FILE [-o PATH] --profile` as a separate build mode. The trailing option cannot be combined with cache, manifest or job options. Normal builds, source checking, language syntax, the independent compiler and the serial translation profile are unchanged.

On normal completion the executable appends one JSON object and a newline to stderr. Program output and exit status are preserved. A process-ending trap retains its diagnostic and produces no report. The object contains integer `interval_us` (1000) and `functions`, an array in declaration order followed by the entry suite. Each row has `file`, `function` (method name for implementations or `IT'S SHOWTIME` for entry), one-based file-local declaration `line` and these nonnegative counters.

- `cpu_samples` counts process CPU timer ticks delivered while that function was active. Only the innermost named function gets a sample. Builtins and anonymous callbacks run under the active caller. Actual timer resolution depends on the host. Short functions may get no samples. Parallel delivery can select another thread or miss a sample.
- `allocations` counts successful explicit malloc, calloc and realloc calls in generated code. A successful resize retires the old request and charges the new request to the resizing function.
- `peak_live_bytes` is the maximum sum of simultaneously outstanding requested bytes attributed to this function across calls. A release debits the original allocating function even when a caller frees the result. Sizes include runtime object headers and spare capacity. They exclude static data, stack, allocator overhead, profiler bookkeeping and allocations internal to external libraries.

Instrumentation reserves SIGPROF and ITIMER_PROF. Timer setup failure exits with status 2. Profiling adds work and may perturb scheduling. A profile is a sample of one run. Per-function peaks can occur at different times and do not sum to a process memory peak.

## Execution tracing

The mixed compiler and bootstrap accept `build FILE [-o PATH] --trace` as a separate mode. No other flags combine with it. Ordinary checking, purity, ownership, argument order and checked errors apply. The independent compiler and public IR omit this mode.

On return from the entry point, including a status selected by ioStatus, the executable writes a JSON object and newline to stderr. Other stderr output remains separate, including existing scheduler logs. A crash or runtime trap can prevent reporting. The object contains an `events` array holding the first 1,024 records and a `dropped` count of later events, saturating at the host size_t maximum. A truncated graph may lack matching completions. Each record has a string `event` and unsigned decimal `ns`, `id` and `parent` fields. No arguments, paths or results are recorded.

- `collect` starts at zero. `bodies` starts body checking and emission. `translated` marks completion through import checks. Each execution reuses these build measurements. `run` has the same timestamp as `translated`. Subsequent times add elapsed runtime to this boundary. The monotonic nanosecond timeline excludes native compilation, linking and the gap before execution. Ties follow array order.
- `call`, `stripe` and `producer` begin a task, with its unique ID and launching parent ID. Zero denotes the root. `finish` and `join` repeat the child and parent IDs on completion and after joining. Independent tasks may interleave.
- `print` and direct effectful builtins whose names start with `io` record entry after argument evaluation. A matching `return` records completion, including a checked error. Pair by nesting within each caller ID. Parent is zero on these records and both IDs are zero for phase markers. Library internals and individual system calls are outside this trace.

## Multipart forms

The native mixed compiler and bootstrap evaluate `ioMultipart(reader, boundary, partBytes, headerBytes, totalBytes, visit)` once left to right. This effectful call returns a part count guarded by IoError?. The callback has type `DO IT(string, string, bytes, bool) => int`. Independent compilation and public IR omit this operation. No changes to HTTP server request buffering.

Supply an open readable file stream, a 1–70 byte ASCII HTTP token without the delimiter prefix, and nonnegative limits. The header allowance is at most 8,192 bytes per part including the blank line. The part allowance covers each payload independently. The total covers every wire byte from the current position through the closing CRLF. The reader must end there. Expect buffering up to the total and a one-byte EOF probe. There is no separate part count limit. The reader is exclusively borrowed during callbacks. Close it afterwards and check close errors.

Require one or more parts. Start with two hyphens, the boundary and CRLF. Use CRLF lines, printable ASCII header values and HTTP token field names. Require a single Content-Disposition with form-data, a nonempty quoted name and optional quoted filename in either order. Compare header and parameter names and form-data without regard to ASCII case. Allow spaces after separators and after closing quotes. No folding, extra disposition parameters, escaped quotes or decoding. Ignore other headers, including transfer encoding. A delimiter starts with CRLF, two hyphens and the boundary, then CRLF for another part or two hyphens and CRLF to finish. Other prefixes remain binary payload.

Visit each payload in order including duplicate names, passing the name, filename (empty if omitted), up to 4,096 bytes and a final flag. Empty parts have one empty final chunk. The parser never opens or normalizes supplied filenames. Return zero to continue. Nonzero aborts with Argument, as do invalid inputs. Stream failures yield Read. Malformed framing and exhausted byte budgets yield Encoding. Earlier callbacks can already have run on failure. Discard their results if the call fails.

Go's [mime/multipart](https://pkg.go.dev/mime/multipart) offers pull readers and a ReadForm helper that can spill files to disk. Go's Part.FileName applies filepath.Base. Arnie streams raw chunks to a synchronous callback, keeps the full filename as untrusted data and accepts only the strict profile above.
