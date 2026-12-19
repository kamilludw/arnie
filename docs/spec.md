---
title: Language specification
section: REFERENCE
---
# Arnie 0.1 draft

This document defines the intended language. The [bootstrap profile](./guide.html) lists the subset available today. The [EBNF grammar](./grammar.ebnf) defines syntax. The rules here decide which syntactically valid programs are well typed. A program that violates a static rule must be rejected before execution.

## Compiler identity

`arnie --build-info` takes no operands. Success returns 0 with empty stderr and a single LF-terminated ASCII line on stdout. Each field has the form `name=value`. Names in order are `driver`, `scanner`, `checker` and `emitter`. Values are `arnie` or `c`. Separate fields with one space. Extra operands yield usage on stderr, empty stdout and status 2. A detected output failure returns 2.

## Independent compiler

`make independent` adds `build/independent`. Its identity line is `driver=arnie scanner=arnie checker=arnie emitter=arnie`. The default and mixed compilers' `independent-host` takes no operands and writes the complete C17 host source to stdout. The host uses POSIX services. The default executable now uses this independent command set. It also accepts `driver-c FILE` for private driver translation with human-readable diagnostics. Ordinary emit-c rejects undeclared host calls. Default source programs use uppercase user identifiers. A leading `--names=legacy` selects the previous project grammar for the normal and mixed drivers. Legacy command descriptions below apply to build/mixed where they exceed this list.

From the source root, `build/independent rebuild-c` takes no operands. It writes a C17 conditional with the exact scanner-ir translation of src/scanner.arn under `#ifdef ARNIE_SCANNER` and the driver-project-ir translation of src/driver.arn under `#else`. It closes with `#endif`. Each directive ends in LF. Translation occurs in this order and neither unit is published until both succeed. Invalid source returns 1 with its original diagnostic. Bad arguments or detected host I/O failures return 2. The bundle excludes the host and private header.

Use `check FILE [--json|--stats]` for experimental project checking. The flags are mutually exclusive. Statistics count local and parameter name comparisons during reference and declaration lookup across the whole project. A hash collision may add probes. With `--stats` the independent resolver counts comparisons in explicit hash buckets in declaration order, including names in enclosing scopes. Ordinary checks use native map lookups keyed by identifier spelling. The two modes must agree on binding identity and diagnostics. Leaving a scope contributes no probes. The independent and mixed builds use different indexes, so probe counts can differ. Static match counts include nested matches and arms in uncalled functions. Only a successful check writes statistics. Use `emit-c FILE`, `build FILE [-o PATH]` or `run FILE [-- ARG...]` for scanner-ir checking and verified C emission. Directories and imports follow the same 128-file inventory rules. Rejected source yields status 1 with a text diagnostic and no published translation. Usage and host failures yield 2. Successful run forwards program status. Linked programs, `emit-c` and explicit IR support interface values with concrete implementations. Uppercase tests and benchmarks support interface parameters and results. The restricted `scanner-ir` command and legacy case runners reject those signatures even in unused functions. No command retries with the bootstrap.

Project checking validates named record fields, enum payloads and match coverage. E009 identifies duplicate declarations or arms and relates them to the first occurrence. E024 identifies a missing arm and relates the matched expression to the first uncovered variant in declaration order. E017 rejects ownership cycles through inline, optional, list and map fields. E008 rejects record layouts exceeding the unsigned 64-bit size range, including alignment padding. A fitting layout does not guarantee that the native compiler can materialize an object of that size.

Unknown scalar builtins produce E004. Passing the wrong argument type or printing bytes directly produces E010. Decode bytes to a string and check for absence before printing.

The independent compiler also accepts tokens, parse, typecheck, resolve, check-arnie, check-driver, ir, ir-opt, emit-ir, scanner-ir, driver-ir and driver-project-ir with one operand. Use `fmt FILE` for validated in-place formatting of regular files. Either `--stdout` or `--check` can precede or follow the operand. Both leave the file intact. Check returns 1 for a valid file needing changes. Only `--stdout` interprets `-` as standard input. The private `fmt-driver FILE` remains read-only. Validation of regular files can report a temporary /dev/fd name. Stream diagnostics use `<stdin>` with one-based lines and byte columns. The independent compiler accepts `test`, `bench`, `test-ir` and `bench-ir` with a file or directory and an optional trailing `--json`. In JSON mode the first project or lowering error goes to stderr in compact form. Checker errors carry a code and byte span. Other failures may provide only a message and start offset. The independent compiler supports `build FILE [-o PATH] [--cache DIR|--rebuild DIR] [--jobs N [--stats]] [--manifest|--verify-manifest JSON]`, `emit-c FILE [--jobs N]` and `explain FILE --cache DIR`. Use `layout FILE` for checked enum sizes. The translated compilers share a usage screen that labels `rebuild-c` as independent-only. Use the mixed build for legacy diagnostic wording and profiling. Both compilers support `describe` and `context` with the same exact filters and report byte limits. The independent compiler accepts `check FILE --json`, `conformance [COMPILER]` and `parity COMPILER FILE...`. Check returns the standard empty error array on success. On source rejection the project checker writes one version 2 diagnostic to stderr and leaves stdout empty. Locations use one-based byte columns and zero-based half-open offsets into the original bytes. An empty span identifies an insertion point. A related declaration in another unit includes its file path. Type details and suggestions can be null. Some messages, codes, ranges and related locations differ from the bootstrap.

## 1. Source and layout

Source is UTF-8 in files ending in `.arn`. An ASCII hash outside strings starts a comment ending at the physical newline. Blank and comment-only lines do not change indentation. LF and CRLF are equivalent. Insert a final newline at EOF if absent.

A suite starts exactly four spaces deeper than its header. Tabs are forbidden as indentation. Emit one INDENT on entry and one DEDENT per exited level, including at EOF. Reject a jump over a level or an empty suite. Inside paired delimiters, physical newlines are whitespace. A line beginning with a member-access dot continues the preceding expression. No semicolons or trailing block colons.

Match [keyword phrases](./keywords.html) at token boundaries with exactly one ASCII space between words. Preserve case and punctuation. No alias spellings. Lowercase primitive names, void, self, in and for are reserved. Use the same uppercase ASCII spelling for every user-defined identifier, including module components. A lone underscore discards a binding and cannot be read.

When two operators share a prefix, consume the longer operator if it matches. For example, `=>` occupies one two-byte span and `= >` contains two separate operators. Keyword and operator spans always refer to the original bytes, including after CRLF line endings.

A name starts with an uppercase ASCII letter. Use uppercase letters, digits and single underscores between groups, up to 63 bytes. A malformed or reserved binding target produces E004 over its source bytes. A longer identifier with the same prefix remains legal. Project checking reports E001 at the start of a physical line containing invalid UTF-8, a NUL byte or more than 65,536 bytes including the line ending.

### Scanner output

`arnie tokens FILE` emits one ASCII row per token, with kind, start and end separated by single spaces and terminated by LF. Spans are zero-based half-open original byte ranges. KEYWORD includes the selected phrases and reserved words. NAME covers other identifiers. INT and FLOAT exclude signs. STRING includes quotes and interpolation. OP includes punctuation, operators and the discard underscore. Use the source slice to distinguish spellings.

SPACE and COMMENT retain runs of spaces and hash comments. BREAK marks physical newlines on blank and comment lines, inside paired delimiters and immediately before a member continuation. NL terminates a logical line. A missing final NL on code, INDENT and DEDENT occupy zero bytes. Place layout changes at the next code token or EOF. Finish with a zero-width EOF. Empty input yields only EOF.

Status 1 indicates a lexical error. Stderr reports a category and byte offset. UTF-8 and raw zero checks refer to the whole file at offset zero. Delimiter mismatches refer to the outer opening delimiter, string errors to the opening quote. Status 2 indicates usage or input failure. Only consume the stream after success.

### Syntax dump

`arnie parse FILE` reads one compilation unit without following imports. A successful dump has one LF-terminated ASCII row per node, with five space-separated fields `index kind start end first`. Indices begin at zero in source-order postorder. The subtree occupies indices first through index inclusive. To enumerate children from right to left, begin at index minus one and jump to each child's first minus one until below first. Leaves have first equal to index.

