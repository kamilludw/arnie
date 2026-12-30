---
title: Version history
section: RELEASES
---
# Version history

[Download source releases](https://github.com/kludw/arnie/releases). Arnie is experimental. Minor releases may change syntax before 1.0. Before 1.0, patch releases may include fixes and compatible follow-up features.

## 0.99.115 · Diagnostic priority

[Diagnose a build conflict](./guide.html#diagnose-a-build-conflict) with `build FILE [-o PATH] --json` on the mixed compiler or bootstrap. This form previously returned usage and status 2. Source errors take priority with status 1. After correction, an output conflict reports `InvalidOutput` and status 2 before cc runs. Plain behavior, input and compiler protection, language syntax and independent compilation are unchanged.

Use the flag alone after the operands. Host errors can still be plain text. See the [contract](./spec.html#native-build-diagnostic-priority). Run `make test-build-diagnostics` for the unchanged replay and both drivers, then review [verification and timings](./performance.html#099115-diagnostic-priority).

## 0.99.114 · Independent diagnostics

[Check a program with the optional compiler](./guide.html#check-a-program-with-the-optional-compiler) using `make independent` and `build/independent check examples/distribution/independent_check.arn --json`. The flag now requests version 2 JSON. Previously it produced usage and status 2. Plain diagnostics, source syntax, the default mixed build and C bootstrap are unchanged.

The [independent checker](./spec.html#independent-compiler) retains its smaller language. Run `build/arnie conformance --frozen build/independent`, `sh tests/milestones/0.99.114.sh "$PWD/build/arnie"` and `python3 -B tests/independent_json.py build/arnie build/bootstrap build/independent`. See [checks and costs](./performance.html#099114-independent-diagnostics).

## 0.99.113 · Strict SQLite pools

[Use strict quoting in a pool](./guide.html#use-strict-quoting-in-a-pool) with `ioSqlPoolStrict(path, capacity)` on the mixed compiler and C bootstrap. Each of the 1–32 connections rejects unresolved double-quoted columns in queries, writes and schema expressions, including after reuse. A partial open closes all connections created by the call.

Migrate double-quoted data to single quotes or bound parameters before switching. Both default APIs keep the system quoting policy. The [pool contract](./spec.html#sqlite-connection-pools), guarded errors, rollback and the optional independent compiler's scope otherwise stay unchanged.

Run `make`, `build/arnie run examples/database/strict_pool.arn`, `sh tests/milestones/0.99.113.sh "$PWD/build/arnie"` and `python3 -B tests/strict_pool.py build/arnie`. Repeat with build/bootstrap. See [checks and costs](./performance.html#099113-strict-sqlite-pools).

## 0.99.112 · Bulk byte construction

[Pack a pixel](./guide.html#pack-a-pixel) with `bytes.fromInts(XS)` on the mixed compiler and C bootstrap. This pure call reads an integer list once and returns one byte per element. An empty list yields empty bytes. Values outside 0 through 255 trigger the checked byte range diagnostic.

This addition preserves the [native compatibility proposal](./spec.html#release-candidate-one), scalar construction, ownership, evaluation order and error handling. Public IR and the optional independent build retain their previous scope.

Run `make`, `build/arnie run examples/binary/octets.arn`, `sh tests/milestones/0.99.112.sh "$PWD/build/arnie"` and `python3 -B tests/from_ints.py build/arnie`. Repeat with build/bootstrap. See [allocations and throughput](./performance.html#099112-bulk-byte-construction).

## 0.99.111 · Bounded append loops

[Convert a list of temperatures](./guide.html#convert-a-list-of-temperatures) on the mixed compiler or C bootstrap. A single append per list item can reserve output once. Fresh output can skip repeated capacity checks. Shared storage, unproven counts, allocation failure and requests over 64 MiB can still take the ordinary growth path.

The [native compatibility proposal](./spec.html#release-candidate-one), syntax, purity, explicit errors, ownership, evaluation order and snapshots are unchanged. Public IR and the optional independent build keep their existing behavior.

Run `make`, `build/arnie run examples/collections/fahrenheit.arn`, `sh tests/milestones/0.99.111.sh "$PWD/build/arnie"` and `python3 -B tests/bounded_append.py build/arnie`. Repeat with build/bootstrap. See [growth counts and peak memory](./performance.html#099111-bounded-append-loops).

## 0.99.110 · Entropy call overhead

[Count seeds](./guide.html#count-seeds) on the mixed compiler and C bootstrap. Each successful `random.entropy()` consumes a separate word from macOS. A thread can retain 31 unused words after a draw. A forked child discards them. A buffered success no longer implies a host call at that instant. A failed refill or unavailable fork protection yields NO CHANCE without a substitute.

The [native compatibility proposal](./spec.html#release-candidate-one), syntax, effects, ownership and 63-bit results are unchanged. The independent compiler and public IR still omit [random sources](./spec.html#random-sources).

Run `make`, `build/arnie run examples/random/entropy.arn`, `sh tests/milestones/0.99.110.sh "$PWD/build/arnie"` and `python3 -B tests/entropy.py build/arnie`. Repeat with build/bootstrap. See [call counts and paired measurements](./performance.html#099110-entropy-call-overhead).

## 0.99.109 · Stream handle lookup

[Compare two readers](./guide.html#compare-two-readers) on the mixed compiler and C bootstrap. [Handle lookup](./spec.html#stream-handle-lookup) checks at most 64 IDs for files, sockets and SQL resources. Each live record uses three more pointers. Pool scheduling and host descriptor limits still apply.

If file stream record allocation fails, ioReader and ioWriter close the file and report Open instead of aborting. A writer may already have created or truncated the file. Syntax, guarded results, effects, non-reuse of IDs and cleanup order retain the [native compatibility proposal](./spec.html#release-candidate-one).

Run `make`, `build/arnie run examples/streams/cursors.arn`, `sh tests/milestones/0.99.109.sh "$PWD/build/arnie"` and `python3 -B tests/stream_lookup.py build/arnie`. Repeat with build/bootstrap. See [lookup counts and retained storage](./performance.html#099109-stream-handle-lookup).

## 0.99.108 · Zero-budget TCP reads

[Check a connection without waiting](./guide.html#check-a-connection-without-waiting) on the mixed compiler and C bootstrap. For a valid request of 1 through 65,536 bytes with a zero millisecond budget, ioTcpRead tries one receive directly. Idle and interrupted reads yield Timeout. An orderly close returns empty bytes once all data has been read. Positive budgets keep one deadline across retries.

The [native compatibility proposal](./spec.html#release-candidate-one), syntax, effect checks, guarded errors and handle ownership are unchanged. The independent compiler and public IR still omit TCP.

Run `make`, `build/arnie run examples/network/check_peer.arn`, `sh tests/milestones/0.99.108.sh "$PWD/build/arnie"` and `python3 -B tests/tcp_immediate.py build/arnie`. Repeat with build/bootstrap. See [call counts and paired measurements](./performance.html#099108-zero-budget-tcp-reads).

## 0.99.107 · Iteration over list literals

[Announce platform stops](./guide.html#announce-platform-stops) on the mixed compiler and C bootstrap. Direct loops over scalar constants can use static arrays. Small computed scalar lists and plain string literals can use up to 16 slots per loop and 64 per declaration. Larger computed lists and dynamic collections keep ordinary list storage. Every element still evaluates once in order before the body, including on early exit.

The [native compatibility proposal](./spec.html#release-candidate-one), syntax, checked errors, purity, ownership, optional independent compiler and public IR are unchanged. Generated C and allocation counts can change.

Run `make`, `build/arnie run examples/collections/platforms.arn`, `sh tests/milestones/0.99.107.sh "$PWD/build/arnie"` and `python3 -B tests/literal_iteration.py build/arnie`. Repeat with build/bootstrap. See [allocation counts and paired measurements](./performance.html#099107-iteration-over-list-literals).

## 0.99.106 · Shared field reads

[Read a shared timetable](./guide.html#read-a-shared-timetable) on the mixed compiler and C bootstrap. Direct field subscripts, lengths and set membership can avoid a retain and release while the source remains live. Nested updates keep their protection and can still copy the collection. The [native compatibility proposal](./spec.html#release-candidate-one), task limits, purity, error checks, CLI, optional independent build and public IR are unchanged.

Run `make`, `build/arnie run examples/tasks/timetable.arn`, `sh tests/milestones/0.99.106.sh "$PWD/build/arnie"`, `sh tests/milestones/0.99.16.sh "$PWD/build/arnie"` and `python3 -B tests/shared_fields.py build/arnie`. Repeat with build/bootstrap. See [worker counts and timings](./performance.html#099106-shared-field-reads).

## 0.99.105 · HTTPS connection reuse

[Check two HTTPS paths](./guide.html#check-two-https-paths) with one verified connection when the peer allows it. This changes the native [compatibility proposal](./spec.html#release-candidate-one) in one observable respect. The mixed compiler and C bootstrap previously closed every ioHttpsGet and ioHttpsRequest exchange. A peer may now see up to eight consecutive main-thread reads on one connection, and the program may retain one idle socket. The call syntax, evaluation order, purity, error guards, ownership, response limits and optional independent build are unchanged.

Only header-free GET and HEAD calls with the same authority and explicit CA path and bytes qualify. Regular PEM files over 65,536 bytes and platform trust still use fresh connections. Reconnects verify the peer. A live connection does not repeat verification on every request. See [limits](./spec.html#outbound-https) and [handshake counts](./performance.html#099105-https-connection-reuse).

Run `make`, `sh tests/milestones/0.99.105.sh "$PWD/build/arnie"`, `python3 -B tests/https_reuse.py build/arnie`, `python3 -B tests/https_exit.py build/arnie` and `build/arnie run examples/network/reuse.arn`. Repeat with build/bootstrap.

## 0.99.104 · Stack checks in nonrecursive helpers

[Price two shipments](./guide.html#price-two-shipments) using a small integer helper inside each task. The mixed compiler and C bootstrap can skip a stack check for an arithmetic return with one optional conditional return, up to eight int inputs and 128 expression bytes in total. Serial programs, callbacks, larger bodies and every link that calls another function keep their checks. A frame too large to enter can still exhaust the stack before a check.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Overflow checks, explicit errors, ownership, scheduling and exhaustion diagnostics retain their existing rules. Public IR and the optional independent build retain their previous scope.

Run `make`, `sh tests/milestones/0.99.104.sh "$PWD/build/arnie"`, `python3 -B tests/stack_leaf.py build/arnie`, `python3 -B tests/task_branch.py build/arnie` and `build/arnie run examples/tasks/cost.arn`. Repeat with build/bootstrap. See the [paired timings](./performance.html#099104-stack-checks-in-nonrecursive-helpers).

## 0.99.103 · Listener burst capacity

[Queue an HTTP burst](./guide.html#queue-an-http-burst) before accepting requests. The mixed compiler and C bootstrap now request SOMAXCONN instead of 16 for loopback listeners. The operating system can still limit the queue, delay connections or reject them.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. HTTP slot and accept limits, handler shutdown, ownership and port reuse retain their existing rules. The independent build retains its previous scope.

Run `make`, `sh tests/milestones/0.99.103.sh "$PWD/build/arnie"`, `python3 -B tests/listener_burst.py build/arnie` and `build/arnie run examples/network/backlog.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#099103-listener-burst-capacity).

## 0.99.102 · File read memory usage

[Measure a source file](./guide.html#measure-a-source-file) with `ioRead`. The native runtime now fills the result allocation directly. For a stable regular file with an accurate size hint, the runtime needs one allocation for the header, contents and trailing zero. Changing files and streams can still require reallocations. The whole input must fit in memory.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Reads continue through EOF, preserve embedded zeros and discard partial results on read or close failure. The call remains effectful and its error still guards the bytes.

Run `make`, `sh tests/milestones/0.99.102.sh "$PWD/build/arnie"`, `python3 -B tests/file_read.py build/arnie` and `build/arnie run examples/streams/source_size.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#099102-file-read-memory-usage).

## 0.99.101 · Reusable SQLite statements

[Reuse a SQLite statement](./guide.html#reuse-a-sqlite-statement) with effectful `ioSqlReset(S)`. Check its error and bind every parameter again, up to 64. Reset discards unread rows and can report a prior step error or a delayed write failure. Only the caller can start another execution.

This addition preserves the [native compatibility proposal](./spec.html#release-candidate-one). Without reset, completed and failed statements still reject further steps. Public IR and the independent compiler retain their previous scope.

Run `make`, `sh tests/milestones/0.99.101.sh "$PWD/build/arnie"`, `python3 -B tests/sqlite_reset.py build/arnie` and `build/arnie run examples/database/reservations.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#099101-reusable-sqlite-statements).

## 0.99.100 · Character slices

[Slice a name by code point](./guide.html#slice-a-name-by-code-point) with pure `string.slice(S, LO, HI)`. Count from zero and exclude HI. Equal valid endpoints yield empty text. Negative, reversed and past-end ranges trap. The mixed compiler and bootstrap scan through HI without building a list. Combining marks count separately.

This addition preserves the [native compatibility proposal](./spec.html#release-candidate-one). Byte slicing keeps its byte offsets. Public IR and the independent compiler retain their previous scope.

Run `make`, `sh tests/milestones/0.99.100.sh "$PWD/build/arnie"`, `python3 -B tests/character_slices.py build/arnie` and `build/arnie run examples/text/character_slices.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#099100-character-slices).

## 0.99.99 · Streaming character iteration

[Read a name one code point at a time](./guide.html#read-a-name-one-code-point-at-a-time) with direct loops over `string.codePoints(S)` or `string.split(S, "")`. The mixed compiler and bootstrap retain S and visit only the required prefix without building a list. A multibyte string item can allocate. Stored lists and computed separators keep their existing costs.

This preserves the [native compatibility proposal](./spec.html#release-candidate-one), including evaluation order, ownership, zero-based indices and snapshot semantics. Public IR and the independent compiler retain their previous scope.

Run `make`, `sh tests/milestones/0.99.99.sh "$PWD/build/arnie"`, `python3 -B tests/character_iteration.py build/arnie` and `build/arnie run examples/text/initial.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09999-streaming-character-iteration).

## 0.99.98 · Constant string splitting

[Reuse a route with an empty stop](./guide.html#reuse-a-route-with-an-empty-stop) using `string.split` with two plain string literals. The mixed compiler and bootstrap can prepare the fields once per call site in functions and loops. The static data costs space proportional to the input and field count. Updating the list can copy all its slots.

This preserves the [native compatibility proposal](./spec.html#release-candidate-one), including empty fields, Unicode boundaries and left-to-right dynamic argument evaluation. Public IR and the independent compiler retain their previous scope.

Run `make`, `sh tests/milestones/0.99.98.sh "$PWD/build/arnie"`, `python3 -B tests/constant_split.py build/arnie` and `build/arnie run examples/text/constant_split.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09998-constant-string-splitting).

## 0.99.97 · Text case conversion

[Convert text case](./guide.html#convert-text-case) with pure `string.lower` and `string.upper` calls on the mixed compiler and bootstrap. Both use Unicode 17.0.0 full default mappings, including expansions and final sigma, independent of locale. Budget up to three input byte lengths of temporary storage plus the result.

These additions preserve the [native compatibility proposal](./spec.html#release-candidate-one). Public IR and the independent compiler retain their previous scope.

Run `make`, `sh tests/milestones/0.99.97.sh "$PWD/build/arnie"`, `python3 -B tests/text_case.py build/arnie` and `build/arnie run examples/text/case.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09997-text-case-conversion).

## 0.99.96 · JSON record decoding

[Decode a station reading](./guide.html#decode-a-station-reading) with the mixed compiler or bootstrap. Typed JSON calls read numbers and punctuation from the validated input and keep only decoded strings and their positions for the schema check. Syntax errors still take priority. The input, strings and temporary key maps must fit in memory. The limit remains 64 open containers.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Public token operations, public IR and the independent compiler keep their existing behavior.

Run `make`, `sh tests/milestones/0.99.96.sh "$PWD/build/arnie"`, `python3 -B tests/json_records.py build/arnie` and `build/arnie run examples/json/reading.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09996-json-record-decoding).

## 0.99.95 · Append and retain call overhead

[Keep the original route](./guide.html#keep-the-original-route) while appending stops. The mixed compiler and bootstrap can fill a spare slot directly when assigning an append back to the same list. Only the final release traverses and destroys the storage. Shared snapshots still use atomic reservations in parallel programs.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Growth and copies still check size and allocation failures. A shorter prefix can require a copy even with one owner. No call count or runtime bound is guaranteed. Public IR and independent builds keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.95.sh "$PWD/build/arnie"`, `python3 -B tests/append_calls.py build/arnie` and `build/arnie run examples/collections/route_copy.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09995-append-and-retain-call-overhead).

## 0.99.94 · Small allocation costs

[Print gate labels](./guide.html#print-gate-labels) with the mixed compiler or bootstrap. After final release, the native runtime can reuse exact-size blocks for short strings, list headers and initial map keys. Each active entry or task worker call can retain up to 4,356 requested bytes plus its pointer slots until return.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Growing byte buffers and large payloads still use the host allocator. Public IR and the independent compiler keep their existing behavior.

Run `make`, `sh tests/milestones/0.99.94.sh "$PWD/build/arnie"`, `python3 -B tests/small_allocations.py build/arnie` and `build/arnie run examples/collections/gate_labels.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09994-small-allocation-costs).

## 0.99.93 · JSON encoding passes

[Encode a JSON label](./guide.html#encode-a-json-label) with the mixed compiler or bootstrap. `string.jsonEncode` validates the tokens while writing compact JSON and skips reparsing its output. Invalid lists still return NO CHANCE. Keep complete number spellings in single tokens, use unique keys within each object and stay within 64 nested containers.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Public IR and the independent compiler keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.93.sh "$PWD/build/arnie"`, `python3 -B tests/json_encoding.py build/arnie` and `build/arnie run examples/json/json_label.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09993-json-encoding-passes).

## 0.99.92 · Stream write overhead

[Write a seat label](./guide.html#write-a-seat-label) with the mixed compiler or bootstrap. A stream writer now configures broken-pipe handling once at open. Writes and closes preserve the process SIGPIPE action even on failure. A setup failure returns Open. Duplicate descriptors can share the setting after close.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Check each transfer and the final close. A failure can leave partial output. Immediate stdout and stderr still flush. Public IR and the independent compiler retain their existing subsets.

Run `make`, `sh tests/milestones/0.99.92.sh "$PWD/build/arnie"`, `python3 -B tests/stream_writes.py build/arnie emit-c emit-ir` and `build/arnie run examples/streams/seat_label.arn`. Repeat with build/bootstrap and omit emit-ir. See the [paired measurements](./performance.html#09992-stream-write-overhead).

## 0.99.91 · Buffered output fragments

[Print a gate in parts](./guide.html#print-a-gate-in-parts) with `ioStdoutFragment(bytes)` and `ioStdoutFlush()`. The mixed compiler and bootstrap share one 8,192-byte stdout buffer. Both calls return `IoError?`. Check the flush to catch delayed write failures. Normal completion and explicit exit drain pending bytes and preserve nonzero status.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Existing immediate writes still flush. A failed transfer can leave a partial result. Public IR and the independent compiler keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.91.sh "$PWD/build/arnie"`, `python3 -B tests/output_fragments.py build/arnie` and `build/arnie run examples/streams/gate.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09991-buffered-output-fragments).

## 0.99.90 · Buffered readers

[Read a station list](./guide.html#read-a-station-list) with a line read followed by a CSV read. The mixed compiler and bootstrap now consume buffered bytes without locking each byte separately. Line, CSV, JSON and XML reads share the same cursor with byte reads.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Existing limits, lookahead, offsets, guarded errors and ownership still apply. Pipes can block while a record is incomplete. Public IR and the independent compiler retain their existing subsets.

Run `make`, `sh tests/milestones/0.99.90.sh "$PWD/build/arnie"`, `python3 -B tests/buffered_readers.py build/arnie` and `build/arnie run examples/streams/station.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09990-buffered-readers).

## 0.99.89 · Single regex match

[Find the first gate](./guide.html#find-the-first-gate) with `string.regex`. The mixed compiler and bootstrap now scan forward as for `string.regexAll` with a limit of one. They can stop before the end of the input. A miss or a competing longer match can still require the full scan.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. The same code-point offsets, greedy capture rules, pattern errors, 128-code-point pattern limit and eight-group limit apply. The independent compiler and public IR still omit both calls.

Run `make`, `sh tests/milestones/0.99.89.sh "$PWD/build/arnie"`, `python3 -B tests/regex_first.py build/arnie` and `build/arnie run examples/text/first_gate.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09989-single-regex-match).

## 0.99.88 · Search from an offset

[Find each separator](./guide.html#find-each-separator) with `bytes.searchFrom(B, Q, FROM)` on the mixed compiler and bootstrap. The result is an absolute byte offset. A miss or an offset outside zero through the input length gives `NO CHANCE`. An empty pattern matches at every valid starting offset, including the end. The search skips the prefix and avoids copying the suffix. A fitting pattern longer than 16 bytes needs one temporary machine word per pattern byte on each call.

This addition preserves the [native compatibility proposal](./spec.html#release-candidate-one), including purity, argument order, ownership, error checks, naming and formatting. The independent compiler and public IR keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.88.sh "$PWD/build/arnie"`, `python3 -B tests/search_from.py build/arnie`, `python3 -B tests/search_from_pair.py build/arnie` and `build/arnie run examples/text/search_from.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09988-search-from-an-offset).

## 0.99.87 · Byte and text search

[Compare search offsets](./guide.html#compare-search-offsets) on the mixed compiler and bootstrap. First searches count code points in text and octets in bytes. Patterns through 16 bytes skip the prefix table. Longer patterns that fit the input use one machine word per pattern byte. Search, split and replacement now share linear matching even for repeated prefixes. Building the result can still allocate.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Pure calls retain argument order, ownership, errors, naming and formatting. The independent compiler and public IR keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.87.sh "$PWD/build/arnie"`, `python3 -B tests/substring.py build/arnie` and `build/arnie run examples/text/search_offsets.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09987-byte-and-text-search).

## 0.99.86 · Integer formatting

[Report a stock change](./guide.html#report-a-stock-change) with the mixed compiler or bootstrap. Direct printing, interpolation and `string.fromInt` now share a decimal conversion that handles every signed 64-bit value in at most 20 characters. Printing adds a newline. Building a string can still allocate.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Purity, evaluation order, errors, ownership, naming and formatting remain the same. Public IR and the independent compiler keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.86.sh "$PWD/build/arnie"`, `python3 -B tests/integer_format.py build/arnie emit-c emit-ir` and `build/arnie run examples/text/stock_change.arn`. Repeat with build/bootstrap and omit emit-ir. See the [paired measurements](./performance.html#09986-integer-formatting).

## 0.99.85 · Short string storage

[Read a booking code](./guide.html#read-a-booking-code) with the mixed compiler or bootstrap. ASCII fields, empty and one-byte partial slices, octets, short joins and replacements and JSON punctuation can share fixed storage. A zero byte remains distinct from empty text. Multibyte fields, list buffers and temporary arrays can still allocate.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. Pure operations preserve argument order, ownership, diagnostics, naming and formatting. Allocation counts can fall. Independent builds and public IR share the byte helpers within their existing subsets.

Run `make`, `sh tests/milestones/0.99.85.sh "$PWD/build/arnie"`, `python3 -B tests/short_strings.py build/arnie` and `build/arnie run examples/text/code_letters.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09985-short-string-storage).

## 0.99.84 · Unchanged text results

[Print a train ticket](./guide.html#print-a-train-ticket) with the mixed compiler or bootstrap. A replacement miss, identical search and replacement strings, unchanged trim, single-item join or full byte slice can reuse the original storage. Shorter byte slices still copy. Argument evaluation and creating the input list can still allocate.

The [native compatibility proposal](./spec.html#release-candidate-one) is unchanged. The calls retain their pure value semantics, evaluation order, error checks, naming and formatting. Allocation counts can fall. Public IR and independent compilation keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.84.sh "$PWD/build/arnie"`, `python3 -B tests/unchanged_text.py build/arnie` and `build/arnie run examples/text/ticket.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09984-unchanged-text-results).

## 0.99.83 · Integer shifts and wrapping

[Follow a counter across the sign bit](./guide.html#follow-a-counter-across-the-sign-bit) on the mixed compiler and bootstrap. The five new pure calls accept two ints and return one int. `int.wrappingAdd`, `int.wrappingSub` and `int.wrappingMul` keep the low 64 bits. `int.shiftLeft` and `int.shiftRight` shift in zeros. A count outside 0 through 63 gives E011 when statically known and a checked failure at runtime otherwise.

These additions preserve the [native compatibility proposal](./spec.html#release-candidate-one). Ordinary arithmetic stays checked. Evaluation order, error guards, ownership, naming and formatting are unchanged. Public IR and independent builds retain their existing subsets.

Run `make`, `sh tests/milestones/0.99.83.sh "$PWD/build/arnie"`, `python3 -B tests/integer_shifts.py build/arnie` and `build/arnie run examples/binary/counter.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09983-integer-shifts-and-wrapping).

## 0.99.82 · Bounded task scheduling

[Count orders in parallel](./guide.html#count-orders-in-parallel) with the mixed compiler or bootstrap. Parallel suites and worker stripes reuse threads within a shared limit of 32. Nested groups of two or more jobs can now use spare workers. Previously they always ran inline. Trace modes, available stack and completion order can change. Each worker can reserve 8 MiB until exit. Nested singletons, saturated launches, deterministic runs and live handlers stay inline. Queue producers and HTTP handlers have separate limits.

Syntax, naming, formatting, argument order, ownership, cancellation snapshots, explicit error checks and the [native compatibility proposal](./spec.html#release-candidate-one) are unchanged. Public IR and independent builds keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.82.sh "$PWD/build/arnie"`, `python3 -B tests/task_scheduling.py build/arnie` and `ARNIE_TASK_TRACE=1 build/arnie run examples/tasks/orders.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09982-bounded-task-scheduling).

## 0.99.81 · Shared list reads

[Count letters in parallel](./guide.html#count-letters-in-parallel) with the mixed compiler or bootstrap. Repeated helper calls can borrow the same list, including across direct tail steps. Immutable indexed strings and bytes can borrow from that list. Escaping values keep their own references. Appends can still copy shared storage. Syntax, naming, evaluation order, purity, explicit errors, formatting and the [native compatibility proposal](./spec.html#release-candidate-one) are unchanged. Public IR and independent builds retain their existing behavior.

Run `make`, `sh tests/milestones/0.99.81.sh "$PWD/build/arnie"`, `python3 -B tests/shared_list_reads.py build/arnie` and `build/arnie run examples/tasks/labels.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09981-shared-list-reads).

## 0.99.80 · Record iteration ownership

[Read a departure board](./guide.html#read-a-departure-board) with the mixed compiler or bootstrap. Managed records can borrow their fields from a loop snapshot or an immutable list when bound by subscript. Match arms borrow payloads while the subject stays live. Escaping values retain ownership. Records still copy by value. With tasks or parallel servers, records containing collections retain their references. Syntax, naming, formatting, purity, evaluation order, explicit errors and the [native compatibility proposal](./spec.html#release-candidate-one) are unchanged. Independent builds and public IR keep their existing behavior.

Run `make`, `sh tests/milestones/0.99.80.sh "$PWD/build/arnie"`, `python3 -B tests/record_iteration.py build/arnie` and `build/arnie run examples/collections/departures.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09980-record-iteration-ownership).

## 0.99.79 · Stream cleanup scope

[Read a file header](./guide.html#read-a-file-header) with the mixed compiler or bootstrap. Only bodies that directly acquire file, TCP or SQLite handles save a stream mark and run automatic cleanup. Conditional acquisitions still require a mark. Explicit close errors, ownership, purity, evaluation order, naming, grammar, formatting and the [native compatibility proposal](./spec.html#release-candidate-one) are unchanged. Independent builds and public IR retain their existing behavior.

Run `make`, `sh tests/milestones/0.99.79.sh "$PWD/build/arnie"`, `python3 -B tests/stream_cleanup.py build/arnie` and `build/arnie run examples/streams/file_header.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09979-stream-cleanup-scope).

## 0.99.78 · Adaptive sorting

[Group parcels by zone](./guide.html#group-parcels-by-zone) with the mixed compiler or bootstrap. Stable `sortby` can share an ordered list or reverse strictly decreasing keys without merge scratch. Mixed inputs use at most half a list of scratch entries. Every sort still stores the keys, and a later update to shared storage can copy the list. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, naming, formatting, selector order, purity, errors and ownership rules are unchanged. Public IR and independent builds still omit this operation.

Run `make`, `sh tests/milestones/0.99.78.sh "$PWD/build/arnie"`, `python3 -B tests/adaptive_sort.py build/arnie` and `build/arnie run examples/collections/parcels.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09978-adaptive-sorting).

## 0.99.77 · Slice iteration

[Number a batch of postcards](./guide.html#number-a-batch-of-postcards) with the mixed compiler or bootstrap. A bounded list slice ending a loop header can use the original storage. The loop fixes both bounds before the first visit and numbers items from zero. It can retain the whole source until exit. Intermediate slices can still copy. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, naming, formatting, evaluation order, purity, errors and ownership rules are unchanged. Public IR and independent builds keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.77.sh "$PWD/build/arnie"`, `python3 -B tests/slice_iteration.py build/arnie` and `build/arnie run examples/collections/postcards.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09977-slice-iteration).

## 0.99.76 · List front removal

[Serve a waiting list](./guide.html#serve-a-waiting-list) with the mixed compiler or bootstrap. A private list can drop its first element without copying the rest. An append can reclaim space at the front. Empty lists can retain capacity, and shared lists or very large offsets can still require a copy. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, naming, formatting, evaluation order, purity, errors and ownership rules are unchanged. Public IR and independent builds keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.76.sh "$PWD/build/arnie"`, `python3 -B tests/list_front.py build/arnie` and `build/arnie run examples/collections/waiting_list.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09976-list-front-removal).

## 0.99.75 · Table deletion and set union

[Update a volunteer roster](./guide.html#update-a-volunteer-roster) with the mixed compiler or bootstrap. A private map or set can drop an entry in place, and union can extend its left input while preserving the original prefix. Shared tables, shrinking and compaction can still require copies. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, naming, formatting, evaluation order, purity, error checks and ownership rules are unchanged. Public IR and independent builds keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.75.sh "$PWD/build/arnie"`, `python3 -B tests/table_updates.py build/arnie` and `build/arnie run examples/collections/volunteers.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09975-table-deletion-and-set-union).

## 0.99.74 · Record field updates

[Change a boarding gate](./guide.html#change-a-boarding-gate) with the mixed compiler or bootstrap. Whole-record assignments with or without a constructor base can reuse storage for list.put, priority.push and priority.pop on a direct field. Shared storage, nested fields, additional reads and queue growth can still require copies. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, naming, formatting, evaluation order, purity, error checks and ownership rules are unchanged. Public IR and independent builds keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.74.sh "$PWD/build/arnie"`, `python3 -B tests/record_field_updates.py build/arnie` and `build/arnie run examples/collections/boarding.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09974-record-field-updates).

## 0.99.73 · Nested collection updates

[Change a route in two steps](./guide.html#change-a-route-in-two-steps) with the mixed compiler or bootstrap. Nested list.append, list.put, map.put, set.add, priority.push and priority.pop can reuse a temporary between calls. Shared inputs, growth and later reads of the destination can still require copies. The [native compatibility proposal](./spec.html#release-candidate-one), purity, evaluation order, fault locations, ownership, naming and formatting are unchanged. Public IR and independent builds keep their existing subsets.

Run `make`, `sh tests/milestones/0.99.73.sh "$PWD/build/arnie"`, `python3 -B tests/nested_updates.py build/arnie` and `build/arnie run examples/collections/reroute.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09973-nested-collection-updates).

## 0.99.72 · Persistent list snapshots

[Keep a route snapshot](./guide.html#keep-a-route-snapshot) while extending a list. The first shared append copies the prefix. Subsequent appends can fill spare slots in that copy while earlier versions remain live. An old snapshot can retain later items. Branches from shorter versions still copy. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, names, formatting, errors and ownership rules are unchanged.

Run `make`, `sh tests/milestones/0.99.72.sh "$PWD/build/arnie"`, `python3 -B tests/list_snapshots.py build/arnie` and `build/arnie run examples/collections/snapshots.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09972-persistent-list-snapshots).

## 0.99.71 · Repeated pure calls

[Build a table of powers](./guide.html#build-a-table-of-powers) once across repeated lookups. The mixed compiler and bootstrap reuse completed results of eligible parameterless pure loops, including across tasks. A reached function can retain one result until process exit and an update can copy the collection. The [native compatibility proposal](./spec.html#release-candidate-one), naming, formatting, errors and ownership rules are unchanged. Public IR and independent builds retain their existing behavior.

Run `make`, `sh tests/milestones/0.99.71.sh "$PWD/build/arnie"`, `python3 -B tests/pure_calls.py build/arnie` and `build/arnie run examples/collections/powers.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09971-repeated-pure-calls).

## 0.99.70 · Constant table literals

[Look up a fare](./guide.html#look-up-a-fare) with a map in a function and a set in a loop. The mixed compiler and bootstrap share each eligible scalar table after first use, including across tasks. Each reached site keeps its table until process exit. Updates may copy it. Dynamic entries still run in order on every visit. The [native compatibility proposal](./spec.html#release-candidate-one), purity, errors, formatting and snapshot semantics are unchanged. Public IR and independent builds retain their existing subset.

Run `make`, `sh tests/milestones/0.99.70.sh "$PWD/build/arnie"`, `python3 -B tests/constant_tables.py build/arnie` and `build/arnie run examples/collections/fares.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09970-constant-table-literals).

## 0.99.69 · Integer set lookup

[Check a seat number](./guide.html#check-a-seat-number) with the mixed compiler or C bootstrap. Integer and boolean sets now use numeric keys for literals, membership, updates and set algebra. Table growth, shared updates and deletion may still allocate. Strings and bytes retain their existing buffer keys. The [native compatibility proposal](./spec.html#release-candidate-one), type errors, purity, evaluation order, ownership and iteration order are unchanged. Public IR and the independent compiler still omit sets.

Run `make`, `sh tests/milestones/0.99.69.sh "$PWD/build/arnie"`, `python3 -B tests/integer_sets.py build/arnie` and `build/arnie run examples/collections/seats.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09969-integer-set-lookup).

## 0.99.68 · Map insertion work

[Update a room directory](./guide.html#update-a-room-directory) in insertion order. Maps and sets reuse incoming hashes. Larger text tables cache one word per capacity slot. Growth of unique, fully visible tables preserves the dense arrays through realloc. The allocator may move them, and shared or shorter inputs can still need a full copy. The [native compatibility proposal](./spec.html#release-candidate-one), errors, purity, evaluation order and snapshot semantics remain unchanged. Public IR and the independent compiler retain their string-keyed map subset.

Run `make build/arnie build/independent`, `sh tests/milestones/0.99.68.sh "$PWD/build/arnie"`, `python3 -B tests/map_insert.py build/arnie --ir` and `build/arnie run examples/collections/rooms.arn`. Repeat with build/bootstrap without --ir. See the [paired measurements](./performance.html#09968-map-insertion-work).

## 0.99.67 · List concatenation and filling

[Fill open places on a roster](./guide.html#fill-open-places-on-a-roster) with two new pure calls on the mixed compiler and bootstrap. `list.concat(XS, YS)` joins lists of the same type. `list.fill(N, X)` evaluates X once, even for zero items. Negative counts and length or byte-size overflow produce a checked list range error. Available memory still limits allocation. These additions preserve the [native compatibility proposal](./spec.html#release-candidate-one) and existing legacy receiver methods. The independent compiler and public IR omit both calls.

Run `make`, `sh tests/milestones/0.99.67.sh "$PWD/build/arnie"`, `python3 -B tests/list_build.py build/arnie` and `build/arnie run examples/collections/roster.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09967-list-concatenation-and-filling).

## 0.99.66 · Scalar list cleanup

[Correct a sensor reading](./guide.html#correct-a-sensor-reading) while preserving the original list. The mixed compiler and bootstrap skip element ownership calls for integers, booleans, floats and unmanaged records and enums. Copying still moves the selected bytes. Managed lists still retain and release their contents. Syntax, evaluation order, bounds checks, alias behavior and the [native compatibility proposal](./spec.html#release-candidate-one) stay unchanged.

Run `make`, `sh tests/milestones/0.99.66.sh "$PWD/build/arnie"`, `python3 -B tests/scalar_cleanup.py build/arnie` and `build/arnie run examples/collections/readings.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09966-scalar-list-cleanup).

## 0.99.65 · Append ownership traffic

[Plan a round trip](./guide.html#plan-a-round-trip) by appending to the same local. In a loop growing one unshared list through 128 integers, both native drivers now need zero list retains and one final release, down from 255 retains and 256 releases. Shared buffers and shorter prefixes still require copies. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, evaluation order, error checks and value semantics stay unchanged.

Run `make`, `sh tests/milestones/0.99.65.sh "$PWD/build/arnie"`, `python3 -B tests/append_ownership.py build/arnie` and `build/arnie run examples/collections/round_trip.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09965-append-ownership-traffic).

## 0.99.64 · Small list growth

[Save a short list](./guide.html#save-a-short-list) and append without changing the saved value. For eight integer appends, the mixed compiler and bootstrap now request storage three times instead of five. A dynamic singleton can retain 48 extra bytes. Elements wider than eight bytes keep the previous policy. The [native compatibility proposal](./spec.html#release-candidate-one), syntax, evaluation order, ownership and bounds errors stay unchanged.

Run `make`, `sh tests/milestones/0.99.64.sh "$PWD/build/arnie"`, `python3 -B tests/small_lists.py build/arnie` and `build/arnie run examples/collections/short_list.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09964-small-list-growth).

## 0.99.63 · Numeric string keys

[Keep leading zeros in route codes](./guide.html#keep-leading-zeros-in-route-codes) with maps and sets. Programs built with the mixed compiler or bootstrap inspect fewer buckets on the measured sequential and zero-padded decimal workloads. The [native compatibility proposal](./spec.html#release-candidate-one) stays intact. Syntax, exact byte equality, insertion order and errors are unchanged. Generated C and internal probe counts can differ. Collisions can still make a lookup linear.

Run `make`, `sh tests/milestones/0.99.63.sh "$PWD/build/arnie"`, `python3 -B tests/numeric_keys.py build/arnie` and `build/arnie run examples/collections/numeric_keys.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09963-numeric-string-keys).

## 0.99.62 · PNG input compatibility

[Read a transparent palette](./guide.html#read-a-transparent-palette) with the mixed compiler or bootstrap. Under the [native compatibility proposal](./spec.html#release-candidate-one), this changes an observable error result. Valid RGB8, grayscale, grayscale with alpha, indexed PNGs and RGBA8 with supported ancillary chunks can now succeed where 0.99.61 returned Encoding. Programs relying on that rejection must check input formats separately. Existing RGBA8 pixels, the writer, syntax and error guards stay unchanged. Public IR and the independent compiler still omit PNG calls.

The [PNG contract](./spec.html#png-files) keeps noninterlaced sides of 1 through 4,096 pixels and counts metadata against the wire budget. Indexed and grayscale samples support 1, 2, 4 and 8 bits. Explicit alpha requires 8-bit channels. The reader applies tRNS and discards other ancillary data after CRC checks.

Run `make`, `sh tests/milestones/0.99.62.sh "$PWD/build/arnie"`, `python3 -B tests/png.py build/arnie` and `build/arnie run examples/binary/palette.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09962-png-input-compatibility).

## 0.99.61 · Explicit child environments

[Inherit a child environment](./guide.html#inherit-a-child-environment) with `ioRunInherit` or set a deadline with `ioRunTimedInherit`. Each accepts up to 256 case-sensitive overrides, including empty values. Use only with children trusted to receive every inherited setting. Existing process calls keep their explicit environments under the [native compatibility proposal](./spec.html#release-candidate-one). The independent build and public IR omit the new calls.

Directly returning the four results of `ioRunTimed` or `ioRunTimedInput` used to pass checking but could leave the generated C without a timed helper. Forwarded timed launches now enable Timeout just like bindings. A six-arm IoError match in such a program can now give E024. Add a Timeout arm or a final fallback.

Run `make`, `sh tests/milestones/0.99.61.sh "$PWD/build/arnie"`, `python3 -B tests/child_environments.py build/arnie` and `env -i PATH=/usr/bin:/bin ARNIE_SAMPLE=spring build/arnie run examples/processes/inherit.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09961-explicit-child-environments).

## 0.99.60 · Partial variant inspection

[Find a train platform](./guide.html#find-a-train-platform) with the mixed compiler or bootstrap. A final `I GUESS NOT` after a named arm covers all remaining variants without binding payloads. A fallback with no remaining variant is an error. Matches without one still require exhaustive coverage. This extends the [native source contract](./spec.html#release-candidate-one) while preserving existing programs. Public IR and independent builds still require named arms.

Run `make`, `sh tests/milestones/0.99.60.sh "$PWD/build/arnie"`, `python3 -B tests/partial_matches.py build/arnie` and `build/arnie run examples/functions/platform.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09960-partial-variant-inspection).

## 0.99.59 · Immutable record updates

[Extend a booking](./guide.html#extend-a-booking) with the mixed compiler or bootstrap. Write `BOOKING(FIRST, NIGHTS = 3)` to copy the other fields. The base must have the same record type. Supply at least one named replacement. The original stays unchanged. This extends the [native source contract](./spec.html#release-candidate-one) without changing previously accepted programs. Public IR and independent builds still require full constructors.

Run `make`, `sh tests/milestones/0.99.59.sh "$PWD/build/arnie"`, `python3 -B tests/record_updates.py build/arnie` and `build/arnie run examples/collections/booking.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09959-immutable-record-updates).

## 0.99.58 · Structural equality

[Compare two trips](./guide.html#compare-two-trips) with the mixed compiler and bootstrap. The native drivers now accept `==` and `!=` for compatible lists, records and sets. List order matters and set order does not. A nested map prevents equality. Public IR and independent builds omit the new comparisons. Previously accepted programs keep their [native compatibility guarantees](./spec.html#release-candidate-one).

Run `make`, `sh tests/milestones/0.99.58.sh "$PWD/build/arnie"`, `python3 -B tests/structural_equality.py build/arnie` and `build/arnie run examples/collections/trips.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09958-structural-equality).

## 0.99.57 · Integer map keys

[Look up readings by station number](./guide.html#look-up-readings-by-station-number) on the mixed compiler and bootstrap. Maps now accept the full signed integer range as keys. Choose one key type per map. Lookups remain optional, replacement preserves insertion order and deletion followed by reinsertion moves the key to the end. Shared updates may copy the table. Public IR and independent builds still require string keys. Existing programs retain the [native compatibility contract](./spec.html#release-candidate-one).

Run `make`, `sh tests/milestones/0.99.57.sh "$PWD/build/arnie"`, `python3 -B tests/integer_maps.py build/arnie` and `build/arnie run examples/collections/stations.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09957-integer-map-keys).

## 0.99.56 · String ordering

[Sort names and find the first match](./guide.html#sort-names-and-find-the-first-match) on the mixed compiler and bootstrap. Strings support `<`, `<=`, `>` and `>=` in unsigned UTF-8 byte order, including embedded zeros. Stable `sortby` and `lowerbound` accept pure string keys on scalar lists. Search requires ascending keys and a matching target type. No locale rules or normalization apply. Sorting holds all keys through the merge. Scalar IR supports string comparisons. The list operations remain outside public IR and independent builds. Existing valid programs retain the [native compatibility contract](./spec.html#release-candidate-one).

Run `make`, `sh tests/milestones/0.99.56.sh "$PWD/build/arnie"`, `python3 -B tests/string_order.py build/arnie` and `build/arnie run examples/text/names.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09956-string-ordering).

## 0.99.55 · Unicode scalar encoding

[Build text from Unicode scalars](./guide.html#build-text-from-unicode-scalars) on the mixed compiler and bootstrap. Pure `string.fromCodePoints(XS)` returns an optional string and preserves embedded zeros, noncharacters and combining sequences. A surrogate, negative integer or value above U+10FFFF yields `NO CHANCE`. Encoding takes linear time and temporary space. The [native compatibility proposal](./spec.html#release-candidate-one) remains unchanged. Public IR and the independent compiler omit the new call.

Run `make`, `sh tests/milestones/0.99.55.sh "$PWD/build/arnie"`, `python3 -B tests/from_code_points.py build/arnie` and `build/arnie run examples/text/scalars.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09955-unicode-scalar-encoding).

## 0.99.54 · Float math functions

[Measure an angle and find a cube root](./guide.html#measure-an-angle-and-find-a-cube-root) on the mixed compiler and bootstrap. The pure calls `float.atan2(Y, X)`, `float.asin`, `float.acos`, `float.atan`, `float.tan`, `float.pow` and `float.cbrt` return `float?`. Angles use radians. Domain errors, nonfinite inputs and overflow yield `NO CHANCE`. The host math library determines the last bits. Existing calls and the [native compatibility proposal](./spec.html#release-candidate-one) remain unchanged. Public IR and independent builds omit these calls.

Run `make`, `sh tests/milestones/0.99.54.sh "$PWD/build/arnie"`, `python3 -B tests/float_math.py build/arnie` and `build/arnie run examples/numeric/float_math.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09954-float-math-functions).

## 0.99.53 · Float bit conversion

[Inspect float bits](./guide.html#inspect-float-bits) with `float.toBits` and restore them with `float.fromBits` on the mixed compiler and bootstrap. Both pure calls preserve signed zeros, infinities and NaN payloads. Integers with bit 63 set are negative and cannot be written as a single unsigned field. Numeric conversions and [native compatibility contracts](./spec.html#release-candidate-one) remain unchanged. Public IR and independent builds omit both calls.

Run `make`, `sh tests/milestones/0.99.53.sh "$PWD/build/arnie"`, `python3 -B tests/float_bits.py build/arnie` and `build/arnie run examples/numeric/float_bits.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09953-float-bit-conversion).

## 0.99.52 · Shortest float text

[Write shortest float text](./guide.html#write-shortest-float-text) with the pure `string.fromFloatShortest(X)` on the mixed compiler and bootstrap. Finite floats round trip with the fewest significant digits, including subnormals and signed zero. Special values keep their existing spellings and cannot be parsed by `float.parse`. Printing, interpolation, `string.fromFloat`, diagnostics and the CLI retain their [compatibility contracts](./spec.html#release-candidate-one). Public IR and independent builds retain their previous scope.

Run `make`, `sh tests/milestones/0.99.52.sh "$PWD/build/arnie"`, `python3 -B tests/float_shortest.py build/arnie` and `build/arnie run examples/numeric/shortest.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09952-shortest-float-text).

## 0.99.51 · Decimal float parsing

[Parse a decimal reading](./guide.html#parse-a-decimal-reading) with `float.parse(S)` on the mixed compiler and bootstrap. The new pure call accepts signed decimal text with an optional exponent in any locale. Guard the optional result before use. Invalid text and overflow yield `NO CHANCE`. Very small values can round to signed zero. This addition leaves source literal syntax, existing calls, the CLI and the [compatibility proposal](./spec.html#release-candidate-one) intact. Public IR and independent builds retain their previous scope.

Run `make`, `sh tests/milestones/0.99.51.sh "$PWD/build/arnie"`, `python3 -B tests/float_parse.py build/arnie` and `build/arnie run examples/numeric/reading.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09951-decimal-float-parsing).

## 0.99.50 · Read-only record arguments

[Read a frame](./guide.html#read-a-frame) on the mixed compiler or bootstrap. Repeated reads of a record of byte buffers can skip retaining and releasing every field on each call. A returned field still has its own reference. Records containing collections and first parameters eligible for ownership transfer keep the previous behavior. Generated C and ARC counts change within the [compatibility proposal](./spec.html#release-candidate-one). Syntax, evaluation order, purity, explicit error checks, CLI forms, diagnostics, formatting, public IR and independent builds keep their contracts.

Run `make`, `sh tests/milestones/0.99.50.sh "$PWD/build/arnie"`, `python3 -B tests/record_reads.py build/arnie` and `build/arnie run examples/binary/read_frame.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09950-read-only-record-arguments).

## 0.99.49 · Owned byte buffers

[Build a byte buffer](./guide.html#build-a-byte-buffer) on the mixed compiler or bootstrap. Direct appends can grow exclusive storage geometrically. An immediate presence guard and assignment back to the source can avoid a full copy for checked big-endian and little-endian writes. Shared inputs, snapshots and intervening reads preserve their values and may require copies. Generated C and allocation counts change within the [compatibility proposal](./spec.html#release-candidate-one). Syntax, CLI forms, purity, evaluation order, diagnostics, public IR and independent compilation keep their contracts.

Run `make`, `sh tests/milestones/0.99.49.sh "$PWD/build/arnie"`, `python3 -B tests/owned_bytes.py build/arnie` and `build/arnie run examples/binary/header.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09949-owned-byte-buffers).

## 0.99.48 · Removing the last list item

[Remove the last list item](./guide.html#remove-the-last-list-item) by assigning a shorter prefix to the same local. On both native drivers an exclusive buffer with no hidden elements can release just the removed slots and keep its capacity. Shared and static buffers still require copies. Empty input still needs a guard before subtracting one. Generated C, allocation and release counts change within the [compatibility proposal](./spec.html#release-candidate-one). Syntax, diagnostics, purity, evaluation order, CLI forms, public IR and independent builds keep their existing contracts.

Run `make`, `sh tests/milestones/0.99.48.sh "$PWD/build/arnie"`, `python3 tests/list_tail.py build/arnie` and `build/arnie run examples/collections/tail.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09948-removing-the-last-list-item).

## 0.99.47 · Collection updates across calls

[Collect readings across calls](./guide.html#collect-readings-across-calls) on both native drivers. Assigning a helper's single result back to its first argument can reuse the storage of an exclusively owned list, list field or map. Aliases and iteration snapshots keep their contents. Shared and static storage can still require copies. Generated C and copy counts change within the [compatibility proposal](./spec.html#release-candidate-one). Source syntax, evaluation order, diagnostics, CLI forms, public IR and independent builds keep their previous contracts.

Run `make`, `sh tests/milestones/0.99.47.sh "$PWD/build/arnie"`, `python3 tests/call_updates.py build/arnie` and `build/arnie run examples/collections/updates.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09947-collection-updates-across-calls).

## 0.99.46 · Constant list reuse

[Reuse a price list](./guide.html#reuse-a-price-list) across function calls with either native driver. Nonempty lists of plain int, float or bool literals of one type share immutable storage in functions. Updates copy the list. Calls, names and managed elements keep their existing evaluation and ownership rules. Entry and test blocks retain their previous lowering. Generated C and allocation counts change within the [compatibility proposal](./spec.html#release-candidate-one). Syntax, diagnostics, CLI forms, public IR and independent compiler behavior are unchanged.

Run `make`, `sh tests/milestones/0.99.46.sh "$PWD/build/arnie"`, `python3 tests/constant_lists.py build/arnie` and `build/arnie run examples/collections/reuse.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09946-constant-list-reuse).

## 0.99.45 · Large literal compilation

[Build a table of squares](./guide.html#build-a-table-of-squares) with either native driver. Lists of at least 64 plain int, float or bool literals of one type use a compact C initializer and fresh owned storage. Expressions and managed elements keep the ordinary append path. Generated bytes and allocation counts change within the [compatibility proposal](./spec.html#release-candidate-one). Source syntax, evaluation order, diagnostics, CLI forms, public IR and the independent compiler retain their existing contracts.

Run `make`, `sh tests/milestones/0.99.45.sh "$PWD/build/arnie"`, `python3 tests/large_literals.py build/arnie` and `build/arnie run examples/collections/literals.arn`. Repeat with build/bootstrap. See the [paired measurements](./performance.html#09945-large-literal-compilation).

## 0.99.44 · UTC range handling

[Check UTC before 1970](./guide.html#check-utc-before-1970) on both native drivers. For UTC and its seven links, `time.offsetSeconds` returns zero across signed 64-bit milliseconds and `time.parseLocal` accepts valid local dates in years 0001–9999. This changes documented results under the [native compatibility proposal](./spec.html#release-candidate-one). Code relying on NO CHANCE outside 1970–2037 for these names must check its own range. Other zones including GMT retain that limit and all transition rules. Syntax, CLI forms, diagnostics and the independent compiler's scope are unchanged.

Run `make`, `sh tests/milestones/0.99.44.sh "$PWD/build/arnie"`, `python3 tests/zones.py build/arnie` and `build/arnie run examples/time/utc.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09944-utc-range-handling).

## 0.99.43 · Root project tests

[Keep tests beside main.arn](./guide.html#test-a-project) in a manifest project. Both native drivers discover regular `*_test.arn` siblings for directory tests and accept a single test file for testing, checking or formatting. Production builds and their caches exclude those sources. Project tests and formatting retain the 128-file limit. This extends the [native compatibility proposal](./spec.html#release-candidate-one) to previously rejected layouts. Syntax, CLI forms, diagnostic schemas and projects without manifests retain their previous rules. The independent compiler has no test runner.

Run `make`, `sh tests/milestones/0.99.43.sh "$PWD/build/arnie"`, `python3 tests/root_tests.py build/arnie --manifest` and `build/arnie test examples/project_tests`. Repeat with build/bootstrap and omit --manifest. See the [measurements](./performance.html#09943-root-project-tests).

## 0.99.42 · Pure interface implementations

[Use a silent sink](./guide.html#use-a-silent-sink) on either native driver. A pure method can now implement a DO IT requirement. Calls on interface values still require the declared effect. Concrete calls use the implementation's own effect. Pure requirements still reject effectful implementations. Methods retain one result or void. This extends accepted source under the [native compatibility proposal](./spec.html#release-candidate-one). Syntax, CLI forms, diagnostic schemas and the independent build are unchanged.

Run `make`, `sh tests/milestones/0.99.42.sh "$PWD/build/arnie"`, `python3 tests/interface_effects.py build/arnie` and `build/arnie run examples/functions/pure_sinks.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09942-pure-interface-implementations).

## 0.99.41 · Unconditional true loops

[Return from a loop](./guide.html#return-from-a-loop) on either native driver. A standalone `REPEAT AFFIRMATIVE` without a reachable break to that loop now satisfies return analysis. Under the [native compatibility proposal](./spec.html#release-candidate-one) this corrects E022 and introduces a source incompatibility. Previously accepted statements after such loops now receive E015. Remove the unreachable statements. Conditional exits still require a continuing path, and grouped and computed tests retain their prior behavior. Syntax, CLI forms, coverage points and diagnostic schemas are unchanged. The independent build keeps its previous scope.

Run `make`, `sh tests/milestones/0.99.41.sh "$PWD/build/arnie"`, `python3 tests/true_loops.py build/arnie` and `build/arnie run examples/functions/true_loops.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09941-unconditional-true-loops).

## 0.99.40 · Compound optional proofs

[Check two optionals together](./guide.html#check-two-optionals-together) on either native driver. Successful conjunctions and failed disjunctions now prove ordinary optional values present for later operands, branches and loop bodies. Some safe reads previously rejected with E010 now compile. Stored booleans convey no proof. Reassignment and loops still invalidate mutable proofs. Bound errors keep the direct check rules. This extends accepted source under the [native compatibility proposal](./spec.html#release-candidate-one). Syntax, evaluation order, CLI forms and diagnostic schema are unchanged. The independent build retains its previous scope.

Run `make`, `sh tests/milestones/0.99.40.sh "$PWD/build/arnie"`, `python3 tests/compound_proofs.py build/arnie` and `build/arnie run examples/functions/compound_proofs.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09940-compound-optional-proofs).

## 0.99.39 · Builtin call diagnostics

[Diagnose a built-in call](./guide.html#diagnose-a-built-in-call) on either native driver. This changes primary codes and spans in version 2 diagnostics for rejected programs under the [proposed native contracts](./spec.html#release-candidate-one). Missing built-ins now give E019 instead of E004. Wrong result or argument counts give E021 at the callee, including a missing timeout before a named HTTP handler that previously gave E007. A standalone single-result qualified call gives E020. Ordinary naming errors retain E004. The scope is direct calls with recognized spellings. Accepted programs, syntax, CLI forms, exit status and JSON schema are unchanged. Independent builds and public IR retain their previous scope.

Run `make`, `sh tests/milestones/0.99.39.sh "$PWD/build/arnie"`, `python3 tests/builtin_calls.py build/arnie` and `build/arnie run examples/functions/builtin_calls.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09939-builtin-call-diagnostics).

## 0.99.38 · Recursion diagnostics

[Keep recursion within the stack](./guide.html#keep-recursion-within-the-stack) on either native driver. Deep serial recursion now reports `stack exhausted` and exits 1 when a named function detects low space. Earlier output survives. Task diagnostics and direct self tail calls keep their existing behavior. The guard reserves space for another similar frame, so large frames can stop sooner. A much larger next frame or host call can still overrun the stack. No change to syntax, CLI forms, public IR or independent builds.

Run `make`, `sh tests/milestones/0.99.38.sh "$PWD/build/arnie"`, `python3 tests/recursion.py build/arnie` and `build/arnie run examples/functions/recursion.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09938-recursion-diagnostics).

## 0.99.37 · Directory reader errors

[Check a reader open error](./guide.html#check-a-reader-open-error) on either native driver. Opening a directory directly or through a symbolic link now returns IoError.Open without a handle. Previously the open could succeed and a later read and close could report Read. A scoped reader now skips the callback in this case. Check the open error even if no read is planned. Empty files, live pipes, whole-file reads, source syntax and CLI forms keep their existing behavior.

Run `make`, `sh tests/milestones/0.99.37.sh "$PWD/build/arnie"`, `python3 tests/directory_reader.py build/arnie` and `build/arnie run examples/streams/directory_reader.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09937-directory-reader-errors).

## 0.99.36 · File-local runtime diagnostics

[Locate a runtime failure](./guide.html#locate-a-runtime-failure) in a multi-file native program. The mixed compiler and bootstrap now report checked arithmetic and bounds failures in the originating file, including after cached builds and source renames. Human diagnostics change. Single-file runs retain `line N`. Test JSON keeps its schema and counts lines within the file. Source semantics, CLI forms, stream selection and exit statuses are unchanged. Public IR and the independent build retain their previous scope.

Run `make`, `sh tests/milestones/0.99.36.sh "$PWD/build/arnie"`, `python3 tests/runtime_locations.py build/arnie` and `build/arnie run examples/runtime_locations.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09936-file-local-runtime-diagnostics).

## 0.99.35 · Password hashing and verification

[Hash and verify a password](./guide.html#hash-and-verify-a-password) on the mixed compiler and bootstrap. Hashing draws a fresh salt and requires an effectful context. Verification is pure. Use 1–1,024 password bytes and 600,000–1,000,000 PBKDF2-HMAC-SHA256 rounds. Keep the entire 56-byte AP01 record. Existing native source and CLI contracts remain unchanged. Independent builds and public IR retain their previous scope.

Run `make`, `sh tests/milestones/0.99.35.sh "$PWD/build/arnie"`, `python3 tests/password.py build/arnie` and `build/arnie run examples/binary/password.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09935-password-hashing-and-verification).

## 0.99.34 · Constant-time comparison

[Verify an HMAC tag](./guide.html#verify-an-hmac-tag) with `bytes.equalConstantTime` on the mixed compiler and bootstrap. Compare fixed-length bytes with macOS `timingsafe_bcmp`. Lengths are public and unequal lengths return immediately. Existing source and CLI behavior under the proposed native contracts is unchanged. Independent builds and public IR retain their previous scope.

Run `make`, `sh tests/milestones/0.99.34.sh "$PWD/build/arnie"`, `python3 tests/equal_constant_time.py build/arnie` and `build/arnie run examples/binary/equal_constant_time.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09934-constant-time-comparison).

## 0.99.33 · HMAC authentication

[Compute an HMAC tag](./guide.html#compute-an-hmac-tag) with bytes.hmacSha256 on the mixed compiler and bootstrap. macOS CommonCrypto processes an in-memory key and message and returns 32 raw bytes. Existing programs and CLI behavior under the proposed native contracts are unchanged. Independent builds and public IR retain their previous scope.

Run `make`, `sh tests/milestones/0.99.33.sh "$PWD/build/arnie"`, `python3 tests/hmac_sha256.py build/arnie` and `build/arnie run examples/binary/hmac_sha256.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09933-hmac-authentication).

## 0.99.32 · SHA-256 digests

[Compute a SHA-256 digest](./guide.html#compute-a-sha-256-digest) on the native mixed compiler and bootstrap. The pure call bytes.sha256 accepts one in-memory byte buffer and returns 32 raw bytes using macOS CommonCrypto. Existing source and CLI behavior under the proposed native contracts is unchanged. The independent compiler and public IR retain their previous scope.

Run `make`, `sh tests/milestones/0.99.32.sh "$PWD/build/arnie"`, `python3 tests/sha256.py build/arnie` and `build/arnie run examples/binary/sha256.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09932-sha-256-digests).

## 0.99.31 · Bounded request concurrency

[Serve two requests in parallel](./guide.html#serve-two-requests-in-parallel) on the native mixed compiler and bootstrap. ioHttpServeParallel permits 1–32 occupied slots with private request and handle state. Both body limits are 65,536 bytes. Cancellation is cooperative. A blocked callback can delay shutdown. Existing servers retain serial handlers. The proposed native contracts, syntax, CLI, independent builds and public IR have no incompatible changes.

Run `make`, `sh tests/milestones/0.99.31.sh "$PWD/build/arnie"`, `python3 tests/http_parallel.py build/arnie` and `build/arnie run examples/network/parallel_server.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09931-bounded-request-concurrency).

## 0.99.30 · Handler failure isolation

[Keep serving after a handler trap](./guide.html#keep-serving-after-a-handler-trap) on both native drivers. This changes the proposed native semantics for live HTTP handlers. A trap now releases the handler’s resources and can send an empty automatic 500 within the original deadline. The listener survives and the failed request adds zero to the completed count. Handler tasks run inline. Already performed effects persist. Explicit program exit, recorder traps, ordinary error checks, syntax, CLI, independent builds and public IR retain their behavior.

Run `make`, `sh tests/milestones/0.99.30.sh "$PWD/build/arnie"`, `python3 tests/handler_traps.py build/arnie` and `build/arnie run examples/network/handler_traps.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09930-handler-failure-isolation).

## 0.99.29 · Configurable HTTP body limits

[Set separate HTTP body limits](./guide.html#set-http-body-limits) on the native mixed compiler and bootstrap. ioHttpServeLimited and ioHttpTestLimited accept 0 through 1,048,576 bytes in either direction. The existing calls keep their 65,536-byte defaults. Invalid limits yield Argument. The server still buffers a complete request before dispatch. There are no incompatible changes to the proposed native contracts, CLI, independent builds or public IR.

Run `make`, `sh tests/milestones/0.99.29.sh "$PWD/build/arnie"`, `python3 tests/http_limits.py build/arnie` and `build/arnie run examples/network/body_limits.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09929-configurable-http-body-limits).

## 0.99.28 · HTTP error responses

[Check a rejected upload](./guide.html#check-an-automatic-http-error) on the native mixed compiler and bootstrap. This changes observable wire behavior under the native compatibility proposal. Where the server previously closed silently, it can now send an empty 400 for malformed requests, 413 for a declared body over 65,536 bytes or 500 for a missing or oversized handler result. Automatic replies use the original deadline and do not increase the response count. They discard staged headers. Recorder errors, syntax, CLI, independent builds and public IR are unchanged.

Run `make`, `sh tests/milestones/0.99.28.sh "$PWD/build/arnie"`, `python3 tests/http_requests.py build/arnie`, `python3 tests/handler.py build/arnie` and `build/arnie run examples/network/http_errors.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09928-http-error-responses).

## 0.99.27 · Listener error recovery

[Reuse an HTTP listener](./guide.html#reuse-an-http-listener) on the mixed compiler and bootstrap. This changes observable error behavior under the native compatibility proposal. Transient accept errors that previously ended serving with Open can now recover. Interrupts and repeated would-block results now share the same bound. The fourth consecutive failure yields Open. The server delays retries by 10, 20 and 40 milliseconds, respects idle Timeout and waits for an active socket to close under descriptor pressure. Syntax, CLI forms, raw TCP, independent builds and public IR are unchanged.

Run `make`, `sh tests/milestones/0.99.27.sh "$PWD/build/arnie"`, `python3 tests/listener.py build/arnie` and `build/arnie run examples/network/listener.arn`. Repeat with build/bootstrap. See the [measurements](./performance.html#09927-listener-error-recovery).

## 0.99.26 · Repeated HTTP headers

[Read repeated request headers](./guide.html#read-repeated-request-headers) with ioHttpHeaderValues on the mixed compiler and bootstrap. Each matching field contributes one value in wire order, even when empty. Missing names yield an empty list. Invalid names and inactive IDs yield Argument. The first-value lookup and 8,192-byte request prefix limit are unchanged. No syntax, CLI, independent compiler or public IR changes.

Run `make`, `build/arnie run examples/network/header_values.arn`, `sh tests/milestones/0.99.26.sh "$PWD/build/arnie"` and `python3 tests/http_requests.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09926-repeated-http-headers).

## 0.99.25 · Child process input

[Send bytes to a child](./guide.html#send-bytes-to-a-child) with ioRunInput or ioRunTimedInput on both native drivers. Send up to 1 MiB while capturing up to 64 KiB of combined output. Early input closure still returns the child status. One deadline covers both pipes and execution. Existing calls retain /dev/null input. Syntax, CLI forms, public IR and independent builds are unchanged.

Run `make`, `build/arnie run examples/processes/input.arn`, `sh tests/milestones/0.99.25.sh "$PWD/build/arnie"` and `python3 tests/process_input.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09925-child-process-input).

## 0.99.24 · SQLite typed values

[Read SQLite values](./guide.html#read-sqlite-values) on both native drivers with ioSqlType, ioSqlReal and ioSqlBlob. Typed reads reject NULL and mismatched classes with Encoding. Blobs are copied in full. Bindings, source syntax, CLI forms, public IR and independent builds are unchanged.

Run `make`, `build/arnie run examples/database/sql_values.arn`, `sh tests/milestones/0.99.24.sh "$PWD/build/arnie"` and `python3 tests/sqlite_adapter.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09924-sqlite-typed-values).

## 0.99.23 · SQLite constraint reporting

[Identify SQLite constraint failures](./guide.html#identify-sqlite-constraint-failures) with ioSqlConstraint after ioSqlExec or ioSqlStep on both native drivers. Read the detail before another attempt on the same handle or before closing it. Only SQLite constraint codes from stepping carry detail. Existing IoError matches, syntax, CLI forms, public IR and independent builds are unchanged.

Run `make`, `build/arnie run examples/database/constraints.arn`, `sh tests/milestones/0.99.23.sh "$PWD/build/arnie"` and `python3 tests/sqlite_adapter.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09923-sqlite-constraint-reporting).

## 0.99.22 · SQLite connection policies

[Choose foreign key enforcement and a busy timeout](./guide.html#choose-sqlite-connection-policies) with ioSqlOpenWith on either native driver. The last argument selects strict quoting. Use 0–2,147,483,647 milliseconds for SQLite lock waits. Legacy openers and new pool connections keep the system foreign key default and no initial busy wait. There are no changes to syntax, CLI forms, error variants, public IR or the independent compiler.

Run `make`, `build/arnie run examples/database/policies.arn`, `sh tests/milestones/0.99.22.sh "$PWD/build/arnie"` and `python3 tests/sqlite_adapter.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09922-sqlite-connection-policies).

## 0.99.21 · Strict SQLite identifiers

[Catch misspelled SQLite columns](./guide.html#catch-misspelled-sqlite-columns) with ioSqlOpenStrict on either native driver. Double quotes now refer to identifiers in queries and schema expressions on that connection. Use single quotes for string literals. Existing ioSqlOpen and pool calls retain the host default, which can silently accept a misspelled name as data. Choose strict mode again on reopen. Syntax, CLI forms, error variants, public IR and independent compiler support are unchanged.

Run `make`, `build/arnie run examples/database/identifiers.arn`, `sh tests/milestones/0.99.21.sh "$PWD/build/arnie"` and `python3 tests/sqlite_adapter.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09921-strict-sqlite-identifiers).

## 0.99.20 · Short reads on live streams

[Read a prefix from a pipe](./guide.html#read-a-prefix-from-a-pipe) with either native driver. In 0.99.19 ioReadSome could wait for the full request or writer closure. It now returns a positive prefix as soon as data is available, including buffered bytes. Requests still accept 0–65,536 bytes. Positive requests can block for the first byte, EOF or an error. Syntax, CLI forms, exact reads, fixture errors, public IR and independent compiler support are unchanged.

Run `make`, `printf hi | build/arnie run examples/streams/live.arn -- /dev/stdin`, `sh tests/milestones/0.99.20.sh "$PWD/build/arnie"` and `python3 tests/live_streams.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09920-short-reads-on-live-streams).

## 0.99.19 · Lists of maps

[Keep a score for each round](./guide.html#keep-a-score-for-each-round) with `[{string: int}]`. Both native drivers now accept maps as list elements. All maps in a list must have the same scalar or record value type. Earlier lists, slices and task inputs keep their entries after updates. Existing accepted programs and CLI forms are unchanged. Nested lists, lists of sets and optional elements remain unsupported. Public IR and the independent compiler retain their existing list types.

Run `make`, `build/arnie run examples/collections/rounds.arn`, `sh tests/milestones/0.99.19.sh "$PWD/build/arnie"` and `python3 tests/map_lists.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09919-lists-of-maps).

## 0.99.18 · Concurrent trap reporting

[Check two labels in parallel](./guide.html#check-two-labels-in-parallel). In 0.99.17 competing tasks could mix diagnostics or append private location codes to a test message. Both native drivers now report one complete failure and exit 1. Which task reports is unspecified. Test and benchmark cases omit scheduler traces to keep the failure channel private. Source syntax, CLI forms, ordinary native tracing, checked errors, independent compilation and public IR are unchanged.

Run `make`, `build/arnie run examples/tasks/invariants.arn`, `sh tests/milestones/0.99.18.sh "$PWD/build/arnie"` and `python3 tests/task_traps.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09918-concurrent-trap-reporting).

## 0.99.17 · Task stack safety

[Compare recursion in a task and its parent](./guide.html#compare-recursion-in-a-task-and-its-parent). On macOS ARM64 both native drivers now request 8 MiB per call or stripe thread. A worker on 0.99.16 could run out of stack much earlier than its parent. Failed launches and nested children run inline. In task programs, named function entries now stop with `task stack exhausted` when 256 KiB or less remains, including on the parent. Very large frames can still overflow before the check. Syntax, direct self tail calls, CLI forms, independent compilation and public IR are unchanged.

Run `make`, then `build/arnie run examples/tasks/recursion.arn`, `sh tests/milestones/0.99.17.sh "$PWD/build/arnie"` and `python3 tests/task_stack.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09917-task-stack-safety).

## 0.99.16 · Shared task projections

[Extend a shared list in two tasks](./guide.html#extend-a-shared-list-in-two-tasks) with the mixed compiler and bootstrap. In 0.99.15 a child could reuse storage for a list, map or set field inside a shared container. Concurrent updates could race even when each call was pure. Children now preserve the original field and each other’s results. Updating a shared field can copy the collection. Syntax, diagnostics, task limits, CLI behavior, public IR and independent compilation are unchanged.

Run `make`, then `build/arnie run examples/tasks/extend.arn`, `sh tests/milestones/0.99.16.sh "$PWD/build/arnie"` and `python3 tests/task_projections.py build/arnie`. Repeat with build/bootstrap. See the [measurements](./performance.html#09916-shared-task-projections).

## 0.99.15 · Unique map replacement

[Update a score](./guide.html#update-a-score) with `M = map.put(M, KEY, VALUE)`. Both native drivers can replace an existing value without copying a uniquely owned, fully visible table. Version 0.99.14 copied the entries on every replacement. Shared versions and iteration snapshots still keep their values and order. Source syntax, diagnostics, CLI behavior, public IR and independent compiler support are unchanged.

Run `make`, then `build/arnie run examples/collections/scores.arn`, `sh tests/milestones/0.99.15.sh "$PWD/build/arnie"` and `python3 tests/map_replace.py build/arnie`. Repeat with build/bootstrap.

## 0.99.14 · Immutable list replacement

[Replace one list element](./guide.html#replace-a-list-element) with `list.put(XS, I, X)` on the mixed compiler and bootstrap. Version 0.99.13 rejected this call with E004. The pure operation preserves prior lists and requires an existing zero-based index and an exact element type. Invalid positions stop execution with the subscript bounds error. A direct assignment to the sole owner can reuse storage. Shared updates copy the visible list. Existing valid programs keep their behavior, including legacy put methods. The independent compiler and public IR are unchanged.

Run `make`, then `build/arnie run examples/collections/replace.arn`, `sh tests/milestones/0.99.14.sh "$PWD/build/arnie"` and `python3 tests/list_put.py build/arnie`. Repeat with build/bootstrap.

## 0.99.13 · Integer bit operations

[Work with bit masks](./guide.html#work-with-bit-masks) using `int.bitAnd`, `int.bitOr`, `int.bitXor` and `int.bitNot` on the mixed compiler and bootstrap. Version 0.99.12 rejected these calls with E004. The pure calls operate on all 64 bits, including the sign bit, and return a signed int. Existing valid programs and checked arithmetic keep their behavior. Independent compilation and public IR are unchanged.

Run `make`, then `build/arnie run examples/binary/masks.arn`, `sh tests/milestones/0.99.13.sh "$PWD/build/arnie"` and `python3 tests/bits.py build/arnie`. Repeat with build/bootstrap.

## 0.99.12 · Explicit failure messages

[Report a broken invariant](./guide.html#report-a-broken-invariant) with `trap(MESSAGE)` on the mixed compiler and bootstrap. Version 0.99.11 rejected the spelling with E004. A pure or effectful suite can now stop with a string message, file location and status 1. Each failing test remains isolated. Traps do not unwind or discharge pending errors. Existing valid programs retain their behavior, including legacy functions named trap. Independent compilation and public IR are unchanged.

Run `make`, then `build/arnie run examples/functions/trap.arn`, `sh tests/milestones/0.99.12.sh "$PWD/build/arnie"` and `python3 tests/traps.py build/arnie`. Repeat with build/bootstrap.

## 0.99.11 · Stable error matching

[Match errors in a shared module](./guide.html#match-errors-in-a-shared-module) on the mixed compiler and bootstrap. Version 0.99.10 rejected a Timeout arm in a plain program with E024. A seven-arm IoError match now works with or without timed, network or SQL pool calls. Six arms remain valid when Timeout is unavailable. Cached builds recheck imported matches when that requirement changes. Existing valid programs, constructor availability, the independent compiler and public IR are unchanged.

Run `make`, then `build/arnie run examples/processes/errors.arn`, `sh tests/milestones/0.99.11.sh "$PWD/build/arnie"` and `python3 tests/error_match.py build/arnie`. Repeat with build/bootstrap.

## 0.99.10 · Explicit result forwarding

[Forward a complete result list](./guide.html#forward-a-complete-result-list) with `TAKE IT BACK` on the mixed compiler and bootstrap. Version 0.99.9 rejected a direct call to another function with E021 even when every result matched. The call now runs once and forwards every result in order. Counts and types must match exactly. The caller must still check the final optional error before reading a guarded value. Existing programs keep their behavior. Only direct self-calls guarantee constant stack space. Independent compilation and public IR are unchanged.

Run `make`, then `build/arnie run examples/functions/forward.arn`, `sh tests/milestones/0.99.10.sh "$PWD/build/arnie"` and `python3 tests/forward.py build/arnie`. Repeat with build/bootstrap.

## 0.99.9 · Short-circuit error guards

[Guard a result in an assertion](./guide.html#guard-a-result-in-an-assertion) on the mixed compiler and bootstrap. Version 0.99.8 reported E020 for a direct success check followed by a guarded read and E010 for a second read in an && chain. NO FEAR now accepts both. Only the leading check counts, and the proof ends at a disjunction or the end of the assertion. Existing valid programs retain their behavior. Syntax, ownership, effects, the independent compiler and public IR are unchanged.

Run `make`, then `build/arnie test examples/paths/guard.arn`, `sh tests/milestones/0.99.9.sh "$PWD/build/arnie"` and `python3 tests/assert_guards.py build/arnie`. Repeat with build/bootstrap.

## 0.99.8 · Escaping handle diagnostics

[Check for handles that close on return](./guide.html#check-for-handles-that-close-on-return) with the mixed compiler and bootstrap. Version 0.99.7 silently accepted this return in vet. Vet can now print V004 on stdout with status zero for a returned file, TCP or SQLite handle, including a possible local alias after a branch. Analysis stays within one function and visits loops once. Source acceptance, ownership, error checks, formatting, the independent compiler and public IR are unchanged.

Run `make`, then `build/arnie vet examples/streams/escape.arn` and `build/arnie run examples/streams/escape.arn`. Replay `sh tests/milestones/0.99.8.sh "$PWD/build/arnie"` and `python3 tests/vet.py build/arnie`. Repeat with build/bootstrap.

## 0.99.7 · Named constants

[Name a constant](./guide.html#name-a-constant) in the mixed compiler or C bootstrap. Version 0.99.6 reported E003 on the declaration. The new syntax adds checked int and bool expressions, forward references and documented exports. Calls, cycles, shadowing and writes are rejected. Evaluation shares the 128 active expression and 64 MiB declaration limits. Existing source keeps its behavior. Symbol reports can now include constants, and compat flags a change of constant type. Independent compilation and public IR are unchanged.

Run `make`, then `build/arnie run examples/functions/constants.arn`. Run `sh tests/milestones/0.99.7.sh "$PWD/build/arnie"` and `python3 tests/constants.py build/arnie`. Repeat with build/bootstrap.

## 0.99.6 · Explicit exit statements

[Exit with a status code](./guide.html#exit-with-a-status-code) on the mixed compiler and bootstrap. Version 0.99.5 treated HASTA as an unknown assignment target. The statement now requires effects and an int, ends its path and releases owned values across calls. Statuses outside 0 through 255 produce a runtime diagnostic and status 1. ioStatus still allows execution to continue. Independent compilation and public IR are unchanged.

Run `make`, then `build/arnie run examples/cli/exit.arn -- extra` and check for status 2. Run `sh tests/milestones/0.99.6.sh "$PWD/build/arnie"` and `python3 tests/explicit_exit.py build/arnie`. Repeat with build/bootstrap.

## 0.99.5 · Multiline expressions

[Split an expression across lines](./guide.html#split-an-expression-across-lines) inside parentheses, brackets or braces, or continue with a member dot on the next line. Both production builds now accept the layouts rejected by 0.99.4. The formatter keeps comments and expression breaks, and diagnostics use physical source positions. The 65,536-byte physical limit remains. Logical lines can use up to 64 MiB subject to declaration storage for offsets. Strings stay on one line.

Run `make`, then `build/arnie run examples/functions/multiline.arn` and `build/arnie fmt examples/functions/multiline.arn --check`. Run `sh tests/milestones/0.99.5.sh "$PWD/build/arnie"` and `python3 tests/multiline.py build/arnie`. Repeat with build/bootstrap.

## 0.99.4 · Formatting nested modules

[Format a nested module](./guide.html#format-a-nested-module) with the mixed compiler or bootstrap. In 0.99.3 a library could fail with E007 or pick a same-named directory inside the library. Preview, check and replacement now resolve imports beside the nearest enclosing main.arn. Without that marker the library keeps its local base. Standard input and the independent compiler are unchanged.

Run `make`, then `build/arnie run examples/nested/main.arn` and `build/arnie fmt examples/nested/OUTER/lib.arn --check`. Replay `sh tests/milestones/0.99.4.sh "$PWD/build/arnie"` and repeat with build/bootstrap.

## 0.99.3 · TCP listener restart

[Restart a loopback listener](./guide.html#restart-a-loopback-listener) immediately after a completed exchange. In 0.99.2 a server that closed first could get IoError.Open when reclaiming its port. Both native production builds now allow that restart. An active listener still excludes a second bind, and another process can claim the port between close and restart. Syntax and the optional independent compiler are unchanged.

Run `make`, then `build/arnie run examples/network/restart.arn`. Run `sh tests/milestones/0.99.3.sh "$PWD/build/arnie"` and repeat with build/bootstrap.

## 0.99.2 · SQLite schema changes

[Add a checked column](./guide.html#add-a-checked-column) with ioSqlExec. On 0.99.1 a valid ALTER TABLE on a STRICT table or an addition with CHECK could return Argument. Both production builds now let SQLite validate the rows and report Write for a failed check. Calls still require a single statement without parameters or application result columns. Source syntax and the optional independent compiler are unchanged.

Run `make`, then `build/arnie run examples/database/schema.arn`. Compare schema and stored rows with `python3 tests/sqlite_adapter.py build/arnie` and repeat with build/bootstrap.

## 0.99.1 · Loop discard bindings

[Discard unused loop values](./guide.html#discard-loop-values) with `_` in either or both positions of a list, set or map loop. This extends the mixed compiler and bootstrap without changing existing programs. A discard binds no name and preserves collection evaluation and visit order. The optional independent compiler is unchanged.

Run `make`, then `build/arnie run examples/collections/discards.arn`. To check ownership and diagnostics, run `sh tests/loop_discards.sh "$PWD/build/arnie"` and repeat with build/bootstrap.

## 0.99.0 · Release candidate two

[Rehearse installation, upgrade and rollback](./guide.html#rehearse-an-upgrade-and-rollback) on macOS ARM64. A native build now rejects an output naming the running compiler or its links with status 2. In 0.98.0 this could replace an installed link and prevent normal package removal. Keep outputs separate from all installed versions. Source syntax and package formats are unchanged.

Run `make`, `build/arnie run examples/distribution/recovery.arn` and `python3 tests/recovery.py /path/to/0.98.0/source` for both archive formats. Recovery covers the compiler installation only.

## 0.98.0 · Release candidate one

[Try the proposed source and CLI contracts](./guide.html#test-release-candidate-one) on macOS ARM64. Native source rules stay unchanged. The mixed compiler and bootstrap now accept filenames like --report.arn before a formatter flag. On 0.97.0 put the flag first or prefix the filename with ./.

Run `make`, `build/arnie run examples/distribution/candidate.arn -- --check` and `python3 tests/candidate.py /path/to/previous/arnie build/arnie`. The last command compares CLI, service and compiler builds and repeats with the previous executable. It uses fresh state and excludes installation and stored data migration. Please report differences and the rollback outcome.

## 0.97.0 · Conformance suite

[Check a compiler against fixed results](./guide.html#check-a-compiler-against-fixed-results) with `make` and `build/arnie conformance --frozen build/bootstrap`. Repeat with build/arnie. Run `build/arnie run examples/distribution/frozen.arn` to see the expected result of 14.

Suite 1 freezes ten single-file syntax, typing, runtime and formatter cases. It requires Python 3 and a trusted compiler with version 2 JSON checks. The optional independent compiler lacks that interface. Syntax and the differential conformance command stay unchanged. Both drivers now reject nonfinite JSON constants. Malformed provenance returns 2, valid mismatches still return 1 and malformed frozen diagnostics count as differences.

## 0.96.0 · Release provenance

[Verify a release rebuild](./guide.html#verify-a-release-rebuild) with the mixed compiler or bootstrap. From the trusted extracted release root run `make`, then `build/arnie provenance . > ../provenance-0.96.0.json`. Check with `build/arnie provenance . --verify ../provenance-0.96.0.json`. Each command rebuilds in a temporary tree. The report identifies source inputs, common flags, Clang, target, both compilers and generated scanner and driver C.

The new command leaves source syntax, program manifests and packaging unchanged. Only use trusted sources. The report is unsigned and native bytes depend on the Apple toolchain. Run `sh tests/milestones/0.96.0.sh "$PWD/build/arnie"` to exercise verification and a changed digest.

## 0.95.2 · Image composition

[Blend two RGBA images](./guide.html#blend-two-rgba-images) with bytes.rasterOver. Both native compilers support clipped source-over on immutable straight RGBA8 rasters up to 4,096 pixels per side. Channels round to nearest with ties up. Existing syntax and calls are unchanged. Public IR and the independent compiler omit this call.

Run `build/arnie run examples/binary/composition.arn` and `python3 tests/composition.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.95.1 · PNG image I/O

[Read and write a PNG](./guide.html#read-and-write-a-png) with ioPngRead and ioPngWrite. Both native compiler builds support bounded noninterlaced RGBA8 files without metadata, up to 4,096 pixels per side. Existing syntax and operations are unchanged. Independent compilation and public IR omit both calls.

Run `build/arnie run examples/binary/png.arn` and `python3 tests/png.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.95.0 · Distribution artifacts

[Install a native package](./guide.html#install-a-native-package) on macOS 15 or later on Apple silicon. Run `make package` for versioned tar.gz and ZIP archives with SHA-256 checksums. Keep the extracted package on the same volume to remove its installed link. Python 3 manages the link and Apple Clang builds programs.

The mixed compiler and bootstrap add `--version`. Source syntax and existing build identity fields are unchanged. Run `python3 tests/distribution.py` for isolated installation, execution, integrity and removal checks.

## 0.94.2 · Raster image values

[Crop an RGBA image](./guide.html#crop-an-rgba-image) and read its dimensions and rows as checked optional results. Straight RGBA8 preserves invisible colors. Each side accepts 1 through 4,096 pixels. The mixed compiler and bootstrap add pure bytes calls without changing existing syntax. Public IR and the independent compiler omit them.

Run `build/arnie run examples/binary/raster.arn` and `python3 tests/raster.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.94.1 · HTTP cookie parsing

[Parse HTTP cookies](./guide.html#parse-http-cookies) with string.parseCookie and string.parseSetCookie. Both preserve ordered pairs and reject the whole field on error. Each call accepts up to 16,384 ASCII bytes and 2,048 pairs. Existing syntax and calls are unchanged. The independent compiler and public IR omit these calls.

Run `build/arnie run examples/network/cookies.arn` and `python3 tests/cookies.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.94.0 · Migration assistant

[Preview name changes](./guide.html#preview-a-migration) with `build/arnie migrate tests/legacy/examples/match.arn`. Add `--output build/uppercase-match` to export a checked graph to a fresh directory. Resolve ambiguous names manually. Both drivers and the standalone helper refuse manifest projects to prevent metadata or asset loss. Existing programs, checking defaults and formatting are unchanged.

Run `sh tests/milestones/0.94.0.sh "$PWD/build/arnie"` and `python3 tests/migration.py build/arnie`. Repeat with build/bootstrap.

## 0.93.2 · Mailbox address lists

[Parse a mailbox list](./guide.html#parse-a-mailbox-list) with string.parseAddressList and render validated pairs with string.formatAddressList. Both pure calls accept up to 2,048 mailboxes and 16,384 ASCII bytes. Groups, comments and folded headers fail as a whole. Existing syntax and calls are unchanged. Public IR and the independent compiler omit these calls.

Run `build/arnie run examples/network/mail.arn` and `python3 tests/mail.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.93.1 · Quoted-printable streams

[Encode a MIME body](./guide.html#encode-a-mime-body) with ioQuotedEncode and recover arbitrary bytes with ioQuotedDecode. The mixed compiler and bootstrap use binary line endings and enforce a 76-byte encoded line limit before CRLF. Existing calls and syntax are unchanged. Public IR and the independent compiler omit these operations.

Run `build/arnie run examples/compression/quoted.arn` and `python3 tests/compression.py build/arnie`. Repeat with build/bootstrap.

## 0.93.0 · Compatibility tooling

[Compare two releases](./guide.html#compare-two-releases) with `build/arnie compat examples/context.arn examples/compat/next.arn`. The mixed compiler and bootstrap compare checked public declarations, effects, exhaustive enum cases and module metadata. Both inputs must fit the 128-file inspection limit. The independent compiler, language syntax and existing reports are unchanged. Reproduce with `python3 tests/compat.py build/arnie --measure`.

## 0.92.2 · MIME media types

[Parse and format a media type](./guide.html#parse-a-media-type) with string.parseMediaType and string.formatMediaType. The mixed compiler and bootstrap support quoted ASCII values, reject duplicate and extended names and sort parameters. Each header allows 64 parameters and 16,384 bytes including canonical expansion. Syntax and existing calls are unchanged. Public IR and independent compilation omit these calls.

Run `build/arnie run examples/network/media.arn` and `python3 tests/media.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.92.1 · Zlib streams

[Encode and decode zlib streams](./guide.html#use-a-zlib-wrapper) with ioZlib and ioUnzlib on the native mixed compiler and bootstrap. Both require input and output byte limits. Decoding validates the Adler-32 trailer and rejects preset dictionaries and trailing data. Gzip, raw DEFLATE and syntax are unchanged. Public IR and independent compilation omit these calls.

Run `build/arnie run examples/compression/zlib.arn` and `python3 tests/compression.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.92.0 · Independent reference workloads

[Compare sales and outages](./guide.html#compare-sales-and-outages) with independent Go and C programs. Successful benchmark JSON entries add an allocations count across all 576 measured calls. Allow for instrumentation overhead when comparing older timings. Source syntax and ordinary executables are unchanged.

Run `build/arnie bench examples/reference.arn --json`. With Go on PATH run `python3 tests/reference.py build/arnie` for both workloads and their error cases. Inputs use at most 8,192 bytes for valid measurements.

## 0.91.2 · In-memory filesystem fixtures

[Test files in memory](./guide.html#test-files-in-memory) with ioFixture. Replay library calls against a read-only tree and inject partial transfers, read and close errors. Registration is test-only, with implicit directories and up to 128 path components. Existing syntax and ordinary disk behavior are unchanged. Public IR and independent compilation omit fixtures.

Run `build/arnie test examples/paths/fixtures.arn` and `python3 tests/fixtures.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.91.1 · Filesystem glob patterns

[Match filesystem paths](./guide.html#match-filesystem-paths) with pure ioMatch or list matching descendants using ioGlob. Patterns accept up to 4,096 bytes. Directory searches require depth 0–128 and a nonnegative visit limit. They return traversal errors and avoid symlinks during descent. The independent compiler and public IR omit both calls. Syntax is unchanged. Callback effect mismatch diagnostics now explain that an effectful callback needs a reachable effect. Both E018 and E023 still reject the same programs.

Run `build/arnie run examples/paths/glob.arn` and `python3 tests/path_patterns.py build/arnie --measure`. Repeat with build/bootstrap.

## 0.91.0 · Long-running reliability

A non-string replacement followed by a ranged edit could terminate `arnie lsp`. The server now rejects that batch and retains the previous document and version. Valid edits, the 16 MiB frame limit and Arnie syntax are unchanged.

Run `sh tests/milestones/0.91.0.sh "$PWD/build/arnie"` to replay the failure. [Check a running service and editor](./guide.html#check-a-running-service-and-editor) with `python3 tests/reliability.py build/arnie --measure`. See [sampled costs and limits](./performance.html#0910-long-running-reliability).

## 0.90.2 · Stable priority queues

[Schedule jobs by priority](./guide.html#schedule-jobs-by-priority) with pure calls on [int]. Lower priorities come first and ties keep arrival order. Capacity is 1–65,536. A full queue declines pushes. Empty inspection returns NO CHANCE. Existing syntax and types are unchanged. The independent compiler and public IR omit these calls.

Run `build/arnie run examples/collections/priority.arn` and `python3 tests/priority.py build/arnie --measure`. Repeat with build/bootstrap. See [comparison and copying costs](./performance.html#0902-stable-priority-queues).

## 0.90.1 · Integer bit operations

[Count and rotate bits](./guide.html#count-and-rotate-bits) on signed 64-bit integers with int.onesCount, int.leadingZeros, int.trailingZeros and int.rotateLeft. These pure calls add no syntax or types. The independent compiler and public IR omit them.

When a root directory exceeds the file limit, E008 now points to the directory at line 1, column 1. Limits remain 10,000 files for native check and build and 128 for ir. Reproduce with `python3 tests/directory_limits.py build/arnie`.

Run `build/arnie run examples/binary/bits.arn` and `python3 tests/bits.py build/arnie`. Repeat with build/bootstrap. See [native checks](./performance.html#0901-integer-bit-operations).

## 0.90.0 · Large module graphs

Native check, run, build, emit-c and explain now accept up to 10,000 files including the root in the mixed compiler and bootstrap. Syntax and import rules are unchanged. Rebuild old caches. Other graph commands and independent compilation retain the 128-file limit. Each locked release still allows 128 sources.

Run `build/arnie run examples/scale.arn` and `python3 tests/module_scale.py build/arnie --measure`. See [build costs and budgets](./performance.html#0900-large-module-graphs).

## 0.89.2 · Aligned text tables

The mixed compiler and bootstrap add [string.table](./guide.html#align-a-text-table) without changing syntax or existing calls. Supply flat cells, row lengths, space padding and a byte limit. Invalid input and output above the requested limit or 16 MiB return NO CHANCE. Scalar widths can differ from terminal widths. The independent compiler and public IR omit this call.

Run `build/arnie run examples/text/table.arn` and `python3 tests/table.py build/arnie --measure`. Repeat with build/bootstrap. See [memory costs](./performance.html#0892-aligned-text-tables).

## 0.89.1 · Quoted string conversions

The mixed compiler and bootstrap add [string.quote and string.unquote](./guide.html#quote-and-unquote-a-string). String expressions now accept `\0` for one zero byte, including before digits. Earlier compilers reject this escape. Raw source NUL and escaped zero in test or benchmark names remain invalid. Decoding accepts one double-quoted value and never evaluates interpolation. Independent compilation and public IR omit the new calls.

Run `build/arnie run examples/text/quote.arn` and `python3 tests/quote.py build/arnie --ir --measure`. Repeat the test with build/bootstrap and omit --ir. See [allocation costs](./performance.html#0891-quoted-strings).

## 0.89.0 · Optimised release builds

[Native builds](./guide.html#choose-a-native-build-profile) accept `--debug` and `--release` in the mixed compiler and bootstrap. Existing builds keep release optimization. Both modes retain checked arithmetic and indexing. The manifest records the optimization flag. Independent compilation, source syntax and instrumentation commands are unchanged.

Run `sh tests/milestones/0.89.0.sh "$PWD/build/arnie"` and `python3 -B tests/build_profiles.py build/arnie --manifest --corpus --measure`. See [profile measurements](./performance.html#0890-native-build-profiles).

## 0.88.2 · Repeated regular expression matches

The mixed compiler and bootstrap add [string.regexAll](./guide.html#find-successive-matches) for nonoverlapping matches with a nonnegative result limit. Each result includes whole-match and capture ranges in code points. The existing dialect, eight-group limit and single-match call are unchanged. Independent compilation and public IR omit this call.

Run `build/arnie run examples/text/matches.arn` and `python3 tests/regex.py build/arnie --measure`. Repeat with build/bootstrap. See [scan costs](./performance.html#0882-repeated-regular-expression-matches).

## 0.88.1 · Incremental UTF-8 decoding

The mixed compiler and bootstrap add [bytes.readScalar](./guide.html#decode-utf-8-across-chunks) using existing two-target bindings. The optional scalar and consumed byte count distinguish incomplete and malformed input. Save at most three bytes between chunks. Whole-buffer decoding is unchanged. Independent compilation and public IR omit the new call.

Run `build/arnie run examples/binary/scalar.arn` and `python3 tests/read_scalar.py build/arnie --measure`. Repeat with build/bootstrap. See [decoding costs](./performance.html#0881-incremental-utf-8-decoding).

## 0.88.0 · Portable runtime contract

The mixed compiler and bootstrap support [linking a C17 runtime](./guide.html#link-a-runtime) for generated programs. ABI 1.0 covers version negotiation, checked integer arithmetic and resource IDs. Incompatible versions stop before user code. Normal builds stay self-contained and existing source syntax is unchanged. Regenerate older C for negotiation. The only target remains macOS ARM64.

Run `sh tests/milestones/0.88.0.sh "$PWD/build/arnie"` and `sh tests/runtime_abi.sh build/arnie`. Repeat with build/bootstrap. See [runtime costs](./performance.html#0880-portable-runtime-contract).

## 0.87.2 · Byte search and splitting

The mixed compiler and bootstrap add [bytes.search, bytes.searchLast and bytes.split](./guide.html#search-and-split-binary-data) without changing syntax or text operations. Search returns optional byte offsets. Splitting on an empty separator produces one field per octet. The independent compiler and public IR omit these calls. The matcher needs at most one table proportional to separator length. Split also holds all output fields.

Run `build/arnie run examples/binary/search.arn` and `python3 tests/byte_search.py build/arnie --measure`. Repeat with build/bootstrap. See [search costs](./performance.html#0872-byte-search-and-splitting).

## 0.87.1 · Single-pass string cuts

The mixed compiler and bootstrap add [string.cut and string.cutLast](./guide.html#cut-at-the-first-or-last-separator). Each returns two fields for a match and an empty list for a miss. Existing split behavior and syntax are unchanged. The independent compiler and public IR omit both calls. Search needs at most one table proportional to the separator length.

Run `build/arnie run examples/text/cuts.arn` and `python3 tests/string_cuts.py build/arnie --measure`. Repeat with build/bootstrap. See [memory costs](./performance.html#0871-single-pass-string-cuts).

## 0.87.0 · Restricted native bindings

Run `build/arnie run examples/native/bindings.arn` to try ioNativeSign, ioNativeCount and ioNativeAt. Generated wrappers borrow immutable bytes only for the duration of the call and return an int guarded by IoError?. The mixed compiler and bootstrap support only these three fixture bindings. Existing syntax and user function precedence are unchanged. Independent compilation and public IR omit them.

Run `sh tests/milestones/0.87.0.sh "$PWD/build/arnie"` and `python3 tests/native_bindings.py build/arnie --measure`. Repeat with build/bootstrap. See [performance evidence](./performance.html#0870-restricted-native-bindings).

## 0.86.2 · Unicode whitespace and fields

The mixed compiler and bootstrap add [string.fields](./guide.html#split-text-on-unicode-whitespace). Unicode 17.0.0 whitespace separates nonempty fields. Existing trim and split calls are unchanged. Each field costs one string allocation. Run `make` and `python3 tests/string_fields.py build/arnie --measure` to check boundaries and measure allocation growth.

## 0.86.1 · Checked integer text conversions

The mixed compiler and bootstrap add [signed integer conversions](./guide.html#convert-integer-bases) for explicit bases 2 through 36. Existing decimal calls are unchanged. Both new calls return optional values. Parsing requires ASCII digits and a signed 64-bit result. Run `make` and `python3 tests/integer_bases.py build/arnie --measure` to check all bases and measure binary, decimal and hexadecimal round trips.

## 0.86.0 · Apple silicon deployment

The compiler and native programs now target macOS 15.0 on ARM64. Source syntax is unchanged. Regenerate build manifests because the target and flags now include the deployment version. Intel and earlier systems are unsupported. Run `make` and `sh tests/milestones/0.86.0.sh "$PWD/build/arnie"` for a [temporary install and Mach-O check](./guide.html#inspect-a-native-build).

## 0.85.2 · Reproducible embedded assets

The mixed compiler and bootstrap support [embedded files](./guide.html#embed-a-file) through root `asset PATH` lines and pure `bytes.asset` lookups. Existing projects stay compatible. Older compilers reject the new manifest entries. List up to 64 files totaling 1 MiB. Run `make` and `python3 tests/assets.py build/arnie --measure` for cross-root builds, cache invalidation, size and timing checks.

## 0.85.1 · Streaming XML tokens

The mixed compiler and bootstrap add guarded `ioXmlRead` and `ioXmlIssue` calls with no grammar changes. [Read XML tokens](./guide.html#read-xml-tokens) from one UTF-8 document with ASCII qualified names, 64 levels and 65,536 bytes per token. Declarations, DTDs and external entities are unsupported. Run `make` and `python3 tests/xml_tokens.py build/arnie --measure` for boundary tests and sibling memory measurements.

## 0.85.0 · Build cache resilience

The mixed compiler and bootstrap reclaim abandoned writes in a private single-host [build cache](./guide.html#recover-a-build-cache). Use separate output paths for concurrent builds. Eviction of complete entries remains manual. Older temporary files lack owner information and are left alone. Language syntax and build options stay compatible. Run `make` and `sh tests/milestones/0.85.0.sh "$PWD/build/arnie"` to interrupt publication and check recovery.

## 0.84.2 · HTTP handler tests

The native mixed compiler and bootstrap can [test an HTTP handler](./guide.html#test-an-http-handler) in memory with `ioHttpTest`. Existing server callbacks and syntax stay compatible. Use one complete HTTP/1.1 request with up to 8,192 header bytes and 65,536 body bytes. Cancellation is fixed for each call. Independent compilation and public IR omit the server. Run `make`, `build/arnie run examples/network/handler.arn` and `python3 tests/handler.py build/arnie --measure`.

## 0.84.1 · Streaming multipart forms

The native mixed compiler and bootstrap support [streaming multipart fields](./guide.html#read-a-multipart-form) with a guarded part count. File readers and ordinary calls remain compatible. The strict CRLF profile requires explicit byte limits and passes filenames through as data. See [multipart limits](./spec.html#multipart-forms). Run `make`, `build/arnie run examples/network/multipart.arn` and `python3 tests/multipart.py build/arnie --measure`.

## 0.84.0 · Execution tracing

The mixed compiler and bootstrap can [trace a native program](./guide.html#trace-a-native-program). Run `make`, `build/arnie build examples/tasks/execution.arn -o build/traced --trace` and `build/traced 2>build/trace.json`. The JSON report combines compiler phase boundaries, task relationships and I/O calls. It keeps the first 1,024 events and counts later ones. Ordinary builds, existing scheduler logs and source syntax remain compatible. See the [trace limits](./spec.html#execution-tracing).

## 0.83.2 · Outbound HTTPS requests

The mixed compiler and bootstrap support [explicit HTTPS requests](./guide.html#send-an-https-request) with verified peers, bounded headers and bodies, and no redirect following. A completed exchange returns status and bytes. Existing loopback calls and syntax are unchanged. Run `make`, `build/arnie run examples/network/outbound.arn` and `python3 tests/outbound.py build/arnie --measure`. See [limits and platform dependencies](./spec.html#outbound-https).

## 0.83.1 · HTTP requests and responses

The mixed compiler and bootstrap support [binary POST and response headers](./guide.html#echo-a-post-body). Run `make`, then `build/arnie run examples/network/requests.arn` and `python3 tests/http_requests.py build/arnie --measure`. Existing GET handlers keep their signature and now receive other methods. Check ioHttpMethod before GET-only work. Request and response bodies each have a 65,536-byte limit. HEAD suppresses payload bytes. Duplicate lengths and transfer codings fail before dispatch. No grammar change. See [server limits](./spec.html#serving-loopback-http).

## 0.83.0 · Native function profiles

The mixed compiler and bootstrap can [profile a native executable](./guide.html#profile-a-native-program). Run `make`, `build/arnie build examples/profiling/main.arn -o build/measured --profile` and `build/measured`. On normal completion stderr includes sampled CPU counts, explicit runtime allocations and peak live requested bytes by source function. Short calls can receive zero samples. External library allocations are excluded. Ordinary builds, source syntax and independent compilation are unchanged. See [measured overhead](./performance.html#native-profiling-costs).

## 0.82.2 · Ordered form query fields

The mixed compiler and bootstrap [read and write ordered form fields](./guide.html#read-ordered-form-fields), including repeated keys. Malformed input yields no partial fields. The complete form must fit in memory. Raw URLs, component escapes, syntax and independent compilation are unchanged. Run `make`, `build/arnie run examples/network/forms.arn` and `python3 tests/forms.py build/arnie --measure`. See [form query costs](./performance.html#form-query-costs).

## 0.82.1 · IP addresses and networks

The mixed compiler and bootstrap [parse and print IP addresses](./guide.html#check-an-ip-address) and test membership using packed bytes. IPv4 and IPv6 stay separate. Zones and DNS are outside this release. Existing syntax and independent compilation are unchanged. Run `make`, `build/arnie run examples/ip/network.arn` and `python3 tests/ip.py build/arnie`. See [IP membership costs](./performance.html#ip-membership-costs).

## 0.82.0 · Deterministic test environments

The mixed compiler and bootstrap can [test a timeout without sleeping](./guide.html#test-a-timeout-without-sleeping). Run `make` and `build/arnie test examples/tasks/deterministic.arn --deterministic`. Each case gets a fake clock, temporary working directory and serial tasks. Host I/O deadlines stay real. The flag takes no other options. Ordinary tests and source syntax are unchanged. See [deterministic test costs](./performance.html#deterministic-test-costs).

## 0.81.2 · Streaming JSON values

The mixed compiler and bootstrap [read successive JSON values](./guide.html#read-streaming-json) from a file with explicit end of input, a 65,536-byte ceiling per value and up to 64 open containers. Existing string calls and independent compilation are unchanged. Run `make`, `build/arnie run examples/json/stream.arn` and `python3 tests/json_stream.py build/arnie`. See [streaming JSON costs](./performance.html#streaming-json-costs).

## 0.81.1 · Signed variable-length integers

The mixed compiler and bootstrap add [signed ZigZag varints](./guide.html#read-signed-varints) using existing calls and bindings. Each canonical value occupies one to ten bytes. Failed reads consume zero bytes. Existing fixed-width calls and independent compilation are unchanged. Run `make`, `build/arnie run examples/binary/varints.arn` and `python3 tests/varints.py build/arnie`. See [varint costs](./performance.html#varint-costs).

## 0.81.0 · Coverage reporting

The mixed compiler and bootstrap add [native test coverage](./guide.html#measure-test-coverage) for source functions. Run `make`, `build/arnie test examples/coverage.arn --coverage` and `python3 tests/coverage.py build/arnie`. The JSON map records whether each statement or outcome ran across all ordinary tests. Entry points, test bodies, generated helpers and expression branches are excluded. Source syntax, ordinary test output and independent compilation are unchanged. See [coverage costs](./performance.html#coverage-costs).

## 0.80.2 · Cancellable timers

The mixed compiler and bootstrap add [task.wait](./guide.html#wait-for-a-cancellable-timer) to existing task scopes. Pure snapshots and independent compilation are unchanged. Each wait blocks one caller and checks cancellation before reporting expiry. Compared with [Go NewTimer](https://pkg.go.dev/time#NewTimer), the call returns a guarded result directly and provides no channel, reset or reusable timer object. Run `make`, `build/arnie run examples/tasks/wait.arn` and `python3 tests/timers.py build/arnie --measure`. See [timer costs](./performance.html#timer-costs).

## 0.80.1 · Duration text

The mixed compiler and bootstrap add pure [duration conversions](./guide.html#read-and-write-durations) using existing call and guard syntax. Existing timestamps and independent compilation are unchanged. Compared with [Go time](https://pkg.go.dev/time#ParseDuration), Arnie stores signed 64-bit milliseconds instead of nanoseconds, omits microsecond and nanosecond units, requires digits on both sides of a decimal point and rejects fractional millisecond loss. Whole hours print as `1h` rather than `1h0m0s`. Run `make`, `build/arnie run examples/time/duration.arn` and `python3 tests/clocks.py build/arnie --measure`. See [duration costs](./performance.html#duration-costs).

## 0.80.0 · Property testing

The native test runner checks a pure integer predicate against 100 bounded inputs and shrinks the first failure. Existing suites and source syntax are unchanged. Run `make`, `build/arnie test examples/properties.arn --property SQUARE --seed 42` and `python3 tests/properties.py build/arnie`. See [replay a property](./guide.html#replay-a-property) and [property testing costs](./performance.html#property-testing-costs).

## 0.79.2 · Child process deadlines

The mixed compiler and bootstrap add [ioRunTimed](./guide.html#cancel-a-slow-child). Existing ioRun calls keep their behavior. Using the timed call adds Timeout to exhaustive IoError matches. Cancellation kills and reaps the direct child only. Run `make`, `build/arnie run examples/processes/deadline.arn` and `python3 tests/process_deadlines.py build/arnie`. See [child cancellation costs](./performance.html#child-cancellation-costs).

## 0.79.1 · Scoped temporary files and directories

The mixed compiler and bootstrap add [ioWithTempFile and ioWithTempDir](./guide.html#use-a-temporary-directory) with existing call syntax. Check creation, callback status and cleanup separately. Use a stable parent. Cleanup descends at most 128 directory levels and only runs after normal return. Independent compilation and public IR are unchanged. Run `make`, `build/arnie run examples/temporary/main.arn` and `python3 tests/temporary.py build/arnie`. See [temporary scope costs](./performance.html#temporary-scope-costs).

## 0.79.0 · Static analysis

The mixed compiler and bootstrap add [vet](./guide.html#review-advisory-findings). Findings cover discarded close results, nested conditionals and direct empty string concatenation. No syntax changes or new compilation errors. These local checks cannot prove resource safety. Run `make`, `build/arnie vet examples/vet/main.arn` and `python3 tests/vet.py build/arnie --measure`. See [vet costs](./performance.html#vet-costs).

## 0.78.2 · Environment lookup

The mixed compiler and bootstrap add [ioLookupEnv](./guide.html#read-an-environment-variable) with existing effect and guard rules. Read one UTF-8 value at a time. No syntax changes, environment mutation or implicit forwarding to ioRun. Run `make`, `ARNIE_LABEL= build/arnie run examples/environment/main.arn` and `python3 tests/environment.py build/arnie`. See [lookup costs](./performance.html#environment-lookup-costs).

## 0.78.1 · Deterministic directory walks

The mixed compiler and bootstrap add [ioWalk](./guide.html#walk-a-directory-tree) without changing syntax. Visit descendants in byte order, skip subtrees or stop early. Depth is limited to 128 and every root component must be free of symlinks. Each entered directory is sorted in memory. Run `make`, `build/arnie run examples/walk/main.arn` and `python3 tests/walk.py build/arnie --measure`. See [walk costs](./performance.html#directory-walk-costs).

## 0.78.0 · Safe fixes

The mixed compiler and bootstrap support a [versioned editor quick fix](./guide.html#preview-a-quick-fix) for a trailing semicolon. Clients must preserve diagnostic data and enforce edit versions. Only a fully checked repair is offered. Existing syntax and command-line diagnostics stay unchanged. Run `make`, `sh tests/milestones/0.78.0.sh "$PWD/build/arnie"` and `build/arnie run examples/fixes.arn`. See [quick fix costs](./performance.html#quick-fix-costs).

## 0.77.2 · Lexical file paths

The mixed compiler and bootstrap add [pure path operations](./guide.html#compare-file-paths) with no syntax changes. Existing ioJoin behavior stays intact. Only slash separates components. Cleaning cannot prove containment. Public IR and the independent compiler omit these calls. Run `make`, `build/arnie run examples/paths/main.arn` and `python3 tests/paths.py build/arnie`. See [path measurements](./performance.html#lexical-path-costs).

## 0.77.1 · Exact reads and bounded stream copies

The mixed compiler and bootstrap add [ioReadExact and ioCopy](./guide.html#read-an-exact-record) without changing syntax or existing calls. Exact reads accept up to 65,536 bytes. Copies stop at EOF or the caller’s limit. Both leave handles open. The independent compiler and public IR omit these operations. Run `make`, `build/arnie run examples/streams/exact.arn` and `python3 tests/exact.py build/arnie`. See [copy measurements](./performance.html#bounded-stream-copies).

## 0.77.0 · Semantic navigation

The mixed compiler and bootstrap add [definition lookup, references, incoming calls and rename previews](./guide.html#navigate-a-checked-file) for checked standalone editor buffers. Hover now respects declaration identity. Rename excludes methods. No source syntax or runtime changes. Run `make`, `build/arnie run examples/navigation.arn` and `python3 tests/navigation.py build/arnie`. See [editor costs](./performance.html#navigation-costs).

## 0.76.2 · Buffered line reads

Run `make`, `build/arnie run examples/streams/lines.arn` and `python3 tests/lines.py build/arnie`. The mixed compiler and bootstrap add [ioReadLine](./guide.html#read-a-bounded-line) with ordinary guarded results and no syntax changes. Payloads are limited to 65,536 bytes. Oversized lines drain through LF or EOF and return Argument. Existing chunk operations and the public IR are unchanged. See the [comparison with chunk reads](./performance.html#counting-lines).

## 0.76.1 · String and byte prefixes and suffixes

Run `make`, `build/arnie run examples/text/affixes.arn` and `python3 tests/affixes.py build/arnie`. The mixed compiler and bootstrap add [prefix and suffix checks](./guide.html#check-a-prefix-or-suffix) without changing existing syntax or identifiers. They compare exact bytes and accept empty needles. The independent compiler and public IR remain unchanged. See [measurements](./performance.html).

## 0.76.0 · Language server core

Run `make`, `build/arnie run examples/editor/main.arn` and `sh tests/milestones/0.76.0.sh "$PWD/build/arnie"`. [Connect an editor](./guide.html#connect-an-editor) using `arnie lsp` and Python 3.9 or later. Both compiler builds now accept incremental UTF-16 edits to standalone buffers and publish the first diagnostic. Hover and completion use checked top-level symbols. Existing syntax and command behavior are unchanged. See [measurements](./performance.html).

## 0.75.0 · Documentation generator

Run `make`, `build/arnie doc examples/documentation.arn > api.html` and `sh tests/milestones/0.75.0.sh "$PWD/build/arnie"`. The new command [documents public declarations](./guide.html#document-a-public-api) and executes root tests as examples. Imported tests remain check-only. Existing syntax and commands are unchanged. The mixed compiler and bootstrap require a native C toolchain. See [measurements](./performance.html).

## 0.74.0 · Vendoring and offline builds

Run `make`, `build/arnie run examples/vendored` and `sh tests/milestones/0.74.0.sh "$PWD/build/arnie"`. The example prints 9 without a registry. [Vendor dependencies](./guide.html#vendor-dependencies) to copy up to 64 locked packages. The reserved arnie.vendor directory requires both root metadata files and disables registry fallback and upgrades. Move it aside to resume registry use. See [measurements](./performance.html).

## 0.73.0 · Dependency lockfiles

Run `make`, `build/arnie run examples/locked` and `sh tests/milestones/0.73.0.sh "$PWD/build/arnie"`. The example prints 9 with both releases installed. Use [lock and upgrade](./guide.html#lock-dependencies) to pin or refresh the full offline selection. Projects without arnie.lock keep resolving as before. The loader verifies SHA-256 over manifests and package sources for up to 64 packages. See [measurements](./performance.html).

## 0.72.0 · Version resolution

Root projects can select dependencies from a local registry. The compiler tries newer compatible releases first, explains incompatible ranges and rejects cycles. Projects without requirements retain their existing lookup rules. A selected name takes precedence over a same-named local module. No versions are pinned. Search allows 64 packages and 4096 candidate attempts.

Run `make`, `build/arnie run examples/versions` and `sh tests/milestones/0.72.0.sh "$PWD/build/arnie" --manifest`. See the [offline guide](./guide.html#resolve-package-versions-offline) and [measurements](./performance.html).

## 0.71.0 · Module manifests

Use `arnie new DIR NAME` to create an offline project. A root arnie.mod now selects a single main.arn and explicit identities for reachable modules. Existing trees without this file keep their previous layout. Names fit 63 bytes and complete identities fit 255. The independent compiler only validates projects.

Run `make`, `build/arnie run examples/starter` and `sh tests/milestones/0.71.0.sh "$PWD/build/arnie"`. See the [project guide](./guide.html#create-an-offline-project) and [measurements](./performance.html).

## 0.70.0 · Service lifecycle

The native visit service combines typed TOML, structured logging and SQLite on loopback. A handler can call ioHttpUnavailable to return 503 when storage is busy. Existing handlers still send 200 by default. The new call uses existing guarded results and the HTTP Timeout variant. The service accepts up to 10000 connections per launch and serves one GET per connection.

Run `make` and `sh tests/milestones/0.70.0.sh "$PWD/build/arnie"` to exercise load, lock contention, recovery, graceful stop and restart. See the [guide](./guide.html#run-a-local-visit-service) and [measurements](./performance.html).

## 0.69.0 · Connection pooling

Native programs can hold up to 32 connections per SQLite pool. Requests queue in arrival order and share a monotonic deadline with release. Close a pending request to cancel it. Pool calls add the Timeout case to exhaustive IoError matches. Existing SQLite calls keep their syntax and error variants.

Run `make`, `build/arnie run examples/database/pool.arn`, `sh tests/milestones/0.69.0.sh "$PWD/build/arnie"` and `python3 tests/sql_pool.py build/arnie`. See [measurements](./performance.html) for costs.

## 0.68.0 · Database interfaces

Native programs can open a local SQLite database, bind integer, text and null parameters, and read typed columns. Use ioSqlExec for begin, commit and rollback. Statements accept up to 64 parameter slots. Existing syntax and IoError variants are unchanged. The independent compiler and public IR omit SQLite.

Run `make`, `build/arnie run examples/database/ledger.arn`, `sh tests/milestones/0.68.0.sh "$PWD/build/arnie"` and `python3 tests/sqlite_adapter.py build/arnie --manifest`. See [measurements](./performance.html) for costs.

## 0.67.0 · HTML templates

The pure `string.html` call compiles a trusted HTML fragment and renders typed string and integer slots. It escapes text, quoted titles and query values. Missing or extra values and unsupported contexts yield `NO CHANCE`. Fragments allow 32 nested tags and 256 substitutions including literal percent signs. Existing syntax is unchanged. The independent compiler and public IR omit templates.

Run `make`, `build/arnie run examples/network/html.arn`, `sh tests/milestones/0.67.0.sh "$PWD/build/arnie"` and `python3 tests/html_templates.py build/arnie`. See [measurements](./performance.html) for cost.

## 0.66.0 · Routing and middleware

Use `string.route` to select a path pattern and pass decoded values to typed handlers through explicit callback wrappers. Duplicate patterns invalidate the entire table. The limits are 128 patterns, 32 segments and 4,096 bytes per target or pattern. Existing HTTP signatures and syntax are unchanged. Independent compilation and public IR omit routing.

Run `build/arnie run examples/network/routing.arn`, `sh tests/milestones/0.66.0.sh "$PWD/build/arnie"` and `python3 tests/routes.py build/arnie` to check precedence, error cases, middleware order and a loopback request.

## 0.65.0 · TLS integration

Run `make` and `build/arnie run examples/network/https.arn` to [verify a loopback HTTPS peer](./guide.html#verify-a-loopback-https-peer). Native ioHttpsGet requires a CA bundle and checks the IP identity and certificate dates. It returns up to 65,536 bytes for a 2xx response. Only HTTPS callers link libcurl. Existing syntax and plain HTTP behavior are unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.64.0/build/arnie`. See [measurements](./performance.html).

## 0.64.0 · HTTP server

Run `make` and `build/arnie run examples/network/server.arn` to [serve a loopback request](./guide.html#serve-a-loopback-request). Native typed GET handlers can check cancellation and stop acceptance while up to 32 active exchanges drain. Handlers run serially. The existing TCP Timeout variant applies. No grammar or legacy match changes. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.63.0/build/arnie`. See [measurements](./performance.html).

## 0.63.0 · HTTP client

Run `make` and `build/arnie run examples/network/http.arn` to [read part of an HTTP response](./guide.html#read-part-of-an-http-response). The native mixed compiler and bootstrap support HTTP/1.1 GET on loopback connections. A request and its streamed response share one deadline. Follow redirects explicitly, drain a framed body before reuse or close to cancel. Headers are limited to 8,192 bytes. No TLS or automatic retries. HTTP uses TCP’s existing Timeout variant. Existing programs keep their exhaustive matches. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.62.0/build/arnie`. See [measurements](./performance.html).

## 0.62.0 · URLs and queries

Run `make` and `build/arnie run examples/network/urls.arn` to [resolve a URL](./guide.html#resolve-a-url) with repeated keys. The mixed compiler and bootstrap add pure URL parsing, resolution and UTF-8 query component encoding and decoding. ASCII references preserve escapes and delimiters. Host addresses are opaque. Existing syntax and IoError matches are unchanged. Independent compilation and public IR omit these calls. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.61.0/build/arnie`. See [measurements](./performance.html).

## 0.61.0 · Network streams

Run `make` and `build/arnie run examples/network/echo.arn` to [echo a byte over loopback](./guide.html#echo-a-byte-over-loopback). The mixed compiler and bootstrap add local IPv4 listeners, connections, timed operations and transfers of up to 65,536 bytes. Programs using TCP must handle the new Timeout arm in exhaustive IoError matches. Other programs keep six variants. Independent compilation and public IR omit TCP. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.60.0/build/arnie`. See [measurements](./performance.html).

## 0.60.0 · Scheduler observability

Run `make` and `ARNIE_TASK_TRACE=1 build/arnie run examples/tasks/trace.arn` to [trace a task graph](./guide.html#trace-a-task-graph). Native calls, stripes and queue producers report parentage, completion, join waits and queue pressure on stderr. Existing syntax and defaults are unchanged. Tracing can affect timing. Independent compilation and public IR still omit tasks. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.59.0/build/arnie`. See [measurements](./performance.html).

## 0.59.0 · Parallel memory safety

Run `make` and `build/arnie run examples/tasks/sharing.arn` to [share a list between tasks](./guide.html#share-a-list-between-tasks). The mixed compiler and bootstrap accept immutable reference-counted data as task and bounded worker inputs. Existing programs keep snapshot semantics. Mutable captures, callback arguments, managed results and managed queue items remain excluded. Independent compilation and public IR still omit tasks. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.58.0/build/arnie`. See [measurements](./performance.html).

## 0.58.0 · Task communication

Run `make` and `build/arnie run examples/tasks/queue.arn` to [drain a bounded queue](./guide.html#drain-a-bounded-queue). The mixed compiler and bootstrap add a single producer over a list of unmanaged items, capacity 1 through 1024, optional receives and explicit close. Early close drops unread items. Existing task calls are unchanged. Independent compilation and public IR omit queues. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.57.0/build/arnie`. See [measurements](./performance.html).

## 0.57.0 · Bounded workers

Run `make` and `build/arnie run examples/tasks/workers.arn` to [process a list with bounded workers](./guide.html#process-a-list-with-bounded-workers). The mixed compiler and bootstrap add task.workers with a constant limit of 1 through 32 and an ordered enum outcome per item. The pure local worker accepts and returns only unmanaged values. Existing task scopes and checked errors are unchanged. Independent compilation and public IR omit this call. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.56.0/build/arnie`. See [measurements](./performance.html).

## 0.56.0 · Cancellation and deadlines

Run `make` and `build/arnie run examples/tasks/cancellation.arn` to [cancel one child](./guide.html#cancel-one-child). The mixed compiler and bootstrap add lexical task handles and YOU'RE FIRED. Workers poll immutable cutoff snapshots. Later cancellation cannot interrupt a running call. Existing task calls and error checks are unchanged. Independent compilation and public IR omit these operations. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.55.0/build/arnie`. See [measurements](./performance.html).

## 0.55.0 · Task scopes

Run `make` and `build/arnie run examples/tasks/ordered.arn` to [join parallel tasks](./guide.html#join-parallel-tasks). The mixed compiler and bootstrap now accept HE HAD TO SPLIT with up to 32 direct, pure calls in the same module. Only values without reference counting cross the boundary. Each child retains its own error checks. Existing serial calls, independent compilation and public IR are unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.54.0/build/arnie`. See [measurements](./performance.html).

## 0.54.0 · Resource lifetimes

Run `make` and `build/arnie run examples/resources/scoped.arn` to [scope a stream](./guide.html#scope-a-stream). The mixed compiler and bootstrap provide ioWithStream for a borrowed reader or writer. Check open first, then callback status and close separately. Early return and cooperative cancellation close the handle. Existing syntax, ordinary stream ownership, independent compilation and public IR stay unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.53.0/build/arnie`. See [measurements](./performance.html).

## 0.53.0 · Archives

Run `make` and `build/arnie run examples/archives/bundle.arn` to [build a deterministic archive](./guide.html#build-a-deterministic-archive). The mixed compiler and bootstrap support bounded in-memory regular files in canonical USTAR and stored ZIP. Readers reject unsupported metadata. Native builds link system zlib for archive calls. Add `-lz` for manual linking. Syntax, IoError variants, independent compilation and public IR stay unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.52.0/build/arnie`. See [measurements](./performance.html).

## 0.52.0 · Compression

Run `make` and `build/arnie run examples/compression/gzip.arn` to [compress a stream](./guide.html#compress-a-stream). The mixed compiler and bootstrap support a single gzip member or raw DEFLATE stream with explicit input and output limits. Check completion and close before trusting the output. Native builds link system zlib automatically when enabled. Add `-lz` when linking emitted C that uses compression. Syntax, IoError variants, independent compilation and public IR stay unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.51.0/build/arnie`. See [measurements](./performance.html).

## 0.51.0 · Configuration files

Run `make` and `build/arnie run examples/config/project.arn` to [read a project manifest](./guide.html#read-a-project-manifest). Native and bootstrap builds add typed TOML decoding, byte ranges for errors and canonical writing for flat records of strings, integers and booleans. Tables and arrays are excluded. Existing builds, JSON manifests, independent compilation and public IR are unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.50.0/build/arnie`. See [measurements](./performance.html).

## 0.50.0 · CSV streaming

Run `make` and `build/arnie run examples/csv/rows.arn` to [read CSV records](./guide.html#read-csv-records). Native and bootstrap builds add checked record reads, writes and physical line and field diagnostics on existing stream handles. Each row must fit in memory. The dialect uses UTF-8, commas and double quotes. Syntax, independent compilation and public IR remain unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.49.0/build/arnie`. See [measurements](./performance.html).

## 0.49.0 · Typed JSON

Run `make` and `build/arnie run examples/json/typed.arn` to [decode a typed ticket](./guide.html#decode-a-typed-ticket). The native compiler and bootstrap derive strict record and tagged enum codecs. Required keys distinguish missing members from explicit nulls. Bytes, collections and interfaces are excluded. The JSON depth limit stays at 64 containers. Existing token calls, independent compilation and public IR are unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.48.0/build/arnie`. See [measurements](./performance.html).

## 0.48.0 · JSON values

Run `make` and `build/arnie run examples/json/roundtrip.arn` to [round-trip JSON](./guide.html#round-trip-json). The mixed compiler and bootstrap add pure parsing, encoding and byte diagnostics. String lists preserve member order and number spellings. Reject duplicate decoded keys and nesting beyond 64 containers. Existing syntax is unchanged. Public IR and the independent compiler omit these calls.

## 0.47.0 · Structured logging

Run `make` and `build/arnie run examples/logging/event.arn -- 42` to [write a structured log](./guide.html#write-a-structured-log). The mixed compiler and bootstrap accept ioLog with up to 32 typed fields, four severity levels and caller-supplied clock and sink callbacks. Sink failure returns IoError.Write. Existing syntax, independent compilation and public IR remain unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.46.0/build/arnie`. See [measurements](./performance.html).

## 0.46.0 · CLI options

Run `make` and `build/arnie run examples/cli/greet.arn -- --wave Ada` to [parse command arguments](./guide.html#parse-command-arguments). Native and bootstrap programs can declare up to 256 flags and positional arguments with ioOptions. Usage and parse failures are returned to the caller. Existing syntax, independent compilation and public IR remain unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.45.0/build/arnie`. See [measurements](./performance.html).

## 0.45.0 · Processes and environment

Run `make` and `build/arnie run examples/processes/capture.arn` to [capture a child process](./guide.html#capture-a-child-process) with explicit arguments and environment. The mixed compiler and C bootstrap add effectful `ioRun` on macOS. It waits without a timeout and retains up to 65,536 merged output bytes. Existing calls, independent compiler and public IR remain unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.44.0/build/arnie`. See [measurements](./performance.html).

## 0.44.0 · Streams and buffering

Run `make` and `build/arnie run examples/streams/progress.arn` to [track stream progress](./guide.html#track-stream-progress). Native and bootstrap programs can read or write up to 65,536 bytes per partial call and inspect progress before explicit close. Existing chunk calls keep their short transfer rules. Transfers now stop before signed offset overflow. Calls block and buffered output requires a checked close. Independent and public IR interfaces are unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.43.0/build/arnie`. See [measurements](./performance.html).

## 0.43.0 · Filesystem and paths

Run `make` and `build/arnie run examples/filesystem/inspect.arn` to [inspect a directory](./guide.html#inspect-a-directory). The macOS mixed compiler and bootstrap add sorted traversal, file kinds, byte sizes, pure joins and atomic replacement. Existing writes still truncate immediately. Replacement requires a trusted existing directory and does not preserve metadata or promise crash durability. Public IR and independent compiler support are unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.42.0/build/arnie`. See [measurements](./performance.html).

## 0.42.0 · Random sources

Run `make` and `build/arnie run examples/random/replay.arn` to [replay a draw](./guide.html#replay-a-draw). The mixed compiler and bootstrap add pure indexed SplitMix64 draws and separate optional macOS entropy. Failed and unsupported reads return NO CHANCE. Existing calls remain valid. The independent compiler and public IR keep their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.41.0/build/arnie`. See [measurements](./performance.html).

## 0.41.0 · Time zones

Run `make` and `build/arnie run examples/time/zones.arn` to [resolve a local time](./guide.html#resolve-a-local-time). The mixed compiler and bootstrap add pure local parsing and offset lookup with IANA 2026f rules for 1970–2037. Gaps and overlaps return NO CHANCE. Existing fixed-offset syntax and the independent compiler and public IR limits are unchanged. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.40.0/build/arnie`. See [measurements](./performance.html).

## 0.40.0 · Time and duration

Run `make` and `build/arnie run examples/time/timer.arn` to [test a timer](./guide.html#test-a-timer) across a backwards wall clock adjustment. The mixed compiler and bootstrap add millisecond wall and monotonic readings, checked elapsed time and fixed-offset Gregorian timestamps for years 0001–9999. Existing syntax remains valid. Native output now requests POSIX 2008. The independent compiler and public IR keep their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.39.0/build/arnie`. See [measurements](./performance.html).

## 0.39.0 · Base encodings

Run `make` and `build/arnie run examples/binary/token.arn` to [encode a URL-safe token](./guide.html#encode-a-url-safe-token). The mixed compiler and bootstrap add pure hex and padded or raw Base64 calls for buffers and chunk lists. Inputs and results must fit memory. Existing syntax and valid calls are unchanged. List argument diagnostics now name the required list type, including for `string.join`. The independent compiler and public IR retain their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.38.0/build/arnie`. See [measurements](./performance.html).

## 0.38.0 · Binary codecs

Run `make` and `build/arnie run examples/binary/packet.arn` to [write a mixed-endian packet](./guide.html#write-a-mixed-endian-packet). The mixed compiler and bootstrap add pure checked reads and immutable writes without changing existing calls or types. Unsigned fields span one to eight bytes and values must fit int. The independent compiler and public IR retain their earlier limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.37.0/build/arnie`. See [measurements](./performance.html).

## 0.37.0 · Pattern matching

Run `make` and `build/arnie run examples/text/captures.arn` to [find capture offsets](./guide.html#find-capture-offsets). Pure `string.regex` adds bounded scalar matching to the mixed compiler and bootstrap without changing existing calls. Patterns allow 128 code points and eight captures. Classes, alternatives and repeated groups return a syntax error code. The independent compiler and public IR keep their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.36.0/build/arnie`. See [measurements](./performance.html).

## 0.36.0 · String operations

Run `make` and `build/arnie run examples/text/routes.arn` to [edit a route](./guide.html#edit-a-route). The mixed compiler and bootstrap add pure search, split, replace, trim and join calls without changing existing syntax. Matching is case-sensitive and trim uses ASCII whitespace. Search indices count code points. The independent compiler and public IR retain their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.35.0/build/arnie`. See [measurements](./performance.html).

## 0.35.0 · Unicode text

Run `make` and `build/arnie run examples/text/graphemes.arn` to [traverse six clusters](./guide.html#walk-grapheme-clusters). The mixed compiler and C bootstrap add `string.codePoints` for scalar values and `string.graphemes` using Unicode 17.0.0 default extended boundaries. The list copies each cluster. Byte offsets and code-point lengths are unchanged. The independent compiler and public IR keep their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.34.0/build/arnie`. See [measurements](./performance.html).

## 0.34.0 · Decimal arithmetic

Run `make` and `build/arnie run examples/numeric/invoice.arn` to [calculate invoice tax](./guide.html#decimal-arithmetic). The mixed compiler and C bootstrap add exact decimal parsing, exact rescaling and explicit nearest rounding with ties away from zero. Coefficients are signed integers with scales 0 through 18. Existing syntax and conversions are unchanged. The independent compiler and public IR retain their earlier limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.33.0/build/arnie`. See [measurements](./performance.html).

## 0.33.0 · Checked numeric operations

Run `make` and `build/arnie run examples/numeric/distance.arn` to print `5` and `AFFIRMATIVE`. The mixed compiler and bootstrap add [exact conversions, rounding and math calls](./guide.html#checked-numeric-operations). Existing conversions retain their rounding and truncation rules. Invalid domains and nonfinite checked results give `NO CHANCE`. The independent compiler and public IR keep their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.32.0/build/arnie`. See [measurements](./performance.html).

## 0.32.0 · Stable sorting and search

Run `make` and `build/arnie run examples/collections/ordering.arn` to [sort words by length](./guide.html#stable-sorting-and-search) and find the first four-letter word. The mixed compiler and bootstrap accept two new list calls with pure integer keys. Existing calls are unchanged. These operations require scalar elements and search assumes ascending keys. The independent compiler and public IR do not support them. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.31.0/build/arnie`. See [measurements](./performance.html).

## 0.31.0 · Ordered sets

Run `make` and `build/arnie run examples/collections/sets.arn` to compare a guest list with arrivals. The C bootstrap and mixed compiler now accept [ordered sets](./guide.html#ordered-sets) of int, bool, string or bytes. Brace literals without colons can now construct sets. Existing maps and imported modules retain their meaning. The independent compiler and public IR do not support sets. Shared updates and deletions can copy the full table. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.30.0/build/arnie`. See [measurements](./performance.html).

## 0.30.0 · Loop fusion

Run `make` and `build/arnie run examples/functions/fusion.arn` to print `7`. The C bootstrap and mixed compiler [combine compatible scalar list stages](./guide.html#loop-fusion) in groups of up to eight. A potentially failing callback ends its group. Existing syntax, diagnostic order and value semantics are unchanged. The independent compiler and experimental IR retain their previous limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.29.0/arnie`. See [measurements](./performance.html).

## 0.29.0 · Collection chaining

Run `make` then `build/arnie run examples/functions/chains.arn` to print `20`. The C bootstrap and mixed compiler add [list chains](./guide.html#list-chains) with pure scalar callbacks. Existing list operations keep their syntax. Filter and map allocate intermediate lists. Fold returns its seed on empty input. Records, enums, effectful callbacks, independent compilation and experimental IR remain outside this feature. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.28.0/arnie`. See [measurements](./performance.html).

## 0.28.0 · Immutable closures

Run `make` and `build/arnie run examples/functions/closure.arn` to print `OK` twice. The mixed compiler and bootstrap support [immutable closures](./guide.html#immutable-closures) in callback arguments and returns. Previously unknown names can now resolve to immutable outer bindings. Mutable and callback captures are errors. Existing named callbacks, compositions and capture-free lambdas keep their source syntax. Rebuild generated C because the private callback representation changed. The independent compiler and experimental IR keep their prior limits. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.27.0/arnie`. See [measurements](./performance.html).

## 0.27.0 · Explicit typed lambdas

Run `make` then `build/arnie run examples/functions/lambda.arn` to print `42`. The mixed compiler and bootstrap accept [typed lambdas](./guide.html#typed-lambdas) wherever a callback argument is expected. Existing named callbacks and chains remain compatible. Lambdas require explicit scalar signatures and a single expression. Captures, lambda stages in chains, independent compilation and experimental IR support remain outside this feature. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.26.0/arnie`. See [performance measurements](./performance.html).

## 0.26.0 · Effect-aware callbacks and function composition

Run `make` then `build/arnie run examples/functions/compose.arn` to print `40` and `41`. The mixed compiler and bootstrap accept explicit callback effects and [named composition](./guide.html#named-function-values). Existing callback signatures stay pure. Chains require same-module functions and scalar links. Captures, independent compilation and experimental IR support remain outside this feature. Reproduce with `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.25.0/arnie`. See [performance measurements](./performance.html).

## 0.25.0 · Named function values

Run `make` and `build/arnie run examples/functions/apply.arn` to print `42`. The native compiler and bootstrap accept [pure named callbacks](./guide.html#named-function-values) with scalar inputs and one scalar result. Existing naming modes remain compatible. The opt-in independent compiler and IR retain their previous limits. Run `make sanitize`, `make verify`, `python3 tools/release.py --gate` and `make bench BASELINE=/path/to/0.24.0/arnie`. See [performance measurements](./performance.html).

## 0.24.0 · Uppercase names in the C checker

Run `make` and `build/arnie run examples/naming.arn` to print `42`. User-defined names now require SCREAMING_SNAKE_CASE by default. Use `--legacy-names` for historical source. Preview changes with `python3 tools/migrate_names.py tests/legacy/examples/match.arn`. The [guide](./guide.html#uppercase-identifiers) covers export and scope-aware conflict detection. The 63-byte limit remains. Compiler provenance is unchanged. Run `make sanitize`, `make verify` and `make bench BASELINE=/path/to/previous/arnie` for the regression and performance checks.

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
