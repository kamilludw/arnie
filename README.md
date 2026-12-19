# Arnie

A functional-first language for humans and machines, with a vocabulary drawn from Arnold Schwarzenegger's movie lines. Inspired by [ArnoldC](https://github.com/lhartikk/ArnoldC).

```text
IT'S SHOWTIME
    TALK TO THE HAND "Hello, world!"
```

[Version history](docs/history.md) · [Milestones](milestones/README.md) · [Documentation](https://kludw.github.io/arnie/) · [Manifesto](docs/manifesto.md) · [Keyword reference](docs/keywords.md)

Inspect a [branch inside a loop](docs/guide.md#follow-two-branches) with `build/arnie ir examples/diamonds.arn`.

Run `build/arnie run examples/quotient.arn` to see how the checker [tracks an immutable divisor](docs/guide.md#check-a-divisor).

Arnie is experimental. The design targets a C17 bootstrap compiler, native executables, explicit effects and checked errors.

## Build from source

**Supported target: macOS ARM64 (Apple silicon).** Install the Xcode Command Line Tools for Make and Apple Clang. The native driver uses `cc` from PATH.

Run `make independent-check` for the [independent fixed point and offline rebuild](docs/guide.md#rebuild-the-independent-compiler). This requires local Git history through 0.23.14.

This 0.24.0 candidate uses Python 3, awk and the checked-in C seed to build both compiler roots offline. Run `make seed-check` for the isolated rebuild and recovery drill. [See the instructions](docs/guide.md#rebuild-the-default-from-the-seed).

The default now uses [uppercase user identifiers](docs/guide.md#choose-the-project-grammar). Both examples below print `items 42`. The compiler requires an explicit selection for legacy programs.

```sh
make
build/arnie run examples/namemode.arn
build/arnie --names=legacy run tools/fixtures/examples/namemode.arn
```

See [checker and formatter measurements](docs/performance.md#scanner-work-and-list-capacity) for remaining performance warnings.

### Reproduce the migration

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

See the [migration walkthrough](docs/guide.md#preview-uppercase-names) for additional examples. Run the historical rehearsal commands below from `build/compatibility` after `make compatibility`. Return to the repository root for current development.

After `make`, run `python3 -B tools/rehearse.py` to [rehearse uppercase as the default](docs/guide.md#rehearse-the-uppercase-default) in temporary directories. It checks the reviewed migrations and runs every example under both grammars. The normal compiler keeps its current default.

Run `python3 -B tools/rehearse.py --roots` to [rebuild both uppercase compiler roots](docs/guide.md#rebuild-the-uppercase-roots) across three temporary links and check recovery from handwritten C.

Run `python3 -B tools/rehearse.py --offline` after `make` to [test an offline uppercase build](docs/guide.md#build-the-uppercase-compiler-offline) with fresh compiler objects and a seedless C fallback. Only the temporary Makefile adds legacy objects to the links. The staged seed, rebuilt and mixed compilers accept `--names=legacy` explicitly and otherwise use uppercase.

Run `python3 -B tools/rehearse.py --history` after `make` to [replay the historical milestones](docs/guide.md#replay-the-historical-milestones). It runs the offline rehearsal, the original `make test` target and all 62 unchanged milestone scripts in a separate legacy environment.

Run `make verify` for the full suite with [isolated parallel discovery](docs/guide.md#run-isolated-discovery). The preflight reports the total inventory. Per-worker logs are in `build/discovery`.

Run `python3 -B tools/rehearse.py --discovery` after `make` to [inventory the discovery tests](docs/guide.md#inventory-the-discovery-tests) and exercise their legacy compiler assumptions in a disposable checkout.

Run `python3 -B tools/rehearse.py --guide --choices tools/guide-choices.json` after `make` to [compare 87 standalone guide programs and four module projects](docs/guide.md#rehearse-the-runnable-guide). Omit `--choices` to inspect the collisions before any program is staged.

Check [incremental compiler builds](docs/guide.md#check-incremental-compiler-builds) in both grammars with `PYTHONPATH=tests python3 -B -m unittest test_incremental test_rehearsal_offline` after `make`. Both tests touch files only in disposable trees.

Run `make build/scanner build/mixed` to [try the standalone scanner and mixed compiler](docs/guide.md#try-the-scanner-and-mixed-compiler). The offline rehearsal builds both again from uppercase sources without any seeds in the staged checkout.

Run `python3 -B tools/rehearse.py --assemble --choices tools/guide-choices.json` after `make` to [assemble the uppercase checkout](docs/guide.md#assemble-the-uppercase-checkout) and replay the original suite with explicit legacy selection.

Use `python3 -B tools/rehearse.py --assembled-discovery --choices tools/guide-choices.json` after `make` to [check the complete staged specification and discover tests in both trees](docs/guide.md#discover-tests-in-the-assembled-checkout).

To [measure both source grammars](docs/guide.md#benchmark-both-grammars), select the candidate spelling with `--names` and the reference spelling with `--baseline-names`. The [paired results](docs/performance.md#benchmark-inputs-for-both-grammars) include all six runs against 0.23.15.

After `make`, use `python3 -B tests/candidate.py --plan` to [preflight the complete uppercase candidate](docs/guide.md#verify-the-candidate-checkout) before the extended verification run.

To [compare both naming conventions in one executable](docs/guide.md#select-a-naming-convention), run `python3 -B tools/dual.py --choices tools/target/scanner-names.json -o build/dual` after `make`. Try `build/dual --names=uppercase run tools/target/namemode.arn`. Omitting the selector keeps legacy spelling. [Compare naming modes](docs/guide.md#compare-naming-modes) with `build/dual --names=uppercase parity --reference-names=uppercase build/dual tools/target/comparegrammar.arn`. Both modes can [share one cache directory](docs/guide.md#share-a-cache-across-naming-modes) while keeping their entries and manifests separate. The [standalone uppercase compiler](docs/guide.md#reuse-an-uppercase-build) shares entries with the equivalent dual uppercase mode.

Try the [isolated uppercase compiler](docs/guide.md#try-the-uppercase-compiler) with `python3 tools/target.py -o build/target-arnie` after `make`. Run `build/target-arnie check tools/target/read_id.arn` for the single-file example. Check [uppercase imports](docs/guide.md#check-uppercase-imports) with `build/target-arnie check tools/target/modules`. The normal compiler still runs `examples/dispatchkind.arn` and `examples/dispatchmodule.arn`.

To [check private driver calls](docs/guide.md#check-private-driver-calls), run `build/target-arnie check-driver tools/target/driver_probe.arn`. The public commands keep private host calls unavailable.

To [rebuild the uppercase compiler from its own sources](docs/guide.md#rebuild-the-uppercase-compiler), use `python3 -B tools/target.py --self-host --choices tools/target/scanner-names.json -o build/uppercase` after `make`. Choose a new output directory.

Build the [isolated uppercase C fallback](docs/guide.md#recover-the-uppercase-compiler) with `python3 -B tools/target_c.py -o build/uppercase-c`. It compiles handwritten C without reading a generated seed. Run `build/uppercase-c run tools/target/restore.arn` to print `42`.

Inspect [draft constant references](docs/guide.md#inspect-constant-references) with `python3 -B tools/naming.py check tools/target/constantlinks.arn --constants`. This reports name resolution only. Use local bindings for executable values.

Compare [uppercase naming diagnostics](docs/guide.md#compare-uppercase-diagnostics) with `python3 -B -m unittest discover -s tests -p test_target_diagnostics.py`. Both experiments leave the input file unchanged.

Keep a [reviewed source snapshot](docs/guide.md#export-and-verify-a-source-snapshot) with `python3 -B tools/target.py --snapshot --choices tools/target/scanner-names.json -o build/uppercase-sources` after `make`. Check the copy before recovery with `python3 -B tools/target_c.py --verify-snapshot build/uppercase-sources`.

Inspect [member references and private driver calls](docs/guide.md#inspect-member-references) with `python3 tools/naming.py preview examples/memberlinks.arn --members` or `python3 tools/naming.py check src/driver.arn --driver`.

Run `build/arnie run examples/guarded.arn` to [use two results after checking one error](docs/guide.md#use-two-checked-results).

Run `build/arnie run examples/prefixes.arn` to [use local names that start with reserved words](docs/guide.md#choose-a-local-name). See the [scanner measurements](docs/performance.md#token-spellings-and-identifier-reads).

Run `build/arnie run examples/borrow.arn` to [return a string from a temporary record](docs/guide.md#return-a-string-from-a-temporary-record). See [parameter lifetime measurements](docs/performance.md#borrowed-parameters).

Run `build/arnie run examples/signal.arn` to [match an enum stored in a record](docs/guide.md#match-a-record-field).

Run `build/arnie run examples/roster.arn` to see how [a function signature supplies the type of an empty map](docs/guide.md#start-an-empty-map).

**Release blocked.** The [memory review](docs/performance.md#memory-review) remains open. The [default command set](docs/spec.md#independent-compiler) now supports interface dispatch in tests and benchmarks. Run `build/arnie test examples/INTERFACE_CASES/meter.arn` to [check a meter reading](docs/guide.md#test-and-benchmark-an-interface). Legacy case runners still reject interface signatures. Use that release for existing applications. On this branch, `make fallback` builds the C compiler and `make build/mixed` builds the compatibility reference. Run `build/arnie run examples/concrete.arn` for [direct calls on concrete receivers](docs/guide.md#call-a-concrete-method). Run `build/arnie run examples/interfaces.arn` for [dynamic dispatch](docs/guide.md#call-a-method-through-an-interface). Use `emit-c` to inspect the generated C for interface values. The [native comparison](docs/guide.md#compare-native-programs) checks both emitters. Both translated compilers report enum sizes with `layout`. Run `build/arnie` without operands for independent usage. Check a file with `--stats` to count local name comparisons and [static enum branches](docs/guide.md#count-nested-matches).

```sh
make
./build/arnie --build-info
./build/arnie check-arnie examples/independent.arn
./build/arnie scanner-ir src/scanner.arn > build/translated.c
cc -std=c17 build/translated.c -o build/translated
./build/translated examples/field.arn
./build/arnie run examples/hello.arn
./build/arnie run examples/driver.arn -- "Ada Lovelace"
./build/arnie run examples/functions.arn
./build/arnie run examples/records.arn
./build/arnie run examples/stages.arn
make build/mixed
./build/arnie run examples/interfaces.arn
./build/arnie run examples/enums.arn
./build/arnie run examples/match.arn
./build/arnie run examples/optional.arn
./build/arnie run examples/dispatch.arn
./build/mixed check examples/dispatch.arn --stats
./build/arnie layout examples/layout.arn
./build/arnie run examples/declarations.arn
./build/arnie conformance
./build/arnie fmt examples/functions.arn --check
./build/arnie fmt - --stdout < examples/preview.arn
./build/arnie check examples/countdown.arn --json
./build/arnie check examples/scopes.arn --stats
./build/arnie build examples/countdown.arn -o build/countdown
./build/countdown
make test
```

Use `build/arnie --build-info` to identify the driver, scanner, checker and emitter. Compare with `build/bootstrap --build-info` for the all-C build. See the [example](docs/guide.md#identify-the-compiler-components).

Declaration tables grow on demand within a shared 64 MiB budget. Checking skips C generation. Add `--stats` to print local name probes and emitted bytes as JSON on success.

Run `build/arnie run examples/bindings.arn` to see [valid local names](docs/guide.md#choose-a-local-name) that begin with reserved words. A reserved word used on its own as a binding produces E004.

Use `build/arnie check FILE --json` for version 2 diagnostics with UTF-8 byte ranges. Argument mismatches include type details, the parameter location and a suggestion. Unsafe result reads identify both the error binding and the producing call. Run `build/arnie run examples/proofs.arn` to see a [guarded optional update](docs/guide.md#updating-an-optional-result). Other errors can still differ from `build/mixed`. Try the [diagnostic example](docs/guide.md#diagnostics).

Run `build/arnie conformance` for a JSON comparison of eleven pinned programs. The [uppercase corpus](docs/guide.md#check-the-uppercase-corpus) has twelve cases. Try `build/dual --names=uppercase conformance` after building the dual compiler. Pass a second compiler path to compare another build. See the [guide](docs/guide.md#compare-the-two-checkers) for replay instructions. Run `build/arnie parity build/bootstrap examples/parity.arn` after `make fallback` to see the generated C difference. A difference returns status 1.

Inspect [typed blocks](src/syntax/ir.arn) with `build/arnie ir examples/ownership.arn`. Follow the string references across an early return and a tail swap. Compare `build/arnie ir examples/optimized.arn` and `build/arnie ir-opt examples/optimized.arn` to see which discarded values can disappear safely. Both experimental commands also accept module graphs. Try `build/arnie ir examples/graph.arn` to follow a [qualified scalar call](docs/guide.md#lower-imported-functions).

Try `build/arnie ir examples/octet.arn` to [inspect a UTF-8 byte](docs/guide.md#inspect-a-utf-8-byte). The join instruction combines literal text and computed values in source order.

Inspect [map lookup](docs/guide.md#look-up-a-price) with `build/arnie ir examples/prices.arn`. The sale keeps the original key order.

Inspect [list snapshot iteration](docs/guide.md#iterate-over-a-snapshot) with `build/arnie ir examples/snapshot.arn`. Appending to the source preserves the sequence being visited.

Run `build/arnie ir examples/checkedpair.arn` to inspect [a checked pair and an early return](docs/guide.md#check-a-pair).

Try [matching an enum inside a record](docs/guide.md#match-a-record-field) with `build/arnie ir examples/envelope.arn`.

Read files and use streams in verified programs. Try `build/arnie test examples/testing.arn` or `build/arnie bench examples/benchmark.arn --json`. The default compiler checks the project and runs selected root cases through verified IR. See [file I/O and runners](docs/guide.md#read-a-file-through-verified-ir).

Generate standalone C from verified graphs with `build/arnie emit-ir examples/emitter.arn > build/message.c`. Compile it with `cc -std=c17 build/message.c -o build/message`. See the [emitter guide](docs/guide.md#compile-a-verified-graph).

To translate the full compiler driver with the Arnie checker and verified IR, run `build/arnie driver-project-ir src/driver.arn > build/private.c`. Use `driver-c` for human-readable errors from the same independent driver translation. See [linking both translated units](docs/guide.md#translate-the-driver). The default build links an independent POSIX host.

Compiler contributors can use `build/arnie driver-ir FILE` to emit C for scalar code using the private host ABI. See the [link example](docs/guide.md#check-private-driver-calls).

Inspect direct slot printing with `build/arnie emit-ir examples/direct.arn`. See [performance evidence](docs/performance.md) for generated C sizes and checked comparisons with handwritten C.

Try `build/arnie typecheck examples/checked.arn` for an independent [Arnie semantic pass](src/syntax/checker.arn). It compares single-file scalar calls, branches, effects and enum matches. Keep using `check` for builds. See the [comparison limits and example discrepancies](docs/spec.md#comparison-check).

Use `build/arnie resolve examples/resolution.arn` to list declarations and follow references to their source bytes. The [resolver written in Arnie](src/syntax/resolver.arn) also follows imports. Use `check` for type and member validation.

Run `build/arnie parse examples/precedence.arn` for an indexed syntax tree from the [parser written in Arnie](src/syntax/parser.arn). Parse reports up to 16 syntax errors per file. Try removing both parameter colons in a copy of [recovery.arn](examples/recovery.arn). Use `check` for semantic validation.

Run `build/arnie tokens examples/tokens.arn` to inspect source spans with the [scanner written in Arnie](src/scanner.arn). Use `make build/scanner` for a standalone executable.

## Status

Declare multiple results with `(int, Problem?)` and bind both positions with `STAY HERE data, err = fetch(ok)`. Check that the final optional enum is absent before reading the data. Run `./build/arnie run examples/returns.arn` or see [multiple results](docs/guide.md#multiple-results). Run `build/arnie run examples/tailpair.arn` for a [recursive string swap](docs/guide.md#returning-several-values-from-a-recursive-call).

For independent calls, run `./build/arnie run examples/provenance.arn`. An unsafe read identifies the error to check and the call that produced it. See [finding the right error](docs/guide.md#finding-the-right-error).

Use `T?` for a scalar or enum that may be absent. Check against `NO CHANCE` before reading its value. If a branch invalidates a check, E010 points to the assignment or loop. Try [flow.arn](examples/flow.arn) and see [optional values](docs/guide.md#optional-values).

Run `./build/arnie bench examples/benchmark.arn --json` for native batch timings, median, median absolute deviation and checksum.

Run `./build/arnie test examples/testing.arn` for a native test summary. Add `--json` for ordered results, captured output and failure locations. See [the guide](docs/guide.md) for assertions.

Record a native build with `./build/arnie build examples/manifest.arn -o build/demo --manifest > build/demo.json`. Run `./build/arnie build examples/manifest.arn -o build/demo --verify-manifest build/demo.json` to verify without relinking. See [build manifests](docs/guide.md#build-manifests) to check the executable and its inputs.

Run `build/arnie run examples/siblings.arn` to see how sibling scopes reuse a name. The [scope measurements](docs/performance.md#sibling-scopes) compare resolution and checking as both the outer scope and branch count grow.

Use `build/arnie check examples/reuse.arn --stats` to follow [repeated binding reads](examples/reuse.arn). The [checker measurements](docs/performance.md#repeated-reads-and-scalar-bindings) include the remaining overhead.

Run `build/arnie run examples/forward.arn` to use a [type declared later](examples/forward.arn). The [guide](docs/guide.md#referring-to-later-declarations) explains which errors to expect when checking a file on its own.

Build [an entry and its library](examples/parallel.arn) together with `./build/arnie build examples/parallel.arn -o build/demo --jobs 2`. Append `--stats` to the build command to report peak outstanding jobs. Omit `--jobs` for serial compilation. Independent workers each verify the full graph, so [parallel builds](docs/guide.md#parallel-builds) can use more memory and time.

Inspect public declarations with `./build/arnie describe examples/context.arn`. Include private declarations with `./build/arnie context examples/modules.arn --module maths --bytes 512`. Both return versioned JSON. The independent checker validates private bodies even when the requested symbols are public. Try the [filtered inventory](docs/guide.md#filter-a-declaration-report).

Reuse checked module bodies with `./build/arnie build examples/cached.arn -o build/demo --cache build/cache`. Inspect reuse with `./build/arnie explain examples/cached.arn --cache build/cache`. Use a private, trusted cache directory. The independent compiler rechecks and verifies the project on every build. A hit reuses the module’s generated C. See [incremental builds](docs/guide.md#incremental-builds).

Run `./build/arnie run examples/modules.arn` to call a [documented export](examples/maths/double.arn) that uses a private helper in another file. See [modules and imports](docs/guide.md#modules-and-imports). The independent checker reports E007 for a private function and E019 for an unknown imported function. See [module diagnostics](docs/guide.md#check-module-boundaries).

Stage zero supports enums with positional scalar payloads, equality and exhaustive matching, immutable [nested records and indexed trees](examples/tree.arn), [explicit interface dispatch](examples/interfaces.arn), typed functions, explicit returns, purity checking, direct tail recursion, a single-file formatter, one entry block, int, float, bool, immutable strings with automatic reference counting, [interpolation](examples/interpolation.arn) and [string.concat](examples/strings.arn), local bindings, checked arithmetic, comparisons, conditional and indefinite loops, branches and output. Use `./build/arnie emit-c examples/hello.arn` to inspect the translation.

Run `./build/arnie run examples/maps.arn` to resolve a symbol and traverse an updated string-keyed map in insertion order. Run `./build/arnie run examples/deletion.arn` to delete and reinsert a key.

Run `./build/arnie run examples/lists.arn` to append a token, iterate a slice and read the original list length.

Run `build/arnie run examples/listFork.arn` to keep a three-element list while extending a second copy. The [storage report](docs/guide.md#list-storage-counters) shows how many existing bytes the append copies.

Run `build/arnie run examples/FILE_SIZE/size.arn -- VERSION` to [count bytes in a file](docs/guide.md#count-the-bytes-read).

Run `build/arnie run examples/DECODE/label.arn` to [return a decoded label](docs/guide.md#return-a-decoded-label) through two calls.

Run `build/arnie run examples/MAP_OWNERS/map_owners.arn` to see how a [map snapshot](docs/guide.md#keep-a-map-snapshot) survives an update.

Run `./build/arnie run examples/growth.arn` to build 100,000 integers and keep a snapshot. See [list storage counters](docs/guide.md#list-storage-counters) to measure copies.

Run `build/arnie run examples/rounding.arn` to see a [decimal tie](examples/rounding.arn) and the smallest signed integer. Run `./build/arnie run examples/floats.arn` for binary64 arithmetic and checked conversion to an optional int. Integer arithmetic retains its overflow checks.

Build `./build/arnie build examples/arguments.arn -o build/arguments` and run `./build/arguments café`. See [arguments and byte files](docs/guide.md#arguments-and-byte-files) for checked I/O and process status.

Run `./build/arnie run examples/bytes.arn` to compare byte offsets with code-point counts. The [example](examples/bytes.arn) checks UTF-8 decoding and signed decimal parsing before reading either result.

To check [shared string lifetimes](examples/accounting.arn), compile emitted C with `-DARNIE_ARC_STATS`. The [guide](docs/guide.md#check-string-lifetimes) shows how to read allocation counts and distinguish [nested allocation sites](examples/nested.arn).

The [specification](docs/spec.md) and [EBNF](docs/grammar.ebnf) cover the wider language. See [current limits](docs/guide.md) and [compiler architecture](docs/architecture.md) before contributing.


## Development

Run `make self-check` in a full Git checkout to reproduce the [mixed compiler fixed point](docs/architecture.md#mixed-compiler-fixed-point). It builds from the frozen 0.22.1 bootstrap and runs the suite on stages 2 and 3. The C checker and emitter remain part of each stage.

Use `build/arnie emit-c examples/phase.arn --profile > build/phase.c` to [measure serial translation](docs/guide.md#profiling-a-translation) including imports. The [published samples](docs/self-profile.json) use the earlier declaration allocator. `make self-profile` still requires exact C output parity with the frozen bootstrap.

Follow [the test-first workflow](AGENTS.md). Run `make verify` with Python 3.9+ for regression tests, compiler checks, golden example output and documentation tests. Use `make sanitize` for a clean build with memory and undefined-behaviour instrumentation. The [Mac release checks](docs/mac-checks.md) replay the milestone test against the previous release.

[Roadmap and self-hosting](docs/roadmap.md)

[Performance and correctness](docs/performance.md) · Run `make bench` to measure the compiler and its output.

[Production roadmap](docs/production.md) · [Performance policy](docs/performance.md)

[Stream binary files](examples/stream.arn) in bounded chunks and check both closes. See [the copy walkthrough](docs/guide.md#streaming-a-file).