Use the half-open source byte range to recover spellings. Simple statements exclude NL. Suite-bearing nodes include their final zero-width DEDENT up to the next code token or EOF. The last row is module and covers the full file including trivia. Even an empty file has a module node.

This syntax pass follows the bootstrap profile with the [documented limits](./guide.html). It treats a STRING as one leaf and permits unresolved names. Lexical errors follow tokens. For syntax errors print an expectation and zero-based byte offset on stderr, preserve the first diagnostic and exit 1. Resume after the damaged logical line and any attached indented suite. If an expected indent is missing, retry at the current sibling. Stop parsing immediately after the sixteenth diagnostic, without a summary line. Failed dumps may contain incomplete subtrees. Usage and input errors exit 2.

## Identifier spelling and migration

Each user identifier must match `[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*` with a 63-byte limit. Exclude exact keyword tokens. A single underscore remains a discard. Accept `X`, `USER_ID`, `HTTP_2` and `READ_FILE`. Reject `_NAME`, `NAME_`, `SOME__NAME`, `2FAST`, `userId`, `UserId` and `REPEAT`. The preview preserves conforming constants such as `HTTP2URL`. Use `--names=legacy` to select the earlier grammar explicitly.

This rule covers import components, qualifiers, types, variants, functions, methods, fields, constants, parameters, local bindings, loop targets and match bindings. References in expressions, including interpolations, follow the corresponding names. Preserve `self`, built-in types and operations, test descriptions, comments and literal text. For each conflicting pair report the candidate spelling and both original names, paths and half-open byte ranges. The planner never selects a winner or adds a suffix.

Run these checks from the repository root. The first two report the original `USER_ID` and `METER` collisions and exit 1. The preview applies the reviewed declaration choice in memory. The last two checks read the migrated files and report no issues.

```sh
make compatibility
python3 -B tools/naming.py check tools/fixtures/examples/namechoices.arn --compiler build/compatibility/build/arnie
python3 -B tools/naming.py check tools/fixtures/examples/interfaces.arn --compiler build/compatibility/build/arnie
python3 -B tools/naming.py preview tools/fixtures/examples/namechoices.arn --compiler build/compatibility/build/arnie --choices tools/example-names.json
python3 -B tools/naming.py check examples/namechoices.arn
python3 -B tools/naming.py check examples/interfaces.arn
```

The choice contains a byte range and digest for the original file. Reusing it on the migrated example produces a stale-file error.

The migration commands `check` and `preview` accept `--members` to include original `field`, `variant` and `method` links. Each entry has a declared owner name and two sites, `use` and `definition`. Each site contains the relative path, name and half-open byte span. Constructor labels and match arms count as uses. Intrinsics, implicit `self` and external calls have no user member definition. The separate `--driver` option requests private validation for a single migration command. It confers no private privileges on public checking, name listing or emission.

For `check` and `preview`, `--constants` adds a `constants` array after successful project resolution. Each entry gives the original `definition`, proposed `target` and original `uses`. Sites use the same paths and half-open byte ranges as `--members`. A declaration choice changes the proposed target and its linked uses. Name collisions withhold all edits and moves. A call to a resolved constant in an initializer produces a `constant-call` issue with the definition and call site. A member selection with no established receiver type is unsupported in a draft initializer.

The uppercase Arnie resolver rejects calls to constants with E019, including qualified calls and interpolation. It checks visibility before callability. Ordinary executable reads still fail with E007. Declaration syntax does not define constant evaluation, initializer typing or execution order. The isolated handwritten fallback diagnoses invalid constant spellings with E004 and rejects a well-spelled declaration with E003 at its name. This also applies to documented public declarations.

The optional `--choices FILE` for migration `check` and `preview` reads a JSON array. Each object contains exactly the original relative `path`, integer byte offsets `start` and `end`, original `name`, lowercase hexadecimal SHA-256 digest `sha256` of that complete file and a valid uppercase `target`. Each site must cover one complete user declaration. Reject duplicate JSON keys, repeated declarations, references supplied as declarations, private call sites, stale file hashes and invalid targets. Import components cannot be overridden with this option. Directory moves follow the existing module rules.

Apply a choice only to that declaration and its linked references. Interface methods and their implementations must agree on the resulting spelling. Recheck collisions across the resulting names in each overlapping scope. Any issue withholds all proposed edits and moves. The planner never applies a choice file by convention. Distinct sites with the same spelling can receive different targets, including a parameter and an entry binding that both conflict with one type.

In the isolated self-hosted formatter, recognize complete keyword phrases at word boundaries. A user identifier such as `REPEAT_COUNT` remains one name. Keep calls, constructors, parameter lists and subscripts adjacent to their names. Distinguish a binary minus following a name from a unary minus introducing an operand. Apply these rules inside interpolation and preserve literal text. Formatting never applies migration choices.

The separate executable built by `tools/target.py` accepts `check FILE` and `emit-c FILE` on a source file or module directory. Both check the proposed spelling before translation, including expressions inside interpolation. Spelling errors report E004 at the original byte span. Standard types such as `IoError` retain their spelling in type positions and cannot name user parameters, fields or variants.

In both isolated compilers, E004 covers the original offending bytes, including a complete reserved phrase or a digit-prefixed identifier. Validate all import components before reporting a missing directory. A discard can receive a value in an immutable binding, parameter or match arm. It cannot be read, used as a mutable single binding or used in either target position of a collection loop. The suggestion distinguishes discard misuse from spelling errors. Neither compiler infers a unique rename from a token alone. The handwritten compiler checks constant name spelling but still lacks constant declaration semantics.

Resolve a call against the declared symbol, including forward declarations. A record accepts labeled fields. A function accepts positional arguments of its declared types. Report an unresolved call as E019, wrong argument count as E021, wrong argument type as E010 and invalid record fields as E024. This limited experiment does not change either installed grammar.

In this experiment, apply the proposed name grammar to each dot-separated import component and qualifier. Match the actual spelling of each directory entry exactly. A symlink to a module directory cannot substitute for it. Leave the operand path and source filenames untouched. A valid import names a nonempty directory relative to the root. All files in a module share declarations. Across modules, only public members are visible through the final path component. The 128-file graph limit still applies.

Report a malformed component at its original bytes with E004. A missing, empty or wrongly cased directory reports E007 over the import path. A cycle reports E009 at the path closing the cycle. A private member reports E007 at its name. An unknown qualified function reports E019 at its name. The same source checks apply before emitting C.

The isolated compiler also accepts `check-driver FILE` and `driver-c FILE`. Only these explicit commands expose the private functions in `src/native.h`. Calls use the exact external spelling, require an effectful context and follow the existing parameter and result types. User declarations still follow the uppercase rule. A user function named `DRIVER_MARK` is distinct from the host function `driverMark`. Public checking and emission reject unresolved private calls with E019 regardless of filename or earlier commands. The private checker and emitter report the same JSON source diagnostics and emit no C on rejection.

The explicit builder mode `tools/target.py --self-host --choices FILE -o DIRECTORY` requires a new directory and reviewed choices for the temporary grammar tree. Reject unresolved collisions and stale choices. The staged compiler must accept the scanner through the public checker, accept the driver through the private checker and reproduce the exact bytes of both initial C translations from its own uppercase sources. Compare each root separately. The output directory contains the staged sources, both translations and the linked compiler. The default grammar and seed recovery procedure remain unchanged.

The separate executable built by `tools/dual.py` accepts one leading `--names=legacy` or `--names=uppercase`. Omission selects legacy. An unknown or repeated selector returns status 2. Selection precedes file access and applies to imports, interpolation, checking, formatting and translation. The compiler never retries a rejected source in the other mode. Uppercase mode accepts `check`, `run`, `build`, `explain`, `fmt`, `parity`, `typecheck`, `conformance`, `emit-c`, `check-driver`, `driver-c` and `--build-info`. Profiling is unavailable in that mode. Existing private access boundaries apply. Legacy mode uses the independent compiler command set.

