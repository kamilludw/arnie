---
title: Version history
section: RELEASES
---
# Version history

[Download source releases](https://github.com/kludw/arnie/releases). Arnie is experimental. Minor releases may change syntax before 1.0. Patch releases are for compatible fixes.

## 0.24.0 · Self-hosted default candidate

**Blocked from release pending performance review.** The uppercase runners now accept interface parameters and results, including in unused functions. Run `build/arnie test examples/INTERFACE_CASES/meter.arn` and `build/arnie bench examples/INTERFACE_CASES/meter.arn --json` to [exercise dispatch](./guide.html#test-and-benchmark-an-interface). The legacy case runners and restricted scanner translation keep the earlier limit. The [paired measurements](./performance.html#interface-dispatch-in-tests-and-benchmarks) produced no timing warnings. Two of three release comparisons reached the memory review threshold.

The [file size measurements](./performance.html#file-sizes-and-resident-pages) show lower memory use on large regular files. Run `build/arnie run examples/FILE_SIZE/size.arn -- VERSION` to count the bytes read. Whole-file reads still need memory for all input. In three comparisons with v0.23.15, checking 4,000 bindings took 23–27% longer and the extra resident memory fell two or three pages short of 1 MiB. Four of 31 additional pairs reached the review threshold.

The [earlier checks](./performance.html#decoded-names-and-file-storage) produced no timing warnings in three runs against v0.23.15. All three crossed the [memory review threshold](./performance.html#memory-review-against-v02315). Check time also remains above that release. Returning owned results avoids extra reference updates, and whole-file reads now reuse their input storage. Run `build/arnie run examples/DECODE/label.arn` to print a [decoded label](./guide.html#return-a-decoded-label).

The uppercase emitter transfers an owned result directly to an immediate binding or replacement. Run `build/arnie run examples/MAP_OWNERS/map_owners.arn` to see both versions of a map. The [paired checks](./performance.html#temporary-ownership-in-generated-code) improved on four of five inputs. All three earlier v0.23.15 comparisons flagged `check_4000`, and peak memory remains elevated.

[Scanner measurements](./performance.html#scanner-work-and-list-capacity) separate validation, classification, buffer growth and residency. The [list storage example](./guide.html#list-storage-counters) reports 19 allocations or growths in the current compiler and 18 in the legacy compiler. Both preserve the same values and copy count.

[String comparison measurements](./performance.html#string-comparisons-and-process-memory) include isolated changes, release timings and linked compiler memory samples. Try the [byte sequence example](./guide.html#compare-byte-sequences) to check equality across an embedded zero.

[Declaration order measurements](./performance.html#constructor-labels-and-declaration-order) compare list storage, live keys, map index widths and constructor timings. Try the [constructor example](./guide.html#inspect-local-scope) to see how a field label and a parameter can share a spelling.

[Scope lifetime measurements](./performance.html#name-lifetimes-and-reference-lookahead) show which decoded names survive a branch. The checker now installs public I/O signatures only when a project contains possible I/O names. Try the [field access example](./guide.html#inspect-local-scope).

[Resolver measurements](./performance.html#resolver-token-reads-and-scope-storage) cover name decoding, shared scope depth and declaration indexing. Follow the [nested match example](./guide.html#inspect-local-scope) to trace an outer parameter through an empty scope.

[Token ranges and lookup costs](./performance.html#token-ranges-and-lookup-costs) measures compact spans, spelling and stream cleanup. Token offsets retain their full range. Try the [token example](./guide.html#inspect-source-tokens) and run `python3 -B tests/frontend_cost.py` after `make` to exercise wide spans and stream ownership.

[Identifier decoding and map probes](./performance.html#identifier-decoding-and-map-probes) compares serial, dispersed and colliding keys. The current runtime reuses an empty bucket for unique appends and preserves iteration order. The original runtime remains available with `--names=legacy`. Follow the [map example](./guide.html#maps-and-symbol-lookup) to count native probes.

[Expression ownership and body checking](./performance.html#expression-ownership-and-body-checking) measures repeated token reads and temporary ownership. Run `python3 -B tests/frontend_cost.py` after `make` for these checks and the [divisor exercise](./guide.html#check-a-divisor).

[Token capacity and interpolation](./performance.html#token-capacity-and-interpolation) measures the effect of reusing scan results and releasing completed files during expansion. Run `python3 -B tests/frontend_cost.py` after `make` for the allocation and diagnostic checks.

[Resolution storage and map probes](./performance.html#resolution-storage-and-map-probes) measures the cost of tracking reads across scopes. Run `python3 -B tests/frontend_cost.py` after `make` to check simultaneous live storage, map probes and unused declarations.

[Parser reads and cursor ownership](./performance.html#parser-reads-and-cursor-ownership) reports measurements for the new borrowed token stream. Run `python3 -B tests/frontend_cost.py` after `make` to check ownership counts, syntax dumps and six negative guide exercises.

[Project indexing and local storage](./performance.html#project-indexing-and-local-storage) reduced repeated token scans and peak memory on the binding workload. That comparison against v0.23.15 warned on checks at 1,000, 2,000 and 4,000 bindings. The [forward reference exercise](./guide.html#referring-to-later-declarations) now checks both successful name resolution and a missing uppercase type.

The earlier [expression and formatter measurements](./performance.html#expression-checking-and-formatter-io) show that formatting now clears the timing threshold. All four checker sizes still warn against v0.23.15. Both compiler roots again produce `--profile` reports with byte-identical C. The [profiling example](./guide.html#profiling-a-translation) includes commands for both roots.

[Token reads and interpolation](./performance.html#token-reads-and-interpolation) records paired checks, formatting, peak memory and four remaining timing warnings against v0.23.15. Run `python3 -B tests/frontend_cost.py` after `make` to check token reads, storage and nested diagnostic spans.

[Scanner and binding storage measurements](./performance.html#scanner-and-binding-storage) cover shared keyword indexing, deferred declarations and direct publication of checked scalars. [Body checking measurements](./performance.html#identifier-reuse-and-body-checking) compare retaining identifier slices with avoiding temporary strings for unguarded reads and short decimal literals. [Local probe measurements](./performance.html#local-probe-costs) show reduced allocation, elapsed time and peak check memory. Ordinary checks use native map keys. The `--stats` count describes its explicit bucket comparisons. [Read tracking and formatter measurements](./performance.html#project-resolution-and-formatting) show fewer allocations and lower median times in three paired comparisons. The four check sizes and formatting still trigger warnings against v0.23.15. Spelling checks now read original token ranges and revisit streams only after expansion. [Paired measurements](./performance.html#uppercase-name-validation) still flag checking and formatting against 0.23.15. The independent default now builds from the two reviewed uppercase translations. [Choose the project grammar](./guide.html#choose-the-project-grammar) with `build/arnie --names=legacy` for earlier sources. The command also works with `build/mixed`. The handwritten C fallback remains supported.

`make verify` builds both compiler families from source. The root runs the unchanged 0.24.0 regression, exercises the migrated examples and guide and validates the showcase. The historical Makefile, inputs and original discovery suite run in `build/compatibility`. The sanitizer build passes the same compiler flags into both trees and checks each executable for ASan and UBSan symbols. The following development notes describe the rehearsals leading to this change.

Run `python3 -B tools/rehearse.py` after `make` to [rehearse the uppercase default](./guide.html#rehearse-the-uppercase-default) without publishing a compiler. All 109 migrated programs ran without selectors and all 109 originals ran under explicit legacy mode. The 15 reviews resolved 16 declarations. All 109 repeat previews were empty. Both grammars preserved exact golden output and the line 3 overflow and division faults. The [collision example](./guide.html#resolve-naming-collisions) prints `user 18, account 24` in both modes. The normal default and handwritten fallback remain unchanged.

Run `python3 -B tools/rehearse.py --roots` to [exercise uppercase self-compilation](./guide.html#rebuild-the-uppercase-roots). The temporary selector now admits `rebuild-c`. Three linked stages and a compiler recovered from handwritten C reproduced the same 2,173,409-byte bundle and passed the unchanged 0.24.0 regression. Both altered seeds and both invalid roots failed as expected. The checked-in seeds retain the ordinary grammar.

Run `python3 -B tools/rehearse.py --offline` after `make` to [build the staged uppercase compiler offline](./guide.html#build-the-uppercase-compiler-offline). The disposable checkout extends the ordinary Makefile for explicit legacy selection and verifies the reviewed sources and both C translations. The seed and rebuilt compiler passed the unchanged milestone. The staged host now selects the twelve uppercase conformance cases even after export. The rehearsal also exercises the C fallback without seeds or an earlier build.

Run `PYTHONPATH=tests python3 -B -m unittest test_incremental test_rehearsal_offline` after `make` to [check incremental compiler builds](./guide.html#check-incremental-compiler-builds). Make now records the actual syntax directory spelling and includes the uppercase naming pass. Both grammars detect missing required modules. The offline snapshot pins the updated Makefile. No checked-in translation changed.

The [standalone scanner and mixed compiler](./guide.html#try-the-scanner-and-mixed-compiler) now build and relink in the uppercase offline rehearsal. An include guard prevents duplicate definitions of the directory spelling check. The staged mixed driver uses the 12 uppercase cases. Its legacy counterpart retains 11 cases. Run `PYTHONPATH=tests python3 -B -m unittest test_incremental test_rehearsal_offline` after `make` to exercise both paths.

The offline seed, rebuilt and mixed compilers now run `examples/namemode.arn` with `--names=legacy` and its uppercase counterpart without a selector. Both print `items 42` even after moving the executable. The rehearsal checks 11 legacy and 12 uppercase conformance cases, rejects unreviewed legacy modules and recovers both mixed compiler pairs without seeds. The installed defaults are unchanged.

Run `python3 -B tools/rehearse.py --history` after `make` to [replay the historical milestones](./guide.html#replay-the-historical-milestones) through explicit legacy launchers. The report includes all 89 expanded commands from the original `make test` target and all 62 unchanged milestone scripts. It records the compiler operands and each milestone digest. A missing command after a valid grammar selector now produces the selected compiler’s full usage message. Staged uppercase commands still reject legacy spelling, and the historical replay uses a separate legacy scanner, bootstrap and exported host.

Run `python3 -B tools/rehearse.py --discovery` after `make` to [inventory the discovery tests](./guide.html#inventory-the-discovery-tests). The staged legacy group includes relocation checks. Its native entry links directly to the reviewed legacy objects and works when copied alone. The ordinary discovery command remains unchanged.

Run `python3 -B tools/rehearse.py --guide --choices tools/guide-choices.json` after `make` to [rehearse the runnable guide](./guide.html#rehearse-the-runnable-guide). The temporary migration changes 84 of 87 programs. Thirteen explicit choices resolve 12 blocked programs. Every program must match the original output and formatting rules, and every repeat preview must be empty.

The [shared maths module rehearsal](./guide.html#check-the-shared-maths-module) covers the other five guide fences. Run `python3 -B tools/rehearse.py --guide --choices tools/guide-choices.json` to check four complete projects. They share the same module edits, keep their original filenames and reproduce the legacy outputs. Wrong-case imports fail before the two-step directory move.

Run `python3 -B tools/rehearse.py --assemble --choices tools/guide-choices.json` after `make` to [assemble the uppercase checkout](./guide.html#assemble-the-uppercase-checkout). The offline compiler runs the reviewed examples and guide against the staged naming rules before recovery and historical replay. This rehearsal leaves the checked-in grammar, compiler sources, seeds and fallback unchanged.

The benchmark now [generates inputs for each grammar](./guide.html#benchmark-both-grammars) independently. The ordinary defaults preserve 0.23.15 spellings. The staged candidate selects uppercase inputs. All three [paired measurements](./performance.html#benchmark-inputs-for-both-grammars) against 0.23.15 flagged checking and formatting costs. Native build and runtime stayed within the timing thresholds.

Run `make verify` to [verify discovery in isolated trees](./guide.html#run-isolated-discovery). The scheduler checks the complete inventory before and after execution. Three new cases exercise isolation, failure propagation and result accounting. The recovery review pins the updated Makefile. Release timeouts and individual test limits are unchanged.

Use `python3 -B tools/rehearse.py --assembled-discovery --choices tools/guide-choices.json` after `make` to [exercise discovery in the assembled checkout](./guide.html#discover-tests-in-the-assembled-checkout). The temporary specification now preserves all language sections. The runner compares discovery inventories across both grammars and reports the outer rehearsal cases separately. Normal defaults and release checks remain unchanged.

Run `python3 -B tests/candidate.py --plan` after `make` to [preflight the candidate checkout](./guide.html#verify-the-candidate-checkout). Omit `--plan` for the full root verification rehearsal. The temporary build keeps the numeric release version, qualifies the uppercase compiler identity and packages the compatibility inputs with the recovery kit. The working checkout retains its original default.

The [optional dual compiler](./guide.html#select-a-naming-convention) links both translated compiler pairs. Its default remains legacy. Run `python3 -B -m unittest discover -s tests -p test_dual_names.py` after `make` to reproduce all four C translations and test project selection, formatting, private access and error spans. The two versions of `namemode.arn` print `items 42`. Uppercase `build` and `explain` now separate cache entries and manifests by grammar. Follow the [shared cache example](./guide.html#share-a-cache-across-naming-modes) and run `python3 -B tests/dual_cache.py build/dual` to test both directions with identical C. The [standalone and recovered uppercase compilers](./guide.html#reuse-an-uppercase-build) now use the same qualified toolchain identity as dual uppercase mode. This fixes a legacy cache hit and accepted legacy manifest on `examples/hello.arn`. The separate handwritten uppercase compiler also isolates its cache. Run `PYTHONPATH=tests python3 -B -m unittest test_target_self test_target_c test_target_snapshot test_dual_names` to exercise both build orders and stripped recovery. Release defaults and the ordinary handwritten fallback are unchanged.

The dual compiler now [compares naming modes](./guide.html#compare-naming-modes) with independent selectors for both executables. Run `python3 -B tests/dual_parity.py build/dual` to exercise both grammars on the same path and detect one-byte changes to C and diagnostics. The uppercase candidate requires an explicit reference mode. The two versions of `comparegrammar.arn` print `total 42`.

The [uppercase conformance suite](./guide.html#check-the-uppercase-corpus) compares twelve cases on dual, standalone and recovered Arnie builds. Six reach native execution. The others cover diagnostics, including a legacy spelling rejected with E004. Both versions of `grammarcheck.arn` print `42`. Run `python3 -B tests/dual_conformance.py build/dual build/uppercase/arnie` after building both tools. The original eleven cases remain unchanged.

The two embedded comparison commands now run on the independent compiler. Run `build/arnie conformance` to compare eleven pinned cases. All agree. Project checking now reports invalid initializers before unused bindings. Run `make build/independent build/mixed` followed by `python3 tests/parity.py`. Both emitter pairs agreed byte for byte across 119 inputs including the [native comparison example](./guide.html#compare-native-programs). The resulting programs agreed on status and both output streams. Public `emit-c` now handles interface parameters and results. Run `python3 -B -m unittest discover -s tests -p test_emitter_compat.py` to check interface output and exact overflow and division faults. Raw parity still reports cross-emitter C differences. Run `make independent-check` to compare both frozen 0.23.14 translations, then require all three rebuilt compilers to reproduce the current seeds and agree on generated artifacts. Stages 2 and 3 matched on 210 artifacts including a 2,089,669-byte compiler bundle. Offline recovery and the frozen fallback drill passed. Keep using 0.23.15 while compatibility work continues.

A [read-only naming preview](./guide.html#preview-uppercase-names) reports where user declarations would collide under the proposed uppercase convention. Run `python3 tools/naming.py preview examples/naming.arn` or `python3 tools/naming.py check examples/interfaces.arn`. Both compiler paths still reject the proposed example with E004. The preview leaves the grammar, original fixtures, seeds and normal formatter unchanged. The scanner reports 28 colliding pairs and one reserved spelling by default. Review [explicit declaration choices](./guide.html#resolve-naming-collisions) and run `python3 tools/naming.py preview src/scanner.arn --choices tools/scanner-names.json` for a clean preview. Run `python3 tools/naming.py preview src/driver.arn --driver --members` for an explicit private preview with [member locations](./guide.html#inspect-member-references). A default switch remains blocked.

[Try the isolated uppercase compiler](./guide.html#try-the-uppercase-compiler) with `python3 tools/target.py -o build/target-arnie`. Run `build/target-arnie check tools/target/read_id.arn` and use `emit-c` to build the example. It prints `42`, as does the legacy example `build/arnie run examples/dispatchkind.arn`. [Check uppercase imports](./guide.html#check-uppercase-imports) with `build/target-arnie check tools/target/modules`. The directory version of `examples/dispatchmodule.arn` uses exact component spelling and a private helper. Both versions print `42`. The isolated compiler can translate both staged roots. Public checking still rejects private driver calls.

[Check private driver calls](./guide.html#check-private-driver-calls) with `build/target-arnie check-driver tools/target/driver_probe.arn`. Use `driver-c` for private C emission. Run `build/arnie run examples/driverboundary.arn` for a user function with the same spelling. It prints `42`. Run `python3 -B -m unittest discover -s tests -p test_target_driver.py` to link the staged roots and compare both regenerated C translations with the original seeds. The linked compiler still implements the existing grammar. Neither default compiler nor the seeds changed.

[Rebuild the uppercase compiler](./guide.html#rebuild-the-uppercase-compiler) with `python3 -B tools/target.py --self-host --choices tools/target/scanner-names.json -o build/uppercase`. This separate experiment applies the target grammar to the staged compiler itself. It reproduced 2,071,206 scanner C bytes and 77,842 driver C bytes from its own uppercase sources. Run `build/uppercase/arnie run tools/target/selfround.arn` to print `42`. The existing seed and fallback recovery paths still use the original spelling rules.

[Review example collisions](./guide.html#review-example-collisions) with `python3 tools/naming.py preview examples/declarations.arn --choices tools/example-choices/declarations.json`. Fourteen explicit review files cover fifteen declarations. The isolated formatter now keeps uppercase calls and subscripts adjacent. Run `build/arnie run examples/reviewed.arn` to print `42`. All 97 staged examples at that revision matched their expected output and formatted bytes, with an empty second preview for each. The existing `emit-c` limitation for interface parameters remains. The interface example runs through `run`.

[Recover the uppercase compiler](./guide.html#recover-the-uppercase-compiler) with `python3 -B tools/target_c.py --recover build/uppercase -o build/recovered-uppercase` using trusted staged source files. Omit `--recover build/uppercase` to build just the handwritten uppercase fallback. Run `build/arnie run examples/restore.arn` or use the recovered compiler with `tools/target/restore.arn` to print `42`. The seedless recovery test reproduced both staged C translations. A trusted uppercase source snapshot is still required for this recovery path. The normal fallback and both checked-in seeds stay unchanged.

[Follow two branches](./guide.html#follow-two-branches) with `build/arnie ir examples/diamonds.arn`. The verifier records each entry state once and compares later jumps against it. The [join measurement](./performance.html#verifier-joins) reports 12,276 copied map entries for 4,000 blocks, down from 16,040,272. The seed and opt-in source snapshot review reflect the verifier change.

[Check a divisor](./guide.html#check-a-divisor) with `build/arnie run examples/quotient.arn`. Immutable integer values now participate in E012 and E011 checks. Run `python3 -B -m unittest discover -s tests -p test_immutable_arithmetic.py` to compare diagnostics with the handwritten fallback. The seed and opt-in source snapshot review reflect the checker change.

[Inspect draft constant references](./guide.html#inspect-constant-references) with `python3 -B tools/naming.py check tools/target/constantlinks.arn --constants`. The opt-in Arnie resolver rejects calls to constants. Migration reports declaration links and blocks unproven member edits in initializers. Neither experiment implements constant evaluation. Both public and private C declarations fail explicitly. Run `python3 -B -m unittest discover -s tests -p test_target_constants.py` and export a new snapshot for the refreshed resolver and fallback review.

[Compare uppercase diagnostics](./guide.html#compare-uppercase-diagnostics) with `python3 -B -m unittest discover -s tests -p test_target_diagnostics.py`. Both opt-in paths report E004 over malformed identifiers, reserved phrases and unreadable discards. The handwritten path still lacks constant declaration semantics. Export a fresh reviewed snapshot for this revision. The parser and resolver changed, so the prior snapshot fails verification. Installed grammars and seeds are unchanged.

[Export and verify a source snapshot](./guide.html#export-and-verify-a-source-snapshot) with `python3 -B tools/target.py --snapshot --choices tools/target/scanner-names.json -o build/uppercase-sources` followed by `python3 -B tools/target_c.py --verify-snapshot build/uppercase-sources`. Two exports matched all twelve source files. The stripped recovery test regenerated both compiler translations using `--recover-snapshot`. Keep the trusted review and recovery tools separately. Run `build/arnie run examples/sourcecheck.arn` for a case-sensitive spelling comparison.

The checker now records which results depend on each error. Assigning an unrelated local no longer scans all live bindings. The [assignment measurements](./performance.html#assignment-and-checked-results) cover scalar and guarded workloads. The language rules are unchanged. Run `build/arnie run examples/guarded.arn` and `python3 -B -m unittest discover -s tests -p test_guard_work.py`.

The scanner reuses fixed spellings and the project checker avoids redundant identifier copies. Run `build/arnie run examples/prefixes.arn` and `python3 -B -m unittest discover -s tests -p test_scanner_storage.py`. [Scanner measurements](./performance.html#token-spellings-and-identifier-reads) show fewer allocations on both compiler and application sources. Checking and formatting still exceed the previous release's timing limits.

The verified C emitter now borrows read-only parameters and their projections when the caller keeps the argument alive. Self-tail calls retain their owning slots. Cache format 8 invalidates earlier C bodies. Run `build/arnie run examples/borrow.arn` and `python3 -B -m unittest discover -s tests -p test_parameter_lifetime.py`. See [parameter lifetime measurements](./performance.html#borrowed-parameters).

The independent checker now reports duplicate record fields and enum variants, validates constructor payloads and relates uncovered matches to variant declarations. It reuses completed layouts in shared record graphs, rejects ownership cycles and checks unsigned 64-bit layout overflow. Builtin diagnostics now cover unknown functions, argument types and direct byte printing. Run `build/arnie run examples/signal.arn` and `python3 -B -m unittest discover -s tests -p test_aggregate_diagnostics.py`. The shell regressions are `tests/records.sh`, `tests/enums.sh`, `tests/match.sh`, `tests/arc.sh` and `tests/bytes.sh`.

The default checks missing signature annotations, duplicate parameters, shadowed globals, void calls in value positions and map key types. It applies the 64 MiB compatibility budget to active local storage. The limit does not include the other tables charged by the bootstrap. Empty maps inherit the declared type through map updates. Run `sh tests/functions.sh`, `sh tests/storage.sh`, `sh tests/maps.sh` and `build/arnie run examples/roster.arn`.

The Arnie checker now rejects decimal overflow exactly at the binary64 rounding boundary. Generated C preserves signed zero without warnings for tiny decimal literals. Cache format 7 invalidates older translations. Constant negation of the minimum integer reports E011. Run `build/arnie run examples/rounding.arn`, `sh tests/floats.sh` and `python3 -B -m unittest discover -s tests -p test_literal_limits.py`.

The resolver now restores saved outer bindings on dedent. The checker skips flow joins when the parent has no optional values. Run `build/arnie run examples/siblings.arn` and see [sibling scope measurements](./performance.html#sibling-scopes) for the paired timings and remaining shared type map costs. Name visibility and probe accounting are unchanged.

Native emission now rejects missing entries before body resolution even when a public declaration permits standalone checking. Repeated reads reuse one marker per binding. See the [checker measurements](./performance.html#repeated-reads-and-scalar-bindings) for timings and remaining regressions. Run `python3 -B -m unittest discover -s tests -p test_checker_work.py` to check both behaviors.

Checking standalone files now validates local type names in fields and function signatures before resolving bodies. Missing entry diagnostics use the final physical line. Run `python3 -B -m unittest discover -s tests -p test_standalone_diagnostics.py` or follow the [forward reference example](./guide.html#referring-to-later-declarations).

Independent `check FILE --json` now renders version 2 project diagnostics in Arnie. Argument errors retain the original byte ranges across CRLF, Unicode and imported declarations. Malformed interpolations report positions in the surrounding file. Some declaration errors, messages and locations still differ. Run `sh tests/milestones/0.3.2.sh "$PWD/build/arnie"` and, with `build/mixed` available, `python3 -B -m unittest discover -s tests -p test_check_v2.py`. The historical driver comparison now passes its usage and JSON checks.

The independent checker now traces lost optional proofs to an assignment or loop and unsafe result reads to the error binding and producing call. Typed absence works in local initializers. Numeric compound assignments require a presence proof and invalidate it after the write. Run `build/arnie run examples/proofs.arn`, `sh tests/optional.sh` and `python3 -B -m unittest discover -s tests -p test_flow_sites.py` with both compilers built.

Direct recursive calls enclosed in parentheses can now return several results in constant stack space. The emitter gives tail transfers a restart label after initial parameter acquisition. Seed regeneration now takes two translations from 0.23.15. Project checks report E022 on a reachable function end, E023 on a redundant effect, and the declaration for a call with the wrong number of targets. Run `build/arnie run examples/tailpair.arn`, `sh tests/returns.sh` and `python3 -B tests/checker.py build/arnie`. Calls to other functions still need one target per result.

Usage now lists the independent compiler passes. The default supports `check FILE --stats` for project-wide name comparisons, dispatches and explicit branches. The resolver compares full names within each hash bucket, so probe counts may differ from 0.23.15. Run `build/arnie check examples/nestedmatch.arn --stats`, `sh tests/milestones/0.3.1.sh "$PWD/build/arnie"` and `sh tests/milestones/0.5.1.sh "$PWD/build/arnie"`. Both historical regressions pass. The dispatch harness in `tests/dispatch.py` now passes with the compact enum ABI.

The independent compiler now checks the entire project before writing `describe` and `context` reports. Run `build/arnie context examples/inventory.arn --module . --name Counter --bytes 256` and, with both compilers built, `python3 -B -m unittest discover -s tests -p test_inspection.py`. The byte bound covers output, while the checker still stores the full project.

The independent compiler now supports `explain FILE --cache DIR`, cached builds and forced rebuilds. A hit skips C body emission. Every build still checks the whole project and verifies its IR. Use a private directory for the source and generated C. Run `python3 -B -m unittest discover -s tests -p test_module_cache.py`, `sh tests/milestones/0.14.1.sh "$PWD/build/arnie"` and `sh tests/milestones/0.14.3.sh "$PWD/build/arnie"`. Both historical cache regressions pass. In one nine-round run of `python3 tests/cache_pair.py build/arnie build/arnie` during other verification on Darwin arm64, the warm build median was 37.81 ms with caching and 37.05 ms without it. This small graph showed no speedup.

The independent host accepts `--jobs N` on build and emit-c for limits of 1 through 32. Append `--stats` to a build with an explicit limit to report peak outstanding jobs. Each worker repeats full project verification before emitting assigned modules. Run `build/arnie build examples/workers.arn -o build/demo --jobs 4 --stats`, `sh tests/milestones/0.14.2.sh "$PWD/build/arnie"` and `python3 -B -m unittest discover -s tests -p test_module_jobs.py`. The tests observe worker creation and collection in an isolated host, compare diagnostics and C output, and exercise partial cache hits. Two and four workers were slower than serial emission on both [measured graphs](./performance.html#parallel-emission).

Independent builds now record and verify canonical manifests, including parallel builds with cached bodies. Verification checks the existing executable without relinking or running it. It requires Python 3 and the same compiler toolchain. Run `sh tests/milestones/0.22.1.sh "$PWD/build/arnie"`, `sh tests/manifest.sh "$PWD/build/arnie"` and `python3 -B -m unittest discover -s tests -p test_build_manifest.py`. The [build manifest example](./guide.html#build-manifests) shows a warm verification. Using the nine-round 0.22.1 measurement procedure on Darwin arm64 during verification, median builds of examples/manifest.arn took 37.24 ms without reporting and 107.39 ms with `--manifest`. Each program printed 24 and every recorded executable digest matched.

Independent layout reports and generated C now agree on compact tags, aligned payloads and one-byte boolean fields on macOS ARM64. The cache key changed to discard older emitted layouts. Run `build/arnie layout examples/flags.arn`, `sh tests/milestones/0.4.1.sh "$PWD/build/arnie"` and `python3 -B -m unittest discover -s tests -p test_enum_layout.py`. Both translated compilers share usage and identify the independent-only rebuild command. Run `python3 tests/driver_project_ir.py build/arnie` for the complete linked-driver comparison. The older enum suite still expects different wording for duplicate variants.

Independent module diagnostics now identify private functions, unused imports, duplicate declarations and cycles. `driver-c` prints source locations for private call errors while `driver-project-ir` retains compact spans. For imported modules, `check-arnie` and ordinary checking share a human diagnostic with the module name and byte offset. Flat arithmetic chains no longer consume a recursive level per operator during ordinary native compilation. Explicit IR lowering retains its depth bound. Run `build/arnie run examples/terms.arn`, `python3 tests/module_ir.py build/arnie`, `python3 tests/driver_ir.py build/arnie` and `python3 -B -m unittest discover -s tests -p test_project_diagnostics.py` with both compilers available.

Independent checking now diagnoses reserved binding targets, invalid input lines, missing delimiters and overflowing integer expressions at their original byte positions. Run `build/arnie run examples/bindings.arn` and `python3 -B -m unittest discover -s tests -p test_core_diagnostics.py` with both translated compilers built. The [local name example](./guide.html#choose-a-local-name) shows the 63-byte limit. Human and JSON diagnostics agree on missing suites and unused locals. The human report also names the unused binding. The core checks in `sh tests/check.sh` now reach both runtime arithmetic traps. The historical scripts that follow still block release.

The independent emitter now reports list storage counters for instrumented programs. The [shared append example](./guide.html#list-storage-counters) copies 24 bytes. Growing 100,000 integers then appending to a shared snapshot copies 800,000 bytes in 18 capacity changes. The counters exclude internal realloc moves. Existing generated body caches become cold once. Run `sh tests/milestones/0.10.1.sh "$PWD/build/arnie"`, `sh tests/lists.sh` and `python3 -B -m unittest discover -s tests -p test_list_storage.py` with both compilers built. Invalid slice endpoints and inconsistent elements now identify the offending source position.

Concrete record and enum method calls now use verified functions. The checker rejects missing, undeclared, ambiguous and mismatched methods and assignments to self. Run `build/arnie run examples/concrete.arn`, `sh tests/milestones/0.12.1.sh "$PWD/build/arnie"` and `python3 -B -m unittest discover -s tests -p test_concrete_methods.py`. See the [direct call example](./guide.html#call-a-concrete-method). The default now supports [interface values](./guide.html#call-a-method-through-an-interface) in `run`, `build`, `ir`, `ir-opt` and `emit-ir`. Run `python3 -B -m unittest discover -s tests -p 'test_interface_*.py'` for dispatch, verifier and ownership checks. Cache format 6 invalidates older bodies. The restricted `scanner-ir` and case runner contracts still reject interface-valued signatures.

The independent emitter gives allocating string and bytes calls named owners. Run `sh tests/milestones/0.8.1.sh "$PWD/build/arnie"` to verify the reference counts and the original source range of a deliberately retained object. The [nested example](./guide.html#check-string-lifetimes) exercises two allocation sites. Cache format 5 discards bodies generated before this change.

Serial `emit-c` and `driver-c` translations now accept `--profile`. The [profile example](./guide.html#profiling-a-translation) measures the translated runtime, whose allocation counts differ in scope from the compatibility compiler. Invalid formatter inputs now use the original source path and preserve related diagnostics. Run `sh tests/milestones/0.23.1.sh "$PWD/build/arnie"` and `python3 -B -m unittest discover -s tests -p test_translation_profile.py`. The independent profile is available even while `make self-profile` is blocked by scanner output differences.

Run `make seed-check` for the [offline rebuild and rollback](./guide.html#rebuild-the-default-from-the-seed), then `make sanitize` and `make verify` for the historical gates. Initial median clean builds rose from 4.50 to 8.95 seconds. Removing repeated copies of binding tables and lists reduced the 4,000-name check from 174.13 to 16.36 ms across two runs of the paired suite. The previous release took 3.39 ms in the second run. All five checker and formatting warnings remain. See the [measurements](./performance.html#self-hosted-default-candidate).

## 0.23.15 · Independent fixed point

Run `make independent-check` to rebuild from 0.23.14, compare successive translations and exercise offline recovery. The opt-in compiler adds `rebuild-c`. The source language and default mixed build stay compatible. The independent link still needs a POSIX C host, and verified lowering still excludes interface implementations. See the [rebuild instructions](./guide.html#rebuild-the-independent-compiler) and [measurements](./performance.html).

## 0.23.14 · Independent compiler build

Run `make independent` and `build/independent run examples/linked.arn` to compile with both translated roots and a separate POSIX host. The default compiler stays mixed. Source syntax is unchanged. The opt-in compiler uses the experimental project checker and verified IR, with [limits on interfaces and commands](./spec.html#independent-compiler). Run `python3 tests/independent.py build/arnie build/independent` for differential checks. See the [guide](./guide.html#build-the-independent-compiler) and [measurements](./performance.html).

## 0.23.13 · Driver translation

Run `make` and `python3 tests/driver_project_ir.py build/arnie` to regenerate both compiler units with the translated scanner and exercise the linked driver. The opt-in `driver-project-ir` command enables private calls during project checking and verified lowering. Shadowing a private name no longer makes a pure function effectful in check-driver. The scalar driver-ir command, source syntax and normal build remain compatible. See the [link instructions](./guide.html#translate-the-driver), [remaining limits](./architecture.html#remaining-compiler-work) and [measurements](./performance.html).

## 0.23.12 · Scanner translation

Run `make` and `python3 tests/scanner_ir.py build/arnie` to translate the scanner and its imports without linking the handwritten checker or emitter into the test host. The opt-in `scanner-ir` command uses the [experimental checker](./spec.html#experimental-project-check) and verified IR. Unary operators now apply to selected fields correctly. Source syntax, default builds and compiler identity are unchanged. See the [example](./guide.html#translate-the-scanner), [remaining limits](./architecture.html#remaining-compiler-work) and [measurements](./performance.html).

## 0.23.11 · Independent Arnie checker

Use `make` and `build/arnie check-arnie examples/independent.arn` for experimental project validation. The private `check-driver` variant enables the compiler host signatures. Existing commands and source syntax are unchanged. See the [example](./guide.html#check-a-project-in-arnie), [limitations](./spec.html#experimental-project-check) and [measurements](./performance.html). Run `python3 tests/project.py build/arnie` to compare the corpus and both compiler roots.

## 0.23.10 · Runtime library and tooling

Verified IR supports host I/O, scoped streams, float.fromInt and int.fromFloat. Experimental test-ir and bench-ir run selected root cases. Syntax and ordinary build, test and benchmark commands are unchanged. The C checker still validates inputs and the compiler roots remain outside the verified subset. Run `make` and `python3 tests/runtime_ir.py build/arnie`. See the [file example](./guide.html#read-a-file-through-verified-ir), [remaining compiler work](./architecture.html#remaining-compiler-work) and [measurements](./performance.html).

## 0.23.9 · Byte and string operations

Public IR supports the string and bytes library, int.parse and nested interpolation. Each interpolation builds one result. Syntax, default builds and the private driver path are unchanged. File IO still requires the native path. Run `make` and `python3 tests/strings_ir.py build/arnie` to compare output, allocations and failures. See the [byte example](./guide.html#inspect-a-utf-8-byte) and [measurements](./performance.html).

## 0.23.8 · Maps and lookup

Public IR commands now support string-keyed maps, optional lookup, insertion, deletion, length and ordered snapshot loops. Syntax and default builds are unchanged. Interpolation and nested map literals remain outside this subset. Run `make` and `python3 tests/maps_ir.py build/arnie` to compare growth and cleanup with native builds. See the [price example](./guide.html#look-up-a-price) and [measurements](./performance.html).

## 0.23.7 · Lists and iteration

Public IR commands now support list literals, length, append, index, slice and snapshot loops with one or two bindings. Maps and interpolation remain outside this path. Existing syntax and default builds are unchanged. Run `make` and `python3 tests/lists_ir.py build/arnie` to exercise growth, bounds and cleanup. See the [snapshot example](./guide.html#iterate-over-a-snapshot) and [measurements](./performance.html).

## 0.23.6 · Multiple results and errors

Run `make` and `sh tests/milestones/0.23.6.sh "$PWD/build/arnie"` to compile and execute a checked pair. Public IR commands now lower optional parameters, results, fields and locals, positional bindings and explicit discards. Collections remain unsupported. Syntax, private driver support and default builds are unchanged. See the [example](./guide.html#check-a-pair) and [measurements](./performance.html).

## 0.23.5 · Record and enum lowering

Run `make` and `sh tests/milestones/0.23.5.sh "$PWD/build/arnie"` to pass an imported record field into an enum and match its payload through verified IR and C. The experimental commands now handle nested records, scalar payloads, equality and exhaustive matches. Optional fields and collections remain outside this subset. The private driver-ir command rejects record and enum declarations before lowering. Source syntax and ordinary native builds are unchanged. See the [example](./guide.html#match-a-record-field) and [measurements](./performance.html).

## 0.23.4 · Module graphs in Arnie

Run `make` and `sh tests/milestones/0.23.4.sh "$PWD/build/arnie"` to compile and execute an imported scalar call through verified IR. The experimental ir, ir-opt and emit-ir commands accept file and directory roots with up to 128 files. Multi-file dumps include declaration spans. Existing single-file output, language syntax and native build defaults stay unchanged. Aggregates remain outside this subset. See the [module example](./guide.html#lower-imported-functions).

## 0.23.3 · Private driver calls

Run `make` and `sh tests/milestones/0.23.3.sh "$PWD/build/arnie"` to compile and link a private call through verified IR. The experimental `driver-ir FILE` accepts single-file scalar drivers. The existing private formatter and C path now recognize host names even without other I/O. Ordinary builds and syntax stay unchanged. See the [guide](./guide.html#check-private-driver-calls) and [measurements](./performance.html).

## 0.23.2 · Compiler component identity

Run `make`, then compare `build/arnie --build-info` and `build/bootstrap --build-info`. The new command reports the four component languages for each executable. It accepts no operands and leaves syntax and build defaults unchanged. It omits experimental passes and toolchain details. Run `python3 -B -m unittest discover -s tests -p test_identity.py` to check both builds and output failure.

## 0.23.1 · Self-build profiling

Run `make self-profile` in a full checkout to compare both compiler translations and two rejected inputs against the frozen bootstrap. Try `build/arnie emit-c examples/profile.arn --profile > build/profile.c`. Profiles cover serial translation and the declaration storage allocator. Syntax and default compiler selection remain unchanged. See [raw results and test costs](./performance.html).

## 0.23.0 · Mixed compiler fixed point

Run `make self-check` in a checkout containing the 0.22.1 commit. The generated driver can emit its own C. The default build and language remain compatible. Each stage retains the C host for checking and emission. Run `build/arnie run examples/fixed.arn` for a simple equality example. The paired 4,000-binding check medians were 3.3074 ms before and 3.2349 ms after, with no benchmark warnings. See [measurements and test costs](./performance.html).

## 0.22.1 · Reproducible build manifests

Run `build/arnie build examples/manifest.arn -o build/demo --manifest > build/demo.json` and repeat with `--verify-manifest build/demo.json` in place of the flag and redirection. These optional checks need Python 3 and a local cc with version and target queries. Existing builds and syntax remain compatible. Native executable hashes can differ across toolchains. See [measurements and test costs](./performance.html).

## 0.22.0 · Formatter and diagnostics parity

Run `build/arnie parity build/bootstrap examples/parity.arn src/scanner.arn` after make. Arnie now controls command sequencing, formats tokens and indentation, and renders version 2 source diagnostics. The C host still validates programs and emits native build inputs. Existing syntax and options remain compatible. The new comparison requires Python 3 and regular files. The frozen compiler subset includes private driver calls. Run `python3 tests/parity.py` for the example and diagnostic comparisons. In three paired runs against 0.21.0 the 4,000-binding formatter median increased by 0.97 to 1.65 ms. One run triggered a timing warning. See [measurements and test costs](./performance.html).

## 0.21.0 · Native driver in Arnie

Run `build/arnie run examples/driver.arn -- "Ada Lovelace"` to print Hello, Ada Lovelace! Existing invocations still work. Use the new delimiter before any program arguments. Arnie orchestrates check, emit-c, build and run. They retain the bootstrap checker and emitter and require a POSIX host with cc for native compilation. Reproduce process failures and cleanup checks with `python3 tests/driver.py build/arnie`. See [paired measurements and test costs](./performance.html) for the comparison with 0.20.1.

## 0.20.1 · Generated C quality

Run `build/arnie emit-ir examples/direct.arn` to see a scalar print read its slot directly. The emitter selects runtime helpers from verified operations. Syntax, default builds and the single-file scalar limit are unchanged. Run `python3 tests/quality.py /path/to/0.20.0/arnie build/arnie` for five paired comparisons with handwritten C at -O0 and -O2. Records use emit-c. See [measurements](./performance.html) for results and test costs.

## 0.20.0 · C emitter in Arnie

Run `build/arnie emit-ir examples/emitter.arn > build/message.c` and `cc -std=c17 -O2 build/message.c -o build/message`. The executable prints gogo and 4. The new command accepts verified single-file scalar programs. Projects and aggregates still require the bootstrap. Source syntax and default native builds are unchanged. Run `python3 tests/emitter.py build/arnie /path/to/0.19.1/arnie` to compare runtime and diagnostic behavior. See [measurements](./performance.html) for the paired benchmark and test costs.

## 0.19.1 · Verified IR optimisation

Compare `build/arnie ir examples/optimized.arn` with `build/arnie ir-opt examples/optimized.arn`. Both accept the same single-file scalar subset. The second removes discarded pure trees and redundant managed self-assignment within a block, then verifies the result. Source syntax, native builds and the original dump are unchanged. Run `sh tests/milestones/0.19.1.sh "$PWD/build/arnie"` for the checked overflow and reference counts. See [measurements](./performance.html) for test costs and limits.

## 0.19.0 · Typed IR and ownership in Arnie

Run `build/arnie ir examples/ownership.arn` to see the early return retain its result before cleanup and the tail jump stage both parameters before swapping them. The experimental dump supports one file of scalar functions. Existing syntax and native builds are unchanged. Run `sh tests/milestones/0.19.0.sh "$PWD/build/arnie"` and `python3 tests/ir.py build/arnie` to reproduce the checks. The nine-round paired benchmark reported no timing warnings. The compiler grew to 500,856 bytes on Darwin arm64. See [measurements](./performance.html) and [limits](./spec.html).

## 0.18.1 · Differential compiler conformance

Run `build/arnie conformance` to compare the bootstrap checker with the Arnie pass on seven curated programs and four generated ones. Save stdout to retain full failing inputs and seeds. The default formatter and runtime comparisons exercise shared bootstrap code. Syntax and existing commands are unchanged. Reproduce the status mismatch test with `sh tests/milestones/0.18.1.sh "$PWD/build/arnie"` and the other comparisons with `python3 tests/conformance.py build/arnie`. See [measurements](./performance.html) for paired timings and limits.

## 0.18.0 · Type and effect checks in Arnie

Run `build/arnie typecheck examples/checked.arn` to try the single-file comparison pass. Moving the print after the branch exposes a guarded result and reports E010. Existing syntax, check and native builds are unchanged. The experimental pass covers scalar calls, effects, branch facts, returns and enum matches. It lacks full module, built-in, collection and member semantics. See the [comparison limits](./spec.html) before interpreting a successful check.

Reproduce with `sh tests/milestones/0.18.0.sh "$PWD/build/arnie"` and `python3 tests/checker.py build/arnie`. All 39 focused comparisons agreed. The Arnie pass rejected 14 of 40 valid examples. Checking examples/returns.arn with typecheck took a median 1.7707 ms on Darwin arm64. See [measurements](./performance.html) for the paired benchmark.

## 0.17.0 · Name resolution in Arnie

Run `build/arnie resolve examples/resolution.arn` to follow forward and recursive calls to their definitions. The new command indexes imports, signatures, parameters and lexical bindings. Existing syntax, check and build are unchanged. A graph can contain 128 files. The resolver leaves inferred types and receiver members to later checks. Run `sh tests/milestones/0.17.0.sh "$PWD/build/arnie"` and `python3 tests/resolve.py build/arnie` to reproduce the name checks. Resolving src/scanner.arn took a median 4.742 ms across nine measured runs on Darwin arm64. See [performance](./performance.html) for reproduction details.

## 0.16.1 · Parser recovery at scale

The parse command keeps the first syntax diagnostic, skips damaged declarations with their suites and stops after 16 diagnostics per file. Later messages and partial trees can change. The grammar and bootstrap checker are unchanged. Scanning still stores the entire token list. Run `sh tests/milestones/0.16.1.sh "$PWD/build/arnie"` and `python3 tests/parser.py build/arnie` for offset, depth and stress checks. See [performance](./performance.html) for measurements.

## 0.16.0 · Parser in Arnie

Run `build/arnie parse examples/precedence.arn` to inspect indexed syntax nodes with original byte spans. Existing commands and language syntax are unchanged. Parsing covers one file, retains whole string literals and limits suite depth to 128 and recursive expression depth to 256. Discard partial trees on error. Run `python3 tests/parser.py build/arnie` to check deterministic dumps and recovery. On macOS arm64 the median time to dump src/scanner.arn was 2.41 ms across nine runs. See [performance](./performance.html) for reproduction commands and paired compiler measurements.

## 0.15.0 · Lexer in Arnie

Run `build/arnie tokens examples/tokens.arn` to view UTF-8 byte spans for phrases, literals, trivia and layout. Existing syntax and the C17 bootstrap checker are unchanged. The scanner reads a whole file, limits delimiter and string nesting to 128 each and leaves expression validation to the parser. Run `python3 tests/scanner.py build/arnie` to check the vocabulary and self-scan. On macOS arm64, scanning src/scanner.arn with the standalone executable took a median 2.691 ms (3.70 MiB/s) over nine runs. Peak RSS was 1,671,168 bytes in a separate run. See [performance](./performance.html) for commands and paired compiler measurements.

## 0.14.3 · API and project context

Run `build/arnie describe examples/context.arn` for public declarations or `build/arnie context examples/modules.arn --name twice` to search the whole project. JSON version 1 includes visibility, effects and checked errors. Existing commands and syntax are unchanged. The optional byte limit starts at 64 and bounds output only. Run `sh tests/milestones/0.14.3.sh "$PWD/build/arnie"` to replay the project edit and budget checks.

## 0.14.2 · Bounded parallel builds

Append `--jobs 2` to build or emit-c to compile module bodies concurrently. Existing commands stay serial. Choose 1 through 32 workers. Module-local temporary numbering can change generated C relative to 0.14.1. Each worker needs additional memory and temporary storage.

Run `make sanitize`, `make verify`, `make bench BASELINE=/absolute/path/to/0.14.1/arnie`, `python3 tests/jobs_pair.py /absolute/path/to/0.14.1/arnie build/arnie` and `python3 tools/release.py --gate`. See [measurements and limits](./performance.html).

## 0.14.1 · Incremental module cache

Build with `--cache DIR` to reuse checked module bodies or `--rebuild DIR` to refresh them. Inspect the plan with `./build/arnie explain examples/cached.arn --cache build/cache`. Existing commands remain clean. Use only a private trusted directory. Global declarations and native compilation still run on every build.

Reproduce with `make sanitize`, `make verify`, `make bench BASELINE=/absolute/path/to/0.14.0/arnie`, `python3 tests/cache_pair.py /absolute/path/to/0.14.0/arnie build/arnie` and `python3 tools/release.py --gate`. See [measurements and limits](./performance.html).

## 0.14.0 · Modules and imports

Build one entry with explicit directory imports. Document exports with a nonempty ## comment above TURN IT ON. Existing file operands still select a single root file. A directory selects all regular .arn siblings. Imports resolve from the root, with a limit of 128 files per build. Runtime traps use compilation-wide line numbers.

Run `./build/arnie run examples/modules.arn` for 42. On Darwin arm64 this three-file build took a median 39.0104 ms over nine runs after warmup. The paired single-file benchmark reported no warnings. Sanitizer and verification took 27.19 s and 20.31 s.

Reproduce with `make sanitize`, `make verify`, `make bench BASELINE=/absolute/path/to/0.13.1/arnie` and `python3 tools/release.py --gate`. See [measurements and limits](./performance.html).

## 0.13.1 · Buffered file streams

Read and write binary files in chunks and check ioClose before reporting success. Existing whole-file calls and IoError variants are unchanged. Stream handles expire on function return. Writers truncate on open and failures can leave partial output.

Run `sh tests/io.sh`, `make sanitize`, `make verify`, `make bench BASELINE=/absolute/path/to/0.13.0/arnie` and `python3 tools/release.py --gate`. See [copy measurements and test costs](./performance.html).

## 0.13.0 · File and command-line I/O

Native programs can read UTF-8 arguments, copy binary files, write both output streams and select an exit status. Rename existing types called IoError. Existing functions take precedence over host calls. Reads buffer the whole file and writes can partially replace a destination.

On Darwin arm64 a warm-cache 1 MiB copy took a median 1.8520 ms over nine runs including startup. The paired benchmark raised no timing warnings. Sanitizer and verification runs took 39.08 s and 19.39 s.

Run `sh tests/io.sh`, `make sanitize`, `make verify`, `make bench BASELINE=/absolute/path/to/0.12.1/arnie` and `python3 tools/release.py --gate`. See [paired measurements and suite costs](./performance.html).

## 0.12.1 · Explicit interface dispatch

Existing programs remain compatible. TRUST ME declares a contract and YOU ARE JOHN CONNOR implements it for a record or enum. Concrete calls resolve statically. Interface values use tagged copies and cannot be fields, optionals or collection elements. Methods support one result or void.

Run `./build/arnie run examples/interfaces.arn`, `sh tests/interfaces.sh`, `make sanitize`, `make verify` and `python3 tools/release.py --gate`. See [paired timings and suite costs](./performance.html).

## 0.12.0 · Nested data and compiler records

Existing programs remain compatible. Records now accept parameter types, including later records, enums, lists, maps and optionals. Recursive ownership is rejected. Use checked list indices for trees and guard named optional projections. Large by-value layouts remain subject to host limits.

Run `./build/arnie run examples/tree.arn`, `sh tests/records.sh`, `make sanitize`, `make verify` and `python3 tools/release.py --gate`. The 4,096-node return and copy test ended with zero live ARC bytes. See [paired timings and suite costs](./performance.html).

## 0.11.1 · Map growth and deletion

Existing programs remain compatible. `map.delete` preserves the order of surviving entries and leaves aliases intact. Reinsertion appends. Removing a present key rebuilds the remaining entries and retains table capacity until the last entry is removed. Generated C supports optional growth and probe counters.

Run `sh tests/milestones/0.11.1.sh "$PWD/build/arnie"`, `python3 tests/map_cycles.py build/arnie`, `make sanitize`, `make verify` and `python3 tools/release.py --gate`. See [measurements](./performance.html) for samples and limitations.

## 0.11.0 · Maps and symbol lookup

Existing programs remain compatible. String-keyed maps hold one scalar or record type. Lookup returns an optional, including the newly supported optional record. Updating an existing key copies the entries and preserves their order. Deletion and nested collections remain unsupported.

Run `sh tests/milestones/0.11.0.sh "$PWD/build/arnie"`, `sh tests/maps.sh`, `make sanitize`, `make verify` and `python3 tools/release.py --gate`. The generated C test checked 1,000 lookups under sanitizers and ended with zero live strings. The paired 4,000-binding check median rose from 3.0738 to 3.1732 ms with no warnings. See [measurements](./performance.html) for costs and limits.

## 0.10.1 · Unique list storage reuse

Existing source remains compatible. Growing an unshared list can reuse its element storage. Shared appends now copy the visible prefix even with spare capacity. Compile generated C with `-DARNIE_LIST_STATS` to count explicit copies and capacity changes. The counters exclude allocator moves.

Run `sh tests/milestones/0.10.1.sh "$PWD/build/arnie"`, `sh tests/lists.sh`, `make sanitize`, `make verify` and `python3 tools/release.py --gate`. See [measurements](./performance.html) for paired runs and limits.

## 0.10.0 · Lists and iteration

Existing source remains compatible. Build homogeneous lists of scalars, records or enums, append without changing old values and iterate a snapshot with one or two names. Slices copy and exclude the upper bound. Invalid indices trap. Nested lists and user generics are unsupported.

On Darwin arm64 the paired 4,000-binding check median changed from 3.1431 to 3.2655 ms without timing warnings. Both compilers emitted 8,204 C bytes on the integer workload. Sanitized list checks cover 20,000 string appends and 100,000 tail calls. See [measurements](./performance.html) for details.

Run `sh tests/milestones/0.10.0.sh "$PWD/build/arnie"`, `sh tests/lists.sh`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.9.1/arnie`.

## 0.9.1 · Checked binary64 arithmetic

Existing programs remain compatible. Use decimal float literals, arithmetic and explicit conversions. An invalid float-to-int conversion returns NO CHANCE. Integer overflow checks remain in force. Float literals omit exponents and remainder requires integers.

Run `sh tests/milestones/0.9.1.sh "$PWD/build/arnie"`, `sh tests/floats.sh`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.9.0/arnie`. See [measurements](./performance.html) for samples and limits.

## 0.9.0 · Bytes and UTF-8

Existing source remains compatible. Encode text, index and slice immutable bytes, check decoded text and parse signed decimal integers. Embedded zeros survive printing and interpolation. Slices copy, invalid bounds stop execution and malformed UTF-8 yields NO CHANCE. The private ARC header now stores a length.

On Darwin arm64 the paired 4,000-binding median went from 3.0939 to 3.1450 ms without timing warnings. The integer workload grew from 4,051 to 7,241 generated C bytes. See [measurements](./performance.html) for samples and limits.

Run `sh tests/milestones/0.9.0.sh "$PWD/build/arnie"`, `sh tests/bytes.sh`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.8.2/arnie`.

## 0.8.2 · String interpolation

Embed string, int and bool expressions in braces. Existing literals and escaped braces remain compatible. Parts run in source order and share one checked result allocation. Interpolation is single-line and excludes test and benchmark names. See [performance](./performance.html) for allocation and copy counts.

Run `sh tests/milestones/0.8.2.sh "$PWD/build/arnie"`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.8.1/arnie`.

## 0.8.1 · ARC accounting and lifetime checks

Compile emitted C with `-DARNIE_ARC_STATS` to report heap string traffic and locate survivors by allocation range. Existing Arnie programs remain compatible. Reports require normal entry completion and increase header size. See [performance](./performance.html) for paired samples.

Run `sh tests/milestones/0.8.1.sh "$PWD/build/arnie"`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.8.0/arnie`.

## 0.8.0 · Owned strings and automatic reference counting

Use `string.concat` to join two strings without changing either input. Existing source remains compatible. Generated C uses private string headers. Each join copies both inputs and allocation failure aborts. Three instrumented runs made 3,003 allocations with zero live after each run. See [performance](./performance.html) for paired results.

Run `./build/arnie run examples/strings.arn`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.7.3/arnie`.

## 0.7.3 · Native benchmarking

Use `LET'S KICK SOME ICE` to time pure blocks returning integer checksums. Existing entry and test behavior is unchanged. Measurements use fixed batches with no timeout. See [performance](./performance.html) for samples and limitations.

Run `./build/arnie bench examples/benchmark.arn --json`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.7.2/arnie`.

## 0.7.2 · Native test and assertion runner

Declare named tests with `COME OVER AND FIND OUT` and check boolean expressions with `NO FEAR`. Each test runs in a separate process. Existing programs retain their entry behavior. Test-only files can omit the entry. The runner has no timeout or filesystem sandbox.

Run `./build/arnie test examples/testing.arn --json`, `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.7.1/arnie`.

## 0.7.1 · Checked error provenance

An unsafe result read now identifies its guarding error and producing call. JSON v2 clients should accept two related locations in that order. E020 on an unchecked or illegally discarded error relates the producing call. Syntax and positional discard rules are unchanged. Call spans share the 64 MiB declaration budget.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate`, `./build/arnie run examples/provenance.arn` and `make bench BASELINE=/path/to/0.7.0/arnie`.

## 0.7.0 · Multiple results and checked error pairs

Existing single-result signatures remain valid. Return two or more typed values in order and bind every position explicitly. A final optional enum guards all preceding results. Check the original error before reading them or return the error. Discarding every position is valid. Lists share the 64 MiB declaration budget and cannot be stored as tuples.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate`, `./build/arnie run examples/returns.arn` and `make bench BASELINE=/path/to/0.6.1/arnie`.

## 0.6.1 · Optional flow diagnostics

E010 now identifies an assignment or loop that cleared a presence check on one continuing path. JSON v2 keeps the same shape. A related span may point to the invalidation instead of a declaration. Syntax and accepted flow rules are unchanged. Source locations and larger snapshots consume part of the existing 64 MiB budget.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate`, `./build/arnie run examples/flow.arn` and `make bench BASELINE=/path/to/0.6.0/arnie`. See [performance](https://kludw.github.io/arnie/performance.html) for the 1,000-branch check.

## 0.6.0 · Optional values

Existing programs retain their syntax. Local annotations and function signatures accept optional scalars and enums. Compare with NO CHANCE before a read. Reassignment invalidates a guard. Nested optionals, optional fields and optional payloads remain unsupported. Branch snapshots share the 64 MiB declaration budget.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate`, `./build/arnie run examples/optional.arn` and `make bench BASELINE=/path/to/0.5.1/arnie`.

## 0.5.1 · Single match dispatch

Each exhaustive enum match now uses one C switch. Syntax, evaluation order and the shared 64 MiB declaration limit are unchanged. Consumers of `check --stats` should accept two additional integer fields, `match_dispatches` and `match_branches`. They count static sites and arms, independent of execution frequency. Native code selection still depends on the host C compiler.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate`, `make bench BASELINE=/path/to/previous/arnie` and `python3 tests/dispatch.py /path/to/previous/arnie build/arnie` with 0.5.0 as the reference.

## 0.5.0 · Exhaustive matching

Use `HOW DO I LOOK` to select an enum variant once and bind or discard its scalar payloads. Existing programs remain valid. Every match requires one arm per variant, so adding a variant requires updating its matches. Coverage tables share the 64 MiB declaration budget. Guards, wildcard arms and nested patterns remain unsupported.

Run `make sanitize`, `make verify`, `./build/arnie run examples/match.arn`, `python3 tools/release.py --gate` and `make bench BASELINE=/absolute/path/to/0.4.1/arnie`.

## 0.4.1 · Compact variant layout

Inspect enum storage with `./build/arnie layout examples/layout.arn`. Unit-only enums omit the payload union. Other variants share space with compact boolean fields. Source syntax and equality are unchanged. The private C representation depends on the host. Layout overflow reports E008 and declarations retain the shared 64 MiB limit.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/absolute/path/to/0.4.0/arnie`.

## 0.4.0 · Enums with payloads

Declare nominal enums with `WHAT THE HELL ARE YOU` and compare values with `==` or `!=`. Existing record syntax is unchanged. Enum names share the record namespace. Payloads support int, bool and string within the shared 64 MiB declaration budget. Pattern matching and direct output remain unavailable.

Run `make sanitize`, `make verify`, `./build/arnie run examples/enums.arn`, `python3 tools/release.py --gate` and `make bench BASELINE=/absolute/path/to/0.3.4/arnie`.

## 0.3.4 · Formatter preview from standard input

Run `./build/arnie fmt - --stdout < examples/preview.arn` to preview a stream. Preview now reserves `-` for stdin. Use `./-` for a literal file. The formatter validates without generating C and still needs temporary storage for the candidate. Language syntax and file replacement rules are unchanged.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate` before tagging and `make bench BASELINE=/absolute/path/to/0.3.3/arnie`. See [preview measurements](https://kludw.github.io/arnie/performance.html).

## 0.3.3 · Scalable declaration storage

Functions, records, fields, parameters and locals now share a 64 MiB storage budget with lookup indexes and call data. Programs beyond the old count limits can compile without syntax changes. Tools matching the old count diagnostics should handle E008 with `declaration storage exhausted`. Physical line and nesting limits still apply.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate` before tagging and `make bench BASELINE=/absolute/path/to/0.3.2/arnie`. See [measurements](https://kludw.github.io/arnie/performance.html) for large inputs.

## 0.3.2 · Deterministic diagnostics and source spans

The checker keeps the existing JSON keys and uses version 2 for success and failure. Clients that check the version or match whole text diagnostics must account for the new version, more precise positions and optional notes. The first error can include a declaration location, type details and a suggestion. Some syntax errors have zero-width ranges. Language syntax and evaluation are unchanged.

Run `make sanitize`, `make verify`, `python3 tools/release.py --gate` before tagging and `make bench BASELINE=/absolute/path/to/0.3.1/arnie`. See the [diagnostic example](https://kludw.github.io/arnie/guide.html#diagnostics) and [measurements](https://kludw.github.io/arnie/performance.html).

## 0.3.1 · Indexed locals and emission-free checks

Local lookup now uses a scoped index. Checking skips C generation and temporary output files. Source syntax, diagnostic order, the 4,096 active binding limit and existing JSON diagnostics are unchanged. Use `./build/arnie check examples/scopes.arn --stats` for counters on successful checks.

Run `make verify`, `python3 tools/release.py --gate` before tagging and `make bench BASELINE=/absolute/path/to/0.3.0/arnie`. See [performance evidence](https://kludw.github.io/arnie/performance.html) for samples and limits.

## 0.3.0 · Immutable structs

Arnie now targets macOS ARM64 only. Declare records with `WHAT'S IN THIS`, construct them with named fields in any order and read fields with a dot. Functions accept and return records by value. Existing scalar programs keep their behavior. The bootstrap allows 512 records with up to 64 int, bool or string fields each. Field mutation, nested records, methods and whole-record comparisons or output are unsupported.

Run `make verify` and `./build/arnie run examples/records.arn`. Replay the round-trip regression against 0.2.0 with `python3 tools/release.py --gate` on the candidate commit before tagging.

## 0.2.0 · Functions and formatting

Typed single-result functions, explicit returns, effect checking, direct tail recursion and a single-file formatter. Try `make && ./build/arnie run examples/functions.arn`. The formatter checks the entire program before replacing a file. Multiple results and user-defined types remain unavailable.

This historical release predates the test-first policy. Its original tests passed on Linux x86-64, Linux ARM64 and a local ARM64 Mac.

## 0.1.0 · Native bootstrap

First C17 bootstrap. Build, run, check and emit C for a single entry block. Includes checked integer operations, booleans, strings, branches and loops. Try `make && ./build/arnie run examples/countdown.arn`. Functions are absent in this version.

This historical release predates the test-first policy. Its original tests passed on Linux x86-64, Linux ARM64 and a local ARM64 Mac.
