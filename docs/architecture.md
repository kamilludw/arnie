---
title: Compiler architecture
section: INTERNALS
---
# Compiler architecture

The bootstrap is a host-native C17 program. It validates the root and its imports and emits one C17 translation unit for a local C compiler. The front end owns language semantics. The host compiler handles machine code and linking.

## Native build diagnostics

src/driver.h consumes a final `--json` on a plain build and enables the existing source renderer. Both src/driver.arn and the bootstrap call driverGenerate before driverDestination. The C checker and emitter complete translation to a temporary stream before any destination check. Only driverLink hands that stream to cc.

src/inputs.h follows links and compares device and inode for the running compiler, omitted root tests, locked package sources, manifests and loaded inputs. An absent destination can proceed to the linker. A failed identity check blocks linking. src/process.h renders the reason with the original output operand without assigning a source location. The independent driver retains its own CLI.

## Bulk byte construction

The C checker registers `bytes.fromInts` as a checked, allocating call with an integer list argument. The native feature scan selects src/from_ints.h with list and short byte support. The helper borrows the visible list and returns the static empty value or delegates a singleton to octet. For longer lists, each eight-byte slot supplies one byte of the result. The signed list length fits the header, payload and terminator calculation on ARM64.

The helper checks each integer before writing to the inline payload. A bad value discards the unpublished block before calling bounds, including when a live HTTP handler can recover. On success finish_string writes the terminator and registers ownership at the call site. The result retains no list storage.

## Bounded list appends

In src/arnie.c the native checker records the first logical row, index and captured list length or literal count for an iteration. A slice already has its checked snapshot length. The direct assignment path in src/list_expr.h keeps the item ID until the next logical line confirms the end of the body. Only a single direct append back to its first argument qualifies. Branches, extra statements, text cursors, maps, sets and condition loops retain normal growth.

The C preamble precedes body checking and cache lookup. During record collection, src/records.h checks all logical lines across modules for the spelling `append`. A match in unrelated text can include an unused helper. Only a checked loop can call it.

On the first turn, after the item expression, src/list_reserve.h checks the projected length and byte size with list_fits. It skips hints over 64 MiB or when the count is at most one or no larger than the existing length. A shared, static, shifted or partially visible buffer stays on its existing path. A failed speculative allocation leaves the original list intact. A successful request for a fresh list allows direct writes at the loop index if the item does not read the target. Each write retains managed contents and advances both initialized and visible lengths. Other cases use list_push with its normal ownership and capacity checks. A later fault can leave some reserved space unused.

## Stream handle lookup

In src/streams.h each live Stream belongs to both a newest-first list and a binary digital search tree. The list has a reverse link for constant-time removal and preserves scope cleanup and SQL queue order. The tree starts at ioRoot. Parallel HTTP handlers keep both roots thread-local and share the atomic serial counter.

At each node ioFind compares the full ID. On a mismatch the next low bit of the requested ID selects one of two children. After 63 edges the path specifies every bit of a positive signed ID, so even a miss visits at most 64 nodes. Sequential opens distribute across both branches. Sparse IDs can share long paths.

Files, sockets and SQL handles enter the index on successful acquisition. A refused close keeps both links intact. On removal ioDetach promotes a descendant leaf into the vacated slot. It shares the path to that slot and preserves the depth of both remaining subtrees. This also removes temporary connections when a SQL pool takes ownership. No separate index allocation survives a close. On ARM64 each record adds three pointers and the root adds one pointer per stack.

## Direct list iteration

The outer expression of a collection header receives an IterationSource. In src/list_expr.h the scalar initializer can supply its static array and count when the closing bracket ends that header. For other direct literals the normal checker emits the expressions in order. It saves up to 16 value IDs and delays list appends. The emitter copies those values into one fixed array before the body. Only int, float, bool and pointers to plain static strings qualify. The 64-slot allowance resets at each top-level body and counts nested and sequential sites together.

When a managed expression, a size limit or a postfix requires a list, the emitter appends saved values in order and uses the existing ownership path. No element expression is parsed twice to make this choice. For a direct array the hidden snapshot slot in src/arnie.c is borrowed. The loop uses its ordinary index, coverage branch, item binding and exit cleanup without retaining or releasing a list. Arrays stay local to generated code and never escape as list values.

## File read memory usage

The mixed compiler and C bootstrap embed the same ioRead in src/io.h. For regular files, fstat on the open descriptor supplies a size hint. Without one, including on pipes and test fixtures, start at 8,192 bytes. Read into the payload after the String header. The spare trailing byte can receive the first byte beyond the hint, so an exact fit reaches EOF without growing. Check the payload limit before doubling. Positive short reads continue unless EOF or an error intervenes.

Before publishing a result, close the input and resize any mismatched allocation to the exact header, payload and terminator size. This keeps the inline size inferred by the per-thread cache accurate. The shared finalizer in src/strings.h writes the terminator and registers one owned value only after the address is stable. A read or close failure discards the unregistered buffer, returning reused storage to the cache if eligible. The allocator can move storage during resizing. No second full-file copy is required by the runtime.

## Character slices

The C checker registers `string.slice` as a pure, checked call with an allocation site. Native feature discovery selects the scalar decoder and byte slicing helpers without requiring lists. The runtime walks validated UTF-8 with `next_scalar`, recording the byte offset at the lower bound and stopping at the upper bound. It checks for exhaustion before reading another scalar.

After validating both positions, the runtime passes the byte offsets and original call site to `slice` in src/short_strings.h. The byte helper retains a full input, shares a static short result or allocates just the selected bytes with their header and terminator. Ordinary temporary cleanup releases the arguments. Character range failures have their own message and follow the same checked failure path as byte ranges.

## Streaming character iteration

The native checker passes an iteration context only to the outer expression in a collection header. After checking the arguments, a direct `string.codePoints` or `string.split` with a literal empty separator at the end of that header can supply its source string to the loop. This takes precedence over constant splitting. Nested calls, slices of the result and computed separators still use list values.

The hidden loop local retains the original string before argument temporaries are released. A byte cursor advances by one scalar before the body, so `GO ON` and discarded items make progress. The separate index counts iterations. Integer items use `next_scalar`. String items use `text_next` and an owned byte slice. The ordinary scope cleanup releases each item on fallthrough, continue, break or return and drops the snapshot on loop exit. No runtime layout changes are needed.

## Constant string splitting

In functions and loops, the emitter in `src/arnie.c` inspects argument spans after the C checker validates `string.split`. One-time entry and test calls keep runtime splitting to avoid permanent storage and preserve allocation accounting. It accepts two plain literals with optional grouping and decodes escapes with explicit lengths, preserving embedded zeros. The compiler budgets scratch space for the two source spans and one size_t per decoded separator byte. It keeps the ordinary runtime call if either argument is dynamic or the scratch space would exceed the 64 MiB declaration budget.

For a nonempty separator, the compiler builds a KMP prefix table and resets the matched length after every hit. The final field can be empty. For an empty separator it advances by UTF-8 scalar boundaries. Matching takes linear time in the combined lengths. Each nonempty result uses a static array of terminated String values, a pointer array and one Storage header at the call site. An empty list uses a null store. Generated data grows with input bytes and field count. Separate sites can duplicate data.

Zero reference counts mark the fields and storage as immortal. The header has no spare slots or snapshot claims. Readers need no initialization lock. Append, direct append and replacement all copy before writing, so a task can change its local value without affecting any reader. Retrieving the original list takes constant time.

## Text case conversion

The native feature scan selects `src/text_case.h` and `src/case_data.h` for lower and upper calls. The shared decoder in `src/next_scalar.h` reads validated UTF-8 by byte length. Binary searches select full UTF-8 replacements and classify sigma context. Lowercasing remembers the last significant input scalar's Cased flag. Lookahead skips case-ignorable scalars and stops by the next sigma, so those scans cover disjoint spans. With fixed tables, time is linear in input bytes.

The generator checks that each replacement fits in six bytes and occupies at most three times its input width. The runtime checks multiplication before allocating that buffer, copies the result into an ARC string with the call location and frees the buffer. Ordinary native string length and allocation limits apply.