The assembled compiler selects uppercase when no selector is present. Explicit `--names=legacy` and `--names=uppercase` retain their meanings. Rehearsal does not change the grammar of the ordinary compiler or the published dual executable.

In the temporary uppercase rehearsal, `rebuild-c` takes no additional arguments. It reads `src/scanner.arn` and `src/driver.arn` relative to the working directory. Both translations must succeed before the command writes a single C bundle to stdout. Public `emit-c` still rejects private driver calls.

The offline rehearsal records `0.24.0+names.uppercase` as the staged generator, together with the review digest, every reviewed source digest and the two translation digests. It rejects legacy provenance even when both C digests match. The staged seed, rebuilt compiler and exported host select the uppercase conformance corpus by default.

In the offline rehearsal the staged seed, rebuilt and mixed compilers accept one leading `--names=legacy` or `--names=uppercase`. An absent selector means uppercase. A repeated or unknown selector returns usage status 2. A valid selector without a command returns status 2 with the full usage message of the selected host. The selected compiler handles the whole invocation, including recursive conformance checks. A rejected input is never retried with another grammar.

Compiler builds track the module paths as spelled on disk. Legacy roots use `src/syntax` and reviewed uppercase roots use `src/SYNTAX`. In both cases each required syntax file is a build prerequisite, including `names.arn` for the uppercase grammar.

The staged mixed driver selects the same uppercase conformance corpus as the independent host. The legacy mixed driver retains the original corpus. The standalone scanner checks files under its compiled grammar.

The guide rehearsal requires an explicit review list to resolve collisions. It rejects stale source fingerprints and declaration spans. A blocked preview reports each program once with all its collision sites and emits no staged guide.

Guide project previews must agree on shared module files. A case-only module move preserves filenames. On a case-insensitive filesystem an import still requires the exact directory spelling.

In the disposable assembly, `name` starts with an ASCII uppercase letter and continues with uppercase letters, decimal digits and single separators between groups. Both `recordName` and `moduleName` refer to `name`. The 63-byte limit applies to each identifier. Malformed declarations produce E004 over the offending source bytes. Changing any of these three productions to a legacy rule must invalidate the staged grammar.

The assembled specification preserves the complete language reference. Each reviewed naming change applies to exactly one original passage. A missing or duplicate passage stops assembly. The staged identifier pattern and length bound must match the grammar probes.

The complete candidate keeps the numeric release version in `VERSION`. The uppercase compiler appends `+names.uppercase` to the toolchain identity used for caches and manifests. The candidate must reject a manifest created by the other grammar even for identical input bytes at the same path.

The discovery rehearsal links a standalone legacy entry for each compiler so the selected grammar survives executable relocation. Ordinary discovery retains every test module. The staged run rejects recursive rehearsal assignments before executing the selected tests.

The historical replay selects legacy mode for the complete run. Its normal and mixed launchers prepend one `--names=legacy` selector and forward all operands. The compiler never derives the grammar from the path, script name or source contents.

The `build` and `explain` commands share the selected grammar's toolchain identity in the dual, standalone and recovered compilers. Legacy mode retains the ordinary compiler version. Uppercase mode appends `+names.uppercase` to that version in every module cache key and in the manifest's `toolchain.arnie`. A cache lookup across modes misses even for identical input and translation bytes. Manifest verification across modes returns status 1 with a toolchain mismatch. Equivalent uppercase Arnie builds may reuse each other's cache entries and manifests. The handwritten uppercase compiler also qualifies its cache keys. Its separate emitter has a different key format and no manifest command. The manifest schema and the compiler component identity line stay unchanged.

The opt-in `tools/target_c.py` build uses the proposed spelling for user identifiers, including nominal types, record fields and imported names. In expression position, a declared nominal type selects construction or interface dispatch. An imported qualifier selects the owning module before the member is resolved. An unknown call reports E019. Host spellings are permitted only in their call contexts. Private calls require `check-driver` or `driver-c` for checking or translation. Directory components must match actual entry names exactly.

With `--recover DIRECTORY`, use the trusted uppercase scanner, driver and syntax module as source inputs. Build a handwritten first compiler, translate and link the two roots, then require two successive self-hosted C translations of each root to agree byte for byte. Output must be a new path. No default compiler, installed seed or original project file is replaced.

The optional `--snapshot --choices FILE -o DIRECTORY` mode of `tools/target.py` requires reviewed input bytes and a new output directory. Export exactly the source names and SHA-256 digests identified by the trusted review. No timestamp, absolute path, executable or generated C file belongs in this snapshot.

The `--verify-snapshot DIRECTORY` mode of `tools/target_c.py` verifies the external review, recovery kit and exact source inventory without invoking build tools. Reject missing, changed or additional snapshot entries, alternate casing and symbolic links. `--recover-snapshot DIRECTORY -o FILE` performs the same checks before compiling. It uses only verified copies of those inputs and requires a new file in an existing directory outside the snapshot. Compare directory identities to reject aliases, including case variations on case-insensitive filesystems. On validation failure, return status 2 without publishing the requested output.

## Name listing

`arnie resolve FILE` accepts a file or module directory with the bootstrap import rules. File IDs start at zero in discovery order. Each location is `fileID:byte` at the identifier’s first UTF-8 byte, counting from zero. The command writes LF-terminated rows, first headers across the graph and then lexical declarations and references in file order.

- `file ID module path` gives the root module as a dot and other modules as slash-separated components. The path occupies the remainder of the line. Use paths without line breaks.
- `kind location name type` lists import paths, function signatures, nominal declarations, parameters (`param`) and locals (`local`). Function signatures concatenate source tokens from the opening parenthesis through the result, prefixed by `effect` for DO IT. Nominal types repeat their kind. An unannotated binding uses `inferred`.
- `ref location name definition` links a lexical use to a declaration location. Qualified references include both qualifier and exported name. A plain assignment target links to its declaration without counting as a read.

The listing includes interpolation expressions. It excludes individual field and variant symbols, method dispatch, built-ins and implicit self. Member and type checks remain with the bootstrap. There is no requirement to have an entry for name inspection. Stop at the first name error or a failed syntax pass (up to 16 parser diagnostics). Exit 1 on source errors and 2 on usage or input failure. Discard partial output on failure.

## Differential conformance

`arnie conformance [COMPILER]` compares this driver's check with the chosen driver's typecheck. On the default compiler the reference is the Arnie project checker. The candidate defaults to this driver. For successful checks the bootstrap JSON success record counts as silence. For failures compare primary code and half-open byte span, retaining unrecognized diagnostics as stderr. For each reference-accepted case also compare `fmt FILE --stdout` and `run FILE`. Compare status and both streams separately in every phase.

Stdout is JSON with a case count and ordered divergences. Each record names the case and phase and includes the source, generator seed (null for curated cases), and changed fields as reference/candidate pairs. Status 0 means agreement and 1 means differences. Usage errors, missing tools, a 30-second child timeout, signals and child statuses 2 or 128 and above abort with status 2.

The legacy corpus pins calls, an incorrect annotation, runtime overflow, a guarded read outside its branch, a valid optional proof, a pure function calling an effectful one and an incomplete enum match. Seeds 17, 31, 41 and 53 generate arithmetic expressions, the last with a boolean operand. This profile excludes modules and full diagnostic text comparison between checkers. Both paths within one build share the same formatter and runtime.

Uppercase conformance uses reviewed counterparts of the seven curated cases, the four arithmetic seeds and an extra legacy spelling rejection with E004. The corpus is selected before validation. The dual executable passes its own grammar selector to every self-comparison child. An external candidate receives ordinary command arguments unless the dual caller specifies `conformance --candidate-names=uppercase|legacy COMPILER`. Invalid selectors or missing operands return status 2. Standalone uppercase and recovered Arnie compilers use the uppercase corpus. The compact uppercase `typecheck` validates spellings in the original tokens and expanded interpolation references. Its semantic scope remains the single-file checker subset.

## Experimental project check

