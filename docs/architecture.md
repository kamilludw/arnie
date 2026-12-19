---
title: Compiler architecture
section: INTERNALS
---
# Compiler architecture

The bootstrap is a host-native C17 program. It validates the root and its imports and emits one C17 translation unit for a local C compiler. The front end owns language semantics. The host compiler handles machine code and linking.

## Seed and rebuild

Make checks the canonical seed manifest before compiling the two C files. The hashes detect accidental edits. Verify the revision independently when establishing trust. The seed executable translates the current Arnie roots into build/stage. The final executable repeats the translation and checks those bytes. The uppercase scanner and driver use `src/scanner.arn`, `src/driver.arn` and `src/SYNTAX`. The second pair of generated objects uses separate host symbols and the original grammar. Both links use the selector in `src/offline_selector.h`. A missing selector dispatches to the uppercase entry point. A leading `--names=legacy` dispatches to the older one. Selection happens once before any source is read. Public compilation never retries an invalid program in another grammar.

The reviewed generator and overlays come from `6bec71e498aca8f26ed04910071f04a456c07f9f`. The [reproduction steps](./guide.html#rebuild-the-default-from-the-seed) compare both generated units. The generator identity is pinned separately from the current release number. The historical manifest in `seed/legacy` records its generator and source revisions. Recovery uses `make fallback` for the uppercase C bootstrap or `make build/mixed` for a mixed driver built without either seed.

`make compatibility` reconstructs a separate historical source tree from `tools/legacy`, `tools/fixtures`, the original seed pair and the current test files. Builds never import existing executable artifacts from the working tree. The root runs the migrated guide and examples, while the reconstructed tree runs the complete original test recipes and discovery. Sanitizer flags pass into the recursive builds. Standalone executables have one grammar each. Use the corresponding tree for historical tools and migration rehearsals described below.

## Scanner and binding storage

Each scanner command builds an index of the fixed vocabulary, sorted by initial byte. Neighboring offsets delimit candidates for one letter. The scanner checks each candidate from the second byte because the index establishes its initial. It still checks the boundary after every match. The newline handler reuses the spaces it examines before a possible continuation dot, retaining separate byte spans for newlines and indentation. It classifies the six bracket bytes directly and keeps their source positions on the nesting stack. The same immutable lists serve imported files and recursive interpolation scans.

A significant token occupies 16 bytes on ARM64. It retains a shared kind string and packs a nonnegative start below 2³¹ and an exclusive end below 2³² into one integer. Division and remainder by 2³² recover the offsets. Wider tokens keep `-1 - start` in the integer and prefix the kind with the decimal end and a colon. Both endpoints still cover the full nonnegative signed 64-bit range. The first colon terminates the number, so punctuation remains unambiguous. The lexer and syntax module project ordinary tokens locally. Wide projections use the shared syntax helpers.

The spelling pass retains the previous kind as it iterates. It reuses the current token for interpolation checks and consults the declaration context only if the spelling would require a library exception.

The parser borrows each file’s token list separately from its cursor. The caller keeps the list alive through parsing and recovery. The cursor stops at the final EOF slot. Suite members reuse the token kind that selected them. Recovery runs on a failed member, and only syntax dumps compute postorder node indices and byte ranges.

The resolver carries the previous token kind across a line. It visits leading names so calls and assignments still resolve, and reuses the current token’s full source range to decode a name. A declaration needs a lookahead for its type separator only when producing a listing. After a reference, the resolver consumes a following delimiter or operator directly. It closes the target list on `=`, `)` or `in`, stops at a line ending or EOF and leaves a following name for its own lookup. A module reference still requires export and call checks before resolution resumes after the member.

The scope map owns local names and the declaration list stores full-width token indices. The active frame records the shared lexical depth, with −1 for an empty stack. Only nonempty frames need saving. Parameters, loop variables and match bindings enter the upcoming suite. The resolver checks pending targets after resolving their initializer and restores the enclosing frame when indentation falls below the active depth.

Declaration indexing handles names and single-byte tags first, including optional markers and the first arithmetic operator in each body. Other tags shorter than `INDENT` cannot be declaration markers. This comparison uses the token kind’s length, independent of the source spelling.

The scanner checks for NUL and line length on each physical input. The first non-ASCII byte triggers whole-file UTF-8 validation. Invalid files still get line-specific checks. Interpolation delimiters are ASCII, so the resulting slices already have valid character boundaries.

While scanning each file the scanner records whether a string contains an unescaped opening brace. Files without interpolation reuse the original token list. Embedded expressions with no pending indentation omit synthetic line and file terminators. Each physical stream still ends in EOF. It shifts simple interpolation fragments into the output list once. A nested quotation triggers recursive expansion with the original byte offset. This preserves diagnostic coordinates through nested strings and CRLF line endings.

The resolver holds the first pending binding directly and allocates a list for subsequent targets. It publishes all targets in declaration order after resolving the complete initializer. The checker returns an unannotated primitive scalar type to the enclosing block for direct insertion. It still records mutability and folded integers. Annotated, optional and multiple results continue through the general additions map.

After expansion, checked units own their source bytes and either the original or the expanded token list. Once at least half the remaining files have been processed, the scanner keeps just the unprocessed suffix of the file list. Each slice copies at most as many file records as it drops. Token arrays remain shared until the last owner releases them. Both streams can be live during expansion, and the final original file list is released before body checking.

The runtime dependency scan marks each function whose call instructions produce a fresh `__handle` result. Only those frames save the stream serial and clean up at every return or tail restart. A method reached through an interface follows the same ownership rule. Explicit closes continue to report errors. Callers keep their earlier streams unless a callee explicitly closes them.

The formatter renders into a private temporary stream. Only the active driver writes it, so output uses `putc_unlocked`. The independent host checks stream errors and flushes before comparing 8 KiB blocks. A length or byte difference marks the file changed. Both outcomes still require validation before publication.

## Body checking

The checker keeps the first operand or assignment operator when finding the end of a statement. It skips an already matched equals sign in a bare binding. Annotations and multiple targets still use the full delimiter search. Only assignment targets need identifier decoding at statement entry. Numeric checks reuse the matched token kind. Expression dispatch validates the range and depth before choosing project or single-file checking. A project atom borrows the unit already held by the expression checker.

For a single literal or name, the checker skips the infix and postfix searches. Atom validation still checks literal range, optional proofs and checked results. The split search only inspects the preceding token for a possible top-level operator. A synthetic string join checks its argument expressions directly without looking up a function name.

The project checker marks environments containing checked results with `@guarded`. Without that marker, reading a local needs no temporary guard key. The marker survives reassignment of an error so a lost proof still causes a diagnostic. The separate `typecheck` command uses an empty declaration table, installs its own guard entries and looks them up directly. Its bindings never pass through the project guard shortcut.

A single integer token contains only decimal digits. Up to 18 digits always fit in a signed 64-bit integer. Longer and signed literals still use checked conversion.

## Declaration positions

One walk per unit records two ordered lists of token indices. Layout passes need imports, nominal declarations, implementations, optional markers and possible public host references. Signature checks need declaration starts, visibility, scope changes and the first arithmetic operator in each body. Keeping the two lists separate lets the checker preserve forward references and diagnostic order. Optional types and host references can occur in a function body, so indexing still examines every token.

The checker shares these positions during import checks, resolution, layout, signature collection and implementation checks. Each unit also records whether a name beginning with `io` or `Io` occurred. If any unit sets this flag, the checker installs public I/O signatures for the whole project. This includes imported calls and uses of `IoError`. String contents alone do not count. Independent lowering builds its own index and retains its full set of public signatures. Source bytes and token offsets stay in the original unit.

## Local probes

The current map runtime folds the high 16 bits of the 32-bit FNV-1a result into the low bits before masking to the table size. Linear probing still compares complete keys. An append to the same unique table reuses the empty bucket found during lookup. Growth or sharing requires a new search after copying. A bucket holds a one-based dense position, with zero reserved for an empty slot. When capacity fits in `uint32_t`, each slot uses four bytes. A larger table uses `size_t` for every slot. Growth chooses the width from the destination capacity and rebuilds all positions using the original keys. The dense arrays preserve insertion order, including the relative order of surviving keys after deletion. `tools/target/fallback_runtime.patch` applies the same change to the reviewed legacy headers for uppercase self-hosting, offline builds and recovery. Legacy builds retain their original runtime.

The unqualified resolver decodes declaration targets and references after identifying their token roles. It leaves member names and record constructor labels to the type checker. Qualified module names still go through the export checks in the resolver.

Each scope maps names to positions in its ordered list of declaration tokens. A lookup in a parent uses that parent’s list. A miss supplies the insertion key for the active scope.

For ordinary reads in declaration order, the map is the only index of spellings. An isolated out-of-order local read needs just its declaration token. A second distinct sparse local read or the first save of a nonempty parent builds a list of references to its keys in insertion order. Later declarations append to both lists. This lets sparse reads share existing strings even when a scope grows after a gap in read order. A frame without a spelling list can have only the isolated read beyond the known prefix. Statistics mode maintains both lists from the start because its bucket keys cannot supply declaration spellings.

The independent resolver borrows the active map and uses the decoded identifier itself as the scope map key. To search a parent, it reads the map and binding list from the same saved frame. When statistics are requested it uses the decimal polynomial hash as a bucket key and compares each occupied slot in declaration order. Both modes traverse the same active scopes and report the same declaration tokens. An empty global index requires no qualified lookup. The read set and binding lifetime rules are independent of the key representation.

## Read tracking and formatter storage

Each active frame counts an initial sequence of declarations known to have been read. Reading the next declaration advances the count. The first local read beyond a gap is saved as a token index with the frame. Other reads beyond a gap and reads of ancestors go into the frame’s own sparse map. Each entry shares the original name and records the declaration token. Active scopes cannot shadow a name.

At scope exit the resolver checks remaining declarations in reverse order. It restores the parent’s count and map, then transfers only reads whose declaration token precedes the child’s first local. This preserves reads across intermediate scopes and releases the child’s names. A sibling can reuse a spelling without inheriting an earlier read. Unused diagnostics still refer to the original declaration.

The formatter constructs the immutable command list once per input and passes it through token scanning, literal copying and recursive interpolation.

## Spelling checks

Validate names directly against the token’s half-open byte range. At the outermost level reference expansion preserves every ordinary token and replaces an interpolated string with multiple tokens. In resolution mode it retains the original string and adds expression tokens. Both forms increase the count when they introduce names. Only those expanded streams require a second spelling check. Preserve this invariant when changing interpolation lowering.

## Naming migration boundary

`tools/naming.py` is an offline, read-only planner. Use a built compiler with the public `check`, `resolve` and `tokens` commands. A failed project check or incomplete symbol listing blocks preview. The planner indexes definition and reference locations in the original UTF-8 bytes. It uses the scanner's indentation and keyword tokens to recover declaration scopes and the member sites omitted by the lexical listing. Interface implementations share a namespace keyed by the resolved receiver declaration. The checked graph supplies the original member semantics. The member index groups fields, variants and methods by their owner declaration location. Annotations, direct call results, projections, subscripts and loop elements carry owner information. A projected field named `list` therefore remains distinct from the built-in list namespace. For checked uses with no recovered receiver, the planner requires exactly one compatible declaration in the graph. Unresolved or ambiguous links block the plan. Host I/O variants stay external. Unknown arm owners that could denote either an I/O variant or a user variant require review.

Nested interpolation expressions are tokenized separately in temporary storage. The planner leaves the surrounding text intact. Unsupported legacy constants in expressions, paths with line breaks and symlinked dependencies remain outside the supported graph. Directory plans use deepest-first moves through unused sibling names. The comparison mode checks exact case using directory entries.

With `--driver`, `check-driver` validates the unchanged source graph before name listing. The tool reads the zero-argument and indexed declarations in `src/native.h`. It copies only the participating Arnie modules into temporary storage and appends lexical declarations for the private calls used in each module. Appending preserves original byte offsets. Public `resolve` runs on that copy for links only. Links to appended declarations identify external calls and are excluded from renames. The temporary copies are never compiled or executed. A listing failure, including an ambiguous local and private call sharing the same module name, blocks the plan.

The self-hosted scanner project has 28 colliding pairs and the reserved spelling `REPEAT`. For example, `EnumLayout` and `enumLayout` both become `ENUM_LAYOUT`. Run `python3 tools/naming.py check src/scanner.arn`. The private driver fails ordinary checking on `driverMark` and passes `python3 tools/naming.py check src/driver.arn --driver`. Keep the current grammar, formatter, handwritten fallback and both seeds until the target can be checked, translated and rebuilt together. Use `python3 -B -m unittest discover -s tests -p 'test*naming*.py'` for regression coverage.

The planner verifies each choice against the bytes of the resolved unit and indexes it by file ID and declaration offset. Lexical links, qualified names and member projections select the corresponding declaration before choosing a target. A final check rejects unused rows and inconsistent method contracts. The planner computes collision groups from these chosen names. Original member evidence still points to original source ranges.

With `--choices tools/scanner-names.json` the scanner preview covers ten source files. Six record types use `CHECK_CONTEXT`, `IR_SLOT`, `FUNCTION_BODY`, `PARSE_CURSOR`, `GLOBAL_SYMBOL` and `LOCAL_BINDING`. Two functions use `COMPUTE_ENUM_LAYOUT` and `MAKE_INSTRUCTION`. The loop target and boolean use `CURRENT_TOKEN` and `IS_LOOP`, keeping the exported type `Token` and keyword `REPEAT` separate. The review file is tied to the original source digests and requires fresh review after changes to any listed file.

The optional builder `tools/target.py` copies the scanner, syntax modules and host inventory headers into a temporary directory. It adds `tools/target/names.arn` and applies `tools/target/compiler.patch` there with zero fuzz. Recheck this patch whenever the scanner changes. The existing independent compiler translates the temporary tree. The C17 host in `tools/target/main.c` routes `check` and `emit-c` to the public project passes. Explicit `check-driver` and `driver-c` select the corresponding private passes. The checker and emitter share the Arnie host signature table, effect checks and original source positions. The host never chooses a pass by file name.

Run `python3 -B -m unittest discover -s tests -p test_target_driver.py` to stage the scanner with `tools/scanner-names.json` and the driver with the explicit private preview. The driver object uses the declarations in `src/native.h`. Both objects link against `src/independent.c`. The staged sources contain the existing compiler logic, so the linked binary reads the original roots and reproduces the original seed bytes. This checks a translation round trip.

For self-compilation, `--self-host` applies the target grammar before previewing the temporary scanner. Use `--choices tools/target/scanner-names.json`. The ten targets match the original choices, but the checker, parser and resolver hashes changed. The resolver declaration named `token` moved from byte 21191 to 20962. The builder reads the private driver preview separately. It writes both plans only into a temporary tree.

The first compiler translates those uppercase sources into C. Both objects link with the independent host and the same exact-case module inventory. The linked compiler then checks and translates the staged sources again. Any difference in either C translation stops publication. Use `python3 -B -m unittest discover -s tests -p test_target_self.py` to exercise both comparisons, private access, module execution and rejection of stale choices. Release builds still use the original scanner, driver and host.

The optional `tools/dual.py` link keeps two independent host instances. The legacy scanner and driver come from the verified seed. The uppercase objects come from the staged self-host build. A generated C header prefixes the legacy driver ABI symbols listed in `src/native.h`. Each pair retains its own module inventory and observer. The selector in `tools/target/dual.c` dispatches in process. It neither searches for another compiler nor rewrites source. Before publishing a new executable, the builder compares all four root translations against their respective C inputs. The dual build defines `ARNIE_DUAL_NAMES` independently for each host. In parity mode an empty executable slot marks a private grammar argument before the candidate path in the embedded Python invocation. The runner builds separate argument vectors for candidate and reference, then uses those vectors for every check, C translation and format operation. No shell parses the paths. Ordinary hosts and direct script calls retain the executable pair followed by source paths.

The rehearsal sets `ARNIE_REHEARSAL` only when linking the temporary selector. It uses the same four translated roots as the dual build. The test copies the original examples into a separate working directory and checks every reviewed collision without choices before applying the review. It verifies original byte ranges and source hashes. Each planned file is created exclusively in a fresh destination. Repeated imports must agree on their shared files. Each project gets another preview against the complete staged tree. Any remaining edit or module move fails the run.

Both trees use the same relative example paths, including the file read by `readfile.arn`. The harness checks canonical formatting, exit status, exact stdout and empty stderr before counting each execution. Wrong-grammar and runtime fault controls run separately. The discovery test compares checkout hashes before and after the rehearsal.

The `--roots` rehearsal stages the twelve reviewed source files, two independently pinned translations and an unchanged copy of the milestone test. Stage one compiles the staged seeds. Each later stage compiles the preceding bundle twice, defining `ARNIE_SCANNER` only for the scanner. The two hosts and legacy objects stay fixed. Each compiler runs the milestone, which compares the units separately, and reproduces the complete bundle. The harness restores every tampered file and rechecks its digest. It moves both seeds outside the staged tree before invoking verified recovery in a separate directory. The recovered compiler repeats the comparisons after the reference files return. Only the Arnie stages must reproduce these bytes. The handwritten stage zero uses its own emitter.

The offline rehearsal starts a separate checkout from text inputs. It patches the disposable Makefile to include `offline.mk` and link additional objects while keeping the ordinary translation checks. Only the staged seed tool replaces the legacy manifest function. It checks the pinned review, exact Arnie source inventory, uppercase version and two independently pinned C hashes before the compiler link. Altering a translation and updating its manifest digest together must still fail. The temporary generator directory is gone before `make` runs. The build uses system tools on `/usr/bin:/bin` and inherits no Make flags. The staged `independent.c` defines `ARNIE_UPPERCASE` so both `default.c` and the expanded host select the same corpus. A separate fallback build begins with the staged handwritten source restored and both seed and build directories absent.

The disposable checkout holds reviewed legacy sources in `legacy/src` and the pinned legacy manifest and translations in `seed/legacy`. The uppercase manifest records the legacy manifest digest. The two pairs retain separate version headers and module inventories. Generated aliases isolate the driver ABI, scanner observer and mixed JSON entry. A leading selector dispatches directly to one linked host. The legacy host passes its selector to recursive comparisons. No compiler executable is loaded from a neighboring path.

The fallback drill moves both build directories and the entire seed directory away before restoring the two handwritten compilers. Legacy mixed recovery checks the reviewed source set again, builds its own bootstrap and translates both legacy roots from source. The harness compares the resulting legacy IR translations with the trusted originals outside the checkout.

The `--history` mode finishes the offline rehearsal, then stages the original sources, examples, seeds and script inventory separately. It builds the standalone scanner with the recovered legacy bootstrap. It exports a legacy host, compares both Arnie translations with the legacy seeds and links that host with fresh objects. The whole directory moves before replay. The two launchers resolve sibling executables relative to themselves and pass a fixed legacy selector. The rehearsal builds the ordinary prerequisite files before installing its launchers. It preserves the mixed scanner translation when compiling the independent host. The launchers are installed after copying the bootstrap and scanner. A nonexecuting Make timestamp query rejects a pending relink before testing. Only this query discounts the always-pending order-only seed check. A dry run of `make test` supplies the list of expanded commands, including seed integrity. The runner rejects recursive discovery, executes the original target, verifies that Make echoed every command in order and checks both launchers for replacement. The separate milestone replay uses the compiler operand declared by the Makefile for each listed milestone and the normal launcher for all remaining scripts. It checks input hashes again after replay. A failing script prevents a success report.

The benchmark driver generates a separate source directory for each executable before alternating measurements. This keeps later setup from replacing a timed input with the other grammar's spelling. Only the user identifiers change case. Each report records the selected grammar and five input digests. The driver rechecks every input after timing and peak memory measurement.

The verification scheduler discovers test IDs before copying inputs. Most test modules run in one process. The two long historical and discovery orchestration classes have independently runnable methods, so the scheduler runs those methods in separate processes alongside the remaining modules. It checks the substring filters against the full inventory, copies and hashes each input, and runs ordinary verbose discovery with inherited flags. It requires successful process status, an unqualified OK summary and the exact expected IDs in every result. The final comparison rejects any coverage drift between processes.

The `--discovery` rehearsal uses the offline build and its recovered mixed objects. In a separate legacy checkout it links a native entry directly to each staged legacy host and its scanner and driver. Recursive comparisons retain their explicit legacy selector. The raw dual binaries stay available for uppercase controls. This lets tests copy a single compiler executable without depending on a sibling file. The runner records all ordinary test IDs, executes only the reviewed legacy group and requires an exact match between the selected IDs and successful results. It rechecks the original inputs and existing build artifacts after execution.

The guide rehearsal extracts runnable text fences as bytes. It matches a reviewed program to its example by source digest and checks declaration spans against unresolved collision sites. The review list must be supplied explicitly. Any unresolved pair blocks the entire staged guide. The runner replaces only program bodies in a temporary copy, extracts them again, then compares each second preview against the staged file. Both grammars receive the same relative file paths and input bytes for the file-reading example. The original program runs with the legacy selector and the staged program uses the temporary uppercase default.

The guide's four importing entries share one reviewed library fence and one helper from the example tree. The runner compares all five fence bodies with their original example files. Each project independently proposes edits to the two library files and the same directory move. Conflicting edits stop staging. Before moving the directory it checks the exact error span for each wrong-case import. After the move it checks directory entries, formatting, repeated previews and both executions against the golden outputs.

The assembly rehearsal runs before the offline checkout moves the seed and build directories for the recovery drill. The existing compiler plans edits to legacy input. The rebuilt staged executable performs the grammar probes and runs both corpora. The runner creates the complete example tree before checking formatting, then compares the guide projects against that tree and uses its module paths for execution. It verifies reviewed source and translation digests and reruns seed integrity before recovery. After recovery the same binaries supply the legacy replay. The assembly report accompanies the historical results only after both checks succeed.

Assembly applies reviewed edits to the complete specification and reads its identifier pattern and byte limit back before checking the compiler. In discovery mode the runner copies missing documentation, suite files and checkout inputs around the staged sources. It discovers the same test IDs in that tree and in the relocated original fixture tree. The assembled compiler runs the guide and golden examples again through ordinary documentation tests. Those tests also run with the original fixtures. Tests that rely on the original source hashes or the legacy incremental build run in the relocated tree. Successful test IDs must match each selection exactly. Nested rehearsal launches are blocked in both processes. The outer discovery run retains the full suite.

The candidate rehearsal packages the compatibility build inputs inside the ordinary source recovery kit. Its staged Makefile expands these files for the legacy submake and preserves both seed checks. It runs the complete original test target and outer discovery under a separate compatibility directory with explicitly linked legacy entry points. The root uses its uppercase build for its own seed recovery, regression, showcase and assembled discovery checks. Both trees must discover exactly the same test IDs before verification. The runner compares the original dry-run commands against the actual log, checks successful discovery counts and verifies launcher and input integrity afterward.

Make enumerates `src` first, then filters its entries for the two supported syntax directory spellings. A literal directory prefix in a wildcard can retain the wrong case on a case-insensitive filesystem. The scanner dependency list combines the required units with all discovered Arnie files and removes duplicates. This keeps a deleted unit visible as a missing prerequisite. Both compiler links add the driver root to the scanner list. The standalone scanner depends on the scanner list alone among the Arnie sources.

The staged mixed build includes the exact directory lookup from both the handwritten module loader and the translated scanner inventory. An include guard keeps one definition per C translation unit. The staged `arnie.c` defines `ARNIE_UPPERCASE` because the mixed compiler embeds its comparison runner through the handwritten driver header. The rehearsal builds the scanner and mixed compiler after seedless fallback recovery. It compares the mixed handwritten emitter with the bootstrap translations and the two Arnie IR paths with the seed references held outside the checkout. The comparisons repeat after a syntax module touch and a full relink.

The standalone and dual uppercase hosts share the staged `build/version.inc` setup in `tools/target.py`. The temporary copy of `cache_io.h` includes that file relative to its source tree. The handwritten builder in `tools/target_c.py` supplies the same `+names.uppercase` suffix in its temporary VERSION file before building stage zero and linking either recovery stage. The checkout's VERSION and generated includes remain unchanged. The full identity feeds both the shared cache key and the manifest recorder. Each module lookup checks the stored key bytes after selecting the cache filename by hash. Renaming another grammar's cache entry cannot create a hit. The legacy host uses the ordinary build metadata.

The self-host build applies `tools/target/driver.patch` to a temporary copy of the driver before private preview. The staged formatter scans complete keyword phrases and treats other uppercase identifiers as names. This keeps calls and subscripts adjacent and gives minus the correct spacing after an operand. Check the phrase table against the scanner when changing vocabulary. The default driver and the original source previews stay unchanged.

The fourteen files in `tools/example-choices/` name fifteen parameter or local declarations. The resolver already provided the needed links, including different owners for `First.pick` and `Last.pick`. No planner rule selects these files automatically.

The host uses the existing inventory order and 128-file limit. Before descending into a module it compares each directory entry byte for byte and checks the entry with `lstat`. Deferring unavailable imports to the Arnie pass lets it report the original path span even when a case-insensitive lookup would open another spelling. The compiler receives alternating module owners and physical paths. It checks each file, then indexes declarations across the graph before checking calls. The last import component supplies the qualifier.

The Arnie pass validates the original tokens and repeats validation after interpolation expansion. Resolution separately validates bindings and nominal members so a built-in type spelling cannot serve as a declaration. Call checking uses indexed declaration kinds and receiver types. The input never goes through a rename pass. Run `python3 -B -m unittest discover -s tests -p 'test_target*.py'` after building both compilers.

## Uppercase fallback recovery

The optional `tools/target_c.py` copies the Makefile, version, handwritten compiler and runtime headers into temporary storage. The private build applies `tools/target/fallback.patch` there and embeds the keyword table from `docs/keywords.json`. Its C name reader checks spelling and original spans. The nominal lookup examines declarations and imports without consuming input or marking imports used. Ordinary calls continue through the signature and host checks. The C formatter distinguishes keyword phrases from names before applying spacing rules.

Recovery also needs the independent POSIX host, its embedded comparison and manifest scripts, and a trusted uppercase source tree. The handwritten compiler emits C for the scanner and driver. Link those objects against the independent host with the same exact directory inventory used by the isolated Arnie builder. The first linked compiler emits another pair of C translations. Link that pair and repeat. Require the two Arnie generations to match separately for each root. The initial handwritten output differs in representation.

The uppercase Arnie scanner checks names before parsing and again after expanding interpolation. The parser and resolver use the same spelling reporter for reserved tokens and declarations in context. The C overlay checks complete phrases using the generated keyword list, retains the original target span through binding checks and delays a missing-module diagnostic until the import path has been read. The paired diagnostics test compares byte ranges, line and column, guidance and rejection before C emission on CRLF input with non-ASCII text.

Run `python3 -B -m unittest discover -s tests -p test_target_c.py` to exercise a stripped checkout. The test keeps the uppercase roots outside the checkout and compares recovered translations with the independently staged reference. The uppercase sources remain experimental. Recovery requires their availability before loss of the staging compiler.

The migration planner indexes draft constants by the resolver’s file and byte location. After collecting all definitions it visits resolved uses, including those in nested interpolation, and associates each with its declaration. This distinguishes equal names in different modules. It withholds guessed member links in unchecked initializers. The uppercase Arnie resolver uses the declaration token in the defining unit for callability. Public C declarations reach the same spelling check as private ones, then stop before any unsupported initializer can be accepted.

## Reviewed source snapshots

The trusted checkout carries `tools/target_snapshot.py` and `tools/target/snapshot.json`. The verifier pins the review file’s SHA-256 before reading its inventory. Export checks the explicit choices, sixteen export inputs and the recovery kit before applying the temporary overlays. It resolves both projects using the existing compiler, compares the resulting twelve source files to the pinned names and digests and writes those bytes to a new directory.

Verification accepts a stripped checkout with Python, the verifier, its review and the fifty-four listed recovery inputs. The separate export-only files can be absent. Recovery copies the verified kit and source bytes into private directories and launches the verified C builder there. It never reads an executable or manifest from the snapshot. The trusted environment includes the checkout, interpreter, host tools and build configuration.

When changing the compiler or overlays, review the changed inputs, choices and resulting source bytes before revising the inventory and its pinned digest. Existing snapshots are revision-specific. No command automatically approves new hashes. Reproduce the checks with `python3 -B -m unittest discover -s tests -p test_target_snapshot.py`.

## Immutable arithmetic

The project scan marks bodies containing arithmetic. Each block reads the marker once on entry and uses it for both annotated and inferred initializers. Only those bodies retain known integer values in their lexical type environment. The checker records values after checking immutable initializers and reads them when folding later expressions. An unknown operand stops folding. The existing depth bound and signed overflow checks also apply to these values. Nested blocks inherit the environment, and a binding leaves scope with its value.

## Token storage

The scanner reuses literal strings for keyword and operator tags. It tests the complete keyword boundary and handles two-byte operators first. Tokens still store byte offsets into the original source. The project checker selects its expression path before decoding a name and passes the same spelling to the checked-result guard. Layout discovery skips spelling and lookup for names outside the `io` and `Io` prefixes. It still checks for the exact name `IoError` or a public host signature. If a host with another prefix is added to `builtinSignatures`, extend this filter in `collectLayouts` too.

Run `python3 -B -m unittest discover -s tests -p test_scanner_storage.py` for token boundaries, original spans, allocation budgets and live string counts. These internal changes preserve the source grammar, ownership and cached module format.

## Project diagnostics

The independent host selects the output format before project checking. Arnie carries the style, file path and original bytes in each unit. The scanner passes the start offset of each interpolated fragment through recursive scans. The project checker keeps the unit list so it can locate a parameter in the declaring file. On failure, src/syntax/diagnostics.arn computes byte columns from the original source and renders a human message or a version 2 JSON object. The host forwards the object without interpreting language constructs.

The project scanner validates all physical files before parsing their suites. A declaration cannot borrow an indented body from a second file. The scanner keeps opening byte offsets on its delimiter stack. A nested interpolation rebases partial tokens only on a delimiter error. Source validation checks physical line lengths and NUL bytes during its byte scan. If decoding the file fails, it decodes each line to locate the first invalid one. The parser diagnoses reserved tokens where a name is required. The resolver checks the spelling of binding targets before publishing them.

The resolver records a unit and token index for each declaration. Duplicate declarations retain the original site across files. The checker records each import edge and follows remaining edges after topological elimination to locate a cycle. For JSON checking, the host defers nonexistent directories so the checker can point to the actual import. The project scanner selects human-readable diagnostics for driver-c and compact body diagnostics for driver-project-ir. Both paths enable the same private signatures.

The checker and native lowering split same-precedence arithmetic at top-level operators, then consume the terms in order. This bounds recursion for flat chains and preserves side effects and intermediate overflow checks. Explicit IR commands still use recursive lowering and run the same independent project validation first.

The test and benchmark runners, private check-driver and rebuild path retain their compact diagnostics. An unfinished call can be diagnosed before project resolution using declarations visible in the partial token stream. This can miss declarations in another file. Some resolver errors still lack detailed location information. Compare individual cases with `python3 -B -m unittest discover -s tests -p test_check_v2.py` after building both compilers.

While collecting globals the independent resolver saves the file and token indices of function headers and record declarations. Once the module index is complete, it checks unqualified nominal types in those headers against their owning modules. This permits forward references across files. Imported names still use the alias and visibility rules during body resolution. When a root needs an entry, a reverse scan skips one terminating newline and locates the last physical line in the original bytes, including comments and blank lines.

The independent project checker stores an invalidating token index in the same map entry that previously held a presence proof. A comparison replaces it with the new fact. A join retains the first loss on a continuing path. For a checked result the checker also keeps the original error target index when reassignment breaks the link. It derives the producing expression from the binding tokens only on failure. Thus a checked read can identify both the error name and its original call without storing full byte spans per binding.

Project checking records a space-prefixed list of bound result names under `results ERROR` in the same environment as their original error. Discards have no entries. The scanner excludes spaces from names, so the signature splitter can recover the keys without ambiguity. Assignments to nonoptional names leave this state alone. Replacing an optional error visits its own list, marks each still-linked result as lost and preserves the diagnostic origins. Scope exit drops local entries. The existing join combines the loss markers on outer bindings across continuing paths.

See [assignment measurements](./performance.html#assignment-and-checked-results). The index removes an environment scan per assignment. Copying a shared map on a real fact change can still cost time proportional to the number of live entries.

A compound assignment checks the old value before writing. For a proven optional number, verified IR reads the payload, performs checked arithmetic and constructs the present wrapper again for storage. A later read needs a new proof. The independent checker still scans incoming environments at joins, so deeply nested branches with many live names can cost more than in the bootstrap.

## Serial translation measurements

When a C caller renames the entry point, the runtime exposes an optional observer specific to that entry point. The independent host installs it only in the serial translation worker for `--profile`. Successful runtime storage requests supply byte counts and exported Arnie calls supply names. Entry to `syntax.projectBodies` closes collection and resets the allocation counters. Both roots use the same scanner and the same boundary. A predecessor without observation support can still build the initial seed stage. A successful profiled translation requires the boundary to have been observed.

The worker retains the input descriptors for source size accounting. It prints the report after checking the temporary output stream, leaving C bytes and normal error output unchanged. Cache format 7 invalidates older bodies that could emit rounded zero as an out-of-range C literal.

## Formatting and publication

The independent host stages the Arnie formatter's output in a temporary stream and validates it with the project checker. The host captures the checker’s complete report and replaces the candidate descriptor prefix with the original input path or `<stdin>`. Imported paths and related locations are preserved. The original file's directory anchors import discovery for regular files. The two host implementations share src/format_write.h for filesystem operations. A changed, validated file is written beside the original, given its permission bits and renamed after a device, inode, size and modification-time check. This check cannot exclude every concurrent edit. An unchanged file keeps its inode.

## Record ownership and layout

The independent checker indexes record declarations by module and type. An explicit stack holds the current field and accumulated size for each unfinished parent. A reference to a started but unfinished type closes an ownership cycle. The walk follows optional, list and map references, even though collection fields use fixed-size descriptors. Completed layouts are reused when several fields refer to the same child.

On the 64-bit target the checker uses two 32-bit halves to represent unsigned byte counts in signed Arnie integers. Field alignment and width contribute to the low half and carry into the high half. A carry out of the high half signals E008, including during final padding. This allows the checker to distinguish a size of 2^63 bytes from an overflow at 2^64 without allocating either value.

## Binding lifetimes

On dedent the resolver checks departing names from newest to oldest, preserving the first unused-binding diagnostic. Each nonempty scope owns its ordered declarations and hash index. The first child declaration saves both parent collections in one frame. A dedent drops the child and restores the parent collections by reference. Slicing the frame stack copies descriptors for retained ancestors. Empty scopes never push a frame. The project checker reads the existing environment when validating an initializer. It collects new names and optional-value metadata separately. The owning block applies the additions only after the whole declaration succeeds. This lets the runtime append to a uniquely owned map while preserving shared branch snapshots.

The resolver counts active parameters and named bindings across all live frames. Each published binding consumes one slot and a scope exit releases its count. The capacity doubles from four. On the 64-bit target the compatibility charge per slot is 144 bytes for a bootstrap local and 12 bytes for its link and two index heads. Growth beyond 64 MiB reports E008. This models the active local table only. The bootstrap also charges other tables to its shared budget.

The Arnie resolver uses a 32-bit rolling hash starting at 5381 and multiplying by 33 before adding each identifier byte. Each scope has an ordered bucket for each hash. The resolver searches from outer to inner scope, preserving declaration order when different names share a hash. Every complete name comparison contributes one probe. Lookup cost depends on the number of active frames and colliding names. Restoration contributes no probes.

The type checker marks environments containing optional bindings. Both presence proofs and checked error obligations depend on those bindings. When no outer optional exists, flow joins can return the initial environment directly. The checker examines any obligations created in the child before discarding it. A child binding can still cause a copy of a shared type map.

The native emission and cache passes require an entry before resolving bodies. Ordinary checking accepts a standalone public library. Both paths validate header types first.

The scanner reuses the token list when expansion starts at byte zero and the input contains no string literals. Nested interpolation fragments still receive adjusted source coordinates. Resolution renders listing positions on demand and inserts each declaration’s read marker once, avoiding a copy of the read set on repeated use. A single unannotated scalar target can use the inferred primitive type directly. Annotated targets, optionals and multi-result calls retain their full binding checks.

The same resolver traverses every suite for ordinary checks and `check --stats`. It counts each match and each explicit arm at the corresponding indentation depth. Statistics accumulate across units. The project checker emits them only after type, scope and effect checks succeed. The independent host uses one list of single-operand passes for both usage and argument validation.

## Private driver calls

The generated driver dispatches `driver-ir` directly to the scanner with runtime fragments supplied by the host. Arnie parses the file and builds the private signature table in `syntax/ir.arn`. It removes locally declared functions from that table before checking effects and arguments. The remaining names seed effect reachability, typed calls and C symbol lookup. Ordinary passes receive empty tables. The independent path skips the bootstrap checker. The ABI test reads both macros in `src/native.h` and links emitted C with typed stubs.

## Compiler component identity

The default uses four Arnie components. For the two compatibility builds, the C entry point handles `--build-info` before dispatch. Make sets `ARNIE_TOKENS` when linking the generated driver and scanner together. Stage zero omits both. Both configurations use the C checker and emitter for ordinary native builds. The report describes these linked components, excluding experimental commands such as `typecheck` and `emit-ir`. It requires no source, subprocess or build directory.

## Build manifests

The independent and mixed hosts share option handling and the reporting helper in src/manifest.h. The independent host supplies the C assembled from verified IR, including cache hits and parallel ranges. The option parser skips flag operands before it looks for a trailing report request.

The native link operation reuses the checked module list and rewinds the same temporary C stream passed to cc. After linking, the host launches the embedded src/manifest.py with isolated Python 3 and that stream as stdin. Verification skips the linker and hashes the existing executable. The helper streams hashes in 64 KiB blocks and converts the recorded input names to root-relative paths. Ordinary builds skip the helper. Stage zero retains its existing private call interface.

The record covers the compiler versions and target reported by the local tools. It excludes system headers, SDK contents, environment variables and linker configuration. The source graph still has the 128-file limit. A failed report can leave a successfully linked executable in place.

## Standalone scanner

Make builds the C17 stage zero as build/bootstrap. It emits C for src/scanner.arn and its syntax module using syntax accepted by 0.15.0. Make compiles the generated translation unit with its entry renamed to arnie_tokens and links it into build/arnie. The tokens and parse commands call that entry. The existing checker, formatter and native builder continue to use the bootstrap front end. The optional build/scanner target compiles the same source with an ordinary entry point.

The scanner validates UTF-8, tracks indentation and paired delimiters and streams byte ranges. It checks phrase boundaries against a fixed vocabulary. The golden tests use docs/keywords.json as an independent spelling list. Interpolation stays in a single literal span for a later expression pass. The scanner accepts layout continuations beyond the current bootstrap subset.

## Indexed parser

The parse command calls the same generated entry with a second program argument, parse. In that mode src/scanner.arn collects significant tokens and passes them to src/syntax/parser.arn. The standalone equivalent is `build/scanner FILE parse`. The previous compiler can build both together.

A cursor shares the immutable token list and tracks position, next node index and error state. Precedence climbing handles binary operators. Loops handle postfix chains and adjacent statements. Each reduction writes a row after its children. A saved starting cursor supplies the first index and byte offset, avoiding copies of a growing tree during recursive calls. Consumers can load rows into an array and traverse contiguous subtrees. The cursor counts emitted diagnostics. Recovery consumes the damaged line, balances any following INDENT and DEDENT tokens with one integer and leaves an enclosing DEDENT for its owner. A missing INDENT already points to the next line. The sixteenth error remains pending, unwinding enclosing suites without emitting it again. Recovery uses constant auxiliary space beyond the scanner buffer, token list and bounded parser stack. The C front end remains the reference for checked programs.

## Directory modules

The first declaration pass builds a queue of open inputs. Each new directory appends its files in bytewise filename order. Import discovery follows source order, reuses directories by dotted path and updates transitive reachability to reject cycles. The loader checks indentation at each file boundary so a suite cannot continue in a sibling. Later passes rewind the same streams in the same order. Keep inputs unchanged during compilation.

The checker uses a monotonically increasing row across files and resets byte offsets for each input. The file table maps declaration rows to owning modules and diagnostic rows to local lines. Hash lookup filters matching declarations by owner. Calls through imports require public visibility and then use the ordinary effect, argument and ownership checks. Generated function and type IDs follow collection order. Runtime traps still use compilation-wide row numbers.

## Bounded body workers

The independent host divides modules into contiguous ranges with approximately equal numbers of misses. It forks at most N workers and tracks launches before the first wait. Each process reopens the graph, checks the project, verifies the full IR and emits C bodies only for its assigned misses. This repeats work and increases memory use. The shared verification order keeps type errors and effect diagnostics deterministic. Each worker writes output and diagnostics to its own temporary streams. The parent reaps every child, reports the first failure in order and discards all output on failure. On success it keeps one preamble, merges ranges in discovery order and inserts validated cache hits. A fully cached parallel graph still runs the verifier once with no body jobs. A serial build always counts one pass.

The compatibility compiler collects signatures and forks batches of up to N uncached modules. Even a chain can check bodies concurrently because each call uses an existing signature. Each worker starts at the module’s original row and stops at its last file. Temporary IDs restart for each module in both modes. Each worker writes C and import and effect facts to one temporary file and diagnostics to another.

Wait for every process in a batch in discovery order. Report errors through the first failing module, merge successful batches in order, then propagate effects and check unused imports centrally before cache publication. The final cc command remains serial. A slow module delays the next batch.

## Checked body cache

The independent compiler runs an Arnie declaration pass that records each unit in discovery order, including imports, top-level signatures, members and the entry point’s I/O convention. The resulting key has its own format identifier. The POSIX host adds source bytes and file boundaries, looks up each module with src/cache_io.h and supplies a hit flag per file. Explain stops after lookup. Builds always run the independent checker and verify every IR graph. The emitter generates the shared preamble and prototypes from the full graph and skips body emission for hits. The host replaces internal module markers with validated bodies in source order, so the native compiler sees the same C as a clean build. New entries are published only after assembly succeeds.

In the compatibility compiler, discovery records the ordered graph declarations including record fields and method signatures. Each module key adds the compiler version, host OS and machine, C flags, runtime feature switches, file boundaries, line bases and source bytes. The shared declarations cover all dependency interfaces. Even a private signature change can renumber generated symbols, so this implementation conservatively keys every module on the full declaration set.

A 64-bit FNV-1a index selects a candidate. Compare key bytes and verify body length and checksum before reusing C. In the compatibility compiler, cached functions already proved their declared effects and import usage. The import DAG prevents circular proof across modules. Recheck every miss, then publish only after effect and import validation. Close a unique temporary file before renaming it within the directory. Incomplete temporary files are ignored. This protects against interruption and accidental damage. Anyone able to write cache entries could supply C, so use trusted storage.

The native compiler always receives a single translation unit. Cache disk use grows with distinct keys and repeats graph metadata per entry. Compilation still opens up to 128 input files plus temporary streams.

## Explicit interface dispatch

The independent compiler indexes each implementation by interface, method name and concrete receiver type. It checks method names, effect markers, parameter types and result types against the declaration. A shorter lookup by receiver and method records ambiguity when several interfaces expose the same name. The compiler resolves the full target before emitting a verified function call. The receiver occupies the first argument position and the method body sees it as immutable self. Native calls borrow typed arguments from evaluated cells. The caller keeps temporaries alive until the call completes and the ordinary function cleanup releases managed parameters.

Explicit IR and linked programs assign tags to implementing types in discovery order. The verifier checks a `pack` against the receiver list and checks each concrete target’s receiver, remaining arguments and result before accepting a `dispatch`. Only interfaces used as values need C wrappers. A wrapper holds its tag and one by-value union member. The emitter snapshots the receiver before overwriting its stack cell, then selects the concrete function in a switch. Retains and releases visit the active member only. Large implementing types therefore increase the stack footprint.

The host requests the program variant of the scanner for `run` and `build`, including cache workers. It shares project checking, lowering and verification with explicit IR. Published `emit-c` output and case runners keep their narrower declaration contracts.

The compatibility compiler supports dynamic dispatch as well. When a file contains TRUST ME, collect interface names and explicit receiver pairs after concrete layouts. Emit a tagged union per interface. Collect signatures before checking bodies, including an implicit immutable first parameter for each implementation. Validate the full method set before generating dispatch functions. Known receivers use the concrete function directly. An interface parameter uses a switch on the stored tag to call the same function with the active union member. The union lives by value. ARC visits only the active receiver and uses the existing call and scope cleanup rules. Lookups scan implementation blocks, so dispatch generation and validation can cost more with many implementations.

## List storage and traversal

The compiler encodes a list type as a fixed offset above its element type. When the source contains a left bracket, it emits a C17 list runtime and a dispatcher for string, byte, record and enum ownership. A List pairs a visible length with a shared reference-counted buffer. Each initialized slot owns its element. Subscripts copy the slot into a borrowed temporary. The containing expression keeps its owners until statement cleanup.

The IR verifier uses a trailing [] on each element identity and checks the input and output types of each list operation. The C emitter shares the list runtime with ordinary builds and assigns element tags in graph order. It retains managed index results before dropping temporary sources. A snapshot and cursor survive the loop back edge. Advancing before the body lets continue target the header directly. Break joins exhaustion at the snapshot cleanup block.

Append reuses the buffer only when its reference count is one and the visible length equals the initialized count. At capacity it grows the item array with realloc to twice the length plus one, falling back to one more slot near the size limit. The header stays put and element ownership stays with it. The emitter evaluates the item into a separate temporary before growth. The returned list retains the buffer until statement cleanup drops the previous owner. A shorter prefix can outlive a discarded extension, so even a sole owner must copy in that case. Shared and shorter inputs copy and retain each visible slot in fresh storage. Slices copy their selected elements. Final release drops every initialized element, even those beyond a shorter alias. A hidden loop local owns the snapshot. Each iteration owns the current item, so ordinary scope unwinding handles continue, break, return and tail jumps.

For list programs the Arnie emitter adds a conditional report to the ordinary main return path after cleanup. `ARNIE_LIST_STATS` reads the counters maintained by list allocation and reallocation in src/lists.h. The report precedes ARC output and preserves the I/O exit status. Scalar-only programs have no list counters. Cache format 3 invalidates earlier generated bodies without the report.

## Bootstrap boundary

1. **Source.** Keep physical line numbers and byte columns. Ignore comments outside strings and measure indentation before parsing a statement.
2. **Parsing.** Recursive descent handles suites. Precedence climbing handles expressions. Resolve identifiers to scoped numeric slots so a source identifier never becomes a C identifier.
3. **Checking.** Track type, mutability, lexical depth and reads. Reject an unread binding at scope exit. Track constant arithmetic separately from dynamic checks. Stop at the first diagnostic.
4. **Lowering.** Emit checked operations into a temporary C translation unit. Sequence intermediate values explicitly and place branch bodies inside braces. Encode string bytes independently of host escapes. Only release generated C after checking succeeds.
5. **Execution.** The driver invokes cc with an argument vector. Temporary files belong to one invocation. Build and run share the same front end as check.

## Local lookup and check mode

Tables for functions, records, fields, parameters and active bindings double from four slots. The compiler charges allocated capacity, including spare slots, indexes, caller edges, the effect queue and temporary argument arrays, against 64 MiB. Before multiplying, it checks that the new count fits the available bytes divided by element size. Each compilation runs in a separate process. Scratch arrays are released after use.

Each name index uses FNV-1a over name bytes and two buckets per slot. Growth rebuilds chains in declaration order. Declarations retain their positions across reallocations. Function bodies are checked only after the function and record arrays have stopped growing. Parameter duplicate checks use a temporary index per signature.

For locals, each bucket tracks a stack. Each entry points to the newest declaration in that bucket. A one-based stack index links each declaration to the previous one, with zero marking the end. Compare full names to resolve collisions. Push a local after checking its initializer. Pop in reverse order to restore bucket heads and retain the order of unused-name diagnostics. A bucket of colliding names can still require a linear search.

The independent Arnie checker compares decimal digits with two exact round-to-nearest boundaries. The upper midpoint, `2**1024 - 2**970`, has 309 integer digits. After leading zeros, any larger digit count overflows. Equal counts require a digit comparison. The midpoint is integral, so the fraction cannot rescue an overflowing value. The lower midpoint is `5**1075 / 10**1075`. Its first 323 fractional digits are zero. The emitter compares the remaining digits with the decimal expansion of `5**1075`, padding the shorter side with zeros. At or below this midpoint it emits `0.0` and leaves unary negation intact. Other finite decimal spellings rely on the target C compiler’s binary64 rounding.

The compatibility compiler checks the literal grammar before accepting the end position from strtod. Hexadecimal C literals preserve binary64 bits. Generated C disables contraction so a product rounds before a subsequent sum. Compiler and program retain the initial C locale. Each float interpolation uses 32 bytes of stack scratch. Check the half-open conversion range before casting to int64_t to exclude NaN and the rounded upper bound.

All C writes pass through the emitter. In check mode and during formatter validation the driver leaves the output stream unset and the emitter returns before formatting. Other modes count bytes written by the formatter. The same semantic passes run in either case.

## Function checking

A name scan precedes field parsing so fields can reference later types. An iterative depth-first walk uses a stack charged to declaration storage. An edge to an active type signals a cycle, including through collections. Postorder gives each numbered C struct complete member types, checked host size and alignment, and available ownership helpers for its managed fields. Optional helpers visit only present payloads. Collection handles precede record definitions and the element dispatcher follows them. Each declared record receives a distinct type index. Construction stores initializer results in temporary slots in source order, then emits a C aggregate in declaration order. Field access uses numeric member names. Ordinary C assignments, calls and returns preserve value semantics. String fields share immutable storage.

The independent project checker and verified emitter share the enum layout calculation in src/syntax/inspect.arn. It assumes the supported 64-bit target, with eight-byte pointers, doubles and signed integers. The report walks declarations in discovery order after effect checking. Generated C provides an EnumN typedef in record and enum declaration order. The internal qualified type names still distinguish modules. Constructors, match projections, equality and ownership helpers all use the same zero-based variant and payload positions. The independent cache format changed to prevent old bodies from referencing obsolete member names.

In the compatibility compiler, enums use the same type index as records. A variant stores positional types in a growing array charged to the declaration budget. After counting variants, the compiler chooses an unsigned tag at offset zero. Zero-based tags occupy one byte through 256 variants, two through 65,536 and four thereafter within the declaration budget. Unit-only enums omit the union. Other enums share one union of numbered structs. Each payload uses uint8_t for bool, int64_t for int, double for float and a pointer for string or bytes. The compiler aligns fields in declaration order using host C alignment, rounds each struct and the largest union member up to their respective alignments, then aligns the union after the tag and rounds the total to the strictest alignment. It checks both padding and width before addition. The layout command retains these sizes through body checking with C emission disabled. Construction assigns each evaluated argument in source order. The equality helper checks tags before reading any union member and compares active strings and bytes by length and content. Unit variants need only the tag. The C layout has no stability guarantee.

A match resolves arm names in the subject enum and tracks the first source span for each variant within the declaration budget. Each arm pushes immutable payload locals and removes them on exit. Generated C switches once on the evaluated subject’s tag. Each scoped case ends with a switch break when the arm can resume. An impossible tag aborts. Each REPEAT with an explicit exit gets a label after the loop so ABORT MISSION jumps past intervening switches. GO ON uses C continue. The checker joins arm exit states and counts matches and explicit arms even when emission is disabled.

Each multiple-result signature gets a private numbered C struct. Return expressions write its fields in separate statements, preserving evaluation order. A binding stores the call in one temporary and copies named fields into locals. Result types and temporary target lists use the shared declaration budget.

Each success-only local holds the one-based slot of its error. Only retained positions occupy slots. The error holds a one-based index into the per-body witness table for the full call span. This costs one witness per bound error under the shared 64 MiB limit. The index survives table growth and stays fixed across flow changes. The existing optional snapshots record direct absence, pending checks and possible replacements alongside presence. A join retains success only when all continuing paths establish it. Replacement on any continuing path prevents later checks from recovering the association. Loop transfers check pending obligations down to the enclosing loop’s starting local count.

The signature scan records typed signatures and emits C prototypes. The final pass rewinds the source, binds immutable parameters and checks each suite against its result type. A suite stops after a return, a loop transfer or a branch whose two arms stop. A conditional loop may run zero times. An unconditional loop can fall through only if a break targets that loop.

Calls evaluate their arguments into slots before invocation. A direct returned self-call snapshots its arguments before rebinding the parameter slots, then jumps to the start of the body. This keeps swaps correct even with host optimisations disabled.

A pure body cannot use output or call an effectful signature. To find redundant annotations, the compiler starts with functions containing output and walks sparse lists of caller IDs stored on effectful callees to a fixed point. A cycle of calls without an effect does not justify DO IT.

## Formatting

The formatter retains literal text and comments while normalising whitespace between tokens, recursively formatting interpolated expressions. An indentation stack resolves relative widths. All output goes into a candidate stream. The checker rewinds that temporary stream for each pass without creating a C output file. Preview reads the original once, so a pipe works without seeking or copying the input. Only check-for-changes and replacement compare the validated candidate with the original. A failed check leaves the original unchanged.

## Target pipeline

A future front end can separate parsing from analysis. Retain comments and original byte spans in the syntax tree for the formatter. Intern declarations into a module index shared by the editor, documentation generator and context command.

Lower typed expressions to basic blocks with explicit control-flow edges. At each join intersect proven optional and error facts. Reject a read of a guarded result unless every predecessor established success. Lower direct tail recursion to parallel parameter moves and a back edge.

Generated C uses a pointer to a common string and bytes header with a reference count, byte pointer and explicit length. Encoding and successful decoding retain this storage. The source reader and decoder share a bounded UTF-8 scan that also counts code points. Slices check signed bounds before pointer arithmetic and copy into an independent allocation. Signed decimal parsing accumulates negative inputs directly so the minimum int fits. Static headers use count zero. Interpolation lowers scalar expressions into ordered temporaries, using a 21-byte buffer for each decimal integer. The compiler tracks part identifiers within the declaration budget. The generated builder borrows an array of pointer and length pairs, checks each addition against SIZE_MAX including header and terminator, then copies the parts once into a single allocation. Nested strings remain alive through the join. Stack scratch space grows with part count. Concatenation uses the same builder and allocates a single block for header and terminated bytes. A final release frees the block. Counts are single-threaded. The runtime exposes allocation and live counts to C tests.

The uppercase emitter transfers an owned result to an immediately following bind or replacement. The verifier guarantees that a release-old instruction precedes its matching store with no intervening operation. That pair can release the old value before storing the new one because the result already owns a reference. Borrowed parameter projections and loads still acquire references when stored. Other consumers still require the temporary owner to survive reuse of its operand cell.

When an owned result occupies the first operand cell and only release or end instructions precede the return, the caller takes the existing reference. Those instructions leave the operand stack unchanged. A borrowed projection still requires a retain. The emitter never moves this reference across a branch, another expression or a tail restart. Stream cleanup still runs at the return.

The spelling pass rejects library exceptions immediately after either local binding keyword. The resolver therefore checks spelling again only for other target positions, where a library exception could otherwise be mistaken for a declaration.

The whole-file reader reserves a header before the input and one spare byte after capacity. Reading through that byte distinguishes an exact fit at EOF from a longer input. A longer input doubles capacity after checking the size bounds. A successful read trims unused capacity and registers the string once with ARC. Each allocation and resize reports its full successful request to an attached observer. Read and close failures free the raw buffer before returning an error.

The independent emitter binds each allocating string or bytes builtin result to a C pointer named by instruction index. It copies this pointer into the operand cell and uses the saved owner for cleanup even if a later call overwrites that cell. Each allocation receives its own span from the original token boundaries. Plain preprocessing drops the coordinates, counters and list links. Embedded harnesses that rename main retain the original allocation and live counts. With ARNIE_ARC_STATS each heap header links into a doubly linked list for constant-time removal on final release. Normal entry cleanup precedes a traversal of survivors. Totals use process-local size_t counters and can wrap after SIZE_MAX events.

During bootstrap lowering, locals and parameters own references. Projections borrow through the statement. The emitter tracks temporary owners from calls, concatenations and interpolation within the declaration budget and drains them after use, inside conditional edges for short-circuit operands. Record and enum helpers visit string and bytes fields and active payloads. A hidden match binding preserves the subject across mutations. Return values and tail arguments acquire references before cleanup. The tail jump skips parameter acquisition on reentry. In the independent emitter a verified tail instruction transfers to `restart` after staging the new arguments and releasing outgoing bindings. That label follows the initial acquisition of parameter references. The project checker validates the call before stripping enclosing parentheses to recognize a direct self call returning the full result list.

## Verification

Compile accepted examples, compare stdout and process status, and check exact rejection codes for invalid programs. Exercise arithmetic boundaries with both constant and variable operands. Keep compilation and execution failures distinguishable. Arnie targets macOS on Apple silicon (ARM64) only.

## Diagnostic locations

The bootstrap represents T? as type index -1-T and reserves the encoding of void? for contextual absence. If the declaration pass sees a question mark or opening brace, it emits C wrappers with a presence flag and a typed payload. A guarded read copies only the payload. A signed local slot identifies the proving edge of a comparison. Branches save entry facts and intersect continuing exits using two integers per active optional local per nested split under the declaration budget. For ordinary optionals each integer encodes proven presence, unknown presence or a one-based index into a table of invalidation spans. The table shares one span across all facts lost at a loop and reuses capacity between bodies. Its capacity counts against the same 64 MiB. Each split visits live optionals per arm without enumerating paths. A linked stack of optional slots skips ordinary locals during splits and joins. Loop entry drops mutable proofs to account for back edges.

Each input pass counts raw line lengths before stripping line endings. A span stores integer coordinates so declarations survive buffer reuse and rewinds. The expression parser copies a local value and replaces its declaration span with the current operand range. It trims trailing spaces while preserving parentheses. The checker passes a primary span, an optional declaration and diagnostic details to one renderer for text and JSON.

## Ordered maps

Generated C keeps keys and fixed-width values in insertion order. A power-of-two index holds one-based positions with zero for empty buckets. Linear probing compares complete string bytes and keeps load at or below half. Collisions can make a lookup linear. Growth rebuilds the index. Replacement and shared insertion copy the visible entries and retain their managed contents. A unique append can reuse capacity because each map carries its visible prefix length. Lookup ignores positions beyond that prefix. A loop retains its input until exit.

Deletion first probes for a visible entry. A miss retains the original table. Removing the sole entry returns an empty map. Otherwise two contiguous copies skip the removed position. Reindexing the survivors closes probe chains without tombstones. Each surviving key and managed value receives one retain. The new table keeps the source capacity. A successful deletion typically costs linear work and extra space proportional to capacity. Clustering can make rebuilding quadratic in the number of entries.

Compile generated C with `-DARNIE_MAP_STATS` to report counters on stderr at exit after the first allocation. Growth counts initial tables and increases in capacity. Probes count each inspected bucket including the final bucket, across lookups, updates and reindexing. The maximum covers one bucket search.

The table owns each key and value through the last reference. Lookup borrows from the input until statement cleanup and uses the existing optional proof machinery. String ARC counters exclude the table itself.

## Native tests

The signature pass decodes names into the shared declaration budget. The body pass checks every suite while suppressing emission for the unused entry or test blocks. In test mode the C translation contains numbered functions and an index dispatcher. The driver builds once and executes a fresh process per index. Separate temporary files capture output and private failure coordinates without pipe backpressure. A failed assertion or checked arithmetic operation reports its expression span and exits the child. The parent waits, renders the result and continues. Isolation covers process memory and termination. Files, time and disk consumption remain shared host concerns.

## Native benchmarks

Benchmark mode reuses test isolation and dispatch. The emitter includes a C17 harness only for this mode. A volatile function pointer calls each pure workload and a volatile store retains each result. The child reads CLOCK_MONOTONIC around each batch. Compilation, process startup, warmup and output stay outside reported intervals. The driver reads the last checksum and sample vector after the child exits. It writes raw samples in order before sorting to compute median and MAD. Indirect calls, volatile stores, loop overhead and clock resolution affect the result.

## Host I/O

The record pass detects host names conservatively and builds IoError with the ordinary enum machinery. The generated variant constants share its declaration order. Host signatures in functions.h use the same argument checks and optional result guards as user functions. Effect propagation treats calls as direct I/O.

For streaming calls the compiler also embeds src/streams.h. A newest-first list links open stdio files by increasing integer ID. Lookup scans live streams. Each function saves the last issued ID on entry. Unwinding closes the newer prefix, even when the caller closed a stream out of order. Explicit close removes its node before calling fclose. A read copies at most 64 KiB of stack scratch into one ARC byte value. A writer borrows the supplied bytes through fwrite and records transfer failures until close.

The embedded src/io.h borrows argv and stream handles, copies successful arguments and reads into ARC strings and closes each opened file synchronously. Failed reads supply an inaccessible static empty buffer so discard and cleanup remain safe. Allocation failure aborts. On hosts with SIGPIPE the generated code ignores it around checked writes. After a failed write it leaves the signal ignored because stdio can retry at exit. Normal completion reports ARC leaks before returning the selected status.

## Declaration reports

Both hosts parse filters and unsigned byte limits with src/query.h. The independent host passes the filters and a decimal budget after the graph terminator. It caps the budget at the largest Arnie int, above the size of any report for a supported project. After all bodies and effects pass, src/syntax/inspect.arn walks top-level declarations in three groups. It combines parameter names and visibility from the token stream with resolved types and payloads from the project table. It counts encoded bytes including commas and reserves the longer closing sequence before writing any symbol.

The compatibility driver checks all bodies and import uses with C emission disabled. After successful validation, src/context.h walks resolved types and functions, reading interface requirements from their abstract blocks. Names come from checked identifiers and module paths from import components. Each query reads current sources without consulting the body cache. The byte limit controls stdout including framing. Memory still includes the checker tables and one serialized symbol at a time, which can exceed the requested output limit.

## Name resolution

The driver reuses the bootstrap directory walk for sorted source paths, import graph bounds and cycle checks. It passes module and path pairs to the embedded Arnie scanner without invoking the C declaration or body checker. Inputs must remain stable until resolution ends. The parser validates each token stream with node output disabled. The scanner expands interpolation expressions for lookup and restores original byte offsets.

The first pass in src/syntax/resolver.arn keys signatures and import aliases by module and name. The second follows those aliases, checks visibility and tracks reads separately from references. A stack removes bindings on DEDENT. Pending targets enter the active map after their initializer, including loop targets after the sequence expression. Import usage combines all files in the owning module. The report streams as it goes and retains the source graph in memory. Type-directed members remain outside this pass.

## Comparison checker

The driver passes one path and the typecheck mode to the embedded Arnie program. After scanning and a silent parse, src/syntax/checker.arn indexes function signatures and enum variants by token position. It uses the resolver's Unit and token helpers. No C semantic result enters this path.

The expression walk splits at top-level operators and argument boundaries. Blocks pass maps by value. A binding can record a base type, a proof, a pending obligation or a link to the error that guards it. At a join, keep equal facts and drop obligations only when both continuing paths checked the error. A terminating arm contributes no facts. Each function must end control flow. Propagate print effects through direct calls until no further functions become reachable, so a recursive cycle alone cannot justify DO IT.

Each join scans the incoming environment. Splitting an expression can rescan its token range, and a long chain of callers can require repeated passes. This implementation prioritizes a small comparison corpus. The bootstrap remains responsible for validation and emission.

## Differential harness

Make embeds src/conformance.py as bytes in the linked driver. The conformance command replaces the driver process with Python 3 in isolated mode. It resolves both executables before switching to a temporary directory and restores the same source before each observation. A fixed list and integer arithmetic keep the corpus independent of random library versions. Each child gets 30 seconds. The reference uses check with JSON output and the candidate uses typecheck. Only reference-accepted programs proceed to formatter preview and native execution. With the default compiler both checks run in Arnie. The project resolver remembers the first unused local until body checking finishes so an invalid initializer receives its type diagnostic first. Standalone resolve still reports unused bindings immediately.

The dual hosts pass their grammar selector to the embedded runner. Standalone uppercase hosts instead mark the corpus at link time. The same Python runner accepts `python3 -B src/conformance.py --names=uppercase build/dual` and `python3 -B src/conformance.py --corpus=uppercase build/uppercase/arnie`. It keeps reference and candidate argument lists separate. A supplied standalone candidate receives no dual options. The uppercase inputs are fixed source strings, with the same arithmetic generator as legacy mode. The regression records checks, format previews and native outcomes so that two early rejections cannot substitute for executing the six accepted cases.

## Typed stack blocks

The driver runs the bootstrap check path before invoking the embedded scanner in ir mode. The host supplies the same ordered module and file pairs as resolve, followed by an empty module marker and any runtime fragments. The Arnie scanner rereads each file into a Unit. Keep all files unchanged throughout the command. The Arnie pass in src/syntax/ir.arn collects import aliases scoped by owner, public flags, nominal layouts and function signatures across all units before lowering any body. Each body pairs a file ID with a token index. A local call uses the current owner and a qualified call follows its alias to the full module path. Tail-call detection compares the resolved identities. Dumps recover declaration spans from the original tokens after verification. Each function starts at block zero. Token indices supply stable branch labels. A conditional transfers to its first target on true and its second on false. A jump repeats its sole target. A short circuit pushes a constant on the skipped edge and joins with a boolean on either path.

Each stack value owns its references. Argument expressions push values from left to right. A call consumes its arguments and pushes its result, if any. The dump lists consumed types before produced types. Callees bind parameters from the top in reverse order. Reads of managed slots retain an independent reference. Binding or storing transfers that reference into a slot. Replacement releases the old value after evaluating the new one. Print and discard consume their operands. Scope exits unwind slots in reverse binding order. A loop transfer preserves the enclosing slots. A return or self tail jump first stages all outgoing values, then unwinds the entire frame.

src/syntax/verify.arn checks instruction shapes, typed stack suffixes, live slot names and types, and the exact stack and slot state on each incoming edge. Forward layout introduces each block before any back edge to it. Missing labels, duplicate labels, unclosed blocks and exits with live slots fail verification. The verifier checks calls against collected signatures and relies on bootstrap validation for source semantics. It checks complete field sets, projection types and constructor payloads. A contiguous case group must cover each variant once on a single live owner. Its fresh successors begin with the corresponding payload types.

The scanner reuses its resolver walk over quoted spans for public IR. It keeps nested expression offsets in file coordinates and supplies alternating literal fragments and expressions to lowering. The verifier requires a string at each even position of a join and checks printable scalar types in between. Generated C reads evaluated cells, formats numbers into separate stack buffers and copies the parts once before temporary cleanup. Each nesting level builds its own result.

Byte operations reuse the native UTF-8 validator and immutable string runtime. For string.decode and int.parse the emitter stages the native optional, then copies its fields into the IR layout. A successful decode transfers the retained reference. Invalid input returns an absent value.

Public IR encodes a string-keyed map with the suffix `[:]` on its value type. A lookup can introduce an optional layout even without an explicit type annotation. The emitter stages the result before overwriting the map cell, retaining managed payloads before temporary cleanup. Iteration loads keys and values from the same dense position of a saved map. Both emitters embed src/maps.h and src/map_stats.h. A shared element dispatcher handles records in lists and maps.

The public IR path represents a result list as a private record named with an underscore and the qualified function identity. Return expressions populate numbered fields in source order. Destructuring binds one temporary owner, projects all fields, releases the owner and consumes the operands in reverse order. Each discard consumes one operand. The emitter retains managed projections before releasing the owner.

An optional has a value and a presence flag. The none instruction zeroes the wrapper. Its ownership helper skips the payload when absent. Bootstrap validation proves guarded reads and optional projections before lowering. The graph verifier checks wrapper types and control-flow joins without repeating the source proof.

The emitter orders record definitions after their dependencies and uses C17 designated initializers to preserve declaration layout after evaluating arguments in source order. Each enum has an integer tag and a union. A switch copies the selected payload into operand cells before jumping to the arm. A hidden slot keeps the owner live until the arm exits. Recursive ownership helpers visit record fields and only the active variant. Each operand cell can hold the largest declared aggregate, so large records increase stack usage.

The verifier does not execute the graph or measure runtime reference counts. All graphs must pass before printing. Immutable list copies, linear slot searches and recursive token scans can make large inputs expensive.

In ir-opt mode the pass scans backwards from each discard, starting with one required operand. A comparison needs one additional operand, boolean negation keeps the count and each literal or read satisfies one. Reaching zero identifies a complete removable tree. Any other instruction stops the attempt. A separate three-row pattern removes retain, release-old and store on the same slot. The pass copies surviving ranges in order and reruns the verifier before buffering each result. No rewrite crosses a label. The second list and verification add time and storage even when nothing changes.

## C emission from verified graphs

After bootstrap validation, the driver passes the embedded runtime, strings and bytes headers as in-process arguments to the Arnie scanner. The emitter writes these only after all graphs pass verification. Generated translation units require no compiler objects or source files. The IR carries operator lines and allocation spans separately from the textual dump.

In `verifiedTypes`, the first jump or branch reaching a fresh block records its live slots and operand stack. Both maps must agree on whether an entry exists. Later edges compare the original signatures directly, including repeated targets and jumps back to an earlier block. Equal entries need no write. This avoids copying both maps to replace existing keys. Enum dispatch still requires fresh targets for every case.

src/syntax/emitter.arn assigns numbered function and slot names. Each operand depth has one union cell. An edge records the stack height restored by its target label. Each effect runs in its own statement so argument order survives C evaluation rules. Slot reads borrow until an ownership transfer. Calls borrow arguments and return owned temporaries whose pointers are saved before cell reuse. A store, return or tail jump acquires references before pending releases. A tail jump then replaces parameters and branches past their initial retains.

The verified emitter marks an immutable parameter as borrowed if the function never restarts via a self-tail jump. The caller owns its arguments through the call. Parameter slots targeted by stores and every parameter of a restarting function retain the original ownership protocol.

Each operand cell tracks a saved release, a borrowed parameter or neither. A field, list index or map projection can inherit a parameter borrow from the base cell. A projection from any other base acquires a reference before the emitter drops the base. This distinction matters when destructuring multiple results because the hidden result record can be released before the first binding acquires its value. Consuming an operand clears its lifetime information. Stores and returns still acquire references before releasing old owners. Cache format 8 invalidates older verified C bodies.

This experimental path still scans source prefixes for locations and copies strings while quoting literals. Large inputs may incur quadratic work. Runtime helpers are included even when unused.

At build time src/embed.awk turns marked sections of the shared runtime headers into ordered feature and source pairs. Ordinary embeds skip the markers. The IR driver supplies the pairs in process. A scan across all verified functions selects dependencies before printing any bodies. For example, float output and concatenation both require Part. The base contains the binary64 assertion, String layout and conditional statistics report. A slot read immediately followed by print passes the slot directly to the printer. No call, release or control transfer can intervene.

## Verified runtime and runners

Both translated roots and the current generated runtime compare strings and bytes by length first. Equal-length views of the same storage match immediately, as do empty values. The runtime rejects distinct first bytes before calling `memcmp` on the full length. Embedded zeros and multibyte text still participate in equality. A zero reference count marks an immortal literal. The inline ownership entry checks the count before requesting an update. Dynamic values retain the same overflow, cleanup and reporting paths. The original runtime remains available in the legacy build.

Public IR resolves module functions before trying a reserved `@host.` identity. The verifier checks argument and result layouts. The emitter adapts IoResult and IoHandle into numbered fields and embeds the same io.h and streams.h helpers used by native builds. Each function saves a handle watermark and releases newer handles before return or a direct tail jump. The generated entry supplies user arguments and returns the selected exit status.

In the default compiler, test and bench use the same paths as test-ir and bench-ir. The Arnie driver requires successful project checking before lowering. During lowering each selected graph keeps its quoted title. The generated executable writes NUL-delimited names when invoked without an index. Its indexed dispatch follows the same graph order, including repeated titles. The POSIX host reads this list from a temporary stream before launching cases. The mixed reference retains its existing C title collection. The Arnie scanner and backend run in a child whose stdout feeds a temporary translation unit. Only selected root bodies and ordinary functions enter this graph. The host links it and uses the existing runner to launch one process per case. Assertions and checked operations send failure locations through the runner's private channel. The shared benchmark helper measures the verified function.

## Scanner translation

`scanner-ir` uses the import inventory from `check-arnie`. The host passes module names, paths, a separator and embedded runtime fragments. The scanner parses each file and expands interpolations. The project checker and IR lowering share that unit list. The emitter starts only after every body passes verification. For `!flag.active`, lowering reads the field before applying boolean negation.

`tests/scanner_host.c` links just the generated scanner object and supplies runtime fragments. The test passes an explicit sorted syntax inventory and compares emitted C byte for byte with the driver output. It compiles the isolated result and checks token streams, error bytes and exit status against the existing scanner corpus.

## Driver translation

The generated driver sends driver-project-ir through the scanner-ir inventory path before driverCheck or driverGenerate can run. The project checker enables driverHosts and clears host effects for shadowing declarations. Full IR lowering uses the same private signatures alongside ordinary builtins. Graph definitions override host symbols during emission. The older scalar driver-ir retains its separate validation rules.

tests/driver_project_ir.py links the IR-generated scanner with tests/scanner_host.c alone and requires byte-identical regeneration of both compiler roots. It then links the two IR-generated objects with the normal C host to exercise dispatch, formatting, diagnostics and native commands. These are separate checks so native host services cannot mask a missing translation.

## Independent link

The mixed build embeds a copy of src/independent.c with local includes expanded by src/host.py. Its independent-host command exports the same source, including runtime fragments. Make translates src/scanner.arn with scanner-ir and src/driver.arn with driver-project-ir. Only these two objects and the exported host enter the separate link. The milestone test repeats the link in a temporary directory and checks the symbol table before running a compiled program.

The independent host shares the file inventory, formatter callbacks and process operations with the mixed host. It supplies owner/path pairs and runtime fragments to the generated scanner. For build and run it captures generated C in a temporary file in a child process. Only successful translation proceeds to cc. The generated driver controls execution and cleanup. No handwritten parser, resolver, checker or C emitter enters this link. The independent build gets its first translations from the default compiler.

## Independent fixed point

The opt-in host forks one child per root. Each starts with an empty inventory and enters the translated driver. Both write to one temporary stream with conditional directives between translations. The parent publishes that stream only after both children succeed.

`make independent-check` builds the frozen 0.23.14 independent and mixed compilers from a local Git archive. Both must emit identical scanner-ir and driver-project-ir bytes for the current sources. Stage 1 links those translations with the current exported host. Its first rebuild must reproduce the two checked-in seeds. Stage 1 generates stage 2, then stage 2 generates stage 3. The same C17 flags, host, private header and snapshot of Arnie inputs apply throughout. Each link compiles the same bundle twice. All three stages must agree on regenerated C, formatter bytes and example translations, including public interface C and the restricted scanner-ir rejection. Each stage also runs against golden outputs, the current mixed compiler's experimental checks and invalid inputs with known byte positions.

An instrumented link checks ARC reports for both components on each root. A clean link from saved C and the header must regenerate identical C. The older mixed compiler also runs its own example in a separate directory. Recovery is manual. No translation error switches compilers automatically. Shared runtime or compiler defects can survive a fixed point, and host binaries may vary across links.

## Remaining compiler work

- The default build still uses the bootstrap to generate the first scanner. The experimental scanner translation depends on the C runtime and a file inventory supplied by the host.
- `build/arnie emit-ir src/driver.arn` rejects private driver calls with E019. The private driver-ir command still checks a scalar subset. The full driver requires driver-project-ir and host definitions at link time.
- In the mixed build, source validation, module loading, case title collection, native linking and process isolation still depend on C. The runtime headers implement file access, stream management, storage and the benchmark clock. The experimental commands leave default generator selection unchanged.
- The restricted `scanner-ir` command and case runners reject interface-valued signatures. The graph limit is 128 input files and expression lowering allows 128 recursive steps.

## Native command driver

Make uses the private driver-c mode to compile src/driver.arn with the private zero-argument and indexed host calls listed in src/native.h. The linked entry arnie_driver receives the original argument vector after shared option parsing. It validates the run delimiter, opens inputs through the host, selects checking or C generation, requests the corresponding output and sequences linking, execution and cleanup. Ordinary sources have no access to these calls. The compiler source needs this special mode to resolve them.

The host keeps the source graph, options, raw path bytes and generated C stream. It still checks and emits the full language. The process adapter in src/process.h supplies an argument vector to cc, redirects only the compiler's standard input and waits for the specific child, retrying interrupted waits. The program inherits standard input and receives the original argument suffix. The bootstrap, test and benchmark paths share these process operations. This stage does not establish self-compilation.

## Formatter and diagnostic comparison

The release driver routes each validated action in src/driver.arn. The host retains command-line option parsing, module discovery, process creation, test capture and atomic file replacement. For formatting it opens a temporary stream and re-enters the generated driver with an internal action. The host supplies physical lines, header recognition and byte access. Arnie tracks indentation widths and variant headers, spaces token boundaries and recursively formats interpolations. The host validates the candidate before publishing any bytes. The C bootstrap retains its own formatting loop as the reference.

On a JSON source error the checker supplies three spans and nullable fields. Arnie chooses the schema, numeric coordinates, related locations and field order. Host quoting preserves raw path bytes. Diagnostic rendering ends the failed command. Test and benchmark summaries retain their separate host encoders.

Like conformance, parity launches an embedded Python script in isolated mode. Its reference is the executable the caller selects. The default and mixed hosts use the same comparison scripts. The default's verified IR emitter and the bootstrap's handwritten C emitter produce different source bytes. Parity counts these even if native behavior agrees. Run `build/bootstrap emit-c src/scanner.arn` and `build/bootstrap driver-c src/driver.arn` to reproduce the frozen compiler inputs. The syntax module is imported by the scanner.

Repository tests compare mixed C with bootstrap C and default C with the separately linked independent compiler. Both compiler translations also match their checked-in seeds. Across emitters the fixture harness compares diagnostic bytes, formatting and exit status directly, then compiles and executes successful translations. It runs trusted fixtures only. The public parity command never executes a supplied program.

## Mixed compiler fixed point

Run `make self-check` on macOS ARM64. tools/selfcheck.py extracts commit 8705de5c74cd2b78f94ad93d5badcd33efdb071a (0.22.1) with git archive and builds just build/bootstrap as stage 0. No installed compiler or existing build directory supplies an input. A temporary snapshot supplies the same Arnie modules, runtime, C host and Makefile to each of three clean trees. The host toolchain and flags stay the same throughout.

Make normally translates the two Arnie units with build/bootstrap. The self-check overrides GENERATOR to use stage 0, then the preceding build/arnie twice. Each build also creates a local bootstrap for embedded runtime includes and reference tests. The generated driver handles driver-c through its existing generation and publication path. The host enables private calls only for that translation and fmt-driver.

The check compares both generated units with fresh output from the resulting compiler and compares the two stages across the example and rejection corpus. It runs make verify with build/arnie marked old so Make preserves each tested executable. The mutation test changes and removes bytes from sample outputs passed to the same comparator. This proves reproducibility of the Arnie units under the shared C host. Full-language checking and C generation still depend on handwritten C, so the result does not establish an independent Arnie implementation.

## Self-build profiles

The host brackets collect and the body pass including import checks. The clock excludes opening the root, writing the runtime preamble, final flushing, publishing C and running cc. The allocator counts successful resize calls during each interval. getrusage samples process RSS at each boundary. Serial mode keeps all of this work in one process. The host reads file sizes from the open descriptors before closing imports.

The self-profile target builds the same frozen bootstrap as self-check. It runs both executables on the current scanner and driver sources and two fixed errors. It compares exit status and both streams byte for byte on every timed round. Separate candidate invocations instrument the passes and must reproduce the reference C. The reference predates instrumentation. Both paths share the C checker and emitter design. This comparison leaves the default generator unchanged.

## Independent project checking

The driver routes check-arnie and check-driver through driverResolve before driverCheck. The C host opens and sorts files, follows import prefixes for directory discovery and passes owner and path pairs to the scanner. It skips next_line, collect, compile and the native body pass. The Arnie scanner rereads the files, parses each unit and expands interpolations with original byte coordinates. Inputs must stay stable throughout discovery and checking.

In src/syntax/project.arn the checker validates import edges, then resolves lexical scopes without emitting the resolve listing. A graph-wide signature table uses the same qualified names, layout fields and builtin types as IR lowering. The body walk shares control flow with typecheck. The project path checks calls, member accesses and collections and tracks which error guards each successful result. Reassigning a guard breaks that link even if only one continuing branch changed it. Effect reachability starts with observable operations and propagates through callers to a fixed point. The driver variant supplies the private signatures also used by driver-ir.

Run `build/arnie check-arnie src/scanner.arn` and `build/arnie check-driver src/driver.arn`. For the comparison, tests/project.py runs native check or driver-c separately. Native results never feed the experimental commands. See [remaining limits](./spec.html#experimental-project-check).