Download UnicodeData.txt, SpecialCasing.txt and DerivedCoreProperties.txt from the [Unicode 17.0.0 database](https://www.unicode.org/Public/17.0.0/ucd/) into one directory. Run `python3 tools/text_case.py /path/to/ucd | cmp - src/case_data.h`. The generator verifies pinned SHA-256 digests and embeds the Unicode License v3 from tests/unicode/LICENSE. Builds and tests run offline.

## Small allocations

In ordinary mixed and bootstrap output, src/strings.h keeps one malloc block per exact requested size from 25 through 96 bytes. The 72 pointers occupy 576 bytes on ARM64. Their blocks total at most 4,356 requested bytes, excluding allocator overhead. A miss calls malloc. A second release into an occupied slot goes straight to free.

An inline string has a fixed length and a trailing zero. A growing byte buffer has a capacity word and bypasses the cache. src/lists.h reuses only the fixed Storage header. src/maps.h reuses only four-key arrays. Growth doubles capacity and shrinking creates another table, so a resized key array cannot enter this cache. List payloads, map values and hash indexes keep their original allocation paths.

The final owner releases nested values and removes any ARC record before returning storage to the current thread. A worker can therefore release a value created elsewhere. src/arnie.c drains the slots on normal entry completion and explicit exit. Nested entries such as mixed formatting restore the enclosing slots. src/tasks.h drains each real task call before returning or accepting another job. Inline tasks share the caller's slots. Other threads without an active entry or task use the host allocator.

Native test, benchmark and allocation profile commands keep direct host requests. Public IR and independent builds keep their existing allocation behavior. See [measurements](./performance.html#09994-small-allocation-costs).

## Stream writes

In src/streams.h, ioOpen sets Darwin `F_SETNOSIGPIPE` once on each output file description before issuing a handle. Failure closes the new file. Darwin can then report EPIPE through stdio without delivering SIGPIPE. The setting covers buffered submissions, explicit closes, borrowed stream completion and automatic cleanup. No per-write signal action or extra stream storage is needed.

The C emitter in src/functions.h and the public IR emitter in src/syntax/emitter.arn retain signal guards for ioWrite, ioStdout and ioStderr. Fragment drains keep their own guards. See [stream writers](./spec.html#stream-writers) for the limitation on duplicated descriptors.

## Buffered output fragments

The native feature scan in src/records.h selects src/fragments.h for `ioStdoutFragment` and `ioStdoutFlush`. The feature bit participates in the shared body cache key because imported print sites can need different code. Programs using only immediate writes keep the existing generated calls.

Each append copies into a static 8 KiB array under stdout’s recursive stream lock. A full block, explicit flush, immediate stdout write or print drains pending bytes. The drain clears the pending count before submitting data, guards the transfer against SIGPIPE and checks both stdio operations. A print has no result, so its failure remains pending until a checked drain or final cleanup. The common entry epilogue also runs after explicit exit. See [buffered stdout](./spec.html#buffered-stdout).

## Buffered readers

The native mixed compiler and bootstrap emit `ioReadByte` from src/streams.h for line, CSV, JSON and XML reads. Each file handle owns its FILE. Pure worker tasks cannot do I/O and parallel HTTP handlers have thread-local stream stacks. This lets the reader use `getc_unlocked` on its private stream. Darwin expands the buffered path to a count check and a byte load with cursor advancement. Stdio still refills an exhausted buffer and reports EOF and errors.

Using the existing stdio buffer keeps `ungetc` lookahead, chunk reads and codecs on the same cursor. A pipe can supply a short prefix without waiting to fill another buffer. The runtime still counts consumed bytes, checks offset overflow and latches transfer failures. No new stream storage or cleanup is needed.

## Integer formatting

The C emitter and public IR use `decimal` in src/strings.h. The caller supplies 21 bytes. Converting a negative value to uint64_t and subtracting it from unsigned zero gives its magnitude even for −2⁶³. The helper writes a terminator at index 20, then fills digits backwards at least once, followed by a minus sign if needed. At most 19 digits and one sign fit before the terminator.

The returned Part borrows a suffix of the buffer. Direct print passes its terminated bytes to puts. The IR emitter selects both part and decimal even when printing is the only operation. Interpolation gives each integer separate storage until the join copies it. `string.fromInt` copies the same span into an owned result. Structured logging consumes the length and bytes before returning.

## Short string storage

The native feature scan selects `src/short_strings.h` for slice and fromInt calls, text operations, graphemes and JSON. The public IR selects its table with the site fragment. One empty String and 256 single-byte Strings need 257 headers and 513 payload bytes including terminators. Each has a zero reference count, like a literal. Every payload has a trailing zero beyond the recorded length, even the one containing a zero byte. Static initialization completes before any task can read a value. The table has no entries keyed by input strings and needs no lock or eviction.

The runtime checks bounds before converting an octet or reading a partial slice. Text extraction uses the same slice helper. `src/json_values.h` selects the byte by value before the input buffer can move. A longer token still owns a copy. Static strings never satisfy the sole-owner checks in byte writes or appends. Ordinary concatenation, interpolation and writable buffer construction keep their allocation paths.

## Repeated pure calls

During signature collection src/functions.h marks parameterless pure functions with a REPEAT and one int, bool, [int] or {int: int} result. The C emitter in src/arnie.c buffers each candidate body until it has checked all paths. Calls through the function dispatcher, callback arguments, task scopes and task operations disqualify the body, including a recursive call after an early return. This avoids locking across nested user code. Programs with listener trap recovery and native profile, trace, test and benchmark runs bypass the optimization.

The stack check precedes the lookup. A normal return acquires ownership and unwinds local temporaries before reaching a common completion label. One function-local static holds the result, with a separate ready flag for empty collections and zero values. The cache keeps its own reference until process exit. Each caller owns another reference, so updates copy shared storage. Neither eligible collection type holds managed elements.

In task builds, a mutex serializes first use. A waiting caller checks the atomic flag again under the lock. Only the first thread runs the body. It publishes the fully initialized result before releasing the lock. Later readers skip the mutex and retain the published collection using the runtime's atomic reference counts.

## Constant table literals

The native emitter tracks loop depth in src/arnie.c, including repeated conditions. In functions and loops src/map_expr.h scans ahead using the scalar list recognizer and skips escaped string bytes. It restores the cursor before ordinary parsing. This keeps the same diagnostics, insertion order and duplicate handling. An empty literal needs no table. Interpolations, calls and other expressions use ordinary construction each time.

Generated C keeps one block-local static Map per eligible site. First use transfers the completed temporary into that slot. Every evaluation retains a reference in the original temporary owner slot. The permanent owner prevents a later update from observing unique storage. Only static strings and unmanaged scalars can remain in the table. Storage is bounded by the sum of the capacities of reached sites and persists until process exit.

Task builds guard initialization with a mutex per site. The initializer cannot call user code. A sequentially consistent atomic flag publishes the completed table and lets later readers skip the lock. A reader that waited for the lock checks the table again before constructing it. Shared references use the existing atomic collection counts.

## Immutable record updates

In src/records.h the constructor distinguishes an initial named field by looking for a single equals sign after the first identifier. Otherwise it checks a base expression before parsing replacements. The same declaration-indexed array tracks initialized fields in both forms. The emitter evaluates expressions in source order and builds one C aggregate in declaration order. Each slot reads either a replacement temporary or a field of the saved base. Ordinary expression lifetimes keep both sources alive until the result acquires ownership. No intermediate owned copy needs to release overwritten fields.

The compiler uses one integer slot per field within the existing declaration budget. The generated initializer has one entry per field, even for a single replacement. Managed storage can remain shared. Public IR and independent builds still require full constructors.

## Structural equality

In src/records.h the ownership traversal marks comparable types in dependency order. A map field or a noncomparable child prevents generation of that record's comparison helper. Only a comparison in emitted code queues a helper. A declaration at the call site lets the emitter write definitions at the end of each module, including helpers for nested types discovered while draining the queue. A module suffix keeps these definitions independent across cache entries and parallel workers. Each record helper borrows pointers to both values, skips absent payloads and compares fields individually. Typed list helpers scan visible elements in order. They cannot skip shared storage because a float or an enum payload may contain NaN. The generated set helper checks counts and probes the right table for every visible key on the left.

The native emitter evaluates both expressions into temporaries before calling a helper. Helpers stop on the first mismatch and allocate no collection storage. Stack use follows the nesting depth. Work follows the elements and bytes inspected, including repeated visits to shared values. Set lookups can take quadratic total probes under collisions. Public IR lowering reserves its equal instruction for enums.

## Shared list reads

The C emitter borrows nonoptional list parameters from their callers, including task frames whose owners survive every join. A function that can take ownership of its first argument keeps the ordinary ownership protocol for every list parameter. A second argument can refer to the same storage after the caller's slot has been cleared.

src/arnie.c marks borrowed parameter reads with PARAM_OWNER. src/list_expr.h pins that input across list.append so a concurrent writer cannot see a sole owner and relocate the items. A mutable local copy already owns a reference. The task projection rules still pin collection fields used for updates. An immutable binding of a string or bytes with INDEX_OWNER shares the enclosing list's lifetime. Temporary or mutable sources require independent ownership.

Each borrowed parameter has its own generated ownership flag. At a direct tail jump src/functions.h recognizes an unchanged borrowed list by its local ID. It skips both the retain and the matching cleanup for that jump, preserving the flag. Other arguments acquire snapshots before unwind, including swapped lists and record aliases. This allows a single jump to forward one list and replace another without disturbing either lifetime.

## Record iteration ownership

The C emitter in src/arnie.c marks reads of immutable locals with SCOPE_OWNER. Field projections preserve that lifetime. A list subscript with a stable owner gets INDEX_OWNER so a direct immutable record binding can borrow the element. Other expressions default to NO_OWNER. REPEAT already pins its input across every iteration. Both sites use src/arc.h to check eligibility. In serial code they can borrow a record containing a collection. Appends and new map entries preserve the original visible prefix, and destructive replacement requires an assignment target. Task and parallel server programs retain the extra reference for these records because another reader may observe the same backing store during growth. The separate parameter rule still excludes nested collections.

For HOW DO I LOOK the emitter keeps a synthetic owner for a managed temporary or mutable subject before dropping expression temporaries. An immutable subject can supply its own lifetime. The arm's scalar payload bindings borrow from that subject. Native enum payloads are limited to scalar types.

The scope_borrow flag skips local releases on every exit. It is separate from parameter borrowing because a direct tail jump turns parameter snapshots into owners. Assignment, return, capture and tail argument emission still secure escaping values before cleanup. Task arguments remain live until join. Existing field pins protect collection stores during parallel updates.

## Read-only record arguments

In src/records.h the existing postorder traversal marks records that hold a list, map or set, even through optional and nested fields. These records keep the extra owner that prevents an update from treating shared storage as exclusive. The first argument of a transferable call keeps its existing protocol, including when the caller passes a null source.

An interface argument can borrow its tagged wrapper. The only way to read a field through that wrapper is to dispatch to a concrete implementation. The method applies the concrete record rule to self, retaining the receiver when it contains a collection. The existing task projection pins still protect nested stores.

For other managed records src/arnie.c skips the entry retain. The caller keeps locals and temporary owners live while the callee runs, including until child tasks join. Escaping results, local bindings and captures still acquire references. Cleanup in src/arc.h skips borrowed records until their ownership flags are set. On a direct self return src/functions.h retains every record snapshot before unwinding and sets its flag before restarting. The next unwind releases those snapshots, even after a swap or an early exit. The C calling convention and by-value layout stay the same.

## Owned byte buffers

For a complete byte concatenation assigned to its first local, src/arnie.c emits append_bytes. In src/strings.h a growing allocation has one extra size_t between the String header and the bytes. Ordinary strings still start their payload immediately after the header. Growth reserves the larger of twice the old length and the required length, subject to allocation bounds. A sole owner with enough space moves the suffix before changing the length and restoring the trailing zero. Self-concatenation therefore reads the original range. Growth and shared inputs copy both operands before normal assignment cleanup.

The native emitter initially writes a zero reuse flag for each endian write. A direct binding keeps the flag position and source identity for one statement in the same block. Only a complete `RESULT != NO CHANCE` guard followed by an immediate `SOURCE = RESULT` in the true arm can patch the flag in the seekable C output. The ordinary checker still checks both statements. Other conditions, intervening reads and different targets retain the copy path. In src/fields.h range and value checks finish before any store. Both helpers retain a reused result through assignment cleanup. Static data has zero references and aliases have more than one, so neither permits mutation.

Repeated single-byte appends to an exclusive local copy linear total payload. A successful exclusive field replacement writes only the field. Shared buffers, retained earlier results or other control flow can still cost one full copy per operation.

## Root project tests

The native driver selects the entry, one test or all tests in src/inputs.h. A directory probe lets the loader filter manifest root tests before counting or opening sources. It still checks regular files and protects output aliases by inode. Manifest validation follows source selection to preserve diagnostic paths. Directory tests put main.arn first and sort the remaining files by bytes. Direct operands keep the requested stream first, including the formatter's temporary candidate. Library formatting first looks for an ancestor project to preserve sibling lookup inside imported modules.

The checker sees one root module. A test helper can satisfy a reference in main.arn during testing. A separate production check catches that dependency. Generated C, cache keys and build reports consume only the selected graph. The independent host defaults to the production graph.

## Unconditional true loops

The C checker tries the single token `AFFIRMATIVE` after ruling out iteration headers. If the logical line continues, it restores the cursor and checks the whole expression normally. For the literal alone, the emitter writes the same infinite C loop as bare `REPEAT`. Coverage allocates the usual outcome pair and marks the true point on each visit without emitting a false exit.

Each suite passes its loop target through branches and match arms. Nested loops create fresh targets. A checked `ABORT MISSION` creates an exit label on its target. Without that label the unconditional loop stops the enclosing path. Both spellings use the same handle join without a zero-iteration path.

## Compound optional proofs

The shared C checker in src/arnie.c parses each flat chain once. While checking the next operand it assumes all preceding operands succeeded for `&&` or failed for `||`. Each newly proven ordinary optional saves its one-based slot, previous flow and link to the preceding proof. The checker restores the saved flows at the end of the chain, including any earlier assignment or loop diagnostic location.

The sign of Value.proofs selects the branch that can reuse this list. Negation flips the sign and a local read clears it. Nested expressions contribute only proofs for the required path. The checker applies them before a branch or loop body and uses the existing joins. Lists use indices across reallocations and share the declaration budget. A statement can reuse space after enclosing conditions, which stay live across both arms.

Bound errors use the separate direct comparison and assertion rules. The emitter still evaluates the left operand once and releases temporaries inside the conditional block for each right operand.

## Native built-in call diagnostics

The shared C checker keeps the host lookup in src/functions.h. At an unresolved call it checks the `io` prefix and next letter before applying user naming rules. For host signatures ending in a callback, a bare word immediately before the closing parenthesis reveals a short argument list while there are still scalar slots to fill.

In src/arnie.c the strict checker recognizes a qualified call by its namespace, member and opening parenthesis. Statement and multiple-target contexts reuse the expression checker for operation lookup and argument checking. The two byte readers still use the multiple-result invocation path. A helper trims the space before the opening parenthesis for both native diagnostic renderers. No runtime or public IR changes are required.

## Native recursion diagnostics

The mixed driver and bootstrap emit src/stack.h once for a translation with named functions. On Darwin ARM64 a non-inlined helper samples the stack below the caller’s fixed locals. The distance between frame records estimates another similar call. Each thread caches its own pthread stack bottom plus 256 KiB. This estimates repeated large frames without a recursion counter or a return hook. A single larger call can still cross the boundary before its first check.

Check before retaining arguments, entering the profiler or reaching the restart label. A direct self tail call jumps past the check. Live handlers can return a dummy result immediately. Ordinary serial failures reuse the checked source table outside cached bodies. Cases use the existing trap metadata and concurrent programs retain their task diagnostic.

## File-local runtime diagnostics

The native emitter packs the one-based byte column above the 32-bit graph line in one unsigned 64-bit argument to checked arithmetic and bounds helpers. The value travels with the expression. Each multi-file translation emits a table of input line bases and escaped relative filenames after discovery, outside cached bodies. A failure walks back to the last base strictly below the graph line and subtracts that base. This handles empty inputs and source renames even when a cached body is reused. The logical module directory and the source basename keep registry and vendored builds identical. Successful operations skip the lookup. Only the failure path locks stderr. The external checked arithmetic ABI is unchanged.

Test and benchmark children retain their private graph line and thread-local span metadata. The parent uses the original input table to resolve the path and local line for checked failures. JSON byte offsets already refer to the original file. Live handler recovery still precedes reporting.

## Explicit programmer errors

The native suite checker recognizes the unqualified statement `trap(EXPR)` after checking for legacy bindings. It reads a single string, checks pending errors and marks the path stopped. Generated C writes the message by length while its owner is live and calls exit(1). There is no unwind. The emitter escapes source path bytes as octal and omits the checkout prefix. The module cache includes the source path for files with possible trap sites so a rename cannot reuse an obsolete location.

In tests and benchmarks the generated child sends kind 6 and the span of `trap` on the private metadata line, then writes the raw message. The parent streams those bytes from the existing seekable file, escaping them for JSON. This preserves embedded zeros without a fixed message buffer. The property runner keeps the original failure file open during shrinking.

Outside a live HTTP handler, generated C locks stderr with `flockfile` before the first write for an explicit trap, checked arithmetic, a bounds failure or task stack exhaustion. The reporting thread keeps the recursive stream lock through exit(1). Other tasks cannot insert a prefix, append private metadata or exit during a long message. The lock is taken only on failure, after evaluating the message. The emitter defines ARNIE_CASE for ordinary tests and benchmarks so scheduler traces cannot precede a private record. The deterministic runner already unsets ARNIE_TASK_TRACE, preserving trace support when replaying its executable directly.

## Short-circuit assertions

While checking NO FEAR, the C expression parser keeps the one-based slot of a leading error absence check in Value.assertion_guard. Each && reinstates that proof while checking its right operand and restores the previous flow before continuing. The ordinary signed branch fact stays separate. A disjunction drops the slot and a stored value cannot carry it into a later assertion.

At the end of the assertion the checker changes an unknown original error to checked. It leaves existing branch proofs and replacement states intact. This costs one slot index per expression value and no new flow snapshots. The emitter still evaluates the left operand once and drops right-side temporaries inside the generated conditional.

## Returning local handles

The native host signature table marks the ten operations that allocate a new handle ID. During vet the checker marks the first bound result of each such call. A bit in Value follows copies, including optional conversions. The return checker queues V004 at each marked expression. The ordinary project check must succeed before any queued findings are printed.

When streams are enabled, vet snapshots two bits of information per live slot at a branch, the incoming mark and the union of continuing marks. The array uses two bytes per slot per active branch under the declaration storage budget. Local indices survive table growth. The separate optional proofs still require agreement on all incoming paths. Break and continue contribute to the enclosing loop snapshot. This one-pass analysis does not revisit the loop header. The emitter and cleanup sequence are unchanged.

## Named constants

During signature collection the native checker indexes constants by name and module. It saves each logical declaration line with physical offsets for diagnostics. These copies and the index share the 64 MiB declaration budget. Before checking bodies, a depth-first walk evaluates every initializer with C emission disabled. It reuses the expression parser and checked integer operations. Active references reveal cycles, completed values are reused, and recursive evaluation shares the 128-level expression limit. Release the source copies after evaluation.

Each read emits a scalar literal in the consuming body. No global storage, initializer calls or ARC transfers are needed. Module workers inherit the completed values. Discovery already includes every logical top-level line in the shared cache key, so even a private dependency edit invalidates consumers.

## Explicit exit

During discovery the native reader records whether a statement starts with the exit keyword. This bit participates in the shared module cache key so adding an exit in a dependency also rebuilds its callers. The suite checker reuses the effect, pending error and stopped-path rules. Both formatters count the comma before BABY as a token.

Only translations containing the keyword need a pending status. The emitter checks it after effectful user calls and hosts with callbacks. On exit a function cleans up its frame and returns a dummy C value that its caller ignores. Lambda arguments remain borrowed. Visitors stop and scoped hosts finish cleanup before propagating the status. Pure worker threads never set it. Entry completion runs the ordinary reports and returns the status. Generated cleanup code at a call site scales with the number of live owners.

## Physical and logical lines

The C reader looks ahead one physical line for a member dot and tracks open delimiters with src/layout.h. It skips entire string literals, including nested interpolations. On a continuation it fills the trailing comment and line ending with spaces, keeping byte offsets unchanged. A table of continuation starts maps parser pointers back to physical lines and byte columns by binary search. The first row still identifies the statement across compiler passes. Selecting an input clears lookahead and line offsets.

The bootstrap formatter and generated driver keep the original physical lines. They use the same delimiter scan for continuation indentation and leave suite widths alone until the next statement. The host returns a negative header for these lines, encoding the extra indent as minus one minus the header. Both production builds check the formatted candidate before publishing it.

## Preserving an installed compiler

The three native drivers share the destination check in src/inputs.h. For an existing output on macOS, ask dyld for the running executable path, then compare the device and inode returned by stat for both paths. This follows symbolic links and catches installed hard links. Reject an unresolved compiler identity before linking. The extra check uses space proportional to the executable path and reads no file contents.

Run tests/recovery.py with the previous trusted source directory. It packages each release once and checks both formats in temporary homes. A successful remove after the refused build demonstrates that the manager still recognizes the installed link. The final smoke build uses the restored old package. No persistent machine installation or project data migration is involved.

## Candidate compatibility checks

Both native builds classify formatter operands in src/driver.h before dispatch. With two operands only an exact mode name in the first position takes precedence over the second. The file reader, parser and formatter receive the same paths and modes as in the flag-first form.

Run tests/candidate.py with previous and candidate compiler paths. Each pass builds a small argument reader, starts the HTTP/SQLite service twice and rebuilds the mixed compiler from this checkout in a fresh directory. The selected generator emits the scanner and driver using the existing internal legacy spelling mode. The ordinary C17 build supplies the bootstrap, checker and emitter. The rebuilt compiler must agree with frozen suite 1. Switching the generator back verifies that the previous outcomes recur. The script continues through rollback after a failed project and exits unsuccessfully for candidate failures, setup failures or a changed rollback outcome.

## Frozen conformance

Both native drivers embed src/frozen.py and launch it with isolated Python 3. It also runs standalone. The runner resolves one executable before switching child processes to a temporary directory, removes ARNIE_NAMES and restores the original source before every phase. The ten cases require 18 child invocations including four native runs. The expectations are literals independent of the invoking compiler.

The mixed and bootstrap builds have different scanner paths but share the C checker, emitter and runtime. They can share bugs outside this sample. The optional build/independent has its own checker and emitter. It can run this profile through `check FILE --json`. The independent link remains optional.

## Release provenance

The mixed compiler and C bootstrap embed src/provenance.py. The C driver passes the deployment target and operands to isolated Python. It stages the declared source files by relative name in an empty temporary tree and hashes the bytes it writes. Only the host path, home, temporary directory and Apple tool selectors pass through to make. The locale is C. This keeps outer build flags, generators and stale objects out of the rebuild.

Both standalone scripts reject nonfinite constants during JSON decoding, before selecting report fields or extracting diagnostic spans.

Verification first checks the declared inputs and toolchain against the local snapshot. The normal Makefile builds the C bootstrap, emits scanner and driver C and links the mixed compiler. The helper checks each executable's version and target, hashes all four products and compares canonical bytes. Report fields never select programs, paths or flags. The temporary tree is removed on exit. It provides a clean build, with no isolation from malicious source code.

## Native distribution

The C driver prints the embedded VERSION and linker target. tools/package.py checks that identity and stages the mixed executable, a digest, tools/manage.py and examples/distribution/hello.arn once for both formats. Each archive gets a SHA-256 checksum of its own compressed bytes. The installed compiler still invokes cc to build programs.

Installation reserves .installed in the package with exclusive creation and makes a hard link without overwriting. Removal requires a matching receipt for the resolved destination directory, its device and inode, and the compiler inode. It also compares device and inode without following the destination and checks the payload digest. This protects even a byte-identical replacement with a different inode. There is no shared registry or recursive cleanup. Keep both paths stable and private without concurrent writers. A new hard link to the same inode at the recorded path cannot be distinguished from the original link. Removing the original package loses the ownership record.

## Name migration

The mixed and bootstrap drivers embed tools/migrate_names.py and run it with isolated Python 3. The first child check uses the invoking compiler's private --name-sites stream. The checker records byte offsets, member owners and binding lifetimes, including interpolated uses. The helper applies replacements from the highest offset down and stages reachable files under their new module paths. A second child checks that graph in strict mode before any diff or export. The trace, source bytes and diff live in memory. Neither pass executes the program.

## Compatibility reports

The mixed and bootstrap drivers embed src/compat.py and launch Python 3 in isolated mode for compat. Two sequential child processes check the old and new graph separately so that global declaration and resolver state cannot leak across inputs. The private --compat-api query uses the normal describe path and adds the validated root name, requirements, selected versions and asset names. Public describe and context keep their version 1 envelope and byte accounting.

The parent indexes declarations by qualified name and members by local name, sorting the union of keys in each comparison. It holds both complete reports in memory. The cost includes two full checks and sorting, with no linking or execution of user code. Keep each tree stable during the comparison.

## Benchmark allocations

The native and IR drivers insert wrappers before the generated runtime in benchmark translations. A relaxed atomic increment records each allocation request because pure functions can fork tasks. All tasks join before the next operation. Each case resets its counter after the warmups and writes the checksum, count and ordered times to its private capture. The parent reads those fields before computing medians. Ordinary builds omit the wrappers.

The optional Python reference harness generates a single benchmark block using the functions in examples/reference.arn. It builds standalone C17 and Go programs in a temporary directory. Their input consists of the same two ASCII chunks. Only the comparison requires Go.

## Stable priority queues

The native built-in table checks calls and the feature scan selects src/priority.h. A list stores capacity and the next ticket followed by triples of ID, priority and ticket in binary min-heap order. Compare priorities directly, breaking ties by increasing ticket. Push moves parents down and pop moves smaller children up. Each needs O(log n) comparisons. Length and peek take constant time. Runtime checks bound the layout and count without scanning for heap order.

For direct replacement such as `Q = priority.pop(Q)`, the emitter checks that the first argument names the assignment target and the call spans the whole right side. Such an assignment or a dying input in a nested update permits reuse of a unique buffer with sufficient space. Growth copies geometrically. A borrowed input or shared snapshot requires O(n) copying on each successful update.

Go's [container/heap](https://pkg.go.dev/container/heap) mutates a caller-defined collection and uses its ordering. It also offers Fix and indexed Remove. Arnie fixes the capacity and stable order, accepts integer IDs and priorities, and returns updated values. It separates guarded inspection from removal and has no indexed updates.

## Integer bit operations

The native checker uses the shared built-in table to type arguments and emit ordered temporaries. The feature scan selects `src/bits.h` for the generated translation unit. The mask helpers use C17 bitwise operators directly on exact-width, two’s complement `int64_t` values. The helpers count bits with compiler intrinsics and guard zero before leading or trailing counts. Rotation masks both unsigned shift counts to 0–63, avoiding signed overflow even for the minimum count. It maps a high sign bit back to a negative int through the complemented low value. No allocation or external runtime symbol is needed.

Wrapping arithmetic and logical shifts operate on `uint64_t` and share rotation’s conversion back to a signed value. The checker rejects known shift counts outside 0 through 63. Both shift helpers check the count as unsigned before shifting, which also catches negative counts. The emitter passes the source site through the checked built-in path. An invalid count stops the program, fails the current test or benchmark, or unwinds the live HTTP handler with ordinary cleanup. The test runner records the shift failure separately from overflow.

## Aligned tables

The shared built-in checker supplies both list contexts. The feature scan selects `src/table.h` and the existing UTF-8 scalar decoder. The renderer validates row lengths against the remaining cell count, then records a maximum scalar width per column. It accounts for cell bytes, newlines and gaps against the remaining budget before allocating a temporary output buffer. A final pass fills it and build_string copies it into ARC storage. No cell or row copies persist. Time is linear in rows, cells, input bytes and output bytes. The 16 MiB output ceiling excludes caller lists, width storage and allocation overhead.

## Quoted strings

The bootstrap and mixed compiler share the escape table in `src/literal.h` with generated code for `string.quote` and `string.unquote`. The scanner recognises `\0` and the C and IR emitters write fixed-width octal bytes with explicit lengths. Test names use C strings and reject escaped zero. The runtime decoder reads bytes between delimiters without entering the expression parser. Each conversion scans once into temporary storage, copies into an ARC string and frees the buffer. Invalid input keeps no partial result.

## Native optimization

The shared C driver consumes the build selector before dispatch to the mixed driver or bootstrap. It skips paired options and their operands to distinguish selectors from output and directory names. The selected flag feeds both the cc argument list and the embedded manifest writer. The body cache stores generated C before native optimization, so both profiles can reuse one entry. The fixed `-O2` in the historical cache key identifies the default toolchain configuration. It never selects a native flag or caches machine code. Runtime checks remain in the same C translation unit.

## Runtime linkage

The C emitter embeds `src/runtime.h` in ordinary programs. Its ABI helpers have internal linkage by default. Defining `ARNIE_EXTERNAL_RUNTIME` selects external declarations. A separately compiled `src/runtime.c` exports the same implementations. The entry point checks the provider before setting up arguments, profiling, tracing or executing the body. The compiler and embedded arithmetic wrapper share the checked operation used for constant folding.

The generated stream registry owns its serial counter. File, TCP, SQLite and HTTP paths check exhaustion before calling ioNewId, which passes only the previous serial across the boundary. Cleanup marks keep their ordering. The provider sees neither the registry nor feature-dependent Stream layouts. The IR emitter retains the local successor helper for its I/O fragment. Only ordinary native program translation supports linked providers.

## Restricted native bindings

At compiler build time `src/bindings.py` produces the host table entries and typed C wrappers from three internal contracts. The C checker handles purity, argument types, error obligations and temporary lifetimes as for other host calls. Programs using the ioNative family receive the embedded `src/native_fixture.h` and wrappers in their translation unit. C17 static assertions check the exact fixture prototypes.

The generator rejects unknown signatures, retained or mutable arguments and borrowed results. Each adapter borrows a slice for one call, supplies a local int64_t output slot and maps nonzero status to Argument. The C fixture is trusted code. Prototype checks cannot prove its implementation never saves a pointer. Review that invariant whenever editing the fixture.

## Apple silicon deployment

`src/target.h` defines the deployment triple. Make reads it for the bootstrap, translated objects, mixed compiler and independent compiler. The independent host bundles the same header. Each driver supplies the triple to cc as a separate argument after -target. The shared cache key and mixed driver's build manifest include the target, so a different minimum invalidates old records. The C checker and emitter still produce the production translation unit.

## Embedded assets

The shared project loader calls `src/assets.h` while reading the root manifest. It checks components with lstat, bounds the aggregate before allocating and keeps each snapshot in compiler storage. The manifest input list supplies output protection and paths for the installed driver's digest pass. The shared cache key includes the relative names, lengths and raw snapshots in declaration order.

The native emitter in `src/records.h` writes one lookup function before the module bodies. Each match compares length then bytes and returns an immortal String header backed by fixed-width octal literals. This preserves embedded zeros and needs no ARC allocation. Lookup scans at most 64 names. The ordinary built-in argument checker handles evaluation order and the optional result.

## IP addresses

The dotted call scan selects the optional types and `src/ip.h`. The native built-in table uses ordinary value temporaries for argument order and passes allocation sites to parsing and formatting. The parser checks bounded ASCII input and dotted decimal spelling before calling inet_pton on a terminated copy. The renderer chooses the first longest zero run itself to keep output stable across hosts. Membership validates both buffer lengths and the width before comparing whole bytes and masking a possible last partial byte. It allocates nothing and never calls the parser.

## Streaming JSON

The native call table binds a guarded list and presence flag. The emitter includes `src/json_stream.h` for JSON stream calls and shares `src/json_values.h` with string and typed codecs. A null input pointer selects the original in-memory reader. For files, jsonPeek extends a geometric buffer one byte at a time through ioReadByte. The parser checks raw UTF-8 before making string tokens. Closing a container consumes only its delimiter. A numeric lookahead goes back to stdio with matching offset and line adjustments, so a later chunk read sees it too.

The stream keeps only a diagnostic reason and absolute byte position. Each call frees its input buffer and releases partial token lists on error. As callers release their lists, memory depends on the largest value and its token count. Leading whitespace is skipped without allocation.

## Incremental UTF-8 decoding

The dotted-call scan selects `src/fields.h`. The two-target binding shares the varint reader's result layout and pure call checker. The generated helper borrows the buffer, checks the offset before indexing and examines at most four bytes. Restrictions on the second byte of E0, ED, F0 and F4 distinguish impossible prefixes before the sequence is complete. The helper allocates nothing and retains no state between calls.

## Password storage

The dotted-call scan includes `src/password.h` and the optional bytes and bool layouts. The C checker marks hashing as an effect because it draws a salt with macOS `getentropy`. The helpers borrow their arguments and reject unsupported sizes and costs before invoking CommonCrypto `CCKeyDerivationPBKDF`. The runtime copies the fixed stack record into ARC storage on successful hashing. Verification derives into a stack buffer and uses Darwin `timingsafe_bcmp` for the full derived key. Neither helper logs inputs, records or derived bytes.

## Fixed-length comparison

The C checker uses the two-bytes signature with a bool result. The dotted-call scan selects `src/equal_constant_time.h` for native emission. Its helper borrows both buffers without allocating, checks the public lengths and handles empty input before calling Darwin `timingsafe_bcmp` with the full size_t length. The generated C uses the SDK signature explicitly because _POSIX_C_SOURCE hides this extension in string.h.

See `man 3 timingsafe_bcmp` on macOS for the content-independent timing contract and zero return on equality. The operation has been available since macOS 10.12.1. The generated program links the system primitive directly. Timing samples cannot establish this guarantee.

## HMAC authentication

The dotted-call scan selects `src/hmac_sha256.h` for native emission. The C checker uses the two-buffer built-in signature and passes the source location for allocation diagnostics. The helper borrows the key and message and calls macOS CommonCrypto's `CCHmac` with `kCCHmacAlgSHA256` and both size_t lengths. The string builder copies the 32-byte stack result into fresh ARC-managed storage. No key or message logging is involved.

## SHA-256 digests

The dotted-call scan selects `src/sha256.h` for native C emission. The built-in table marks the result as an allocation and passes its source location to the helper. Each invocation borrows the input and uses a local CommonCrypto context from macOS libSystem. Updates consume at most 65,536 bytes so the length fits the 32-bit CC_LONG even for larger buffers. Finalization writes to a stack buffer. The normal string builder copies the 32 digest bytes into an ARC-managed result.

## Signed varints

The dotted-call scan selects `src/fields.h` with the existing endian operations. The built-in table emits the writer with an allocation site. Direct two-target binding routes the reader through the ordinary pure call checker and optional proof rules. Its C result contains an OptInt and a byte count. The reader validates the offset before subtracting it from the buffer length, then inspects at most ten bytes without allocation. Unsigned shifts and the expression `-1-half` avoid negating the minimum signed integer.

## Deterministic native tests

The driver defines ARNIE_DETERMINISTIC only in the native test translation unit selected by the flag. Each exec initializes a new millisecond counter. The timer loop advances it by the already checked remaining interval and reuses the ordinary deadline comparisons. Timed process capture reads the host monotonic clock directly. Task and queue launches select the synchronous and pull paths already used when threads are unavailable.

The runner creates a private directory under its run directory per child, keeps an open descriptor and changes the working directory only in the child. After waiting, the parent uses the same descriptor-relative traversal as temporary resource scopes. Cleanup takes work proportional to the number of directory entries and one descriptor per active level. A failed cleanup stops the run.

## Native coverage

During serial test emission, the C checker assigns point indices at function statement boundaries, paired loop and conditional outcomes, and explicit match arms. The generated branch helper returns the already evaluated condition. Ordinary code generation omits all probes.

The runner sizes a fresh temporary file to one byte per point. Each test child maps that file shared through descriptor 3 and closes the descriptor. Atomic byte stores allow concurrent workers to record the same hit. Later cases preserve earlier hits. After the last child exits, the parent reads the bytes in source-map order, computes totals and extends the JSON report. Empty maps need no file. Captured program output and failure metadata stay separate.

## Scoped timer waits

The C checker reuses deadline handle resolution, the effect check for clock reads and optional bool guards. The emitter passes the minimum ancestor cutoff from taskSnapshot and a single evaluated delay to src/timers.h. Each call uses constant stack space after the ancestor walk. It sleeps for the smaller remaining interval using nanosleep, reading the monotonic clock again after wakeup or interruption. No queue, timer thread or heap storage survives a return. Tests substitute a controlled clock and sleep in emitted C.

## Native property testing

The C driver parses the seed before normal test dispatch. Signature collection resolves the selected name in module zero. After body and effect checks, the emitter calls the resolved function by numeric ID from a generated main. The runner shares the SplitMix64 implementation in src/random_at.h with the random library. Each probe reuses native case isolation and failure metadata. The parent keeps the original failure during bisection, so a division trap encountered while shrinking a false predicate cannot silently replace that predicate failure.

## Advisory checks

The shared C driver opens and checks the project with emission disabled. The checker records the resolved host close temporary for comparison with the discarded expression, tracks conditional nesting across both arms and examines argument spans on typed string concatenations. It buffers finding positions and static messages until checking succeeds, then maps positions to input files with the ordinary diagnostic helpers. Extra storage grows linearly with findings under the existing 64 MiB compiler storage budget. Other commands allocate no findings.

## Exact records and bounded copies

The native host table selects IoLine for ioReadExact and IoHandle for ioCopy. Copies share the destination writer’s broken-pipe protection. In src/streams.h, ioReceiveBytes updates offsets and LF counts for chunks, exact reads and copies. Each new operation has a single 65,536-byte stack buffer. Successful nonempty exact reads produce owned bytes. Copies drain each span through ioSubmitBytes before refilling, with no per-block ARC allocation. Time is linear in bytes transferred plus handle lookup.

## Buffered line reads

The native function table selects IoLine for the three results. In src/streams.h, CSV and line reads share ioReadByte for stdio buffering, offset accounting and failure tracking. Chunk reads use the same FILE. A line uses limit + 1 scratch bytes for a possible trailing CR. The counter saturates one byte beyond that capacity while the reader drains to LF or EOF. Only successful nonempty payloads are copied into owned bytes. The independent compiler and public IR remain unchanged.

## Prefix and suffix checks

The C built-in table in `src/arnie.c` checks two arguments of the selected type and emits their temporaries in source order. Both types share the immutable String layout. The two helpers in `src/bytes.h` borrow the buffers and handle empty and oversized needles before computing any suffix offset. A single memcmp compares at most the needle length in bytes. This takes constant extra space without allocation, copying, temporary slices or additional ARC operations. The public IR excludes both helpers.

## Language server

The language server checks the type of every replacement before applying it to the temporary text. This keeps malformed intermediate values out of UTF-16 position conversion. An invalid batch leaves the stored document and version intact.

The mixed compiler and bootstrap embed src/lsp.py and launch it with Python isolated mode on `lsp`. The server treats document URIs as opaque keys and checks snapshots serially in a private temporary directory. It never executes user code or writes the editor’s file. Each accepted revision runs `context --module .` on the snapshot. On success the server caches signatures and resolved sites from the private `--bindings check` stream. On failure it runs `check --json` for the primary diagnostic. Processes isolate the compiler’s global state. Changes are incremental at the protocol boundary. Each analysis checks the full document twice. Navigation queries reuse cached data until the next revision or close.

A quick fix starts from the compiler’s E003 point and checks the line suffix in the original bytes. The server stores the diagnostic and offset on that revision only. A matching request runs one additional check on the private copy with the semicolon removed. The server returns the original UTF-16 range extended by one code unit and the original version. No checker, emitter or bootstrap rules change.

The checker emits declaration byte offsets, names and kinds. Uses point to their declaration and direct calls also identify the enclosing body. Record construction and access use the field selected from the concrete record. The server deduplicates repeated visits by byte offset and converts sorted sites to UTF-16 ranges in a forward pass. Rename checks a second private snapshot. Comparing each use’s declaration by source order preserves identity even when edits shift later byte offsets. A failed preview leaves the original index intact. The migration stream and emitted C remain unchanged.

## API documentation

The mixed driver and C bootstrap route `doc` through native test generation. During the body pass, `src/documentation.h` matches exported lines to the collected function table in source order and looks up nominal types in the current module. It reads method effects from interface requirements and error variants from the guarded result type. The renderer escapes source text into a temporary file. The runner suppresses its normal report, sends failures to stderr and copies the page to stdout only after the last successful example. A library with no examples still compiles and links a test runner.

## Signed integer bases

The dotted call scan selects `src/decimal.h` for either conversion. The native built-in table checks each argument before emitting the call. Base ten delegates to the existing decimal helpers. For other bases the parser accumulates signed digits with checked multiplication and addition. The formatter divides the signed value and negates only small remainders, so the minimum int needs no positive signed counterpart. It fills a 65-byte buffer backwards and copies the used suffix into one ARC string.

## Fixed-point decimals

The native built-in table type-checks scalar arguments, evaluates them left to right and returns `OptInt` by value. The dotted-call scan selects `src/decimal.h` independently of checked float helpers. Matching text in strings or comments can also enable it. Parsing borrows the string, accumulates signed digits with checked arithmetic to admit the most negative int, and rejects nonzero excess digits. Rescaling uses a power of ten through 10¹⁸. A signed remainder determines rounding without negating the input. Parsing takes linear time in input bytes, scaling takes at most 18 factor steps and both use constant extra space.

## Native numeric calls

The built-in table in `src/arnie.c` checks argument types and emits temporaries in source order. Absolute value and rounding call C17 math functions directly. A conservative scan for dotted checked calls enables `OptFloat` and `src/numeric.h` even when all optional types are inferred. A matching fragment in a string or comment can include unused helpers. Simple float declarations require none.

The checked trigonometric, power and cube root helpers pass binary64 arguments to the corresponding C17 math functions. They reject nonfinite operands before the call, including special cases such as a NaN raised to zero. The power helper checks integral exponents with `trunc` to avoid narrowing large floats. Passing both coordinates directly to `atan2` preserves quadrant information and signed zeros. Each helper returns an `OptFloat` by value without allocating.

Either `float.toBits` or `float.fromBits` selects the native helpers in `src/bits.h`. They use C17 `memcpy` between `double` and `int64_t` to avoid aliasing and arithmetic on signaling NaNs. The macOS ARM64 target stores both types in eight bytes with the same byte order. Both results travel by value without allocation or reference counting.

For `float.parse`, the scan checks the qualifier to avoid adding float helpers to `int.parse` calls. The runtime borrows the terminated string and screens every byte for the ASCII decimal alphabet. A temporary POSIX C locale on the calling thread fixes the radix for `strtod`. The helper restores the previous thread locale before freeing the temporary one. It requires a nonempty string, exact end pointer and finite result. Testing errno alone would discard valid subnormals and underflows. Locale setup failure returns an absent value.

For `string.fromFloatShortest`, the numeric runtime temporarily selects the C locale on the calling thread. It tests scientific text rounded by `snprintf` at one through 17 significant digits, stopping when `strtod` recovers the input. For a normal power of two above the smallest normal, the upper gap is twice the lower gap in magnitude. If the nearest decimal fails, the next larger decimal may still work. A carry ending in zero would have worked at a shorter precision. The renderer moves the point without rounding again, then copies the selected bytes into a managed string. The search favors a simple correctness check over throughput. It relies on the target libc's nearest-even conversions. Failure to establish or restore the required locale aborts.

The helpers reuse the range guard in `to_int` before casting and compare round trips to detect lost precision. This avoids an out-of-range cast when the largest signed integer rounds to 2⁶³. Math helpers check domains and finite results without relying on errno. They return scalar optionals by value with no managed allocation.

## Native list chains

The bootstrap looks for dotted list calls during source discovery. When a list and a possible call are present, it interns the 25 pure unary and 25 accumulator signatures over the five scalars before module workers fork. This keeps callback IDs stable across serial and parallel emission. These declarations share storage with user signatures. The conservative scan can also match call text in strings or comments.

The postfix checker selects a signature from the item type, seed and callback result. The emitter groups up to eight stages per C loop over a borrowed list snapshot. A checked inline lambda can feed the next stage directly when its expression contains only word characters, spaces and comparison or boolean operators. This excludes operations that could fail or diverge. Lookahead admits only a direct name or lambda and a decimal integer literal for a following fold seed. A factory or computed seed therefore starts a new pass. The last callback can trap, so the loop preserves its item order. Nested filter guards enclose subsequent calls. Unwinding those guards in reverse releases each managed map result on every path where it was produced. At a pass boundary filter and map append to a fresh list, releasing the previous buffer reference at every step. Map releases each managed callback result after append retains it. Fold owns a copy of the seed and releases the prior accumulator after each successful call. Ordinary statement cleanup releases the remaining temporaries.

### Stable sorting and search

Both operations end fusion and reuse the pure unary signature for the element type and int or string result. Discovery enables the `src/order.h` runtime only for a possible sort call. Generated C stores each signed integer or owned string pointer with its source index. After all key calls, an adjacent scan recognizes nondecreasing or strictly decreasing keys in n − 1 comparisons for nonempty input. In the first case the emitter retains the original list. In the second the runtime reverses the entries. Neither path needs merge scratch. Equality rules out reversing a descending run.

On a change of direction, merge sort shares a buffer of floor(n/2) entries across recursive calls. Each merge skips the left prefix that precedes or ties the first right key. If any left entries remain, copy them into the buffer and write the first right entry into the gap. The distance from the output cursor to the unread right side equals the number of buffered entries left. Taking the left entry on ties preserves stability. When the buffer empties the right suffix is already in place.

Scratch entries borrow key pointers. Only the finished permutation releases the owned string keys. For changed order, a preallocated result list retains elements in permutation order through ordinary append. The source owns its values throughout. For n items this costs n key calls, O(n) auxiliary space, O(log n) recursion depth and O(n log n) comparisons in the worst case. The initial scan can add comparisons on mixed input.

Lower bound emits a half-open binary search loop over the original list with constant extra storage. Computing the midpoint from the remaining distance avoids overflowing the index. Both paths compare without subtraction to cover the full int range. Costs exclude work inside the key callback and storage for its results.

The native emitter and scalar IR share a string comparison helper from src/strings.h. It borrows both operands, uses memcmp up to the shorter length and compares lengths on a tie. Each comparison takes time proportional to the common prefix plus one. Sort keeps one owner per string key through the merge. Scratch copies borrow those pointers. Normal completion releases every key, and a live handler trap releases all previously computed keys before unwinding. Search releases each midpoint key immediately after comparing it to the target.

## Native callback parameters

During signature collection the C checker interns each callback shape in declaration storage and emits a C17 struct typedef before the enclosing prototype. It compares signatures structurally when forwarding a parameter or passing a named function. Only checked functions reach the generated pointer assignment. Indirect calls reuse the ordinary argument temporaries, result handling and diagnostics. The struct selects a plain function or a lambda with a hidden environment argument. Plain functions and capture-free lambdas allocate no environment. String and byte arguments and results follow the usual ARC rules. The checker treats invocation of an effectful parameter as a source of effects for the call graph. For each named composition the emitter declares a typed wrapper at the argument site and writes its definition after the enclosing body in the same module cache fragment. The wrapper borrows the initial arguments, releases each managed intermediate after the next call and transfers the final result. Both formatters preserve the adjacent characters in `=>`.

A typed lambda gets a fresh local index and a temporary function context. Its body borrows immutable scalar arguments, retains the result and releases only temporaries created within that body. Effectful calls count toward the lambda's own effect check. Each named callee independently has to pass the whole-program reachability check. The emitter buffers the definition while parsing the expression, then writes it after the enclosing body in the same module. An outer lookup records the binding in each intervening lambda. Creation retains managed captures and packs just the referenced values into one ARC buffer. Calls borrow them via aligned local copies using memcpy. No pointer into the enclosing stack frame escapes. A generated destructor releases managed fields on the final environment release. Ordinary argument snapshots protect aliased callbacks across direct tail calls.

## Identifier migration

The mixed compiler and bootstrap share C name validation, nominal lookup and code generation. Strict naming is the default. A leading naming selector sets the policy for a single invocation. The compiler roots remain in legacy syntax so frozen bootstraps can translate them. Make explicitly selects `--legacy-names` for these roots. The historical harness runs the unchanged scripts in a temporary working directory with the original examples and the current binaries under `ARNIE_NAMES=compat`. The regular test target separately replays the naming regression on both default binaries. The module cache key includes that policy. The C checker can emit a private source-site stream for `tools/migrate_names.py`. The tool consumes it only after successful checking, deduplicates sites across passes, follows lexical push and pop events, checks spelling conflicts within each namespace and validates the rewritten graph with strict checking in a fresh directory. C and Arnie formatters preserve identifier bytes. The independent build remains opt-in.

## Private driver calls

The generated driver dispatches `driver-ir` directly to the scanner with runtime fragments supplied by the host. Arnie parses the file and builds the private signature table in `syntax/ir.arn`. It removes locally declared functions from that table before checking effects and arguments. The remaining names seed effect reachability, typed calls and C symbol lookup. Ordinary passes receive empty tables. The independent path skips the bootstrap checker. The ABI test reads both macros in `src/native.h` and links emitted C with typed stubs.

## Compiler component identity

The C entry point handles `--build-info` before dispatch. Make sets `ARNIE_TOKENS` when linking the generated driver and scanner together. Stage zero omits both. Both configurations use the C checker and emitter for ordinary native builds. The report describes these linked components, excluding experimental commands such as `typecheck` and `emit-ir`. It requires no source, subprocess or build directory.

## Project discovery

The root loader detects arnie.vendor before resolving requirements. The resolver switches the physical store while preserving logical names. The package table retains the sorted file paths used for hashing, so the vendor writer and output alias check see the same inventory even for unimported dependencies. After checking, the driver streams these files in 16 KiB blocks into a temporary directory and renames it into place. An existing store follows the read-only verification path. The independent host shares resolution and verification only.

The shared input loader reads arnie.lock in src/locks.h. A pinned resolver consumes one record per selected package without listing alternate releases. It verifies each digest before following the package requirements. For new locks the writer waits until search succeeds to hash the final graph, so discarded candidates leave no records. CommonCrypto streams file bytes through SHA-256 using a 16 KiB buffer. The mixed and bootstrap drivers run the normal C checker before renaming a temporary sibling over the destination.

The mixed and bootstrap drivers share exclusive file creation in src/new.h. The C input loader reads arnie.mod through src/project.h. The resolver in src/versions.h appends requirements and package names in discovery order. Each recursive choice snapshots the two counts. Restoring them drops the failed candidate's contributions. Numeric sorting removes directory enumeration order from candidate selection. Cycle detection follows requirement edges, including those to already assigned packages. The loader keeps logical module paths for inventory and cache identities while opening selected files under the registry. Ordinary local modules retain root-relative identities. The independent host shares validation but has no new command. Module indexes, source IDs and emitted C remain unchanged. The driver protects manifest paths using the same inode comparison as source files and passes them to the existing build report generator.

## Build manifests

The native link operation reuses the checked module list and rewinds the same temporary C stream passed to cc. After linking, the host launches the embedded src/manifest.py with isolated Python 3 and that stream as stdin. Verification skips the linker and hashes the existing executable. The helper streams hashes in 64 KiB blocks and converts the recorded input names to root-relative paths. Ordinary builds skip the helper. Stage zero retains its existing private call interface.

The record covers the compiler versions and target reported by the local tools. It excludes system headers, SDK contents, environment variables and linker configuration. Reports pass paths as process arguments, so the host argument byte limit can constrain large builds with long paths. A failed report can leave a successfully linked executable in place.

## Standalone scanner

Make builds the C17 stage zero as build/bootstrap. It emits C for src/scanner.arn and its syntax module using syntax accepted by 0.15.0. Make compiles the generated translation unit with its entry renamed to arnie_tokens and links it into build/arnie. The tokens and parse commands call that entry. The existing checker, formatter and native builder continue to use the bootstrap front end. The optional build/scanner target compiles the same source with an ordinary entry point.

The scanner validates UTF-8, tracks indentation and paired delimiters and streams byte ranges. It checks phrase boundaries against a fixed vocabulary. The golden tests use docs/keywords.json as an independent spelling list. Interpolation stays in a single literal span for a later expression pass. The production checker also reads logical lines.

## Indexed parser

The parse command calls the same generated entry with a second program argument, parse. In that mode src/scanner.arn collects significant tokens and passes them to src/syntax/parser.arn. The standalone equivalent is `build/scanner FILE parse`. The previous compiler can build both together.

A cursor shares the immutable token list and tracks position, next node index and error state. Precedence climbing handles binary operators. Loops handle postfix chains and adjacent statements. Each reduction writes a row after its children. A saved starting cursor supplies the first index and byte offset, avoiding copies of a growing tree during recursive calls. Consumers can load rows into an array and traverse contiguous subtrees. The cursor counts emitted diagnostics. Recovery consumes the damaged line, balances any following INDENT and DEDENT tokens with one integer and leaves an enclosing DEDENT for its owner. A missing INDENT already points to the next line. The sixteenth error remains pending, unwinding enclosing suites without emitting it again. Recovery uses constant auxiliary space beyond the scanner buffer, token list and bounded parser stack. The C front end remains the reference for checked programs.

## Directory modules

The first declaration pass builds a queue of source paths. Each new directory appends its files in bytewise filename order. Import discovery follows source order, reuses directories by dotted path and checks for a path from the target back to the importer with an iterative traversal of known edges. The loader checks indentation at each file boundary so a suite cannot continue in a sibling. Large native graphs keep the first stream open and reopen other inputs on demand in the same order. A binary search of ordered line bases locates each declaration. Keep inputs unchanged during compilation.

The checker uses a monotonically increasing row across files and resets byte offsets for each input. The file table maps declaration rows to owning modules and diagnostic rows to local lines. Hash lookup filters matching declarations by owner. Calls through imports require public visibility and then use the ordinary effect, argument and ownership checks. Generated function and type IDs follow collection order. Runtime traps still use compilation-wide row numbers.

## Bounded body workers

After collecting signatures, fork batches of up to N uncached modules. Even a chain can check bodies concurrently because each call uses an existing signature. Each worker starts at the module’s original row and stops at its last file. Temporary IDs restart for each module in both modes. Each worker writes C and import and effect facts to one temporary file and diagnostics to another.

Wait for every process in a batch in discovery order. Report errors through the first failing module, merge successful batches in order, then propagate effects and check unused imports centrally before cache publication. The final cc command remains serial. A slow module delays the next batch.

## Checked body cache

Discovery records the ordered graph declarations including record fields and method signatures. Each module key adds the compiler version, host OS and machine, C flags, runtime feature switches, file boundaries, line bases and source bytes. The shared declarations cover all dependency interfaces. Even a private signature change can renumber generated symbols, so this implementation conservatively keys every module on the full declaration set.

A 64-bit FNV-1a index selects a candidate. Compare key bytes and verify body length and checksum before reusing C. Cached functions already proved their declared effects and import usage. The import DAG prevents circular proof across modules. Recheck every miss, then publish only after effect and import validation. Close a unique temporary file before renaming it within the directory. Incomplete temporary files are ignored. This protects against interruption and accidental damage. Anyone able to write cache entries could supply C, so use trusted storage.

On cache preparation each builder scans the directory once. A process ID in the temporary name lets other builders test for a missing owner with signal zero. Cleanup requires ESRCH and a regular file checked without following links. A reused PID, permission error or legacy name can delay or prevent cleanup. Multiple cleaners can race to unlink an orphan. Readers retain open descriptors across eviction or atomic replacement, and writers may duplicate work. Publication guarantees visibility of a complete file on local filesystems with atomic rename. It does not guarantee persistence after power loss.

The native compiler always receives a single translation unit. Cache disk use grows with distinct keys and stores one 32-byte SHA-256 digest of the shared key per entry. Hash the shared declarations once and compare the digest and exact module key bytes on lookup. Each module records its first file so key construction visits only its contiguous input range. Cache reuse assumes collision resistance of SHA-256. Old cache entries miss and can be removed.

## Explicit interface dispatch

In `src/interfaces.h`, `validate_interfaces` rejects an implementation that adds an effect to a pure signature. It leaves both effect flags intact. The method lookup selects a requirement for an interface receiver and an implementation for a concrete receiver. In `src/functions.h`, `invoke` uses the selected flag for purity and reachability checks. Dynamic calls to DO IT requirements count as effects independently of which tags the program constructs. The effect pass checks marked implementations for reachable effects as usual.

When a file contains TRUST ME, collect interface names and explicit receiver pairs after concrete layouts. Emit a tagged union per interface. Collect signatures before checking bodies, including an implicit immutable first parameter for each implementation. Validate the full method set before generating dispatch functions. Known receivers use the concrete function directly. An interface parameter uses a switch on the stored tag to call the same function with the active union member. The union lives by value. ARC visits only the active receiver and uses the existing call and scope cleanup rules. Lookups scan implementation blocks, so dispatch generation and validation can cost more with many implementations.

## Record field updates

For a whole-record assignment, the native emitter counts reads of the target local, excluding direct numeric and boolean projections. It permits a single list projection and an optional use of the target as the constructor base. It records the projection ID and field index, emits a disabled reuse flag for list.put, priority.push or priority.pop and checks that the result replaces that same field. Only assignment of the completed constructor enables the flag. Another read of the list, a whole-record borrow or a nested field access prevents this optimization. This also protects an earlier replacement that borrowed an element whose storage could otherwise be freed.

The runtime still requires a single storage owner and enough queue capacity. A saved record or two fields sharing storage can force a copy. Task programs retain their existing projection pins. The source record and returned list each keep their normal ownership until statement cleanup, including an exit from a later replacement. No field is cleared during expression evaluation.

## Nested collection updates

The native emitter records a one-based cleanup slot on the result of list.append, list.put, map.put, set.add, priority.push and priority.pop. Binding a local clears this marker. A directly enclosing update keeps the first argument alive through later arguments, bounds checks and the runtime call. Once the call returns an owner, src/arc.h releases the previous temporary and redirects its cleanup slot to the result. This also balances a duplicate set insertion or an unchanged queue. Runtime reference counts still protect shared inputs.

For a nested update of the assignment target, src/arnie.c emits a disabled transfer flag. The checker follows the result ID through successive first arguments. A later local read, even inside interpolation, cancels the pending transfer. Only a complete assignment of the tracked result enables the flag in the generated C. With transfer enabled the first update can replace unique slots. The emitter then releases and clears the destination so that an early exit while evaluating later arguments unwinds exactly one owner. Other expressions retain ordinary cleanup. Public IR and the independent compiler keep their existing lowering.

## List storage and traversal

The native compiler reserves the upper half of its list type range for maps. The offset above MAP_LIST identifies the map value type. Other lists use the offset above LIST for the element type. When the source contains a left bracket, it emits a C17 list runtime and a dispatcher for string, byte, record, enum and map ownership. A map slot stores a Map by value and its runtime tag identifies the map type. The dispatcher calls arcMap on each retained or released slot, leaving key and value cleanup to the table. A List pairs a visible length with a shared reference-counted buffer. Each initialized slot owns its element. Subscripts copy the slot into a borrowed temporary. The containing expression keeps its owners until statement cleanup.

During native emission, src/list_expr.h scans ahead over the logical line for a nonempty sequence of plain integers, decimal floats or booleans of one type. In entry and test blocks it still requires at least 64 items. It restores the cursor before committing. Any other form or a possible expression depth violation uses the ordinary parser, which keeps the partial owner live across calls. The separate check command still checks every expression. Both emission paths use the same numeric conversions and range diagnostics in src/arnie.c.

For a match, the emitter writes one static const C array, using decimal integers, INT64_MIN and hexadecimal floating constants. In a function, including a lambda or benchmark body, the emitter also writes a static Storage header per literal site. Its zero reference count marks immutable storage. arcList skips both retain and release. The item pointer uses the existing buffer representation. All writers (append, put and priority updates) require a reference count of one for in-place changes, so they copy before writing. Parallel readers never initialize or alter the header. Each site costs linear static space, with constant work and no heap allocation per evaluation. Empty lists still use a null store.

In an entry or test block each bulk evaluation reserves an empty list with exact capacity through list_copy, initializes all slots with memcpy and publishes the used count and length together. These scalars need no element retains. The temporary list owner follows normal cleanup. The array occupies static storage and the list still costs linear space and one linear copy per evaluation. Initial writes count as one capacity change and zero copied bytes in the list counters.

After ordering record layouts, src/records.h emits a native list ownership predicate. It excludes int, bool, float and each record or enum whose layout has no managed fields or payloads. Other tags keep the ordinary element_arc dispatch. The shared runtime in src/lists.h tests the tag once outside the copy and cleanup loops. Append and put also skip ownership calls for unmanaged items. IR assigns its own tags and keeps dispatching every item.

The IR verifier uses a trailing [] on each element identity and checks the input and output types of each list operation. The C emitter shares the list runtime with ordinary builds and assigns element tags in graph order. It retains managed index results before dropping temporary sources. A snapshot and cursor survive the loop back edge. Advancing before the body lets continue target the header directly. Break joins exhaustion at the snapshot cleanup block.

The native scanner enables list support for `list.fill` even without a bracket in the source. In src/list_expr.h the emitter evaluates both arguments before the subscript failure path checks result size. It routes the failure through handler cleanup or the ordinary checked diagnostic. In src/lists.h, list_fits checks length addition and the byte limit before allocation. Concatenation copies the two visible ranges into fresh storage, so aliases and hidden suffixes do not require special handling. Fill writes the same evaluated value to each slot. Both operations retain each managed slot and return one owned list. Zero-length results use the empty representation.

The native emitter checks list.put with the subscript bounds check after evaluating all three arguments. A complete assignment `XS = list.put(XS, I, X)` or a dying input in a nested update allows the runtime to overwrite an existing slot. It must also see one buffer owner. Otherwise it copies the visible slots and retains managed items. A sole reference alone would still allow a later read of XS in a larger expression. The replacement has its own temporary and the slot retains its contents before releasing the old element, so replacing an item with itself is safe. The result owns one buffer reference through assignment cleanup.

Each List keeps its visible length. Storage owns every initialized slot, including any suffix hidden from a shorter version. An exclusive append can reuse or grow the buffer when the visible length equals the initialized count. At capacity it increases the logical limit to twice the length plus one, falling back to one more slot near the size limit. For elements up to eight bytes, each nonempty dynamic allocation reserves at least seven slots. This covers the first three logical capacities of 1, 3 and 7 for at most 48 extra bytes in a singleton. Wider elements use exactly the logical capacity. The allocator supplies alignment as before. Only a larger physical request needs realloc. ARNIE_LIST_STATS counts logical capacity changes and explicit prefix copies. Measure actual storage requests separately with tests/small_lists.py. The header stays put and element ownership stays with it. The emitter evaluates the item into a separate temporary before growth. Ordinary append returns a separate owner. For a complete append assigned back to its first local, src/list_expr.h calls list_push and marks the result with consumes_target. This skips temporary cleanup for the result and the retain and release in assign. In-place growth carries the existing reference into the result. On a copy, retain the new item before dropping the old owner because the item may borrow from that buffer. A shorter prefix can outlive a discarded extension, so even a sole owner must copy in that case.

In src/lists.h, list_push checks the signed length, byte limit and logical capacity. An exclusive list at its initialized end advances used. A shared snapshot must win list_claim, which advances used itself. The writer never increments it again, even if the last reader releases its reference during the append. Other cases fall back to list_extend in consuming mode. Both paths use list_write to initialize the new slot and retain its contents.

arcList keeps the static-storage guard, checked retain and decrement together. Only a decrement to zero calls list_destroy, kept out of line so retain sites can inline without duplicating traversal and deallocation. The host compiler chooses whether to inline each call. See the [call and size measurements](./performance.html#09995-append-and-retain-call-overhead).

The first shared append copies the visible slots into a new buffer marked for snapshots. This keeps an isolated extension from pinning new elements through the original owners. A shared append to such a buffer can reserve the next spare slot only at the initialized end. A shorter prefix, a full shared buffer or a failed reservation copies the visible range into another snapshot buffer and retains its managed items.

In task and parallel HTTP builds, a C17 atomic compare-and-exchange advances the initialized count to reserve one slot. The winning writer holds a reference until it has retained the item and written the slot. No other version exposes that slot before the writer returns its longer list. Other writers copy only the visible prefix. The backing array never moves while shared. List statistics use atomic counters in these builds. Sequential native and IR programs use an ordinary count.

Keeping every prefix of one growing list costs linear total storage and copying through geometric growth. Repeatedly branching from older versions can still cost quadratic storage and copying. Final release drops every initialized managed element, even those beyond a shorter alias. A hidden loop local owns the snapshot. The native emitter always advances the cursor. It skips the map key load or item copy for each discarded target. Only named targets need locals and ownership operations. Ordinary scope unwinding handles continue, break, return and tail jumps.

For slice iteration, src/arnie.c passes a bounds destination only to the outer loop expression. In src/list_expr.h the final subscript can return its source and checked bound IDs when the closing bracket ends the logical header. Earlier slices, grouped slices and slices inside calls still produce ordinary values. The emitter saves the lower bound and sets the hidden snapshot length to the checked difference before releasing temporaries. A named item loads from the saved offset plus the relative index. The sum is below the original length, so it fits a signed index. No runtime layout changes are needed.

This uses constant extra space for the range and keeps the entire source buffer and its managed elements alive until loop cleanup. Replacing or updating the source can therefore require a copy even for a narrow range. A temporary source can also require construction and final element cleanup. Public IR keeps copying slices.

For a slice spanning the entire right side of an assignment to the same local, src/list_expr.h emits list_reassign after the ordinary bounds check. The runtime in src/lists.h can reuse a shorter prefix or suffix when one owner sees all initialized slots. It releases removed managed slots, updates the initialized count and retains the result through assignment. A prefix trim drops slots from the end. A suffix trim advances items and decreases capacity by the number of slots skipped, so all readers and writers still see a contiguous array. The 31-bit head offset shares a word with the snapshot flag. An offset above 2,147,483,647 falls back to copying. Final release subtracts the offset before freeing the array.

An empty result resets the pointer and restores full capacity without moving any bytes. When a private append runs out of tail room, list_recenter uses memmove to bring the initialized slots back to the start. Ownership moves with the bytes and ARNIE_LIST_STATS counts them once. If fewer slots were reclaimed than remain in use, ordinary geometric growth provides room for subsequent appends, subject to the size limit. This keeps repeated private FIFO updates amortized constant time for fixed-width values within the offset and growth limits, excluding element cleanup. Emptying a large list can retain its entire allocation until final release.

For reassignment, shared buffers, loop snapshots, static literals and shorter views with a hidden suffix use the copying path. A discarded extension can leave a hidden initialized element even when the original list has just one owner. The fallback retains selected managed elements before the previous buffer can be released. Public IR keeps its existing slice lowering.

## Collection updates across calls

The C emitter gives a named function with a matching managed first parameter and single result an extra pointer parameter for lists, maps and managed records. For `XS = F(XS, X)`, the call must span the assignment and the first argument must have the destination local ID. The caller evaluates every argument before passing the address of XS. Other calls pass NULL. Methods, callbacks, multiple results, public IR and the independent compiler keep their existing conventions.

After the stack check, the callee takes the first argument by value and clears the caller's slot instead of retaining a second reference. An early exit then unwinds exactly one owner. All other parameters retain as usual, including duplicate arguments and borrowed elements. The ordinary restart label follows this setup, so tail jumps cannot take the same owner twice. The runtime still checks uniqueness separately for each store. This lets a returned record append to a list field and keeps saved fields and iteration snapshots safe. Map growth still rebuilds the bucket index. No general last-use analysis or allocation guarantee applies.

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

The decimal scanner checks the literal grammar before accepting the end position from strtod. Hexadecimal C literals preserve binary64 bits. Generated C disables contraction so a product rounds before a subsequent sum. Compiler and program retain the initial C locale. Each float interpolation uses 32 bytes of stack scratch. Check the half-open conversion range before casting to int64_t to exclude NaN and the rounded upper bound.

All C writes pass through the emitter. In check mode and during formatter validation the driver leaves the output stream unset and the emitter returns before formatting. Other modes count bytes written by the formatter. The same semantic passes run in either case.

## Function checking

A name scan precedes field parsing so fields can reference later types. An iterative depth-first walk uses a stack charged to declaration storage. An edge to an active type signals a cycle, including through collections. Postorder gives each numbered C struct complete member types, checked host size and alignment, and available ownership helpers for its managed fields. Optional helpers visit only present payloads. Collection handles precede record definitions and the element dispatcher follows them. Each declared record receives a distinct type index. Construction stores initializer results in temporary slots in source order, then emits a C aggregate in declaration order. Field access uses numeric member names. Ordinary C assignments, calls and returns preserve value semantics. String fields share immutable storage.

Enums use the same type index as records. A variant stores positional types in a growing array charged to the declaration budget. After counting variants, the compiler chooses an unsigned tag at offset zero. Zero-based tags occupy one byte through 256 variants, two through 65,536 and four thereafter within the declaration budget. Unit-only enums omit the union. Other enums share one union of numbered structs. Each payload uses uint8_t for bool, int64_t for int, double for float and a pointer for string or bytes. The compiler aligns fields in declaration order using host C alignment, rounds each struct and the largest union member up to their respective alignments, then aligns the union after the tag and rounds the total to the strictest alignment. It checks both padding and width before addition. The layout command retains these sizes through body checking with C emission disabled. Construction assigns each evaluated argument in source order. The equality helper checks tags before reading any union member and compares active strings and bytes by length and content. Unit variants need only the tag. The C layout has no stability guarantee.

A match resolves arm names in the subject enum and tracks the first source span for each variant within the declaration budget. Each named arm pushes immutable payload locals and removes them on exit. For a final `I GUESS NOT`, src/arnie.c scans the same table and groups the unseen required case labels before one block. An unavailable Timeout has no required label. The fallback has no payload locals and contributes one branch, one coverage point and one path through the usual flow and cleanup logic. Generated C switches once on the evaluated subject’s tag. Each scoped case ends with a switch break when the arm can resume. An impossible tag aborts. Each REPEAT with an explicit exit gets a label after the loop so ABORT MISSION jumps past intervening switches. GO ON uses C continue. The checker joins arm exit states and counts matches and explicit arms even when emission is disabled.

Each multiple-result signature gets a private numbered C struct. Return expressions write its fields in separate statements, preserving evaluation order. A binding stores the call in one temporary and copies named fields into locals. Result types and temporary target lists use the shared declaration budget.

For a direct returned call, the native checker compares result counts and every declared type before emitting the call. A self-call keeps the restart path. Other calls use the same temporary as a multiple binding, including host result structs. The emitter transfers its owned fields into the wrapper’s struct, then closes local handles, releases argument temporaries and locals and restores the profiler. No extra retain is needed. The binding at the caller creates the usual error witness and guards.

Each success-only local holds the one-based slot of its error. Only retained positions occupy slots. The error holds a one-based index into the per-body witness table for the full call span. This costs one witness per bound error under the shared 64 MiB limit. The index survives table growth and stays fixed across flow changes. The existing optional snapshots record direct absence, pending checks and possible replacements alongside presence. A join retains success only when all continuing paths establish it. Replacement on any continuing path prevents later checks from recovering the association. Loop transfers check pending obligations down to the enclosing loop’s starting local count.

The signature scan records typed signatures and emits C prototypes. The final pass rewinds the source, binds immutable parameters and checks each suite against its result type. A suite stops after a return, a loop transfer or a branch whose two arms stop. A conditional loop may run zero times. An unconditional loop can fall through only if a break targets that loop.

Calls evaluate their arguments into slots before invocation. A direct returned self-call snapshots its arguments before rebinding the parameter slots, then jumps to the start of the body. This keeps swaps correct even with host optimisations disabled.

A pure body cannot use output or call an effectful signature. To find redundant annotations, the compiler starts with functions containing output and walks sparse lists of caller IDs stored on effectful callees to a fixed point. A cycle of calls without an effect does not justify DO IT.

## Formatting

The formatter retains literal text and comments while normalising whitespace between tokens, recursively formatting interpolated expressions. An indentation stack resolves relative widths. All output goes into a candidate stream. The checker rewinds that temporary stream for each pass without creating a C output file. Preview reads the original once, so a pipe works without seeking or copying the input. Only check-for-changes and replacement compare the validated candidate with the original. A failed check leaves the original unchanged.

For library files, src/format.h queues the candidate and its private siblings before changing the import base. It walks up from the physical module directory looking for main.arn. The selected ancestor supplies the root identity, lock and root-relative import paths. The shared directory identity check also validates the formatted module when the project has a manifest. The candidate keeps the supplied diagnostic path and its temporary stream. No ancestor entry point is executed or added to the input queue.

## Target pipeline

A future front end can separate parsing from analysis. Retain comments and original byte spans in the syntax tree for the formatter. Intern declarations into a module index shared by the editor, documentation generator and context command.

Lower typed expressions to basic blocks with explicit control-flow edges. At each join intersect proven optional and error facts. Reject a read of a guarded result unless every predecessor established success. Lower direct tail recursion to parallel parameter moves and a back edge.

Source discovery enables `src/string_ops.h` and list support for any exact text operation. The built-in checker emits argument temporaries in order. Valid UTF-8 guarantees that a nonempty match begins and ends on scalar boundaries. Search counts scalars in the matching prefix. Split shares static storage for empty and one-byte fields. Replace compares the needle and replacement by byte length and contents before counting matches. Equal operands and zero matches return a retained input. Join checks the visible list length and retains the sole element before the caller can release the list. Other nonempty joins and changed replacements collect borrowed spans. They check for zero or one byte across all spans and fall back to the checked string builder as soon as a second byte is needed. The temporary array is freed in both cases. Temporary space scales with matches or fields.

In `src/short_strings.h` a checked full-range slice takes a reference directly so the IR fragment also works without the encoder. A partial slice of at least two bytes uses the ordinary string builder. Trim passes its final bounds to the same helper. Split, cut, fields and graphemes append each owned slice to a list and drop the temporary reference. Their inputs must be managed buffers or immortal values because a full field can escape. A stack view into borrowed bytes cannot serve as such an input. The normal uniqueness checks protect retained aliases during later byte updates.

For first matches, the runtime rejects oversized patterns and handles empty patterns before scanning. A single byte uses `memchr`. For patterns of 2 through 16 bytes, find the first mismatch at displacement j and use `memchr` to find the next occurrence of the required byte at that displacement. Each skipped start would fail at j. This handles a repeated prefix even when the differing byte is in the middle. After four skips, switch to bounded `memcmp` checks to limit overhead when potential matches are dense. The cursor moves forward and each comparison inspects at most 16 bytes.

For longer first matches and all multi-byte last matches that fit the input, a Knuth–Morris–Pratt prefix table costs one size_t per pattern byte. The scan stops at the first match or remembers the most recent match and resumes from its longest proper prefix that is also a suffix. This retains overlaps without backing up in the input. Search takes O(input bytes + separator bytes) time even for repeated near matches. Cuts release the table before extracting at most two nonempty slices. A miss allocates no result storage.

The C checker registers `bytes.searchFrom` with two bytes arguments and an int. The runtime checks the signed offset before subtracting it from the input length. It rejects a pattern longer than the remaining range before allocating a prefix table. The matcher reads the borrowed buffer starting at that offset and keeps its original coordinate system. Only the pattern table can allocate, once per call for a fitting pattern over 16 bytes.

All byte searches return the raw byte position as an optional int. Text and binary split share a loop that builds any required table once and restarts with zero matched bytes just beyond each match. Replacement reuses its table across both the counting and span collection passes, freeing it even on a miss. Empty separators bypass matching and advance one octet per binary field or one scalar per text field. The slice helper tags the list with the correct element type for ARC. Empty fields share static storage. For F fields and N input bytes, result storage is O(N + F) including list capacity and field headers. No search allocates a result buffer.

For `string.fields`, the generated runtime uses `next_scalar` to scan once and records the starting byte of each run. It tests Unicode White_Space using fixed ranges independent of the host locale. The runtime takes an owned slice for each completed field and appends it to a uniquely owned list with geometric capacity growth. Time is linear in input bytes. Beyond the copied bytes and list, scanning needs constant space.

The native drivers discover `string.fromCodePoints` even in a call with an empty literal and no explicit types. They include list support and `src/code_points.h`. The encoder borrows the visible list prefix and checks signed 64-bit values before narrowing. Its first pass computes the exact UTF-8 length, bounded by four bytes per eight-byte item. Its second pass writes a temporary buffer. The ordinary string builder copies the explicit length into ARC storage with the call site, then the encoder frees the buffer. Both time and temporary space grow linearly.

The mixed compiler and bootstrap recognise `string.graphemes` during source discovery to include list support and the Unicode runtime even without a list annotation. The shared decoder in `src/next_scalar.h` also fills the integer list for `string.codePoints` without needing the Unicode property table. In `src/graphemes.h` a forward scan over validated UTF-8 looks up each scalar by binary search. It tracks regional indicator parity, pictographic sequences and Indic conjuncts in constant space. Each boundary appends an owned slice to an ordinary ARC list. With a fixed table, time and output storage are linear in input bytes. Many single-byte clusters cost one string allocation each.

The checked-in table embeds the Unicode License v3 in emitted C. Reproduce it with `python3 tools/graphemes.py /path/to/ucd > /tmp/grapheme_data.h` and `cmp /tmp/grapheme_data.h src/grapheme_data.h`. The generator verifies SHA-256 digests of `auxiliary/GraphemeBreakProperty.txt`, `DerivedCoreProperties.txt` and `emoji/emoji-data.txt` from the [Unicode 17.0.0 database](https://www.unicode.org/Public/17.0.0/ucd/). The matching auxiliary GraphemeBreakTest fixture and license live under `tests/unicode`. Builds and tests work offline.

Generated C uses a pointer to a common string and bytes header with a reference count, byte pointer and explicit length. Encoding and successful decoding retain this storage. The source reader and decoder share a bounded UTF-8 scan that also counts code points. Slices check signed bounds before pointer arithmetic and copy into an independent allocation. Signed decimal parsing accumulates negative inputs directly so the minimum int fits. Static headers use count zero. Interpolation lowers scalar expressions into ordered temporaries, using a 21-byte buffer for each decimal integer. The compiler tracks part identifiers within the declaration budget. The generated builder borrows an array of pointer and length pairs, checks each addition against SIZE_MAX including header and terminator, then copies the parts once into a single allocation. Nested strings remain alive through the join. Stack scratch space grows with part count. Concatenation uses the same builder and allocates a single block for header and terminated bytes. A final release frees the block. Counts use ordinary storage unless task scopes or bounded workers are enabled. The runtime exposes allocation and live counts to C tests.

The emitter passes the call span to concat. Plain preprocessing drops the coordinates, counters and list links. Embedded harnesses that rename main retain the original allocation and live counts. With ARNIE_ARC_STATS each heap header links into a doubly linked list for constant-time removal on final release. Normal entry cleanup precedes a traversal of survivors. Totals use process-local size_t counters and can wrap after SIZE_MAX events.

During lowering, locals and parameters own references. Projections borrow through the statement. The emitter tracks temporary owners from calls, concatenations and interpolation within the declaration budget and drains them after use, inside conditional edges for short-circuit operands. Record and enum helpers visit string and bytes fields and active payloads. A hidden match binding preserves the subject across mutations. Return values and tail arguments acquire references before cleanup. The tail jump skips parameter acquisition on reentry.

## Verification

Compile accepted examples, compare stdout and process status, and check exact rejection codes for invalid programs. Exercise arithmetic boundaries with both constant and variable operands. Keep compilation and execution failures distinguishable. Arnie targets macOS on Apple silicon (ARM64) only.

## Diagnostic locations

The bootstrap represents T? as type index -1-T and reserves the encoding of void? for contextual absence. If the declaration pass sees a question mark or opening brace, it emits C wrappers with a presence flag and a typed payload. A guarded read copies only the payload. A signed local slot identifies the proving edge of a comparison. Branches save entry facts and intersect continuing exits using two integers per active optional local per nested split under the declaration budget. For ordinary optionals each integer encodes proven presence, unknown presence or a one-based index into a table of invalidation spans. The table shares one span across all facts lost at a loop and reuses capacity between bodies. Its capacity counts against the same 64 MiB. Each split visits live optionals per arm without enumerating paths. A linked stack of optional slots skips ordinary locals during splits and joins. Loop entry drops mutable proofs to account for back edges.

Each input pass counts raw line lengths before stripping line endings. A span stores integer coordinates so declarations survive buffer reuse and rewinds. The expression parser copies a local value and replaces its declaration span with the current operand range. It trims trailing spaces while preserving parentheses. The checker passes a primary span, an optional declaration and diagnostic details to one renderer for text and JSON.

## Ordered sets

The C checker distinguishes set types from maps and lists. Brace parsing checks for a colon after evaluating the first expression once. The emitter uses map storage and ARC for both the index and the original typed member. Strings and bytes reuse their immutable buffers as keys. Integer and boolean sets use the integer map index. The emitter selects the numeric key field for lookup and deletion. Insertion passes the key kind even for the first member of an empty table. Union takes that kind from the right table and filters take it from the left, so a newly populated result always uses the source representation. Numeric keys need neither buffer references nor cached text hashes. Set iteration advances a physical cursor past removed entries and binds a separate zero-based logical index when requested.

Insertion probes before updating to preserve the first occurrence. Union borrows the left input and adds right members in order. Each append can extend a unique prefix. While the store stays the same the runtime releases the redundant result owner before the next insertion. After detaching, it owns the new table and releases each intermediate result. If the store never changes, it retains the result once on return. Intersection and difference scan the left input and probe the right table, appending selected members to fresh storage. With bounded key lengths and short probe chains these operations take linear time in the combined size. Long collision chains can make them quadratic. Deletion follows the map rules below. Insertion with aliases copies visible entries. The native map prelude includes the set helpers. Public IR keeps its separate map prelude.

## Ordered maps

The C runtime shared with public IR hashes each incoming key once for lookup and placement. Set insertion passes its membership hash to the map update. Union, intersection and difference reuse each source hash for membership and insertion. The searches still inspect buckets separately. For text keys above capacity four, the index allocation holds two bucket words and one cached hash per dense slot. The first growth hashes the four old keys to seed the cache. Later growth, shared updates and deletion take hashes from the old dense positions. Tables of capacity four and integer maps recompute hashes on reindexing. Full equality still decides collisions.

At capacity a sole owner with no hidden suffix can grow the dense arrays with realloc. The runtime checks key, value and index byte counts before resizing. It saves the offset of a borrowed input slot across a possible move, builds the new index in insertion order and frees the old index. Keys and managed values keep their owners. Realloc may still move the bytes. A shared or shorter input takes the copy path, retaining only the visible entries.

The checker encodes the key type in bit 26 of the map type. Lists of maps preserve this bit, and record dependency analysis follows the value type. The emitter selects the matching union member for each key expression and loop binding. A table stores its key type once. Each key slot holds either a retained string pointer or an inline int64_t. Integer keys require no string conversion or ARC. The runtime mixes the unsigned representation with the SplitMix64 finalizer before masking to the index size, so high bits participate even for small tables.

The byte-key path folds every unsigned byte into a rolling hash starting at 5,381 with multiplier 33. For buffers beginning with an ASCII digit, it applies the same 64-bit finalizer as for integer keys before masking. This spreads consecutive decimal suffixes across the index without parsing or allocating. The first byte selects the extra mixing step even for mixed text or a private set key. Empty buffers skip the byte check. [Measured probe distributions](./performance.html#09963-numeric-string-keys) describe specific inputs. No probe limit is guaranteed.

Generated C keeps keys and fixed-width values in insertion order. A power-of-two index holds one-based positions with zero for empty buckets. Linear probing compares complete string bytes or signed integers and keeps load at or below half. Collisions can make a lookup linear. Growth rebuilds the index. The native emitter allows replacement in place when map.put spans the assignment right side and the first operand has the destination local ID. It also permits replacement of a dying input in a nested update or a direct single return of map.put on the first map parameter of a function eligible for transfer. At that point the function has no further reads of the old parameter. The runtime also requires one owner and a visible prefix covering all initialized positions, including holes. It retains the incoming value before releasing the previous slot and leaves keys and buckets intact. The result retains the table until assignment cleanup. Other replacements, including public IR calls, and shared insertions copy the visible entries and retain their managed contents. A unique append can reuse capacity because each map carries its visible prefix length. Lookup ignores positions beyond that prefix. A loop retains its input until exit.

Deletion first probes for a visible entry. A miss retains the original table. Removing the sole entry returns an empty map. The native emitter uses the same assignment and temporary ownership checks as other nested updates. Public IR, shared inputs, hidden suffixes and live originals take the copying path. A dense copy uses up to two contiguous value ranges. Copying a sparse table walks live rows and rebuilds a dense index, so a replacement probes again for its new position.

A dying, private input with no hidden suffix permits backward shifting in the probe chain. Move a bucket into the hole only when the probe path from its home bucket crosses that hole, including wraparound. Release the removed key and value once. The first removal extends the index with a count and one flag byte per physical slot. All visible prefixes include every hole because only the full private version can acquire new ones. Lookup therefore compares physical positions with the visible length plus the hole count. Iteration, equality, set algebra, copying and final release skip flagged slots. Reinsertion always appends.

At one quarter occupancy, deletion halves capacity down to a minimum of four. Appending at the end of a full sparse array compacts into a power-of-two allocation with room for the next item and half the live count in spare entries. This spacing amortizes rebuilding across successive private updates. The first flag allocation, growth and compaction can each take linear work. Long collision chains can make a sequence of updates quadratic.

Compile generated C with `-DARNIE_MAP_STATS` to report counters on stderr at exit after the first allocation. Growth counts initial tables and increases in capacity. Probes count each inspected bucket including the final bucket, across lookups, updates and reindexing. The maximum covers one bucket search.

The table owns each key and value through the last reference. Lookup borrows from the input until statement cleanup and uses the existing optional proof machinery. String ARC counters exclude the table itself.

## Native tests

The signature pass decodes names into the shared declaration budget. The body pass checks every suite while suppressing emission for the unused entry or test blocks. In test mode the C translation contains numbered functions and an index dispatcher. The driver builds once and executes a fresh process per index. Separate temporary files capture output and private failure coordinates without pipe backpressure. A failed assertion or checked arithmetic operation reports its expression span and exits the child. The parent waits, renders the result and continues. Isolation covers process memory and termination. Files, time and disk consumption remain shared host concerns.

## Native benchmarks

Benchmark mode reuses test isolation and dispatch. The emitter includes a C17 harness only for this mode. A volatile function pointer calls each pure workload and a volatile store retains each result. The child reads CLOCK_MONOTONIC around each batch. Compilation, process startup, warmup and output stay outside reported intervals. The driver reads the last checksum and sample vector after the child exits. It writes raw samples in order before sorting to compute median and MAD. Indirect calls, volatile stores, loop overhead and clock resolution affect the result.

## Host I/O

The record pass detects host names conservatively and builds IoError with the ordinary enum machinery. The generated variant constants share its declaration order. The checker reserves one extra match slot for Timeout when the enum ends at Write. It checks that arm as a unit pattern and emits the ordinary case at tag 6. Exhaustiveness uses the actual enum size, so a plain program needs no extra constructor or runtime constant. The shared module cache key includes Timeout availability from TCP, SQL pools and timed capture. Changing a caller body from ioRun to ioRunTimed therefore rechecks imported matches. Host signatures in functions.h use the same argument checks and optional result guards as user functions. Effect propagation treats calls as direct I/O.

In src/streams.h, ioOpen uses the existing fstat result on the opened reader descriptor to reject directories before allocation or ID assignment. This avoids a second path lookup even if the name changes during open. On rejection it calls fclose and returns Open. The scoped wrapper receives the same error before invoking its callback. Other nonregular descriptors and failed metadata queries retain live stream handling. Descriptorless fixture readers and writers skip the check.

For streaming calls the compiler also embeds src/streams.h. A newest-first list links open stdio files by increasing integer ID. Lookup scans live streams. Only a body that directly opens a handle saves the last issued ID on entry. Unwinding closes the newer prefix, even when the caller closed a stream out of order. Explicit close removes its node before calling fclose. A read copies at most 64 KiB of stack scratch into one ARC byte value. A writer borrows the supplied bytes through fwrite and records transfer failures until close.

In stream-enabled projects, src/arnie.c buffers one effectful function, entry or test body at a time during C generation. The checker in src/functions.h identifies direct file, TCP and SQLite acquisitions by the resolved host function’s opens_handle flag, including forwarded results. A user call owns its acquisitions in the callee. Scalar lambdas cannot bind or forward multi-result opens. The separately emitted lambda bodies need no stream mark.

The buffer holds generated text with a NUL separator at each unwind site. Source string bytes are escaped. Once the checker has seen the full body, the emitter writes the mark before the restart label and expands each separator to a cleanup call only for an owner. A return above an open in a loop can run after that open on the next iteration. Entry and tests also clean up on fallthrough. The pass takes linear time and temporary space in the generated body size.

The embedded src/io.h borrows argv and stream handles, copies successful arguments and reads into ARC strings and closes each opened file synchronously. Failed reads supply an inaccessible static empty buffer so discard and cleanup remain safe. Allocation failure aborts. On hosts with SIGPIPE the generated code ignores it around ioWrite, ioStdout and ioStderr. After a failed write it leaves the signal ignored because stdio can retry at exit. Normal completion reports ARC leaks before returning the selected status.

## Declaration reports

The driver checks all bodies and import uses with C emission disabled. After successful validation, src/context.h walks resolved types and functions, reading interface requirements from their abstract blocks. Names come from checked identifiers and module paths from import components. Each query reads current sources without consulting the body cache. The byte limit controls stdout including framing. Memory still includes the checker tables and one serialized symbol at a time, which can exceed the requested output limit.

## Name resolution

The driver reuses the bootstrap directory walk for sorted source paths, import graph bounds and cycle checks. It passes module and path pairs to the embedded Arnie scanner without invoking the C declaration or body checker. Inputs must remain stable until resolution ends. The parser validates each token stream with node output disabled. The scanner expands interpolation expressions for lookup and restores original byte offsets.

The first pass in src/syntax/resolver.arn keys signatures and import aliases by module and name. The second follows those aliases, checks visibility and tracks reads separately from references. A stack removes bindings on DEDENT. Pending targets enter the active map after their initializer, including loop targets after the sequence expression. Import usage combines all files in the owning module. The report streams as it goes and retains the source graph in memory. Type-directed members remain outside this pass.

## Comparison checker

The driver passes one path and the typecheck mode to the embedded Arnie program. After scanning and a silent parse, src/syntax/checker.arn indexes function signatures and enum variants by token position. It uses the resolver's Unit and token helpers. No C semantic result enters this path.

The expression walk splits at top-level operators and argument boundaries. Blocks pass maps by value. A binding can record a base type, a proof, a pending obligation or a link to the error that guards it. At a join, keep equal facts and drop obligations only when both continuing paths checked the error. A terminating arm contributes no facts. Each function must end control flow. Propagate print effects through direct calls until no further functions become reachable, so a recursive cycle alone cannot justify DO IT.

Each join scans the incoming environment. Splitting an expression can rescan its token range, and a long chain of callers can require repeated passes. This implementation prioritizes a small comparison corpus. The bootstrap remains responsible for validation and emission.

## Differential harness

Make embeds src/conformance.py as bytes in the linked driver. The conformance command replaces the driver process with Python 3 in isolated mode. It resolves both executables before switching to a temporary directory and restores the same source before each observation. A fixed list and integer arithmetic keep the corpus independent of random library versions. Each child gets 30 seconds. The reference uses check with JSON output and the candidate uses typecheck. Only reference-accepted programs proceed to formatter preview and native execution. These phases still use the C implementation on both sides unless another executable supplies replacements.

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

src/syntax/emitter.arn assigns numbered function and slot names. Each operand depth has one union cell. An edge records the stack height restored by its target label. Each effect runs in its own statement so argument order survives C evaluation rules. Slot reads borrow until an ownership transfer. Calls borrow arguments and return owned temporaries whose pointers are saved before cell reuse. A store, return or tail jump acquires references before pending releases. A tail jump then replaces parameters and branches past their initial retains.

This experimental path still scans source prefixes for locations and copies strings while quoting literals. Large inputs may incur quadratic work. Runtime helpers are included even when unused.

At build time src/embed.awk turns marked sections of the shared runtime headers into ordered feature and source pairs. Ordinary embeds skip the markers. The IR driver supplies the pairs in process. A scan across all verified functions selects dependencies before printing any bodies. For example, float output and concatenation both require Part. The base contains the binary64 assertion, String layout and conditional statistics report. A slot read immediately followed by print passes the slot directly to the printer. No call, release or control transfer can intervene.

## Verified runtime and runners

Public IR resolves module functions before trying a reserved `@host.` identity. The verifier checks argument and result layouts. The emitter adapts IoResult and IoHandle into numbered fields and embeds the same io.h and streams.h helpers used by native builds. Each function saves a handle watermark and releases newer handles before return or a direct tail jump. The generated entry supplies user arguments and returns the selected exit status.

For test-ir and bench-ir, the C host validates source and collects titles. The Arnie scanner and backend run in a child whose stdout feeds a temporary translation unit. Only selected root bodies and ordinary functions enter this graph. The host links it and uses the existing runner to launch one process per case. Assertions and checked operations send failure locations through the runner's private channel. The shared benchmark helper measures the verified function.

## Scanner translation

`scanner-ir` uses the import inventory from `check-arnie`. The host passes module names, paths, a separator and embedded runtime fragments. The scanner parses each file and expands interpolations. The project checker and IR lowering share that unit list. The emitter starts only after every body passes verification. For `!flag.active`, lowering reads the field before applying boolean negation.

`tests/scanner_host.c` links just the generated scanner object and supplies runtime fragments. The test passes an explicit sorted syntax inventory and compares emitted C byte for byte with the driver output. It compiles the isolated result and checks token streams, error bytes and exit status against the existing scanner corpus.

## Driver translation

The generated driver sends driver-project-ir through the scanner-ir inventory path before driverCheck or driverGenerate can run. The project checker enables driverHosts and clears host effects for shadowing declarations. Full IR lowering uses the same private signatures alongside ordinary builtins. Graph definitions override host symbols during emission. The older scalar driver-ir retains its separate validation rules.

tests/driver_project_ir.py links the IR-generated scanner with tests/scanner_host.c alone and requires byte-identical regeneration of both compiler roots. It then links the two IR-generated objects with the normal C host to exercise dispatch, formatting, diagnostics and native commands. These are separate checks so native host services cannot mask a missing translation.

## Independent link

The mixed build embeds a copy of src/independent.c with local includes expanded by src/host.py. Its independent-host command exports the same source, including runtime fragments. Make translates src/scanner.arn with scanner-ir and src/driver.arn with driver-project-ir. Only these two objects and the exported host enter the separate link. The milestone test repeats the link in a temporary directory and checks the symbol table before running a compiled program.

The independent host shares the file inventory, formatter callbacks and process operations with the mixed host. It supplies owner/path pairs and runtime fragments to the generated scanner. For build and run it captures generated C in a temporary file in a child process. Only successful translation proceeds to cc. The generated driver controls execution and cleanup. No handwritten parser, resolver, checker or C emitter enters this link. The ordinary independent build uses the mixed compiler for its first translations.

## Independent JSON checks

The independent host recognizes a trailing `--json` only for check. Inventory errors use the translated driver's render command with the root path and a point at byte zero. The host selects a private check-json action for the translated scanner. A failed check exits before the driver writes its success record. The production checker, emitter and C bootstrap keep their existing paths.

The scanner carries the original bytes and the offset of each interpolation. The parser stops at the first error in this mode. The project checker defers unused bindings during name resolution and repeats resolution after successful body checks to enforce them. This can add a second walk of the project. The error path counts LF bytes up to each reported location and quotes controls, double quotes and backslashes in JSON strings. Plain checks keep parser recovery and the earlier diagnostic order.

## Independent fixed point

The opt-in host forks one child per root. Each starts with an empty inventory and enters the translated driver. Both write to one temporary stream with conditional directives between translations. The parent publishes that stream only after both children succeed.

`make independent-check` builds the frozen 0.23.14 independent compiler from a local Git archive. Its separate scanner-ir and driver-project-ir translations seed stage 1 with the current exported host. Stage 1 generates stage 2, then stage 2 generates stage 3. The same C17 flags, host, private header and snapshot of Arnie inputs apply throughout. Each link compiles the same bundle twice. The check compares the input and regenerated C, formatter bytes and example translations, including the expected interface rejection. It runs both rebuilt compilers against golden outputs, the previous mixed compiler's experimental checks and invalid inputs with known byte positions.

An instrumented link checks ARC reports for both components on each root. A clean link from saved C and the header must regenerate identical C. The older mixed compiler also runs its own example in a separate directory. Recovery is manual. No translation error switches compilers automatically. Shared runtime or compiler defects can survive a fixed point, and host binaries may vary across links.

## Remaining compiler work

- The default build still uses the bootstrap to generate the first scanner. The experimental scanner translation depends on the C runtime and a file inventory supplied by the host.
- `build/arnie emit-ir src/driver.arn` rejects private driver calls with E019. The private driver-ir command still checks a scalar subset. The full driver requires driver-project-ir and host definitions at link time.
- In the mixed build, source validation, module loading, case title collection, native linking and process isolation still depend on C. The runtime headers implement file access, stream management, storage and the benchmark clock. The experimental commands leave default generator selection unchanged.
- Interfaces and implementations remain outside verified lowering. The graph limit is 128 input files and expression lowering allows 128 recursive steps.

## Native command driver

Make uses the private driver-c mode to compile src/driver.arn with the private zero-argument and indexed host calls listed in src/native.h. The linked entry arnie_driver receives the original argument vector after shared option parsing. It validates the run delimiter, opens inputs through the host, selects checking or C generation, requests the corresponding output and sequences linking, execution and cleanup. Ordinary sources have no access to these calls. The compiler source needs this special mode to resolve them.

The host keeps the source graph, options, raw path bytes and generated C stream. It still checks and emits the full language. The process adapter in src/process.h supplies an argument vector to cc, redirects only the compiler's standard input and waits for the specific child, retrying interrupted waits. The program inherits standard input and receives the original argument suffix. The bootstrap, test and benchmark paths share these process operations. This stage does not establish self-compilation.

## Formatter and diagnostic comparison

The release driver routes each validated action in src/driver.arn. The host retains command-line option parsing, module discovery, process creation, test capture and atomic file replacement. For formatting it opens a temporary stream and re-enters the generated driver with an internal action. The host supplies physical lines, header recognition and byte access. Arnie tracks indentation widths and variant headers, spaces token boundaries and recursively formats interpolations. The host validates the candidate before publishing any bytes. The C bootstrap retains its own formatting loop as the reference.

On a JSON source error the checker supplies three spans and nullable fields. Arnie chooses the schema, numeric coordinates, related locations and field order. Host quoting preserves raw path bytes. Diagnostic rendering ends the failed command. Test and benchmark summaries retain their separate host encoders.

Like conformance, parity launches an embedded Python script in isolated mode. Its reference is the executable the caller selects. Comparing against build/bootstrap exercises independent formatting and diagnostic rendering, but the full checker and C emitter are shared. Run `build/bootstrap emit-c src/scanner.arn` and `build/bootstrap driver-c src/driver.arn` to reproduce the frozen compiler inputs. The syntax module is imported by the scanner.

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

## Bounded regular expressions

The native checker uses the existing string builtin table. The emitter includes src/regex.h and the shared scalar decoder when needed. The parser uses a fixed opening-group stack and emits at most 128 instructions.

`string.regex` calls the `string.regexAll` runtime helper with a limit of one. Both parse once and scan forward with two ordered rows of active instructions. Add a new start after existing paths until a match is found. Follow captures, anchors and skips at the current boundary. Queue consuming paths before skips to preserve greedy tie breaking. Keep the first path to each instruction at a boundary because later paths have the same possible continuations. Retain the earliest start and its longest successful end, including the byte cursor for resumption. Once no contender remains, append that match and resume at its end. Advance a scalar after an empty match or stop at EOF.

The two fixed rows hold up to 129 states each and occupy 38,464 bytes together on macOS ARM64. A single search processes each instruction at most once per boundary and returns an owned list of at most 18 integers. Its worst case takes O((N+1)(P+1)) work for N input scalars and P pattern scalars. For M returned matches and G groups the list holds 2M(G+1) integers, growing geometrically. The limit never sizes an allocation. Each boundary visited costs O(P+1) work. Lookahead may revisit boundaries beyond a winning end, so the conservative bound for N scalars is O((M+1)(N+1)(P+1)). There is no input-sized scratch array.

## Binary fields

The builtin checker stores up to four arguments and emits temporaries before invoking the field helpers in src/fields.h. The source scan enables these helpers and the optional bytes wrapper. Subtract the validated width from the buffer length to check bounds without overflowing the offset. Reads accumulate unsigned octets and check the signed int ceiling before conversion. Writes extract up to eight octets into a stack array and reject leftover bits before allocating. A three-part builder copies prefix, field and suffix into one ARC allocation. Reads take O(width) time and writes take O(packet length) time. Both use constant scratch space.

## Base encodings

A source scan enables list support, optional bytes and the embedded src/bases.h helpers. Single buffers use a one-element input. Count lengths with overflow checks, then stream octets or digits through an unsigned accumulator without joining inputs. After each symbol retain fewer than one output symbol of bits. Decoding validates the alphabet and terminal padding across chunks and rejects nonzero unused bits. Time is linear in input size plus chunk count. The caller supplies all chunks in memory. For N input bytes the scratch buffer uses at most 2N + 4 bytes for encoding or max(1, N) for decoding. Copy successful output into one ARC allocation and free scratch on either outcome.

## Time and duration

The declaration scan reuses its dot search. Before each dot it skips spaces backwards to the first nonspace or the start of the code on that line. A complete preceding word `time` enables src/clocks.h after the optional and string helpers. A suffix such as `runtime` does not qualify. Matches inside literals may include unused code. Native C requests POSIX 2008 before any headers. The built-in checker marks both zero-argument readings as effects. All other calls use the ordinary argument temporaries and optional flow checks.

Duration parsing uses unsigned magnitudes with a sign-dependent ceiling so the negative endpoint fits. Check the remaining budget before multiplying each whole part. Multiply fractional digits by the unit scale from right to left, rejecting any nonzero discarded digit. This takes linear time and constant scratch space even with many trailing zeros. Formatting decomposes the unsigned magnitude into a 40-byte stack buffer and copies the result into one ARC string.

Calendar arithmetic counts whole days from 0001-01-01 and subtracts the Unix epoch for parsing. Formatting first bounds the timestamp and shifts to that nonnegative origin, then binary searches year starts and walks at most twelve months. This avoids platform calendar limits and process timezone state. The formatter copies one 24-byte result through the normal ARC allocator. Tests inject records with independently chosen wall and monotonic readings, without mutable runtime overrides.

## Time zones

The dot scan enables src/zone_data.h and src/zones.h when the word time precedes a dot followed by parseLocal or offsetSeconds. As with the clock scan, a literal can cause unused emission. Neither compilation nor execution consults host zone files. Binary search matches the complete zone name. Identify UTC and its seven links by the matched name because identical transition sequences share storage with unrelated zones. UTC offset lookup returns zero directly without arithmetic. UTC local parsing returns the calendar validator's result. Other names use the bounded table and binary search for the interval whose start is at or before the instant. The local parser reuses the calendar validator without a suffix. Since every offset has magnitude below one day, only intervals within a day of the nominal timestamp can contribute. Subtract each candidate offset and require that the resulting instant belongs to that interval. Accept exactly one match. Lookups use constant scratch space and allocate no strings.

The source is [IANA tzdata2026f](https://data.iana.org/time-zones/releases/tzdata2026f.tar.gz). The archive LICENSE places the data in the public domain. No tz code is bundled. The generator verifies SHA-256 `01b4a91cec5167ed48c11e8ab78f2048cead78ce94b0cafcad0ae8c5a3044d3d`. Reproduce with `python3 tools/zones.py tzdata2026f.tar.gz | cmp - src/zone_data.h` using zic 2022g. Only regeneration requires zic. Compile the regional files, etcetera and backward with fat TZif output clipped to 1970–2037. This range fits the signed 32-bit transition block. Discard abbreviation-only changes and retain second precision.

## Random sources

The dot scan enables src/random.h for the word random before a dot, including possible matches in literals. The native builtin table stages both indexed arguments before calling random_at. Unsigned arithmetic skips directly to a SplitMix64 state in constant time and space. The entropy call uses the same effect checks as clock reads and exposes an optional scalar.

Generated C requests 256 bytes from macOS getentropy on an empty buffer. Each thread owns 32 words, a count and a fork generation. Only a successful refill publishes the count. Each draw clears its consumed slot. On failure the runtime clears the entire buffer, including any partial write. A cancelled thread leaves no shared reservation or lock. Thread exit ends the buffer lifetime without a secure wipe guarantee.

Before the first refill, pthread_once registers a pthread_atfork child hook. If registration fails, entropy remains unavailable in that process. Only the child increments the process generation. This avoids locks, thread-local access in the hook and dependence on process ID reuse. The next draw in the child invalidates the inherited count before reading new bytes. This covers ordinary fork, with no support for draws from signal handlers, fork callbacks or other contexts subject to async-signal-safety restrictions. The probes interpose host functions only in test translations.

## Native filesystem calls

The record pass scans all host prefixes, including calls after stream use. A directory reference enables list support and src/directory.h. It copies each name before the next readdir call and sorts the privately owned list before publication. Errors release the partial list. Other new calls select src/filesystem.h. The host signatures in src/functions.h use the ordinary argument and result checks. ioJoin, ioClean, ioBase, ioExt and ioRel are pure. Metadata uses lstat. Replacement stages with mkstemp and reuses ioSend to detect output and close failures before rename. No new runtime fragments enter public IR.

## Partial stream transfers

The record scan enables the existing stream runtime. Native signatures reuse guarded byte and integer pairs. ioWriteSome returns a guarded count and uses the protection installed at open. In src/streams.h each handle carries a signed byte count. Update it from the number of bytes transferred before inspecting errors. The chunk and partial calls share this path with different short transfer rules. Reads use a 65,536-byte scratch array and copy the returned prefix into ARC storage. Partial writes borrow up to that many bytes directly. Each lookup scans open handles newest first. Storage excludes caller-retained data and stdio buffers.

At open, fstat identifies nonregular input descriptors. Only a positive ioReadSome on these handles uses ioAvailable. It takes one byte through fgetc, then caps fread at the smaller of the remaining request and the Darwin FILE field `_r`, the unread count used by getc. This depends on the macOS stdio layout. Reading the descriptor directly could skip data already buffered by a line, chunk or codec call. The same FILE retains the unused suffix. Regular files and descriptorless fixtures keep their existing fread behavior, including partial device errors. Chunk reads and callers that retry transfers keep their existing fill semantics. Public IR and the independent compiler do not expose ioReadSome.

## Child capture

The native signature table marks ioRun effectful and attaches the optional IoError to the final result. Ordinary binding guards cover status, bytes and truncation together. When host detection selects capture, the generated C includes src/capture.h. The runtime borrows the visible list elements during the synchronous call and builds null-terminated pointer arrays. Duplicate name checks compare at most 256 explicit environment entries pairwise.

Only ioRunInherit and ioRunTimedInherit read the parent environment through Darwin's `_NSGetEnviron`. After validation the runtime assembles a temporary pointer array. It keeps the explicit entries and appends each inherited entry whose name does not match an override through the first equals sign. This takes space proportional to the entry count and at most 256 comparisons per inherited entry. The runtime borrows the strings, leaves the parent untouched and releases the array immediately after the spawn attempt or on any earlier failure. The timed path checks the monotonic deadline again after the merge.

Darwin posix_spawn applies file actions with POSIX_SPAWN_CLOEXEC_DEFAULT to avoid leaking unrelated descriptors. The parent closes the write end immediately, drains into an 8 KiB scratch block and saves up to 64 KiB on the stack. It retries interrupted reads and waits. Even a read failure closes the pipe and waits for the specific child. Successful bytes are copied into an ARC allocation. The compiler driver's own launch path is unchanged.

For ioRunInput and ioRunTimedInput the runtime borrows the bytes through the synchronous call. A second pipe supplies standard input. The parent polls the nonblocking writer and output reader together, taking at most one 8 KiB step per ready direction before checking the deadline again. Darwin F_SETNOSIGPIPE confines broken pipe handling to the writer. EPIPE ends delivery without losing the child status. Closing the writer delivers EOF even for empty input. On a transfer failure or timeout the runtime closes its pipe ends, kills the direct child and reaps it.

## Command arguments

Host detection includes src/options.h and the list runtime for ioOptions. The signature table reuses multi-result checking and the final IoError guard. A fixed array holds up to 256 declarations and borrowed argv pointers. Duplicate detection uses pairwise comparisons and flag lookup scans declarations in order. Positional lookup advances one cursor. The parser builds usage once from borrowed parts. Only a complete parse copies values into ARC strings and publishes two parallel lists. No borrowed pointers escape.

## Structured logging

Host discovery enables ioLog and interns its two effectful callback signatures before body workers start. The C checker uses ordinary callback and effect checks and lowers field pairs to a borrowed C array with scalar tags. The embedded src/logging.h checks levels before reading fields. Enabled calls check up to 496 key pairs, serialize into a growing scratch buffer and copy once into an ARC string for the sink. The sink borrows the line for one synchronous call. Both buffers count toward peak memory. The normal allocation and string length limits apply. No logger state persists between calls. The independent compiler and public IR exclude this API.

## Native JSON values

The C checker resolves three pure string operations. Runtime selection includes list and map support, the bounded recursive reader and the same quoting buffer used by structured logging. Each active object owns a map of decoded keys. A token list owns its strings and retains no input slices. Failure releases all partial tokens and active maps. The diagnostic call reruns the reader so valid callers can avoid building a message.

The encoder borrows the list and consumes exactly one value. It checks punctuation as single tokens and runs the reader's atom scanner over one bounded token at a time. The scanner must consume every byte. Tagged strings bypass the scanner and go directly to the shared quoting buffer. Object keys all carry the same prefix, so the reader's key map compares the decoded contents including embedded zeroes. Success requires exhaustion of the list. No reader runs over the output and no second list is built. The compact buffer and active key maps still require temporary storage. Failure frees both before returning NO CHANCE. Map collisions can make object checks quadratic. The maximum is 64 nested containers. Number spellings and object order are stable for a given token list. This does not canonicalize mathematically equivalent numbers or reorder keys.

## Native typed JSON

During ownership ordering the C checker marks supported nominal types in postorder. When typed calls occur, the emitter writes constant field and variant tables for each supported declaration, indexed by nominal type identity. C17 offsetof follows the actual optional wrappers and enum union layouts. Enum bool payloads occupy one byte. Unsupported declarations remain usable outside codecs.

For typed input the shared reader validates the whole document first. Active objects still own maps for duplicate detection. Instead of emitting the public token list, the reader uses one reusable scratch buffer and saves each decoded string and its closing offset in a growing array. This includes keys, variant names and values. Syntax errors anywhere in the input take precedence over schema errors.

The schema cursor in src/typed_json.h walks the same immutable bytes, skipping validated strings by offset and reading numbers, literals and delimiters directly. A byte per declared field tracks membership. On success element_arc retains the complete result. Releasing the array on every exit also frees partial payloads on failure. No source slice escapes.

Member lookup scans declarations, so wide objects can take quadratic time. Up to 64 containers can be open. Input, decoded strings, offsets, temporary key maps, path and result all contribute to memory use. A large string can keep scratch capacity high until the call returns. Encoding uses the existing quoting buffer. The public IR and independent compiler omit these operations.

## CSV stream calls

The native record scan enables lists, streams and src/csv.h together. The checker reuses guarded host signatures, the directory list result and ordinary output handling for broken pipes. A four-state parser reads through the stream's FILE so stdio handles buffer refills without hiding bytes from raw reads. It grows scratch space geometrically for one field. Each validated field moves into an ARC list, which is released on malformed input. UTF-8 errors trigger a second scan of that field to identify the physical line.

Each stream counts LF bytes, including raw reads. It stores the latest CSV failure location and a static reason separately from the guarded row. Writers submit spans between quotes through the same offset and failure accounting as raw writes. Parsing and writing take linear time in record bytes after handle lookup. Writing needs constant extra space. The reader retains no previous rows.

## Project TOML

The native checker shares the typed JSON call path and record offsets. It restricts TOML targets to flat required string, int and bool fields. Only TOML calls enable the embedded src/toml.h runtime. A byte cursor reads directly from the input string, using the existing escape decoder with TOML restrictions and checked decimal conversion. The writer shares string quoting with JSON and also escapes DEL.

A seen bitmap serves both duplicate detection and cleanup. On failure the parser releases only completed string slots. On success the guarded result owns the record, or the issue call releases it immediately. A linear schema search for each key costs up to the number of fields times input bytes. Scratch space scales with field count and the largest string, plus the record and owned data. Encoding takes linear time and space in output bytes. File access stays in the host I/O calls.

## Quoted-printable streams

The host scan selects src/quoted.h after src/streams.h independently of zlib. Both signatures reuse the codec parameter list, effect check and optional IoError result. ioReadByte shares the stream cursor with other readers. The transfer counts each LF and uses ioSubmitBytes to update the writer offset.

One 78-byte array holds a physical line including CRLF. Encoding reserves the last column for a soft break. Decoding remembers a pending CR and replaces escapes in place only after a physical line is complete. The output cursor never passes unread input. Processing is linear in body size with constant scratch space plus standard stream buffers.

## Stream compression

The native host scan selects src/compression.h after src/streams.h and enables system zlib linking in the driver and manifest. Six host signatures share the ordinary effect check, argument ordering, optional error checks and broken pipe handling. No codec state escapes the call.

The transfer loop refills one 32 KiB input block only after zlib consumes the previous one. It tracks physical lines and reader progress, then passes each bounded output block through ioSubmitBytes. Window bits 31 select gzip, 15 select zlib and −15 select raw DEFLATE. System inflate validates the zlib header and Adler-32 trailer. Z_NEED_DICT follows the same Encoding path as malformed input. Encoding finishes through Z_FINISH. Decoding requires Z_STREAM_END and no remaining input through EOF. The matching end routine releases zlib storage on every initialized path. The caller owns the streams throughout.

## Archive readers and writers

Host detection selects src/archives.h with list storage and system zlib for ZIP CRC-32. The C checker reuses guarded multiple results and effect checking. Packing sizes all entries before allocation. Readers bound each record before reading variable fields and compare reconstructed headers byte for byte. ZIP advances local and central cursors separately. Tar checks zero padding and termination. A late failure releases all three lists through ARC. Memory scales with archive and results, including a temporary output buffer during packing.

## Scoped streams

The record scan selects stream support and src/scope.h. Intern the effectful callback before checking bodies and reuse the final optional error guard for the three results. The host opens before entering the callback, so any cleanup mark in the callback already includes the borrowed ID. The borrowed flag blocks explicit closes including through aliases. Clear it after return and close with the original writer protection. Nested calls use one stack frame and one stream each. Lookup scans active streams newest first. Physical close errors and latched failures share the ordinary close path.

## Task scopes

Source discovery enables pthread helpers and a typed worker for each eligible pure signature. The checker stages argument expressions in the parent before installing any names. Frames borrow input values. The parent holds all argument temporaries until the last join, including owners of projected fields. A worker drops owned parameters on ordinary return, including a cancellation branch. Borrowed parameters remain backed by the parent. Callback environments stay local.

After source discovery the native emitter selects C17 atomic reference counts for string and bytes buffers, list storage and map tables (including sets) in programs with task scopes or bounded workers. Retains and releases use sequentially consistent read-modify-write operations. A shared list can own just one reference to a collection inside a record even when several tasks read the list. The emitter retains maps taken from a list and normally retains projected collection fields until temporary cleanup. This prevents list append from moving a shared array and prevents map insertion or set addition from reusing shared storage.

In src/arnie.c, parse_expr skips the field retain and release for an immediate subscript. The collection_argument helper also marks the outer argument of length and the first argument of set.contains as a read. The field must end that argument. Nested calls choose their own context, so `list.length(list.append(P[0].XS, X))` still protects XS during growth. Extra grouping around a field can keep the ordinary temporary. The parent, local or expression temporary owns the source throughout the read. This changes no lifetime flags for indexed items. Assignment, return and capture still secure escaping values before cleanup.

Each worker writes only its frame’s result. The parent joins all children before reusing ordinary result binding and optional error checks. Frame storage scales with the sum of argument and result sizes. Large values and deep recursion remain subject to native stack limits.

src/tasks.h sets an 8 MiB pthread stack for calls and stripes and destroys the attributes after each launch attempt. Attribute failure follows the inline path. A full suite can reserve 256 MiB of virtual stack space plus platform overhead. Physical memory depends on pages touched. Queue producers do not call user functions and retain their previous stack policy.

During signature collection src/functions.h considers ordinary pure functions with one to eight int parameters and a single int result in task programs. It requires one return, optionally preceded by a condition with one return in its body. Together the expressions may contain at most 128 bytes of ASCII letters, digits, underscores, spaces and arithmetic or comparison operators. No opening parenthesis, member access, literal collection or string can pass. The body checker still validates names, types and effects. These limits bound scalar temporaries and exclude user calls, so a chain of unchecked frames cannot form. They do not predict an exact C frame size.

After all signatures are available, src/arnie.c retains checks throughout programs with any callback shapes. Cached, traced and natively profiled builds also keep the checks. For other task programs the emitter skips the check only for marked leaves. Every guarded function checks before its restart label. A separate non-inlined helper samples the frame address below the caller’s locals. Each thread caches its Darwin stack bottom plus 256 KiB. This adds a helper call and thread-local lookup per entry. A frame too large to enter or an unguarded host call can bypass this check. The module cache key includes task support because the helper and calls must appear together.

The first outer group starts ordinary joinable pthreads so a single split needs no persistent workers. After a direct join, subsequent groups use reusable workers. Nested groups can use these workers immediately unless they contain just one job. A thread-local depth counter identifies nested launches. One mutex protects the count of unjoined direct threads and up to 32 persistent slots. Their sum never exceeds 32. Idle slots retain their stacks until normal exit, when the runtime signals and joins the workers. A fatal exit from a task skips this shutdown to avoid waiting on itself or an ancestor.

Dispatch scans for an idle slot or starts a worker within the remaining budget. With no capacity or on launch failure the caller runs the child immediately. No work waits behind a blocked parent. Each slot has one condition variable. The worker releases the mutex before entering user code, publishes completion under the mutex and waits for new work. Only the parent can release the slot after observing completion. The same mutex makes the result visible before the parent releases borrowed inputs. A broken join aborts to prevent a frame escaping.

ARC, map and list counter builds and embedders renaming main execute inline to protect global instrumentation. Test and benchmark diagnostic locations use thread-local storage.

## Cancellation handles

The checker marks a lexical local and accepts it only in a handle position. Each generated Deadline holds an int64_t cutoff and a link to a still-live ancestor. Earlier declaration and lexical scope guarantee that the parent outlives the child. Cancellation writes INT64_MIN to one node in constant time. Snapshot walks the chain iteratively in time proportional to depth with constant auxiliary space. Each handle consumes one local and one stack node. The usual compiler storage and native stack limits apply. No pointers enter worker frames. Existing joins, ARC cleanup and stream callback boundaries are unchanged.

## Bounded workers

The dotted member scan enables list storage and task helpers for a possible workers call. The checker validates a constant count and selects a typed wrapper for a unary pure function returning an unmanaged enum. For N positive items and limit K the parent reserves N result slots and starts W = min(N, K) stripes. Stripe I handles indices I, I + W and so on. It copies each input by value and writes only its own slots. The parent keeps the input alive and sets the initialized length after all joins. Each worker retains and drops its managed parameters while the parent pins the input list.

This uses linear result storage, up to 32 stack descriptors and no per-item thread or queue allocation. Uneven costs can leave some stripes idle. Task scope rules for nested execution, failed launches, instrumentation, native stacks and join failures also apply here.

## Bounded task queues

The dotted queue scan enables list and optional support. The owner pins the source list once, so appends cannot move its array or change its visible prefix. A producer reads only immutable item bytes. It never updates reference counts. Each nonempty queue reserves K item slots in addition to the retained input and attempts one pthread launch. Thread launch failure switches to pulling directly from the snapshot on demand. Allocation and synchronization failures abort.

The producer and receiver share one mutex and condition variable. Each checks its wait predicate in a loop. The producer advances the source cursor under the lock. The receiver terminates when the cursor reaches the end and the ring is empty. Close sets the stop flag and signals under the lock, unlocks before joining, then destroys synchronization state and releases the ring and list. Reverse local cleanup includes queue handles on every normal exit. Each open nonempty queue can retain a native thread until close, even after the final receive.

## Scheduler tracing

The emitter includes task_trace.h only for potential task or queue programs. A pthread once initializer reads the environment. Disabled runs skip ID allocation, clocks and logging. Enabled launches allocate an atomic ID on the parent and capture its thread-local current ID. The call wrapper installs the child ID and restores the parent on return so inline nesting works even after launch failure. The parent owns the descriptor until join.

Queue waits and peak occupancy use the existing queue lock. Summary output follows join outside that lock. Sent and received totals come from the cursor and remaining count. Each trace line uses one stderr write through fprintf. Storage is constant per live descriptor, with no retained event history. Output volume scales with launches and queue opens.

## Loopback TCP

The native record scan selects src/tcp.h for direct TCP initializers. The cache key tracks this choice because it changes IoError exhaustiveness. Builtins share effect checks, argument staging and guarded results with file operations. A stream with no FILE pointer owns a socket descriptor. File-only lookups reject these entries. One newest-first list and serial counter cover both resources, including early returns and tail calls. Lookup takes linear time in live handles.

The shared TCP runtime in src/tcp.h passes the SDK constant SOMAXCONN to listen. The kernel owns the pending queue and can clamp the request. Only accepted connections enter the HTTP poll loop. Raising the backlog leaves slot storage, worker counts and shutdown logic unchanged.

ioTcpListen sets SO_REUSEADDR before bind so that completed connections in TIME_WAIT permit restart. It leaves SO_REUSEPORT disabled to keep active binds exclusive. Option, bind and listen failures close the new descriptor and return Open before stream registration.

Sockets use nonblocking mode and close-on-exec. For a valid nonempty ioTcpRead with a zero budget, src/tcp.h calls recv directly on the nonblocking descriptor. It skips clock_gettime and poll. EINTR, EAGAIN and EWOULDBLOCK exhaust that attempt. Positive budgets use tcpWait with a monotonic deadline, recomputing the remaining wait after interruptions. Connect checks SO_ERROR. Send suppresses SIGPIPE per operation. Reads use one 64 KiB stack buffer and copy only the received bytes into owned storage. A successful write returns after the first positive send.

## URL references

The member scan enables src/urls.h and list support for URL and query calls. The C checker uses ordinary built-in signatures and ARC temporaries. Parsing borrows five byte spans, including separators so that empty and absent fields remain distinct. Only urlParse materializes them as owned list entries. Resolution merges paths into one scratch buffer and removes dot segments in place before copying the spans into an owned result. The write cursor only backtracks across discarded bytes. Both resolution and the component codecs take linear time and at most linear scratch space. No host I/O or IoError variant is involved.

Form decoding splits borrowed spans before unescaping. The shared URL codec maps plus to space only in form mode. The decoder appends owned strings to a single growing list and releases the entire prefix on failure. A delimiter slot makes zero fields distinguishable from failure without optional lists. The encoder checks a worst-case buffer size before writing separators and escaped bytes in order. Time and space are linear in bytes plus field count.

## Streaming HTTP client

The record scan collects direct HTTP initializers and shadowing declarations per module before choosing the TCP error set. Only HTTP callers need src/http.h. Native calls use the host signature table and the existing guarded result wrappers. A stream acquires one HTTP state on the first submitted GET. Raw TCP operations reject that handle thereafter. Closing releases both the descriptor and state.

A 4,096-byte receive buffer carries bytes across line, header and body boundaries. The parser saves Location and keeps counters for remaining content or chunk bytes. A single monotonic deadline covers all waits on the nonblocking socket. Returning a prefix copies only those bytes. Apart from handle lookup, parsing takes linear time in bytes processed and bounded scratch space independent of total body length. A failed exchange cannot be reused.

## HTTP server

For ioHttpServeParallel the checker selects the existing task stack guard, atomic reference counts and collection protection. A complete request transfers its slot to one joinable thread with an 8 MiB stack. That thread runs serverReply and writes its slot index to a shared pipe. The poll loop ignores active worker sockets until it reads an index and joins the thread. Only then can it inspect staged state, process a stop, write a response or reuse the slot. There are two pipe descriptors per parallel server and at most 32 outstanding single-byte notifications. Startup failure and early exit join every started worker before releasing slots.

Request pointers, handle stacks, handler failures, status and explicit exits are thread-local. A shared atomic serial prevents handles from aliasing across invocations. Immutable captured values live through the final join. A mutex protects optional ARC leak tracking. Other optional counters use atomic operations. SIGPIPE stays ignored during parallel service so overlapping checked writes can restore the same disposition. The owner restores the original disposition after all joins.

The emitter includes a listener flag in the module cache key because a pure imported helper can trap inside a request. In projects with a live serving call, serverReply marks only socket callbacks as active. Checked operations set a thread-local failure flag and return a dummy value. Generated checks transfer control through the same cleanup as explicit exits before using that value. A task stack check runs before retaining parameters. Handler tasks use the inline scheduler path, so the serving thread can release every frame and skip unstarted siblings. Worker stripes discard incomplete output. The server clears the flag, restores ioStatus, discards a pending stop and reuses serverError under the original deadline. Program exit has its own status and continues past the server frame. The recorder never activates this boundary.

The native checker interns the effectful handler shape before module workers start. The host scan selects src/server.h only for unshadowed server calls. The emitted poll loop owns one nonblocking socket per occupied slot and disables admission at capacity. It visits each ready slot once per pass and recomputes the earliest deadline. The original calls delegate to ioHttpServeLimited and ioHttpTestLimited with two 65,536-byte limits. serverBuffer validates each limit before conversion to size_t. A single allocation holds the slot records followed by one shared input and output buffer per slot. Each buffer holds 8,192 bytes plus the larger body limit. The default buffer is 72 KiB. Reusing a slot resets its counters and restores its buffer pointer and both limits. The reader validates ASCII through the first CRLF blank line, splits fields in place, then completes the declared binary body under the same deadline. The handler gets owned copies on demand. A separate 8,064-byte region stages response fields until the handler returns. The writer adds framing and advances a cursor on partial writes. Memory scales with configured capacity, roughly 80 KiB per default slot or 1,040 KiB at the maximum body limit, plus callback allocations. Polling costs linear time in capacity per pass.

The prefix parser stops accumulating digits once Content-Length exceeds the body limit but still checks each digit and subsequent fields. At the maximum limit the accumulator cannot exceed 10,485,769. This keeps arithmetic bounded and gives malformed framing precedence over 413. Before serialization, serverError can replace the slot contents with a fixed empty response. The socket writer uses the same deadline and partial-write cursor. An automatic flag excludes these writes from the completion count. Closing or reusing a slot needs no extra allocation. A negative recorder descriptor bypasses the error writer and preserves Argument.

The poll loop removes the listener from the descriptor array by setting its fd to −1 during retry delays. It still polls every active exchange. On descriptor exhaustion with occupied slots it waits for a close before enabling admission again. Otherwise the retry time joins the earliest slot or idle deadline in the poll timeout calculation. A successful accept resets the three-retry allowance. This state belongs to one ioHttpServe invocation and needs no new allocation or worker thread.

An unshadowed ioHttpHeaderValues call also selects list storage and the guarded IoNames result. Both header lookups walk the parsed fields with a local cursor. Each match produces an owned string, including a zero-length string for an empty field. Only exhaustion returns a null pointer. ioHttpHeader stops on the first match. ioHttpHeaderValues appends each copy to a fresh list and releases temporary references as it goes. Each lookup scans at most the buffered prefix. Additional storage scales with the number and total size of matches.

The calling thread lends the handler a fresh serial for one invocation. The cancellation check peeks without consuming bytes. Only the current thread can access that request by ID. The runtime releases the target and returned body after copying the response. A stop flag suppresses new accepts before the next poll and leaves in-flight reads and writes intact.

`ioHttpTest` uses the same callback type and allocates one zeroed exchange. A negative descriptor selects simulated cancellation and skips the socket deadline. Both transports call `serverDispatch` for framing, callback invocation and serialization. A socket can wait for more data. The recorder requires a complete response after one pass, copies it to owned bytes and frees the exchange. Its working storage is one slot plus the result and callback allocations.

## HTTPS client

The native host scan tracks unshadowed ioHttpsGet calls separately from plain HTTP and server calls. It selects src/https.h and adds -lcurl to the link command and build manifest. A libcurl easy handle receives a fixed numeric loopback authority and a separate request target. Every option must succeed before transfer. Proxying and redirects are disabled. The caller supplies a CA file and the client clears the default CA directory. System libcurl performs TLS and HTTP framing.

The write callback bounds each copy by remaining space in a 64 KiB stack buffer. A successful 2xx exchange copies the body into one immutable Arnie value.

ioHttpsRequest uses the same libcurl setup and transfer callbacks. The host scan also enables list storage for its request headers. The runtime validates the method, URL, fields and sizes before submission, owns a curl_slist for one transfer and borrows immutable upload bytes until curl_easy_perform returns. Separate counters bound response headers and payload. Empty CA input retains platform trust defaults. The three-result wrapper preserves HTTP statuses and guards both values with one error.

Both clients share one main-thread easy handle for [eligible reads](./spec.html#outbound-https). The slot stores copies of authority, CA path and up to 64 KiB of PEM data. A second 64 KiB snapshot on the stack permits a byte comparison before reuse. CURLOPT_CAINFO_BLOB binds new handshakes to the compared bytes. If reuse options cannot be set, discard the handle and use ordinary file verification on a fresh one. Disable TLS session caching for the slot and limit the connection cache to one. Reset easy options after each successful transfer so no callback, target, method, deadline or response buffer survives. A failed transfer or eighth success destroys the handle. Worker calls never touch the slot. Main-thread exit cleans it up through atexit. If a worker terminates the process, the OS reclaims sockets without racing a transfer.

## Path routing

The C checker registers string.route as a pure two-argument builtin. The existing URL runtime in src/urls.h borrows pattern bytes and decodes target segments once. A bounded pairwise scan detects duplicates. A 64-bit unsigned integer holds two bits per segment so an earlier literal outranks a later advantage. Only complete matches of the same length compete. The runtime validates every pattern before constructing a result. The list retains the winner and captured strings, then a shared cleanup releases temporary decoded values. No rule or request state persists between calls.

Duplicate checking costs up to 8,128 comparisons for 128 rules. Matching scans each rule with at most 32 segments. Handler composition uses the existing typed callback ABI and adds no server state.

## HTML templates

The built-in table checks the three arguments and emits the ordinary allocating call with its source span. The native emitter includes html.h and the URL helpers when it detects an html call. A per-call stack plan records up to 256 source offsets and contexts. A 32-entry stack verifies closing tags before rendering begins. The renderer borrows literal ranges and list elements, creates escaped or decimal strings, then joins the parts once. It releases every temporary on success and on arity errors. The template is a trusted fragment. This parser does not validate HTML content models or sanitize arbitrary markup.

## SQLite statements

The native checker resolves ioSql names through the effectful host table. The host scan conservatively enables the embedded sqlite.h adapter for the ioSql prefix, including occurrences in literal text. Native linking and manifest flags include `-lsqlite3` when enabled. The adapter shares the stream stack and its monotonically increasing IDs. A statement always follows its connection, so unwinding finalizes statements first. SQLite rejects an explicit connection close with live statements. Only SQLite builds add fields to Stream.

The three new readers share sqlRow, which checks the current step and the full signed index before narrowing it. ioSqlType maps sqlite3_column_type to an owned lowercase string. ioSqlReal passes sqlite3_column_double through the IoReal pair. ioSqlBlob checks for SQLITE_NOMEM when SQLite returns a null data pointer, shares ioEmpty for zero bytes and copies nonempty bytes into ARC storage without UTF-8 validation.

When sqlite3_step reports SQLITE_CONSTRAINT, the adapter saves sqlite3_extended_errcode on the executing Stream before finalization or another SQLite operation can change it. Direct execution uses the database stream and prepared execution uses the statement stream. Each attempt clears the previous code on its own handle. A pool checkout allocates a fresh stream even when reusing a connection. ioSqlConstraint maps the saved integer to an owned string or the shared empty string. It retains no SQLite buffer.

ioSqlOpenWith checks the signed millisecond range before converting to C int. The shared opener configures quoting first, then uses sqlite3_db_config with SQLITE_DBCONFIG_ENABLE_FKEY and checks the resulting state. It calls sqlite3_busy_timeout before sqlOwn assigns an ID. A configuration failure closes the database. A negative internal foreign key flag skips both policy calls for the older entry points and pools. SQLite handles lock waits within prepare and step. The adapter keeps its existing error classification.

ioSqlOpenStrict passes a flag to the shared opener. After sqlite3_open_v2 and before registering a stream it sets SQLITE_DBCONFIG_DQS_DML and SQLITE_DBCONFIG_DQS_DDL to zero with sqlite3_db_config. On either failure it closes the database and returns Open. SQLite handles name resolution and quoting. ioSqlOpen and ioSqlPool skip both configuration calls.

SQLite may report an internal quick_check result column while preparing ALTER TABLE. After SQLite compiles a single statement and the adapter checks its tail, ioSqlExec recognizes the leading ALTER keyword past whitespace, empty separators, comments and a UTF-8 byte order mark. Only that statement family bypasses the result column check. Stepping a write with RETURNING to inspect its first row could already change the database, so the adapter rejects it before stepping.

ioSqlReset validates the stream and calls sqlite3_reset on its existing statement. It checks the result even after SQLITE_ROW because a write with RETURNING can fail during completion. It always calls sqlite3_clear_bindings, invalidates the row and restores the same unbound mask used at preparation. The last step constraint remains on the stream. No new handle is allocated. Finalization stays with ioClose and scope cleanup.

A 64-bit mask tracks slots awaiting a binding, including explicit nulls. SQLite copies bound strings. A statement records its last step result to prevent implicit restarts and stale row reads. Typed accessors check the column class before conversion and copy validated text into ARC storage before the next step can invalidate SQLite's buffer. ioSqlExec finalizes its private statement on every path after preparation.

## SQLite pools

The host scan tracks pool calls and shadowing declarations alongside HTTP calls to select Timeout and the sql_pool.h runtime. Both constructors use the same eager loop. ioSqlPoolStrict selects ioSqlOpenStrict for each slot. If any opener fails, closing the pool owner closes all earlier slots. A pool owns an array of idle connections. Checkout and release transfer the same SQLite pointer, preserving the quoting policy without any additional configuration calls. Requests and leases point to their older pool stream. Checkout walks older streams to find any unexpired waiter for the same pool. This takes linear time in the number of streams and avoids a separate queue with dangling links after cancellation. The I/O owner runs these operations serially. Pure worker tasks remain unable to perform I/O.

Checkout transfers an idle connection and the request deadline to a fresh stream, invalidating the request ID. Statements follow the lease in allocation order. Reverse cleanup therefore finalizes statements, releases leases and cancels requests before destroying the pool. A failed rollback reduces capacity permanently.

## Service lifecycle

The host scan groups ioHttpUnavailable with server calls. The native runtime stores status 503 in the active exchange. Reinitializing the slot clears the status. The write path chooses a status line after the callback and uses the existing bounded body and deadline. No changes to scheduling, public IR or independent compilation.

The visit example opens and closes SQLite per visit on the serial handler thread. A writer lock can fail one insert without stopping admission. File operations can delay other handlers, and a commit can survive a missed response deadline. The listener remains owned by the caller through draining.

## Lexical paths

The filesystem runtime slices borrowed string bytes for the base and extension. Cleaning and relative paths use a stack of component views per input. A parent pops an ordinary component in constant time. Relative paths compare whole components before rendering the unmatched suffix. The runtime copies into one owned string and releases temporary arrays on success or error. Time and auxiliary storage are linear in input bytes. The checker uses existing multi-result guards and the emitter reuses IoResult for ioRel.

## Directory walks

The host scan enables core I/O for ioLookupEnv. The native checker registers an effectful three-result call and the emitter selects IoLookup. The runtime validates the name before getenv and validates UTF-8 before copying the borrowed value into an ARC string. Missing and error paths use the static empty string. No environment pointer escapes the runtime.

The host scan enables directory and filesystem helpers for ioWalk. The checker interns an effectful visitor before module workers start. Generated C uses IoMetadata for the guarded count and shares name sorting, path joining and mode classification with ioDirectory, ioJoin and ioKind.

The runtime opens root components individually using openat with O_NOFOLLOW and O_DIRECTORY. It holds one directory stream per active level, checks entries with fstatat and AT_SYMLINK_NOFOLLOW, then opens a child relative to the same parent after the callback. A symlink swapped in by the visitor cannot redirect descent. A different real directory can replace the original. There is no snapshot or sandbox and `..` remains a real parent lookup.

Each active frame retains a sorted list of sibling names and its relative path. The visit limit bounds callbacks. Sorting still costs O(n log n) comparisons for n siblings and requires space for all their names. Depth is capped at 128 and host descriptor limits may fail earlier. Each frame releases its names and directory stream on return, including stop and error paths.

## Test file trees

The native host table restricts ioFixture to test blocks. The emitter selects src/fixtures.h on demand. Its sorted sibling lists own the names and retain payloads until after stream cleanup. Each Darwin funopen reader borrows a stable node with a private cursor. This lets byte-oriented codecs and whole-file reads see the same errors. The partial transfer helper applies the short read bound before fread. A separate tree traversal supplies the existing Walk visitor, including glob filtering. Lookup scans siblings linearly, so constructing a wide directory can take quadratic time.

## Filesystem patterns

The native checker uses the lexical call table for ioMatch and the effectful host table for ioGlob. The emitter selects IoMatch and IoNames for their guarded results. Both use src/pattern.h to compile UTF-8 tokens and class ranges once per call. A single dynamic programming row tracks which pattern prefixes accept the input so far. Each star can consume a nonseparator or inherit the preceding state. No recursive backtracking is needed. For P pattern bytes and N input scalars the bound is O((P+1)(N+1)) time and O(P+1) scratch space.

The walker accepts an internal visitor with a borrowed context. ioWalk forwards to the language callback. ioGlob reuses the compiled pattern and row for each relative path, retaining matches in an ARC list. On failure it releases the entire list. On success it sorts the matches by full path because depth-first sibling order can differ from global byte order.

## Temporary scopes

The host scan selects src/temporary.h and interns the effectful string callback before module workers begin. Temporary and stream scopes share IoScope and the final error guard. The runtime creates an exclusive name with mkstemp or mkdtemp and holds an open descriptor across the call. Comparing device and inode with lstat detects a missing or substituted root before deletion. This check assumes no concurrent mutations during cleanup.

Directory cleanup uses fdopendir, descriptor-relative lookup, O_NOFOLLOW and unlinkat. It visits raw names without decoding them, attempts remaining siblings after errors and uses one descriptor per active directory, up to 129 including the root. No list of entries is retained.

## Timed child capture

The record scan recognizes unshadowed ioRunTimed, ioRunTimedInherit and ioRunTimedInput initializers and direct returns, including parenthesized returns. It enables IoError.Timeout and the existing monotonic clock helper. ioRunTimed shares the first three parameters of ioRun. ioRunTimedInput shares the first four parameters of ioRunInput. All six calls use the same results and validate the command and explicit entries alike.

For a timed call, src/capture.h sets the read end nonblocking and polls with the remaining budget before each block, including after truncation. Interruptions return to the clock check. After EOF, waitpid with WNOHANG checks for exit at intervals of up to two milliseconds. The runtime keeps the direct child unreaped until EOF or cancellation, so an inherited writer cannot force an unbounded drain. On expiry it closes the pipe, sends SIGKILL to that child and reaps it. No process group is created. Ordinary ioRun retains blocking reads and waits.

## Native function profiling

Only `build FILE [-o PATH] --profile` embeds src/native_profile.h. The C emitter writes one row for each declared function or implementation method and one for entry. Source paths are encoded as octal bytes in C and escaped when printed as JSON. Functions save the thread's current row, select their own and restore the saved row after ownership cleanup. A self-tail jump stays inside the active row. Normal entry completion stops the process CPU timer before reporting to stderr.

SIGPROF samples the receiving thread's active row using lock-free atomics. The handler never enters the allocation tracker. A separate pointer table guarded by an atomic flag records requested size and owner until release or successful resize. This preserves object layouts and allows a callee's allocation to be freed in its caller. Each outstanding tracked allocation requires an extra table node. Long collision chains and concurrent allocations can increase cost. The profiler's own allocations precede the generated runtime's allocator macros and are excluded from its counts.

## Execution tracing

The driver measures serial translation with the existing monotonic profile clock. After import checks it emits a small initializer with the two measured offsets. The traced executable therefore carries the timings of its own translation. Rebuilding can change the binary. The generated entry point initializes the fixed array in src/execution_trace.h and reports after structured cleanup. Task hooks reuse the scheduler’s thread-local IDs, including inline calls. Print and builtin hooks surround emitted operations after argument evaluation. A mutex covers timestamp acquisition and insertion together, keeping records ordered even across threads. Once full, the array stops growing and subsequent events only update a counter. Tracing can change scheduling. Ordinary builds omit the array and report.

## Multipart reader

The call scan enables streams and the multipart callback. The native emitter interns the effectful four-argument visitor and embeds `src/multipart.h`. The refill loop preserves the unread delimiter candidate before fetching another 4 KiB. Only a complete delimiter ends the current chunk. A failed candidate commits one byte and resumes scanning, preserving overlapping prefixes. A fixed 8 KiB header block and 4 KiB chunk buffer bound working storage independently of upload length. The parser releases each chunk after the synchronous visitor and both metadata strings after the part. Application retention and nested calls cost additional space.

## Streaming XML

The host scan selects src/xml.h, lists and stream support for XML calls. The existing native function table supplies the effect and result guards. Public IR and the independent compiler omit XML. Each file stream allocates its XML reader on first use and releases it on close. A 65,537-byte array holds one raw token and a terminator. Tag scanning tracks quotes and rejects declaration and instruction openers immediately. Text scanning returns the next opening bracket to stdio. The parser decodes values in place behind the raw cursor so diagnostics retain file byte positions. Sixty-four name slots track open elements and a pending flag expands an empty element. Attribute scratch is local to a tag. Completed sibling tokens belong to the caller and the reader retains no tree.

## PNG files

The native host call table reuses the guarded byte result and optional I/O error. Feature detection selects stream, raster and PNG helpers and adds system zlib to linker and manifest flags. src/png.h uses ioReceiveBytes and ioSubmitBytes for cursor accounting. The decoder validates the fixed header before allocating (4 × width + 1) × height + 1 bytes. One inflater receives consecutive IDAT payloads in blocks of at most 32 KiB. The same scratch space streams past ancillary data, checking CRCs without allocating from chunk lengths. PLTE and tRNS populate fixed tables for at most 256 colors or a single transparency key. The inflater can write only the encoded rows and one extra byte to detect overrun. After CRC, completion and size checks the decoder reverses filters at the encoded byte distance. It then expands pixels from bottom right to top left in the same allocation so unread samples survive. raster_pack copies the resulting rows into an ARC value. Both buffers coexist during packing, about 128 MiB at maximum dimensions plus row descriptors and runtime overhead. The encoder stages one row and a 32 KiB payload at a time.

## Image composition

The raster runtime validates both packed values before testing for disjoint placement. Comparing each offset with the destination extent and negative source extent bounds further arithmetic even at signed integer extremes. A disjoint call retains the destination. Otherwise build_string copies the destination once. The blend loop writes only into this new allocation and always reads source pixels from the original. No temporary image is needed. Even a one-pixel overlap copies the whole destination, up to 64 MiB plus header and ARC overhead. Combined alpha weights are at most 65,025, so unsigned 32-bit arithmetic also covers weighted colors and the rounding bias.

## Raster images

The C checker extends its built-in argument slots to five for cropping. A raster call selects optional support and src/raster.h in native output. Both compiler builds emit argument temporaries in source order. The runtime checks dimensions before multiplication, checks crop origins against the remaining width and height by subtraction and validates the exact packed length on every read.

Construction and partial crops pass a four-byte header and up to 4,096 borrowed row spans to build_string. The span table lives on the heap until that single copy completes. Row reads copy one span. Whole-frame crops retain the original immutable value. These operations use existing ARC temporaries and allocation sites.

## HTTP cookie fields

The C checker registers two string operations. The native scan selects list support and src/cookies.h on demand. Both entry points share a linear scanner with constant scratch space. It first checks the byte bound and printable ASCII, then walks semicolon-delimited spans. Only the response path switches to attribute validation after the first pair. It checks Expires directly without locale or clock access. The parser copies accepted spans into an owned list of up to 4,096 strings and releases the entire prefix on error. No pointers into the input escape and no state survives outside the caller’s result.

## Mailbox lists

The C checker registers two pure calls. The native scan selects src/mail.h, list storage and optional strings for either operation. The parser scans a private 16 KiB copy and unescapes names in place. It appends owned string pairs to a unique list and releases the whole list on any later error. A shared validator measures the canonical size before writing each mailbox. Formatting borrows list entries and copies the final buffer into an owned result. Each path takes linear time in the bytes visited, including amortized list growth.

## MIME media types

The native call scan selects src/media.h, list support and optional results. Both pure calls share validation, ASCII folding and insertion into a sorted array of at most 64 parameters. Parsing scans a private copy once to split fields and unescape quoted values in place. Formatting copies names and borrows immutable values. Validation counts canonical bytes before writing the output. The 16,384-byte limit bounds each scratch buffer. Insertion takes at most 2,016 name comparisons, with at most 63 comparisons per inserted name. Failed validation creates no owned strings. Successful results use ordinary list and string reference counting.