`arnie check-arnie FILE` checks one root file or a directory plus its imports. `arnie check-driver FILE` enables private driver calls for checking the compiler driver. Both return 0 silently on success, 1 on a source error and 2 on usage or input failure. They never emit code or run a program. The ordinary `check-arnie` command shares the human-readable project diagnostics of `check`. In the independent compiler, private imported functions report E007, unknown imported functions E019, and unused imports E014. Duplicate function declarations report E009 with a related location at the earlier name. An import cycle points to the import that closes the detected cycle. Some resolution errors report a path and byte position. The private `check-driver` command retains compact codes and byte ranges for body errors and text for scanner and parser failures.

Keep using `check` for release builds. The experimental path shares its 128-file inventory limit with the bootstrap and limits recursive expression checking to 128 levels. The independent checker and ordinary native translation iterate over arithmetic operators of equal precedence. Explicit IR lowering, including `emit-ir`, retains the recursive bound on flat chains. The project checker does not guarantee identical diagnostics, declaration ordering, layout size checks, constant evaluation, interface method resolution or flow analysis for every program. It targets the executable bootstrap language. Draft features such as closures and parallel suites remain outside the checked subset.

## Comparison check

`arnie typecheck FILE` runs the experimental Arnie checker on a parsed file. Success is silent with status 0. On the first semantic error return 1 and write one LF-terminated JSON object to stderr, for example `{"code":"E010","start":255,"end":260}`. Compare those fields to the primary diagnostic from `arnie check FILE --json`. Offsets count original bytes from zero, end exclusive. Scanning and parsing keep their existing text diagnostics. Usage and input failures return 2.

Compare direct scalar calls, parameter types, ordinary returns, print effects, direct optional tests and guarded results, continuing branches and enum arm coverage. Use `check` as the authority. The comparison pass does not perform complete name resolution, declaration validation, import traversal, constant or test checking, builtin typing, member dispatch, interpolation analysis or collection checks. It may accept an unchecked member or reject a valid program. Qualified expressions use their leading name. Payload constructors, pattern arity, compound assignments, mutable proofs across loops, error reassignment, multi-result tail calls, operator precedence and nested optional expressions are incomplete. It limits recursive expression checks to 128 steps.

In 0.18.0 the bootstrap accepted all 40 top-level example files. The Arnie pass accepted 26. The remaining primary errors are listed below. Reproduce with `for f in examples/*.arn; do echo "$f"; build/arnie check "$f" && build/arnie typecheck "$f"; done`. Host calls, collection literals, record and interface declarations, qualified imports and conversion results account for these differences.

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

The independent resolver limits the active local table and its index to a 64 MiB compatibility budget. Capacity doubles from four slots, each charged at 156 bytes on the 64-bit target. Leaving a scope makes its slots available again. The budget excludes other compiler allocations. Growth beyond the budget produces E008.

The bootstrap shares 64 MiB of storage among declaration tables, indexes, call graph data, argument slots, result lists, binding targets, optional flow facts and coverage tables for active matches. Exceeding this budget or failing to allocate that storage produces E008 with the message `declaration storage exhausted`. There are no separate count limits for locals, functions, parameters, records, fields, enums, variants or payloads. A name can be reused after its scope ends. The command `arnie check FILE [--json|--stats]` performs semantic checks without emitting C. On success `--stats` writes one JSON object with integer counts for local name comparisons (`name_probes`), generated C bytes (`emitted_bytes`, always zero for checks), static enum matches (`match_dispatches`) and their total explicit arms (`match_branches`, including nested matches and excluding generated defaults). Failure retains the default text diagnostic with this flag.

The command `arnie test FILE [--json]` requires at least one top-level `COME OVER AND FIND OUT` declaration with a string name and a nonempty effectful block. Each declaration is a separate case, even with repeated names. Check the whole file before executing cases in declaration order. Check, format and test accept a test file without an entry. Test skips the entry. Ordinary builds and runs omit tests after validation.

Only a test block may contain `NO FEAR`. Evaluate its bool expression once using ordinary short circuit rules. False stops that case with expected AFFIRMATIVE and actual NEGATIVE. Checked arithmetic traps also fail just that case. Text reports PASS or FAIL with the name, any failure and captured output. JSON writes a `tests` array of `name`, `passed` and `output` plus integer `passed` and `failed` counts. Failures include `message`. Assertions also include boolean `expected` and `actual`. Assertions and arithmetic traps identify the failing expression by one-based line and byte column and zero-based half-open byte offsets `start` and `end`. An abnormal process termination can lack a location. Exit 0 for all passing, 1 for failed cases or source errors and 2 for setup errors. Source diagnostics go to stderr before a summary can be produced.

The command `arnie bench FILE [--json]` requires at least one top-level `LET'S KICK SOME ICE` with a string name. Each block follows the rules for a pure parameterless function returning int. Validate the whole file, then run only benchmarks in declaration order. Check, format and bench accept benchmark files without an entry. Other commands skip benchmarks after validation.

One operation calls the block once. Discard two warmup batches, then time nine batches of 64 operations each on a monotonic clock. JSON lists `benchmarks` with integer `passed` and `failed` totals. Successful entries contain `name`, the last returned `checksum`, `warmups` in batches, `operations_per_sample`, total measured `operations`, ordered batch durations `samples_ns`, their median `median_ns` and median absolute deviation from that median `mad_ns`. Failures and exit codes follow test conventions.

An executable has exactly one top-level IT'S SHOWTIME suite. It is effectful and falls through with status zero. Explicit exit takes an integer in 0 through 255. A library has no entry. For a root without an entry, a public declaration, a test or a benchmark permits standalone checking. Native `emit-c`, `build` and `run` require an entry even in a root with public declarations or test cases. When required, a missing entry produces E003 at the start of the final physical line, or byte zero for an empty source. Unresolved unqualified record names in fields or signatures produce E017 immediately after the type name, before body resolution. A directory is a module. Imports precede declarations, name a module explicitly and cannot form cycles or execute code. References to imported symbols use the module name. Public declarations start with TURN IT ON and require a preceding documentation comment. Definitions are private by default.

In the bootstrap a file operand selects only that root file. A directory operand selects all regular .arn files directly inside it. Each import names a nonempty directory relative to that root, even inside dependencies. Each dot-separated component uses the uppercase identifier grammar with a 63-byte limit. Match directory entries exactly, including case. The last component binds the qualifier throughout the importing module. Declare it once, before declarations in its file. Cycles, ambiguous or unused imports and imported entries are errors.

The commands `describe FILE` and `context FILE` check the same file or directory graph as check. Describe selects public declarations across all reachable modules. Context includes private ones too. Both return one newline-terminated JSON object with integer version 1, a symbols array and a boolean truncated. Normal source errors produce diagnostics without a report.

Each symbol has a module (root `.` or slash-separated root-relative import path), name, public boolean and kind. Declaration table order is records and enums together, interfaces, then functions, in discovery order within each group. Records have fields with name and type. Enums have variants with name and payload type array. Interfaces have methods with name and signature, omitting implicit self. Function and method signatures include an effect boolean for DO IT, ordered params with name and type, results as an array including void for a void result, and error. Error names the guarded final optional enum of a multiple return without its question mark, otherwise null. Type strings qualify imported declarations with their module path and a dot. Implementation bodies, built-ins, tests, entries and locals have no individual symbols.

Supply each of `--name NAME`, `--module PATH` and `--bytes N` at most once in any order after FILE. Filters intersect and compare exact case-sensitive top-level names and module paths. The default output is unlimited. N is decimal, from 64 to SIZE_MAX. Include the longest filtered prefix of whole symbols that fits with the envelope, reserving space for false and the final newline. Set truncated when any matching symbol was omitted. Invalid options exit 2.

The optional build arguments `--cache DIR` enable reuse of checked module bodies. `--rebuild DIR` forces replacement for the current inputs. Without either flag the compiler ignores cached results. `explain FILE --cache DIR` reports hit or miss in discovery order after checking declarations. Source changes invalidate the containing module. Dependency interface changes invalidate importers. The independent compiler rechecks the project and verifies IR before reusing emitted C. Ordered declarations and the entry point’s I/O convention affect every module key. Explain does not populate the cache. Truncated entries and checksum mismatches count as misses. The cache must be trusted because it holds generated code. The bootstrap can also invalidate other modules when shared declaration text, language features or compilation-wide line bases change. All inputs must remain stable throughout a build.

Append `--jobs N` to build (after output and cache options) or emit-c. N is a decimal integer from 1 through 32. The default is one. The independent compiler divides uncached body emission across at most N workers. Each worker checks the complete project and verifies the IR. The final native compilation remains serial. Parallel and serial emission must produce identical C. The compiler reports the first error in serial order. Build accepts a further `--stats` to print peak outstanding body jobs as JSON on stderr after successful checking. The peak counts workers launched before collection. A fully cached multi-module graph with N greater than one has zero body jobs. Serial mode and single-module builds count one body pass even for a warm cache.

The independent and mixed compilers accept one final build option, `--manifest` or `--verify-manifest JSON`. An operand of a preceding option is always consumed as its value, even when it resembles a flag. After successful linking, --manifest writes one compact ASCII JSON object with sorted keys and a final LF to stdout. Schema 1 records target (cc -dumpmachine), toolchain (Arnie version, first cc --version line and compilation flags), inputs (paths relative to the entry directory or directory root) and artifacts (c and executable). Each input and artifact value is a lowercase SHA-256 digest of the original bytes. Output paths and timestamps are omitted.

Verification regenerates C and reads the existing executable without linking or running it. Require byte equality with the canonical report. Verification succeeds silently unless the caller separately requested job statistics. Differences return 1 and malformed JSON or host failures return 2. Neither mode authenticates the report. Inputs must remain unchanged throughout compilation and hashing.

A nonempty top-level `##` comment must immediately precede TURN IT ON. Functions, records, enums and interfaces can be public. Use qualified names for external types, constructors and calls. Resolve unqualified names locally to the module. Libraries with a public declaration can be checked without an entry. Build and run require exactly one entry. Imported test and benchmark bodies are checked but never scheduled by the root runners.

Top-level names are resolved before function bodies. No overloading or shadowing. Local scope starts after the initializer and ends at the enclosing DEDENT. Reject duplicate declarations, unused bindings and imports, unread parameters and unreachable statements. A write alone does not count as reading a binding. Compound assignment reads the previous value. STAY HERE binds an immutable value. LIQUID METAL permits local reassignment with the same type. Constants must be computed at compile time. Mutable globals are forbidden.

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

In the bootstrap, one `?` is permitted on int, float, bool, string, bytes or a declared record or enum in fields, parameters, results and local annotations. An initializer, assignment, argument or return expecting T? accepts T, T? or `NO CHANCE`. Inference preserves optional types. A bare absence has no inferred type. The operators `==` and `!=` accept absence on either side of an optional and test presence alone. Other reads as T require proof. Optional values have no implicit truth value.

The pure expression `string.concat(left, right)` evaluates exactly two string arguments once each, left to right. Its result contains their UTF-8 bytes in order, without normalisation. Empty inputs are valid. Comparison uses content. Neither operand changes.

The following pure calls evaluate arguments once from left to right. Bytes support content equality and inequality, including embedded zeros. Decode before printing or interpolating. No operation normalises text.

| Call | Result |
|---|---|
| `bytes.encode(s)` | UTF-8 bytes of string s |
| `string.decode(b)` | string? containing the decoded bytes, or NO CHANCE for malformed, truncated, overlong, surrogate or out-of-range input |
| `string.length(s)` | int count of Unicode code points, including U+0000 |
| `bytes.length(b)` | int count of octets |
| `bytes.at(b, i)` | int from 0 through 255 at zero-based int index i |
| `bytes.slice(b, lo, hi)` | bytes in the half-open interval from lo to hi, allowing empty slices and split UTF-8 sequences |
| `bytes.fromInt(n)` | one octet with int value n |
| `bytes.concat(a, b)` | bytes of a followed by bytes of b |
| `string.fromInt(n)` | signed decimal string in interpolation format |
| `int.parse(s)` | int? from an optional minus and one or more ASCII decimal digits, allowing leading zeros. Return NO CHANCE for other text or overflow |

Require `0 <= i < bytes.length(b)`, `0 <= lo <= hi <= bytes.length(b)` and `0 <= n <= 255` for octet construction. Violations terminate at runtime with exit 1 and `line N: byte range out of bounds`. The test and benchmark runners report the call span. Empty text and bytes round-trip. Lengths cannot exceed the positive int limit.

Compile emitted C with `-DARNIE_ARC_STATS` to enable ARC reporting. Normal entry completion writes a summary to stderr with heap string and bytes allocations, live objects, live bytes, retains and releases. Live bytes include instrumented headers and terminating zeros. Initial ownership counts as allocation only. Releases include the final decrement. Literals contribute nothing. Each surviving object adds a preceding leak line with its allocating call's one-based line and byte column, zero-based half-open byte range in the input, remaining references and allocated bytes. Each nested allocating call has its own span. Columns count UTF-8 bytes and offsets include both bytes in a CRLF line ending. Any survivors cause exit status 1. Accounting is disabled by default.

Literals live forever. Each concatenation allocates a new immutable string. Copies share storage through automatic reference counting, including present optionals, record fields and active enum payloads. Assignment secures the replacement before releasing the previous value. Scope exits release bindings in reverse order, including returns, direct tail jumps, breaks and continues. Returned values survive cleanup. The bootstrap aborts on allocation failure or size or reference count overflow. Runtime storage is separate from the declaration budget.

There are no implicit numeric conversions or user-defined generic types. Decimal integers are base ten. Permit the magnitude 2^63 only under direct unary minus. String escapes are backslash, double quote, n, r, t and escaped braces, each preceded by a backslash. In string expressions, each unescaped brace pair encloses one nonempty expression. Evaluate these expressions once each from left to right. Insert string bytes unchanged, int as signed decimal without leading zeros, float as in `string.fromFloat` and bool as AFFIRMATIVE or NEGATIVE. Apply ordinary optional proof rules and reject other types. Nested string expressions are permitted. Reject unmatched braces and interpolation in test or benchmark names. Each interpolated string allocates one immutable result, including when empty. No implicit Unicode normalisation.

Operands and arguments evaluate left to right. Binary arithmetic is left associative. The grammar orders precedence from range through logical OR, AND, comparison, sum, product, unary and postfix. Comparisons cannot chain. Logical operators require bool and short-circuit. Equality requires compatible types. Ordering is numeric. Arithmetic requires identical numeric types. Remainder is integer only. Integer division truncates toward zero and the remainder has the dividend's sign. Integer division or remainder by zero, minimum integer divided by minus one, and signed overflow are errors. Reject provable constant faults. Otherwise stop with a source diagnostic. Float arithmetic follows IEEE 754. Round each operation separately to binary64. Signed zeros compare equal. Division by zero gives signed infinity for finite nonzero numerators and NaN for zero over zero. NaN compares unequal to every value and all ordered comparisons with it are false.

Integer arithmetic checking propagates known values through immutable local integer bindings, including explicit `int` annotations and aliases. Report E012 for a known zero divisor or remainder operand and E011 for a proven signed overflow at the end of the faulty operation. Mutable bindings and unknown results retain runtime checks. This rule does not evaluate draft top-level constants.

Float literals require decimal digits on each side of the point and allow no exponent. Round to nearest with ties to even, allowing subnormals and underflow to zero. A literal with magnitude at least 2¹⁰²⁴ − 2⁹⁷⁰ rounds to infinity and produces E011 at the end of the literal. Magnitudes at or below 2⁻¹⁰⁷⁵ round to zero, retaining the sign. E011 also rejects a constant integer negation whose operand is −2⁶³. The pure call `float.fromInt(n)` rounds an int using the same rule. The pure call `int.fromFloat(x)` returns int? truncated toward zero for −2⁶³ ≤ x < 2⁶³ and NO CHANCE otherwise, including infinities and NaN.

Printing and the pure call `string.fromFloat(x)` use C-locale `%.17g` for finite values, preserving negative zero as `-0`. Special values print as `inf`, `-inf` or `nan`. Output can include an exponent or omit the decimal point.

Collections have value semantics. Infer the element type from homogeneous contents or an annotation. Empty literals need a type context. A missing map key produces an optional. Replacing a map entry preserves its position. Iteration follows insertion order, including for sets. Indices start at zero. Ranges and slices exclude the upper endpoint. Out-of-bounds access traps. Text has no integer subscript. Use explicit byte or character operations.

The bootstrap accepts `{string: T}` for a non-optional scalar or record T. Map literals evaluate each key then its value once in source order. Require string keys and exactly matching value types. Infer from the first pair. An empty `{}` requires map context from an annotation, assignment, parameter or return. Keys compare by exact UTF-8 bytes. Duplicate keys use the last value at the first position.

In the uppercase compiler, an owned temporary used immediately to initialize or replace a binding can supply its existing reference. The previous value stays alive through evaluation of the right side. Aliases retain their original contents. ARC statistics count the actual operations and can differ between compilers.

Pure `map.put(m, key, value)` evaluates arguments once from left to right and returns an updated map. A new key goes last. Pure `map.delete(m, key)` evaluates the map then the string key once and returns the same map type without that entry. An absent key leaves the contents unchanged. Survivors retain their order and reinsertion goes last. Pure `map.length(m)` counts distinct keys as an int. Evaluate the map then the string key for `m[key]`. Return T? with the stored value or `NO CHANCE`. A loop traverses one snapshot, binding either the value alone or the key and value as immutable locals. Whole maps cannot be printed or compared.

The bootstrap accepts `[T]` for a non-optional scalar, record or enum T. List elements evaluate once from left to right and must have the same type. For `[]`, supply a list context through a declaration, assignment, parameter or return type. Pure `list.length(xs)` returns an int. Pure `list.append(xs, x)` returns the original sequence followed by one element of exactly the element type. Old values remain unchanged.

A list subscript and both endpoints of a slice require integers. Missing endpoints produce E004. A noninteger endpoint produces E010 at that operand. An append requires an element of the list’s declared type. A mismatched element produces E010 with expected and received types.

The bootstrap can extend a uniquely owned list in geometric steps while preserving visible lengths. Appending to a shared buffer copies its visible prefix. Storage identity and capacity are private.

Evaluate the sequence and then each int bound once in order. For `xs[i]` require `0 <= i < list.length(xs)`. For `xs[lo..hi]` require `0 <= lo <= hi <= list.length(xs)`. Violations exit with status 1 and `line N: list range out of bounds`. Runners identify the subscript span. A REPEAT item and its optional preceding int index are immutable locals scoped to the loop body. Reassigning the source does not change the sequence being traversed.

### Host I/O

The built-in enum IoError has six unit variants in order, Argument, Encoding, Path, Open, Read and Write. Its name is reserved as a type. It is excluded from layout reports. User functions take precedence over the following effectful calls. Ordinary argument evaluation, purity and result rules apply.

| Call | Result | Semantics |
|---|---|---|
| ioArgument(int) | (string, IoError?) | Zero-based user argument. Argument for missing or negative index, Encoding for invalid UTF-8. |
| ioRead(string) | (bytes, IoError?) | Read through EOF. Read covers input and close failures. |
| ioWrite(string, bytes) | IoError? | Open in binary truncate mode and close after writing. |
| ioReader(string), ioWriter(string) | (int, IoError?) | Open binary input or create/truncate binary output. |
| ioReadChunk(int, int) | (bytes, IoError?) | Read up to the requested 0–65,536 bytes. Zero consumes nothing. For a positive request, empty success means EOF. |
| ioWriteChunk(int, bytes) | IoError? | Submit all bytes to the buffered writer. Short writes yield Write. Empty input is allowed. |
| ioClose(int) | IoError? | Flush output and close, invalidating the handle even on failure. Report Read for input and Write for output, including prior transfer errors. |
| ioStdout(bytes), ioStderr(bytes) | IoError? | Write exact bytes without a newline and flush the stream. |
| ioStatus(int) | void | Select status on normal program completion. Default zero, last call wins, values outside 0 through 255 select 1. Execution continues. |

The uppercase runtime keeps the complete `ioRead` result in memory. A successful read produces one owned byte buffer, including for empty input. A regular file's reported size can guide allocation. EOF determines the result length. Internal resizes count separately in storage profiles. Use chunked reads for a bounded working set.

A stream handle is a positive process-local int. Unknown or closed handles, wrong directions and invalid counts yield Argument. Handles are never reused. Opening after exhausting the positive int range yields Open. A callee can use or close a caller's handle. Return (including a direct tail jump) closes remaining handles opened in that invocation, newest first. Entry and test completion also release streams. Automatic cleanup discards close errors. Check ioClose explicitly for successful completion.

Success uses NO CHANCE. Paths pass unchanged to the host. Embedded zeros yield Path and failed opens yield Open. Write covers output, flush and output close failures. No atomicity or durability guarantee. The test runner supplies no program arguments and controls its own status.

## 4. Functions and data

In independent checks, missing parameter or result annotations and non-string map key types produce E017. A duplicate parameter produces E009 with the original parameter as a related location. Using a void call as a value produces E020. When a map type is required, `map.put` and `map.delete` pass that type to their first argument, including through nested updates.

Signatures specify every input and result, including void. Parameters are immutable. An underscore parameter consumes one typed argument without binding a name. Calls are positional. No defaults, implicit returns or variadic arguments. All reachable function paths must return explicitly or terminate. A returned direct call to the same function must run in constant stack space. Parentheses surrounding the call preserve tail position. A void function uses bare TAKE IT BACK. Closures capture immutable values. Pure functions may use local mutation but cannot perform I/O, access time, invoke effectful code or mutate external state. DO IT marks an effectful signature. Entry and test suites allow effects. Reject a redundant DO IT when the compiler can prove there is no reachable effect.

A parenthesized result list declares two or more non-void types. Return exactly one expression per position in source order, evaluating each once with its declared context. A direct tail call to the same function may supply the whole list, including through nested parentheses. This rule still requires the declared argument count and types. A missing return on a reachable path reports E022 at the function name. Otherwise multiple results are consumed only by a binding with one target per position and a direct call on the right. Evaluate the call once before introducing any names. Each annotation must match exactly. Both binding forms accept positional discards in lists. Multiple results are not first-class tuples.

Records are nominal types. Two declarations with identical fields define distinct types. Resolve record names before function signatures. Construct records using each named field exactly once, evaluating initializers in written order. A dot selects a field of a local or temporary value. Bindings, arguments and results copy records by value. Fields are immutable.

Fields accept all parameter types except interfaces, including later concrete declarations. A field initializer supplies type context for empty collections and absence. Reject direct and indirect cycles through any field, including optional values, list elements and map values (E017). Reject host size overflow (E008). A field selection requires a declared field of the current record. Bind an optional projection to a name and prove presence before reading the payload. Whole-record arithmetic, comparison and output remain unsupported.

Enums share the nominal type namespace with records. Declare at least one distinct uppercase variant per enum. Variant names are local to the enum. Write `TYPE.VARIANT` for a unit value and `TYPE.VARIANT(VALUE)` for one payload. Multiple positional payloads require comma-separated values of exactly the declared types, evaluated once from left to right. The bootstrap accepts int, float, bool, string and bytes payloads. Bindings, arguments and results copy enum values. Equality requires the same enum type and compares the variant and all its active payloads, comparing strings by content. Inequality negates equality. Ordering, field selection and direct output are invalid.

`arnie layout FILE` validates the whole file and reports enums in declaration order, one per line. Each line gives the name followed by byte counts for total size (`size`), required alignment (`align`), tag width (`tag`), shared union size (`payload`) and payload start (`offset`). The independent target uses one-byte tags through 256 variants, two-byte tags through 65,536 and four-byte tags above that. Boolean payload fields use one byte. Other supported scalar payload fields use eight bytes with eight-byte alignment. For unit-only enums the payload size is zero and the offset equals the tag width. Files without enums produce no output. Errors suppress the report. Layout arithmetic exceeding the host size_t range produces E008. These host-specific details are internal and may change between compiler versions.

`HOW DO I LOOK` evaluates one enum expression once. List every variant exactly once by its unqualified name. A unit arm takes no parentheses. For other arms supply one target per positional payload. Use `_` to discard one payload or bind an immutable name, optionally annotated with its exact type. Names follow local use and shadowing rules and expire at the end of the arm. Arms may reuse names from sibling arms. Only the selected block executes, without fallthrough. The match ends control flow only when every arm does. Loop transfers target the enclosing loop.

TRUST ME introduces an uppercase nominal interface with one or more method signatures. YOU ARE JOHN CONNOR names the interface and, after for, one record or enum. Declarations may appear in any order. Reject duplicate types, implementation pairs and method names within a block. Require exactly the declared methods, with identical ordered parameter types, result type and DO IT marker. Parameter names may differ. The bootstrap supports one result or void per method.

A concrete value converts to an interface in a typed local initializer, assignment, argument or return only when the pair has an explicit implementation. Interface values cannot be fields, optional or collection elements. A receiver call x.m(args) requires a unique method on the static type. I.m(x, args) selects the named interface. Evaluate x once before the remaining arguments, from left to right. Calls on interface values select the implementation of the stored concrete type. A void call statement uses a local receiver name or a qualified call. Ordinary effect checks apply.

An implementation receives its immutable receiver as self and may leave it unused. Chaining passes the preceding value as receiver. User-visible pointers, inheritance, macros and implicit interface implementations are excluded.

## 5. Control and failure

Conditions must be bool. REPEAT without a header runs until interrupted. With a condition, test it before every iteration. With in, evaluate the collection once and bind the item or index and item per iteration. Map iteration with two bindings yields key and value. GO ON starts the next iteration and ABORT MISSION leaves the innermost loop. Neither is legal outside a loop.

A direct comparison of a named optional against absence proves presence on the unequal path. Negation reverses the paths. The right operand of && or || may use a direct proof from the left operand when evaluated. Compound conditions and stored booleans convey no proof to the body. Intersect facts across continuing branches and exhaustive arms, excluding terminated paths. Reassignment clears the target fact. Both the bootstrap and the independent project checker discard mutable presence proofs at loops. A compound assignment to an optional number requires proof of presence, uses its numeric payload and clears the proof after storing the new value. A direct loop test may prove presence in its body.

When an assignment or loop clears a presence proof, E010 on a subsequent unguarded read relates the assignment target or REPEAT keyword. A new proof clears this history. At joins use the first continuing arm in source order with a recorded loss. If no loss was recorded, a named read relates its declaration.

A fallible operation returns a final optional error alongside its results. The bootstrap conservatively treats every final optional enum in a multiple-result signature as an error. Single results and other final types carry no such obligation. Test the original error directly against absence in a branch or return it as the final optional result. Checking a copy or discarding a bound error does not discharge the obligation. Each path leaving the binding scope must satisfy it. Overwriting the error requires a prior check and breaks the association with preceding values. A mutable error must also be checked before entering a loop, which conservatively breaks the association. Each result must be bound or explicitly discarded. Access a success-only result only on paths proving the error absent. A join keeps only facts true on all incoming paths. A non-empty error must be handled or returned. Discarding the error while retaining a success-only result is invalid. Discarding all outputs is explicit and valid.

An assignment to an unrelated binding leaves the checked results available. Rechecking a replaced error cannot restore access to any of the original results. If one continuing branch replaces the error, the association is lost after the join.

```text
STAY HERE data, err = fs.read(path)
WHAT IF THIS IS A DREAM err != NO CHANCE
    TAKE IT BACK err
TALK TO THE HAND data
```

A parallel suite launches independent calls, then joins all children before the following statement. Bindings become visible after the join. Children cannot share mutable locals or consume sibling results. A failed child never implicitly cancels siblings. No detached tasks.

## 6. Runtime and tooling

Heap storage uses automatic reference counting. The language must prevent ownership cycles. An implementation may reuse storage when no observer can see a mutation. Resource cleanup that can fail must surface the failure separately from memory reclamation.

Use arnie.toml, arnie.lock, src/, tests/ and build/ for packages. One canonical formatter must preserve comments and meaning and be idempotent. In `fmt FILE --stdout` and `fmt --stdout FILE`, the operand `-` reads standard input and uses the diagnostic label `<stdin>`. Preview never replaces the source. It writes the formatted program to standard output only after semantic validation without C emission. Semantic locations refer to the formatted candidate. Diagnostics carry a stable code and source location. Human and JSON renderings describe the same error. Complexity findings start as advice.

## 7. Unresolved contracts

Before stabilisation, define the error-enum marker, cancellation handles and their lifetimes, checked resource cleanup, C binding restrictions and the cycle-prevention analysis. The full grammar reserves their vocabulary. No runtime guarantees for these features are claimed by the bootstrap.

For `check --json`, version 2 retains `version`, `code`, `file`, `line`, `column` and `message` on failure. Line and byte column start at one. The half-open interval [`start`, `end`) counts bytes from zero in the original file, including both bytes of CRLF. Equal offsets mark a point. The `related` array contains up to two locations using the same four coordinates. Declarations in another file include its path. E010 on an unsafe result read, including a compound assignment, identifies the guarding error binding first and the full call expression second. E020 on an unchecked bound error or an illegal error discard marks the error target and relates the call. Other diagnostics retain zero or one location (declaration or optional proof loss). The strings `expected` and `received` name the types in a concrete mismatch and are null otherwise. A stable `suggestion` string gives guidance when available and is null otherwise. Success writes `{"version":2,"errors":[]}`.

## Typed IR

`arnie ir FILE` accepts a bootstrap-validated file or directory and its imports under the ordinary 128-file limit. The root keeps unqualified function names. Other functions use their slash-separated module path followed by a dot and the declared name. Only public functions are callable through an import. Files within one module share private declarations.

In a multi-file graph, each function header follows a `source fileID:start:end module` row. File IDs match resolve discovery order and start at zero. The half-open byte range covers the declared name or the entry keyword in the original file. The root module is a dot. Single-file dumps omit source rows.

The experimental dump covers scalar parameters and locals, scalar or void results, direct calls, arithmetic, comparisons, short circuits, conditional branches, simple loops with break and continue, assignments, print and return. Scalars here are int, bool, float, string and bytes. Public IR supports all string and bytes calls above and int.parse. The join instruction consumes alternating string fragments and printable scalar expressions, beginning and ending with a fragment, and produces one owned string. Empty fragments are allowed. Escapes, evaluation order, nested interpolation and byte bounds follow the ordinary rules. Direct self returns, including parenthesized calls, transfer control to the same function with fresh arguments.

Record and enum types keep their module-qualified identity in slots, parameters and results. Record fields may contain scalars, records and enums. The record instruction lists field names in evaluation order. A field instruction projects one member, including from a temporary. The variant instruction consumes positional scalar payloads. Equality compares the tag and active payloads by value. A match binds its owner once and lists one case edge per variant in source order. Each target receives the payload in declaration order. Matches may nest.

Public IR supports optional fields, locals, parameters and results for supported scalars and nominal types. Compare directly against NO CHANCE. A multiple return packs expressions in source order. Destructuring evaluates one call and consumes every position, including explicit discards. The bootstrap enforces the same error checks, continuing-path proofs and diagnostics as ordinary builds.

Public IR accepts lists of nonoptional scalars, records and enums in fields, signatures and locals. The list instruction creates an empty or singleton sequence. Further literal elements lower to append in source order. Length, index and slice use the ordinary list bounds and evaluation rules. REPEAT over a list binds the source once and releases the current item before continue, break or return.

Public IR accepts the bootstrap map types in fields, signatures and locals. The map instruction creates an empty or singleton map. Further pairs use map.put in source order. The map.get instruction consumes a map and string key and produces an optional value. Length, deletion and snapshot iteration follow the ordinary map rules, including insertion order after replacement and reinsertion.

Public IR includes float.fromInt, int.fromFloat and the full Host I/O table above. An unqualified user function takes precedence over a host call. Ordinary IR commands validate test and benchmark declarations and omit their bodies from the executable graph.

`arnie test-ir FILE [--json]` and `arnie bench-ir FILE [--json]` validate the project, lower functions and matching root cases, and run each selected case in isolation. The ordinary test and benchmark rules govern ordering, captured output, status, timing and JSON. A NO FEAR assertion consumes a bool. Checked operations report their source span to the runner. Neither command falls back to native code generation on a lowering failure.

Direct method calls on concrete records and enums lower to ordinary verified calls. The first argument holds the receiver. Qualified calls disambiguate implementations by interface. In `ir`, `ir-opt`, `emit-ir`, `emit-c`, `run`, `build` and the uppercase test and benchmark runners, a `pack` instruction converts a concrete receiver to an implemented interface. A `dispatch` consumes the interface value followed by the declared arguments. Every target must match the argument and result types. Dispatch requires at least one available implementation. The pass excludes sets and library calls outside the listed operations. Unsupported record fields prevent lowering even in unused declarations. Expressions allow up to 128 recursive lowering steps. Unsupported bodies or failed verification return an error without a partial graph. The internal format may change. The independent compiler uses the verified graph for native builds.

`arnie ir-opt FILE` accepts the same input as `ir` and verifies both the original and rewritten graphs before printing only the latter. Within one block it may erase an entire discarded expression built from scalar literals, slot reads, comparisons and boolean negation. It may also erase a managed slot assignment from the same slot. These changes preserve stack and slot state at block boundaries. Calls, checked arithmetic, control flow and visible effects retain their original order. Neither dump changes native execution.

### C from typed IR

`arnie emit-ir FILE` emits a standalone C17 translation unit from the original verified graph for an executable module graph. The same type and library restrictions as `ir` apply. Source errors use bootstrap diagnostics. A failed verification or unsupported body produces no C. Generated names depend on declaration and instruction order, independent of the source path. Checked arithmetic reports the operator line. The optional ARNIE_ARC_STATS macro includes reference counts at normal exit.

`arnie scanner-ir FILE` experimentally checks an executable project with the Arnie project checker and emits C17 from the same parsed units after IR verification. It accepts the scanner and its syntax imports. Both the experimental project check limits and public IR restrictions apply. A source rejection returns 1 with diagnostics on stderr and no C. Usage and input errors return 2. Success returns 0. The generated scanner accepts one source path and follows the scanner output contract above.

The host compiler must support the runtime's overflow builtins and binary64 requirements. The command does not change emit-c, build or run.

Generated C may borrow read-only parameters and values reached through their fields and collection elements until the call returns. Returned values and values stored in bindings must remain valid after their source owners are released. The reference counts reported by instrumented programs may change across compiler versions. Source lifetimes and the verified IR ownership rules are unchanged.

The emitter may select runtime helpers by operation and print directly from an adjacent slot read. These decisions do not change source evaluation order, arithmetic traps or reference accounting. The selection covers the whole verified graph, including uncalled functions. It does not perform call graph pruning. Generated C sizes and temporary names are implementation details.

## Native driver

`run FILE [-- ARG...]` accepts zero or more arguments after a literal double dash. Without it, FILE must be last. The driver passes the argument bytes unchanged as separate entries following the executable name. The ordinary ioArgument encoding rules apply. Neither compiler options nor shell syntax are interpreted after the delimiter.

Check and emit-c require no external compiler. Build and run send generated C to cc on standard input with -std=c17 and -O2. A source rejection returns 1. Invalid usage, compiler failures and driver errors return 2. Run propagates the program exit status or 128 plus its terminating signal. Cleanup failures after a successful run return 2. An earlier child failure takes precedence.

## Compiler comparison and frozen bootstrap subset

`arnie parity COMPILER FILE...` compares each regular file in argument order. Run check, check --json, emit-c, fmt --stdout and fmt --check under each compiler. Compare exit status, stdout and stderr byte for byte, including LF endings and paths. Count each differing field once and identify the command and field. A matching pair of source rejections is agreement. Exit 0 for agreement, 1 for differences and 2 for usage, unavailable inputs, launch failure, timeout (60 seconds per command), signal termination or child status outside 0 and 1. No native executable is produced.

The dual build accepts `parity --reference-names=MODE COMPILER FILE...`. Each candidate child receives the selected grammar. For `uppercase` or `legacy`, each reference child receives the corresponding leading `--names` argument. For `native`, the reference receives the original command directly. Omission selects native in legacy mode and is a usage error in uppercase mode. Repeated or unknown reference selectors are usage errors. The five commands, timeouts and byte comparisons remain identical.

The 0.22.0 stage-zero contract is the subset exercised by src/scanner.arn, src/syntax/*.arn and src/driver.arn at this release. Keep these sources buildable using the 0.22.0 C bootstrap. They use indentation and single-line expressions, imports, scalar and nominal values, optional and multiple results, immutable collections, functions with explicit effects, loops, branches, pattern matching and the built-in libraries as accepted by this revision. Draft-only grammar productions are outside the contract. Future compiler sources must also build with this frozen bootstrap until the stage protocol changes. The private host operations in src/native.h accept zero arguments or one int and return int. Private names are available to driver-c, driver-ir, driver-project-ir, check-driver and the read-only fmt-driver preview. Ordinary programs retain the existing vocabulary and limits.

## Self-check

`driver-ir FILE` is an experimental one-file compiler command. It checks a program using the Arnie parser and comparison checker and emits C from verified scalar IR on stdout. Calls to DRIVER_CALLS names require zero arguments. DRIVER_INDEXED names require one int. All return int and require an effectful context. A user function with the same name takes precedence. Wrong argument counts report E021 at the name, wrong types E010 at the argument and pure calls E018 at the call. Semantic errors return 1 with byte offsets on stderr and no C output. Compile with `-include src/native.h` and provide definitions at link time. The comparison checker and IR limits apply. Imports and the full compiler driver remain outside this subset.

`driver-project-ir FILE` accepts an executable project under the scanner-ir rules and enables the private signatures above for checking and lowering. It supports the full src/driver.arn including interpolation, enums, collections, I/O and guarded results. A declared function overrides a private signature and its effect annotation. On success the command writes C17 to stdout and returns 0. Source failures return 1 with diagnostics on stderr and no C. Usage or input errors return 2. Compile with `-include src/native.h -Dmain=arnie_driver` and link with the host and scanner. Public scanner-ir and emit-ir keep private functions unavailable.

`driver-c FILE` emits C for the compiler driver with private host declarations enabled. It accepts one file operand. The independent compiler reports argument count (E021), argument type (E010) and effect (E018) errors with one-based line and byte columns. The resulting unit requires the host declarations and implementation to link. Ordinary emit-c and check keep rejecting private calls.

`make self-check` uses a single snapshot of tracked working files. Stages 2 and 3 must emit identical C for the scanner (including syntax imports), driver and top-level examples. Each stage must reproduce the compiler C used to build it. For two rejected programs compare the complete JSON diagnostic after sorting object keys and serialising with the same whitespace. File names are relative and identical. Any difference or failing verify run fails the command. Native executable bytes are outside the comparison.

## Serial translation profile

`emit-c FILE --profile` and `driver-c FILE --profile` accept a single trailing flag with no other options. Standard output retains the generated C. Source failures keep their normal diagnostic. After successful checking, standard error receives one JSON object with files, source_bytes and phases. Input counts and byte sizes cover the opened regular files, including imports. Use stable files for the duration of translation.

The collect and bodies objects each report elapsed_ns from the monotonic clock, allocations, requested_bytes and peak_rss_bytes. The independent worker measures collection from scanner invocation through declaration checking. Bodies covers the remaining checks and translation through flushing generated C. Both phases count successful nonzero storage requests by the translated runtime, including strings, lists, maps and input buffers. Resizing counts the full new capacity. Library-internal allocations and host inventory work are outside these counters. Peak RSS is the process high-water mark through each boundary, in bytes.

The compatibility compiler counts requests to its declaration storage allocator. Its 64 MiB live capacity limit remains in force even when cumulative requests exceed it. The two allocators have different scopes, so their request counts are not directly comparable.
