# Arnie

A functional-first language for humans and machines, with a vocabulary drawn from Arnold Schwarzenegger's movie lines. Inspired by [ArnoldC](https://github.com/lhartikk/ArnoldC).

```text
IT'S SHOWTIME
    TALK TO THE HAND "Hello, world!"
```

[Version history](docs/history.md) · [Milestones](milestones/README.md) · [Documentation](https://kludw.github.io/arnie/) · [Manifesto](docs/manifesto.md) · [Keyword reference](docs/keywords.md)

Arnie is experimental. The design targets a C17 bootstrap compiler, native executables, explicit effects and checked errors.

[Diagnose a build conflict](docs/guide.md#diagnose-a-build-conflict) with `build/arnie build examples/distribution/build_diagnostics.arn -o build/count --json`. Both native drivers report source errors first. Once the source checks, an output alias identifies the protected compiler or input.

[Check a program with the optional compiler](docs/guide.md#check-a-program-with-the-optional-compiler) using `make independent` and `build/independent check examples/distribution/independent_check.arn --json`. The independent checker now reports version 2 diagnostics. Plain `make` keeps the C checker and emitter.

[Catch a typo on every SQLite lease](docs/guide.md#use-strict-quoting-in-a-pool) with `build/arnie run examples/database/strict_pool.arn`. Choose `ioSqlPoolStrict` to reserve double quotes for identifiers across checkouts. `ioSqlPool` keeps the system default.

[Pack a pixel](docs/guide.md#pack-a-pixel) with `build/arnie run examples/binary/octets.arn`. On both native compilers, `bytes.fromInts` converts an integer list to bytes in one pass and checks every octet.

[Convert a list of temperatures](docs/guide.md#convert-a-list-of-temperatures) with `build/arnie run examples/collections/fahrenheit.arn`. The native compilers can reserve the output once when each input produces one append.

[Compare two readers](docs/guide.md#compare-two-readers) with `build/arnie run examples/streams/cursors.arn`. Each reader keeps its own position. Native handle lookup checks at most 64 stream IDs.

[Check a connection without waiting](docs/guide.md#check-a-connection-without-waiting) with `build/arnie run examples/network/check_peer.arn`. A zero millisecond read can distinguish an idle peer from an orderly close.

[Announce platform stops](docs/guide.md#announce-platform-stops) with `build/arnie run examples/collections/platforms.arn`. The native compilers can visit short lists of computed numbers without allocating a temporary list.

[Measure a source file](docs/guide.md#measure-a-source-file) with `build/arnie run examples/streams/source_size.arn`. The native runtime reads directly into the storage it returns as bytes.

[Write a seat label](docs/guide.md#write-a-seat-label) with `build/arnie run examples/streams/seat_label.arn`. Write two pieces to a temporary file and check the final close before printing the label.

[Print a gate in parts](docs/guide.md#print-a-gate-in-parts) with `build/arnie run examples/streams/gate.arn`. Send the label, letter and number to one stdout buffer, then check the flush.

[Read a station list](docs/guide.md#read-a-station-list) with `build/arnie run examples/streams/station.arn`. Read a header as bytes, then parse the first CSV row from the same stream.

[Find the first gate](docs/guide.md#find-the-first-gate) with `build/arnie run examples/text/first_gate.arn`. A single regex search can stop as soon as it resolves the first match and its captures.

[Find each separator](docs/guide.md#find-each-separator) with `build/arnie run examples/text/search_from.arn`. Encode a row once and use `bytes.searchFrom` to get absolute byte offsets without copying the remaining input.

[Compare search offsets](docs/guide.md#compare-search-offsets) with `build/arnie run examples/text/search_offsets.arn`. The same stop starts at code point 7 and byte 12. Both searches take linear time even when the input repeats.

[Report a stock change](docs/guide.md#report-a-stock-change) with `build/arnie run examples/text/stock_change.arn`. Native integer printing, interpolation and `string.fromInt` use the same decimal digits across the full signed range.

[Read a booking code](docs/guide.md#read-a-booking-code) with `build/arnie run examples/text/code_letters.arn`. The native runtime can split ASCII text without allocating a string for each character.

[Print a train ticket](docs/guide.md#print-a-train-ticket) with `build/arnie run examples/text/ticket.arn`. The mixed compiler and bootstrap reuse unchanged text when trimming, replacing, joining one item or slicing a whole byte sequence.

[Follow a counter across the sign bit](docs/guide.md#follow-a-counter-across-the-sign-bit) with `build/arnie run examples/binary/counter.arn`. Use logical shifts to move bits and wrapping arithmetic to keep the low 64 bits of a result.

[Count two warehouses’ orders](docs/guide.md#count-orders-in-parallel) with `build/arnie run examples/tasks/orders.arn`. Split each day's work by warehouse and then by box size. Nested calls can share up to 32 worker threads.

[Count letters in parallel](docs/guide.md#count-letters-in-parallel) with `build/arnie run examples/tasks/labels.arn`. Give two tasks different ranges of the same list and add their counts after both finish.

[Read a departure board](docs/guide.md#read-a-departure-board) with `build/arnie run examples/collections/departures.arn`. Look up the first flight and print each boarding gate or delay.

[Read a file header](docs/guide.md#read-a-file-header) with `build/arnie run examples/streams/file_header.arn`. Open a reader in one function and pass the byte count to a pure helper.

[Group parcels by zone](docs/guide.md#group-parcels-by-zone) with `build/arnie run examples/collections/parcels.arn`. Keep parcels for the same zone in arrival order.

[Number a batch of postcards](docs/guide.md#number-a-batch-of-postcards) with `build/arnie run examples/collections/postcards.arn`. Loop over two cities and replace the list while the batch is in progress.

[Serve a waiting list](docs/guide.md#serve-a-waiting-list) with `build/arnie run examples/collections/waiting_list.arn`. Serve the first person, add a new arrival at the back and finish in order.

[Update a volunteer roster](docs/guide.md#update-a-volunteer-roster) with `build/arnie run examples/collections/volunteers.arn`. Remove a volunteer and their role, then merge a reserve list in signup order.

[Change a boarding gate](docs/guide.md#change-a-boarding-gate) with `build/arnie run examples/collections/boarding.arn`. Update a gate and count the change while keeping the boarding queue in the same record.

[Change a route in two steps](docs/guide.md#change-a-route-in-two-steps) with `build/arnie run examples/collections/reroute.arn`. Replace the first stop and move its original value to the end in one assignment.

[Inherit a child environment](docs/guide.md#inherit-a-child-environment) with `env -i PATH=/usr/bin:/bin ARNIE_SAMPLE=spring build/arnie run examples/processes/inherit.arn`. The second launch overrides one variable for that child alone. Ordinary `ioRun` still takes the complete environment.

[Find a train platform](docs/guide.md#find-a-train-platform) with `build/arnie run examples/functions/platform.arn`. Read the platform when boarding starts and use one final `I GUESS NOT` arm for delayed and cancelled trains.

[Extend a booking](docs/guide.md#extend-a-booking) with `build/arnie run examples/collections/booking.arn`. Copy the guest and room from the original booking and change only the number of nights.

[Compare two trips](docs/guide.md#compare-two-trips) with `build/arnie run examples/collections/trips.arn`. The native drivers compare stops in sequence and days as a set, even inside a record.

[Look up readings by station number](docs/guide.md#look-up-readings-by-station-number) with `build/arnie run examples/collections/stations.arn`. Use an integer directly as a map key and check for a missing reading.

[Sort names and find the first match](docs/guide.md#sort-names-and-find-the-first-match) with `build/arnie run examples/text/names.arn`. String comparisons, sorting and search use the same UTF-8 byte order.

[Build text from Unicode scalars](docs/guide.md#build-text-from-unicode-scalars) with `build/arnie run examples/text/scalars.arn`. Check for invalid values before using the text.

[Measure an angle and find a cube root](docs/guide.md#measure-an-angle-and-find-a-cube-root) with `build/arnie run examples/numeric/float_math.arn`. Check the optional result before using it.

[Inspect float bits](docs/guide.md#inspect-float-bits) with `build/arnie run examples/numeric/float_bits.arn`. See how negative zero maps to the smallest signed integer and how to preserve a NaN payload.

[Write shortest float text](docs/guide.md#write-shortest-float-text) with `build/arnie run examples/numeric/shortest.arn`. The new call writes `0.3` for the same value that `string.fromFloat` writes as `0.29999999999999999`.

[Parse a decimal reading](docs/guide.md#parse-a-decimal-reading) with `build/arnie run examples/numeric/reading.arn`. Check the result before using it. A unit suffix or an overflowing value gives `NO CHANCE`.

[Read a frame](docs/guide.md#read-a-frame) with `build/arnie run examples/binary/read_frame.arn`. Both native drivers can read a record without retaining each buffer on every call. A returned payload survives replacement of the original frame.

[Build a byte buffer](docs/guide.md#build-a-byte-buffer) and check a big-endian header with `build/arnie run examples/binary/header.arn`.

[Remove the last list item](docs/guide.md#remove-the-last-list-item) with a bounded slice. Run `build/arnie run examples/collections/tail.arn` to undo a sequence of steps in reverse order.

[Collect readings across calls](docs/guide.md#collect-readings-across-calls) with `build/arnie run examples/collections/updates.arn`. Both native drivers can reuse a list or map inside a helper when the caller assigns the result back to its first argument.

[Reuse a price list](docs/guide.md#reuse-a-price-list) with `build/arnie run examples/collections/reuse.arn`. Both native drivers share storage across calls to a function that returns a list of integer literals. Changing one price leaves the original list intact.

[Build a table of squares](docs/guide.md#build-a-table-of-squares) with `build/arnie run examples/collections/literals.arn`. Both native drivers now emit a single C initializer for large lists of literal integers, floats or booleans.

[Check UTC before 1970](docs/guide.md#check-utc-before-1970) with `build/arnie run examples/time/utc.arn`. Both native drivers now return zero for the UTC offset at every signed 64-bit Unix millisecond.

[Keep project tests beside main.arn](docs/guide.md#test-a-project) with `build/arnie test examples/project_tests`. The test calls a private function. Production builds skip the separate test file.

[Diagnose a built-in call](docs/guide.md#diagnose-a-built-in-call) with `build/arnie run examples/functions/builtin_calls.arn`. See why `string.cut` needs one binding and how to look up a map key.

[Keep recursion within the stack](docs/guide.md#keep-recursion-within-the-stack) with `build/arnie run examples/functions/recursion.arn`. Compare a pending addition with a direct tail call that handles two million steps.

[Check a reader open error](docs/guide.md#check-a-reader-open-error) with `build/arnie run examples/streams/directory_reader.arn`. Opening the current directory returns `IoError.Open` before the first read.

[Locate a runtime failure](docs/guide.md#locate-a-runtime-failure) with `build/arnie run examples/runtime_locations.arn`. When checked arithmetic or indexing fails in an import, both native drivers identify the file, line and byte column.

[Hash and verify a password](docs/guide.md#hash-and-verify-a-password) with `build/arnie run examples/binary/password.arn`. The example uses a public fixture and prints only the verification result.

[Verify an HMAC tag](docs/guide.md#verify-an-hmac-tag) with `build/arnie run examples/binary/equal_constant_time.arn`. Use `bytes.equalConstantTime` for fixed-length secret bytes. Lengths are public.

[Compute an HMAC tag](docs/guide.md#compute-an-hmac-tag) with `build/arnie run examples/binary/hmac_sha256.arn`. The public test key and message come from RFC 4231.

[Compute a SHA-256 digest](docs/guide.md#compute-a-sha-256-digest) with `build/arnie run examples/binary/sha256.arn`. The example converts the 32 raw bytes to lowercase hex.

[Serve two requests in parallel](docs/guide.md#serve-two-requests-in-parallel) with `build/arnie run examples/network/parallel_server.arn`. Choose how many handlers can run at once. Existing servers still run handlers serially.

[Keep serving after a handler trap](docs/guide.md#keep-serving-after-a-handler-trap) with `build/arnie run examples/network/handler_traps.arn`. Check the empty 500 response and a successful second exchange on the same listener.

[Set HTTP body limits](docs/guide.md#set-http-body-limits) with `build/arnie run examples/network/body_limits.arn`. Choose separate request and response limits from zero through 1 MiB. The original calls still allow 65,536 bytes each.

[Check an automatic HTTP error](docs/guide.md#check-an-automatic-http-error) with `build/arnie run examples/network/http_errors.arn`. The server replies with 413 as soon as it sees a valid request declaring more than the default 65,536 body bytes.

[Reuse an HTTP listener](docs/guide.md#reuse-an-http-listener) after an idle timeout with `build/arnie run examples/network/listener.arn`. Both native compilers now retry transient accept failures while active requests keep their deadlines.

[Read repeated request headers](docs/guide.md#read-repeated-request-headers) with `ioHttpHeaderValues`. Run `build/arnie run examples/network/header_values.arn` to see three fields in wire order, including an empty value.

[Keep a score for each round](docs/guide.md#keep-a-score-for-each-round) with a list of maps. Run `build/arnie run examples/collections/rounds.arn` to compare a corrected score with the original.

[Check two labels in parallel](docs/guide.md#check-two-labels-in-parallel) with `build/arnie run examples/tasks/invariants.arn`. When tasks trap together, the program reports one complete failure.

[Price two shipments](docs/guide.md#price-two-shipments) with `build/arnie run examples/tasks/cost.arn`. The native compiler can skip repeated stack checks for small integer helpers in task programs.

[Compare recursion in a task and its parent](docs/guide.md#compare-recursion-in-a-task-and-its-parent) with `build/arnie run examples/tasks/recursion.arn`. Native task threads now request the same 8 MiB stack as a default macOS main thread.

[Read a shared timetable](docs/guide.md#read-a-shared-timetable) with `build/arnie run examples/tasks/timetable.arn`. Two tasks check the length of the same list and look up different departures.

[Extend a shared list in two tasks](docs/guide.md#extend-a-shared-list-in-two-tasks) with `build/arnie run examples/tasks/extend.arn`. Each child gets its own result and the parent keeps the original list.

[Update a score](docs/guide.md#update-a-score) with `SCORES = map.put(SCORES, "red", 8)`. Run `build/arnie run examples/collections/scores.arn` to compare halftime and final scores.

[Replace a list element](docs/guide.md#replace-a-list-element) with `list.put(ROSTER, 1, "Sam")`. Run `build/arnie run examples/collections/replace.arn` to compare both rosters.

[Report a broken invariant](docs/guide.md#report-a-broken-invariant) with `trap("expected an even count")`. Run `build/arnie run examples/functions/trap.arn`.

[Match errors in a shared module](docs/guide.md#match-errors-in-a-shared-module) with a single seven-arm handler. Run `build/arnie run examples/processes/errors.arn`.

[Guard a result in an assertion](docs/guide.md#guard-a-result-in-an-assertion) with `NO FEAR ERR == NO CHANCE && PATH == "guide.md"`. Run `build/arnie test examples/paths/guard.arn`.

[Check for handles that close on return](docs/guide.md#check-for-handles-that-close-on-return) with `build/arnie vet examples/streams/escape.arn`. V004 points to the returned reader.

[Name a constant](docs/guide.md#name-a-constant) with `JUDGMENT DAY IS INEVITABLE`. Run `build/arnie run examples/functions/constants.arn` to calculate seating capacity at compile time.

[Exit with a status code](docs/guide.md#exit-with-a-status-code) using `HASTA LA VISTA, BABY 2`. Run `build/arnie run examples/cli/exit.arn -- extra` to see the argument error.

[Split an expression across lines](docs/guide.md#split-an-expression-across-lines) with paired delimiters or a leading dot. Run `build/arnie run examples/functions/multiline.arn` to filter scores and print their sum.

[Format a nested module](docs/guide.md#format-a-nested-module) with `build/arnie fmt examples/nested/OUTER/lib.arn --stdout`. Its import of INNER resolves beside OUTER in the project.

[Queue an HTTP burst](docs/guide.md#queue-an-http-burst) with `build/arnie run examples/network/backlog.arn`. Both native compilers request the host's standard maximum listen backlog. The example queues 32 requests and serves them two slots at a time.

[Restart a loopback TCP listener](docs/guide.md#restart-a-loopback-listener) with `build/arnie run examples/network/restart.arn`. The example also checks that a second active bind fails.

[Reuse a SQLite statement](docs/guide.md#reuse-a-sqlite-statement) with `build/arnie run examples/database/reservations.arn`. Prepare one insert and bind a different seat number after each reset.

[Read SQLite storage classes, floats and bytes](docs/guide.md#read-sqlite-values) with `build/arnie run examples/database/sql_values.arn`. The example reads a blob containing a zero byte.

[Identify SQLite constraint failures](docs/guide.md#identify-sqlite-constraint-failures) with `build/arnie run examples/database/constraints.arn`. Use `ioSqlConstraint` after a failed write to decide whether to try a different name.

[Enforce SQLite foreign keys and set a lock wait](docs/guide.md#choose-sqlite-connection-policies) with `build/arnie run examples/database/policies.arn`. Use `ioSqlOpenWith` to choose both settings and strict quoting per connection.

[Catch misspelled SQLite columns](docs/guide.md#catch-misspelled-sqlite-columns) with `build/arnie run examples/database/identifiers.arn`. Choose `ioSqlOpenStrict` to disable double-quoted string literals. Existing connections opened with `ioSqlOpen` keep the system default.

[Add a checked column to a SQLite table](docs/guide.md#add-a-checked-column) with `build/arnie run examples/database/schema.arn`. The example uses an in-memory STRICT table.

[Keep a route snapshot](docs/guide.md#keep-a-route-snapshot) with `build/arnie run examples/collections/snapshots.arn`. Extend a walk in two directions while keeping its earlier stops.

[Build a table of powers](docs/guide.md#build-a-table-of-powers) with `build/arnie run examples/collections/powers.arn`. The native compilers reuse the first completed table across calls to the lookup helper.

[Look up a fare](docs/guide.md#look-up-a-fare) with `build/arnie run examples/collections/fares.arn`. The native compilers reuse a fare map across calls and an express zone set across loop iterations.

[Check a seat number](docs/guide.md#check-a-seat-number) with `build/arnie run examples/collections/seats.arn`. Integer and boolean sets now test membership without creating temporary strings.

[Update a room directory](docs/guide.md#update-a-room-directory) with `build/arnie run examples/collections/rooms.arn`. See how a new code goes last and a room change keeps its place in the directory.

[Fill open places on a roster](docs/guide.md#fill-open-places-on-a-roster) with `list.fill` and `list.concat`. Run `build/arnie run examples/collections/roster.arn` to see how editing the roster preserves the original lists.

[Correct a sensor reading](docs/guide.md#correct-a-sensor-reading) with `build/arnie run examples/collections/readings.arn`. Keep the original readings and replace the last sample in a shorter list.

[Plan a round trip](docs/guide.md#plan-a-round-trip) with `build/arnie run examples/collections/round_trip.arn`. Append the first stop to the route while keeping the outbound itinerary.

[Save a short list](docs/guide.md#save-a-short-list) before appending another day. Run `build/arnie run examples/collections/short_list.arn` to compare both schedules.

[Keep leading zeros in route codes](docs/guide.md#keep-leading-zeros-in-route-codes) with string keys in maps and sets. Run `build/arnie run examples/collections/numeric_keys.arn` to see how reinsertion changes the route order.

[Discard unused loop values](docs/guide.md#discard-loop-values) with `REPEAT I, _ in GUESTS`. Run `build/arnie run examples/collections/discards.arn` with the mixed compiler or use build/bootstrap.

[Use a silent sink](docs/guide.md#use-a-silent-sink) alongside a console writer. Run `build/arnie run examples/functions/pure_sinks.arn` to see how a pure method can satisfy a `DO IT` requirement.

[Return from a loop](docs/guide.md#return-from-a-loop) with `REPEAT AFFIRMATIVE`. Run `build/arnie run examples/functions/true_loops.arn` to count the digits in zero and a negative number.

**Release candidate two** protects the running compiler from accidental replacement during a native build. [Rehearse an upgrade from 0.99.114 and rollback](docs/guide.md#rehearse-an-upgrade-and-rollback) with both package formats. Check the [proposed compatibility rules](docs/spec.md#release-candidate-two) and report differences on your projects.

[Check a compiler against ten frozen cases](docs/guide.md#check-a-compiler-against-fixed-results) with `build/arnie conformance --frozen build/bootstrap`.

[Verify a release rebuild](docs/guide.md#verify-a-release-rebuild) on Apple silicon with `build/arnie provenance . --verify ../provenance-0.99.115.json`. Use only trusted source trees. This runs their Makefile and rebuilt compilers.

[Blend two RGBA images](docs/guide.md#blend-two-rgba-images) with `build/arnie run examples/binary/composition.arn`.

[Read a transparent palette](docs/guide.md#read-a-transparent-palette) with `build/arnie run examples/binary/palette.arn`. The reader also accepts RGB and grayscale PNGs.

[Read and write a PNG](docs/guide.md#read-and-write-a-png) with `build/arnie run examples/binary/png.arn`.

[Crop an RGBA image](docs/guide.md#crop-an-rgba-image) with `build/arnie run examples/binary/raster.arn`.

Run `build/arnie run examples/network/cookies.arn` to [parse HTTP cookies](docs/guide.md#parse-http-cookies) without storing them.

[Preview uppercase names](docs/guide.md#preview-a-migration) with `build/arnie migrate tests/legacy/examples/match.arn`. Export requires an explicit `--output DIR` and a fresh destination.

Run `build/arnie run examples/network/mail.arn` to [parse a mailbox list](docs/guide.md#parse-a-mailbox-list) offline.

Run `build/arnie run examples/compression/quoted.arn` to [encode a MIME body](docs/guide.md#encode-a-mime-body) with quoted-printable.

Run `build/arnie compat examples/context.arn examples/compat/next.arn` to [compare two releases](docs/guide.md#compare-two-releases).

Run `build/arnie run examples/network/media.arn` to [parse and format a MIME media type](docs/guide.md#parse-a-media-type).

Run `build/arnie bench examples/reference.arn --json` to [compare sales and outage calculations with C and Go](docs/guide.md#compare-sales-and-outages).

Run `python3 tests/reliability.py build/arnie --measure` to [check a running service and editor](docs/guide.md#check-a-running-service-and-editor).

Run `build/arnie run examples/collections/priority.arn` to [schedule jobs by priority](docs/guide.md#schedule-jobs-by-priority).

Run `build/arnie run examples/binary/masks.arn` to [test, set, toggle and clear flags](docs/guide.md#work-with-bit-masks).

Run `build/arnie run examples/binary/bits.arn` to [count and rotate bits](docs/guide.md#count-and-rotate-bits).

Run `build/arnie run examples/scale.arn` or [measure large module graphs](docs/guide.md#measure-large-module-graphs) with up to 10,000 source files.

Run `build/arnie run examples/text/table.arn` to [align a text table](docs/guide.md#align-a-text-table).

Run `build/arnie run examples/text/quote.arn` to [quote and unquote a string](docs/guide.md#quote-and-unquote-a-string).

[Choose a native build profile](docs/guide.md#choose-a-native-build-profile) with `build/arnie build examples/runtime/profiles.arn -o build/demo --release`. Both profiles retain arithmetic and bounds checks.

[Link a runtime](docs/guide.md#link-a-runtime) with C17 on macOS ARM64. Ordinary builds still include the runtime.

Run `build/arnie run examples/binary/search.arn` to [search and split binary data](docs/guide.md#search-and-split-binary-data).

Run `build/arnie run examples/text/cuts.arn` to [cut at the first or last separator](docs/guide.md#cut-at-the-first-or-last-separator).

Run `build/arnie run examples/native/bindings.arn` to [call the audited C fixture](docs/guide.md#call-the-audited-c-fixture) with borrowed bytes and checked errors.

Run `build/arnie run examples/text/fields.arn` to [split text on Unicode whitespace](docs/guide.md#split-text-on-unicode-whitespace).

Run `build/arnie run examples/assets` to [embed a file](docs/guide.md#embed-a-file) and read its immutable bytes.

Run `build/arnie run examples/xml/read.arn` to [read XML tokens](docs/guide.md#read-xml-tokens) from a UTF-8 file.

Run `build/arnie run examples/network/multipart.arn` to [read multipart fields and binary uploads](docs/guide.md#read-a-multipart-form) in bounded chunks.

Use `build/arnie build examples/tasks/execution.arn -o build/traced --trace` and `build/traced 2>build/trace.json` to [follow tasks from compilation to output](docs/guide.md#trace-a-native-program).

Run `build/arnie run examples/network/forms.arn` to [read ordered form fields](docs/guide.md#read-ordered-form-fields) with repeated keys.

Run `build/arnie run examples/ip/network.arn` to [check an IP address against a network](docs/guide.md#check-an-ip-address).

Run `build/arnie test examples/tasks/deterministic.arn --deterministic` to [test a timeout without sleeping](docs/guide.md#test-a-timeout-without-sleeping).

Run `build/arnie run examples/json/stream.arn` to [read successive JSON values](docs/guide.md#read-streaming-json) with bounded memory.

Run `build/arnie run examples/binary/scalar.arn` to [decode UTF-8 across chunks](docs/guide.md#decode-utf-8-across-chunks).

Run `build/arnie run examples/binary/varints.arn` to [read signed integers from a packet](docs/guide.md#read-signed-varints).

Run `build/arnie build examples/profiling/main.arn -o build/measured --profile` and then `build/measured` to [measure CPU samples and live heap bytes by function](docs/guide.md#profile-a-native-program).

Run `build/arnie test examples/coverage.arn --coverage` to [find untested statements and branches](docs/guide.md#measure-test-coverage) in a JSON report.

Run `build/arnie run examples/tasks/wait.arn` to [wait for a cancellable timer](docs/guide.md#wait-for-a-cancellable-timer) within a task scope.

Run `build/arnie run examples/time/duration.arn` to [read and write durations](docs/guide.md#read-and-write-durations) in exact milliseconds.

Run `build/arnie run examples/temporary/main.arn` to [use a temporary directory](docs/guide.md#use-a-temporary-directory) and check cleanup separately.

Run `build/arnie vet examples/vet/main.arn` to [review advisory findings](docs/guide.md#review-advisory-findings) for ignored close errors, nested conditionals and unnecessary string copies.

Try `ARNIE_LABEL= build/arnie run examples/environment/main.arn` to [distinguish an empty environment variable from a missing one](docs/guide.md#read-an-environment-variable).

Run `build/arnie test examples/paths/fixtures.arn` to [test short reads in memory](docs/guide.md#test-files-in-memory) without creating any input files.

Run `build/arnie run examples/paths/glob.arn` to [match filesystem paths](docs/guide.md#match-filesystem-paths) and list matching entries with depth and visit limits.

Run `build/arnie run examples/walk/main.arn` to [walk a directory tree](docs/guide.md#walk-a-directory-tree) in byte order with explicit limits and subtree skipping.

Run `build/arnie run examples/paths/main.arn` to [clean and compare paths](docs/guide.md#compare-file-paths) without touching the filesystem.

Use `build/arnie lsp` with a stdio client for [diagnostics, hover, completion, definitions, references, callers, rename previews and quick fixes](docs/guide.md#connect-an-editor). This command requires Python 3.9 or later.

Run `build/arnie doc examples/documentation.arn > api.html` to [document a public API](docs/guide.md#document-a-public-api). This executes the root tests, so use trusted sources.

Run `build/arnie vendor PROJECT` after locking to [ship pinned sources without the registry](docs/guide.md#vendor-dependencies). Try `build/arnie run examples/vendored`.

Run `build/arnie run examples/locked` to [build with pinned offline dependencies](docs/guide.md#lock-dependencies). Create pins with `arnie lock PROJECT` and refresh them with `arnie upgrade PROJECT`.

Run `build/arnie run examples/versions` to [resolve package versions offline](docs/guide.md#resolve-package-versions-offline).

Run `build/arnie new demo DEMO` and `build/arnie run demo` to [create an offline project](docs/guide.md#create-an-offline-project).

[Run a local visit service](docs/guide.md#run-a-local-visit-service) with typed TOML settings, structured logs, SQLite storage and graceful HTTP shutdown.

Run `build/arnie run examples/database/ledger.arn` to [commit a SQLite transaction](docs/guide.md#commit-a-sqlite-transaction) and read the balance as an integer. Native builds use the system SQLite library. Run `build/arnie run examples/database/pool.arn` to [borrow a pooled connection](docs/guide.md#borrow-a-pooled-connection).

Run `build/arnie run examples/network/html.arn` to [render an HTML link](docs/guide.md#render-an-html-link) with typed values and context-aware escaping.

Run `build/arnie run examples/network/routing.arn` to [route a request](docs/guide.md#route-a-request) through two wrappers to a typed handler.

[Check two HTTPS paths](docs/guide.md#check-two-https-paths) with `build/arnie run examples/network/reuse.arn`. Append `-- ca.pem` to contact a local service on port 8443. Eligible GET and HEAD requests can share one verified connection for up to eight transfers. Before reuse, libcurl checks that the connection is at most 30 seconds old. An idle socket can stay open longer.

Run `build/arnie run examples/network/outbound.arn` to [send an HTTPS request](docs/guide.md#send-an-https-request). The example stays offline unless you supply a URL after `--`.

Run `build/arnie run examples/network/https.arn` to [verify a loopback HTTPS peer](docs/guide.md#verify-a-loopback-https-peer) with system libcurl. Supply a PEM trust bundle after `--` to contact a local server. Without arguments the example exercises timeout handling offline.

Run `build/arnie run examples/network/handler.arn` to [test an HTTP handler](docs/guide.md#test-an-http-handler) without a listener.

Run `build/arnie run examples/network/requests.arn` to [echo a POST body](docs/guide.md#echo-a-post-body) with a custom response header and status. Existing handlers can check `ioHttpMethod` to restrict requests to GET.

Run `build/arnie run examples/network/server.arn` to [serve a loopback request](docs/guide.md#serve-a-loopback-request) and stop from a typed handler.

Run `build/arnie run examples/network/http.arn` to [read part of an HTTP response](docs/guide.md#read-part-of-an-http-response) and cancel the rest over loopback.

Run `build/arnie run examples/network/urls.arn` to [resolve a URL](docs/guide.md#resolve-a-url) and encode a query with repeated keys.

Run `build/arnie run examples/network/echo.arn` to [echo a byte over loopback](docs/guide.md#echo-a-byte-over-loopback) with an ephemeral listener and bounded waits.

Run `ARNIE_TASK_TRACE=1 build/arnie run examples/tasks/trace.arn` to [trace a task graph](docs/guide.md#trace-a-task-graph) and inspect queue waits on stderr.

Run `build/arnie run examples/tasks/sharing.arn` to [share a list between tasks](docs/guide.md#share-a-list-between-tasks) and cancel one call before launch.

Run `build/arnie run examples/tasks/queue.arn` to [drain a bounded queue](docs/guide.md#drain-a-bounded-queue) in input order.

Run `build/arnie run examples/tasks/workers.arn` to [process a list with bounded workers](docs/guide.md#process-a-list-with-bounded-workers) and match each outcome in order.

Run `build/arnie run examples/tasks/cancellation.arn` to [cancel one child](docs/guide.md#cancel-one-child) and give another a shorter deadline.

Run `build/arnie run examples/tasks/ordered.arn` to [join parallel tasks](docs/guide.md#join-parallel-tasks) and check each result independently.

Run `build/arnie run examples/resources/scoped.arn` to [scope a stream](docs/guide.md#scope-a-stream) and check close errors after the callback returns.

Run `build/arnie run examples/archives/bundle.arn` to [build a deterministic archive](docs/guide.md#build-a-deterministic-archive) with explicit file modes and limits.

Run `build/arnie run examples/compression/gzip.arn` to [compress a stream](docs/guide.md#compress-a-stream) with separate input and output limits. For [zlib streams](docs/guide.md#use-a-zlib-wrapper), run `build/arnie run examples/compression/zlib.arn`. Native builds use macOS system zlib.

Run `build/arnie run examples/config/project.arn` to [read a project manifest](docs/guide.md#read-a-project-manifest) with checked TOML fields and byte ranges for errors.

Run `build/arnie run examples/csv/rows.arn` to [read CSV records](docs/guide.md#read-csv-records) with quoted newlines and empty fields. Write checked rows with `ioCsvWrite`.

Run `build/arnie run examples/text/character_slices.arn` to [slice a name by code point](docs/guide.md#slice-a-name-by-code-point). On the mixed compiler and bootstrap, `string.slice(NAME, 1, 3)` selects positions 1 and 2 without building a list.

Run `build/arnie run examples/text/initial.arn` to [read a name one code point at a time](docs/guide.md#read-a-name-one-code-point-at-a-time). Direct native loops over `string.codePoints(NAME)` and `string.split(NAME, "")` can stop after the first character without building a list.

Run `build/arnie run examples/text/constant_split.arn` to [reuse a route with an empty stop](docs/guide.md#reuse-a-route-with-an-empty-stop). The native compilers can split two string literals at compile time inside functions and loops.

Run `build/arnie run examples/text/case.arn` to [convert text to uppercase and lowercase](docs/guide.md#convert-text-case). The native compilers use Unicode 17.0.0 default mappings in every locale.

Run `build/arnie run examples/json/reading.arn` to [decode a station reading](docs/guide.md#decode-a-station-reading) and report a missing field. Native typed decoding reads numbers directly from the validated input.

Run `build/arnie run examples/json/typed.arn` to [decode a typed ticket](docs/guide.md#decode-a-typed-ticket) with a tagged enum and a nullable field.

Run `build/arnie run examples/collections/route_copy.arn` to [keep the original route](docs/guide.md#keep-the-original-route) while appending a return stop. A direct append can fill a spare slot without calling the growth helper.

Run `build/arnie run examples/collections/gate_labels.arn` to [print gate labels](docs/guide.md#print-gate-labels). The mixed compiler and bootstrap can reuse small blocks after the last owner releases a string, list or map.

Run `build/arnie run examples/json/json_label.arn` to [encode a JSON label](docs/guide.md#encode-a-json-label). The native encoder validates tokens as it writes, avoiding a second parse of the result.

Run `build/arnie run examples/json/roundtrip.arn` to [round-trip JSON](docs/guide.md#round-trip-json) with exact number spellings and Unicode strings.

Run `build/arnie run examples/logging/event.arn -- 42` to [write a structured log](docs/guide.md#write-a-structured-log) with a reproducible timestamp and checked output.

Run `build/arnie run examples/cli/greet.arn -- --wave Ada` to [parse command arguments](docs/guide.md#parse-command-arguments). Use `--help` after the separator for usage.

Run `build/arnie run examples/processes/input.arn` to [send bytes to a child](docs/guide.md#send-bytes-to-a-child) while collecting its output under one deadline.

Run `build/arnie run examples/processes/deadline.arn` to [cancel a slow child](docs/guide.md#cancel-a-slow-child).

Run `build/arnie run examples/processes/capture.arn` to [capture a child process](docs/guide.md#capture-a-child-process) with explicit arguments, environment and output limit on macOS.

Run `build/arnie run examples/streams/exact.arn` to [check a fixed header](docs/guide.md#read-an-exact-record) before copying a bounded payload with `ioCopy`.

Run `build/arnie run examples/streams/lines.arn` to [read a bounded line](docs/guide.md#read-a-bounded-line) and distinguish a blank record from EOF.

[Read a prefix from a pipe](docs/guide.md#read-a-prefix-from-a-pipe) with `printf hi | build/arnie run examples/streams/live.arn -- /dev/stdin`. The program requests eight bytes and prints 2.

Run `build/arnie run examples/streams/progress.arn` to [count bytes in small reads](docs/guide.md#track-stream-progress). Check `ioOffset` before closing a stream and `ioClose` for final errors.

Run `build/arnie run examples/filesystem/inspect.arn` to [list directory entries](docs/guide.md#inspect-a-directory) and identify their kinds. Use `ioReplace` for atomic file updates on macOS.

Run `build/arnie run examples/functions/apply.arn` to pass a [pure named function](docs/guide.md#named-function-values) to another function. It prints `42`. Run `build/arnie run examples/functions/compose.arn` to double 20, print 40 and return 41 through a composed callback. Try an [inline lambda](docs/guide.md#typed-lambdas) with `build/arnie run examples/functions/lambda.arn` to print `42`. To return a function that remembers a string, run `build/arnie run examples/functions/closure.arn`. It prints `OK` twice. These examples work with the mixed compiler and C bootstrap.

Run `build/arnie run examples/numeric/bases.arn` to [convert signed hexadecimal to binary](docs/guide.md#convert-integer-bases) with checked bases 2 through 36.

Run `build/arnie run examples/numeric/invoice.arn` to [calculate tax in cents](docs/guide.md#decimal-arithmetic).

Run `build/arnie run examples/numeric/distance.arn` to [round a distance and check a conversion](docs/guide.md#checked-numeric-operations).

Run `build/arnie run examples/collections/ordering.arn` to [sort words by length and find the first length of four or more](docs/guide.md#stable-sorting-and-search).

Run `build/arnie run examples/collections/sets.arn` to [compare two guest lists](docs/guide.md#ordered-sets) with union, intersection and difference.

Run `build/arnie run examples/functions/chains.arn` to [filter, map and fold a list](docs/guide.md#list-chains). It squares the even numbers and prints their sum, `20`. Run `build/arnie run examples/functions/fusion.arn` to [sum the items above two in one pass](docs/guide.md#loop-fusion). It prints `7`.

Use `build/arnie run examples/naming.arn` to try uppercase identifiers. It prints `42`. See the [migration guide](docs/guide.md#uppercase-identifiers) for the strict default, explicit legacy checks and read-only project previews.

## Build from source

Run `make package` to build Apple silicon tar.gz and ZIP archives in `build/dist`. Each has a SHA-256 file. [Install and remove a native package](docs/guide.md#install-a-native-package) without a source checkout.

**Supported target: macOS 15.0 or newer on Apple silicon (ARM64).** [Try a temporary install](docs/guide.md#inspect-a-native-build) and check the deployment version. Install the Xcode Command Line Tools for Make and Apple Clang. The native driver uses `cc` from PATH.

Run `make independent-check` for the [independent fixed point and offline rebuild](docs/guide.md#rebuild-the-independent-compiler). This requires local Git history through 0.23.14.

For the opt-in compiler, run `make independent` and `build/independent run examples/linked.arn`. Expect `42`. Its [smaller command set](docs/spec.md#independent-compiler) uses the Arnie project checker and IR emitter. Plain `make` keeps the mixed build.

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
./build/arnie run examples/interfaces.arn
./build/arnie run examples/enums.arn
./build/arnie run examples/match.arn
./build/arnie run examples/optional.arn
./build/arnie run examples/functions/compound_proofs.arn
./build/arnie run examples/dispatch.arn
./build/arnie check examples/dispatch.arn --stats
./build/arnie layout examples/layout.arn
./build/arnie run examples/declarations.arn
./build/arnie parity ./build/bootstrap examples/parity.arn src/scanner.arn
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

Use `check FILE --json` for version 2 diagnostics with UTF-8 byte ranges, declaration locations, type details and suggestions. Try the [diagnostic example](docs/guide.md#diagnostics).

Run `build/arnie conformance` for a JSON comparison of eleven pinned programs. Pass a second compiler path to compare another build. See the [guide](docs/guide.md#compare-the-two-checkers) for replay instructions.

Inspect [typed blocks](src/syntax/ir.arn) with `build/arnie ir examples/ownership.arn`. Follow the string references across an early return and a tail swap. Compare `build/arnie ir examples/optimized.arn` and `build/arnie ir-opt examples/optimized.arn` to see which discarded values can disappear safely. Both experimental commands also accept module graphs. Try `build/arnie ir examples/graph.arn` to follow a [qualified scalar call](docs/guide.md#lower-imported-functions).

Try `build/arnie ir examples/octet.arn` to [inspect a UTF-8 byte](docs/guide.md#inspect-a-utf-8-byte). The join instruction combines literal text and computed values in source order.

Inspect [map lookup](docs/guide.md#look-up-a-price) with `build/arnie ir examples/prices.arn`. The sale keeps the original key order.

Inspect [list snapshot iteration](docs/guide.md#iterate-over-a-snapshot) with `build/arnie ir examples/snapshot.arn`. Appending to the source preserves the sequence being visited.

Run `build/arnie ir examples/checkedpair.arn` to inspect [a checked pair and an early return](docs/guide.md#check-a-pair).

Try [matching an enum inside a record](docs/guide.md#match-a-record-field) with `build/arnie ir examples/envelope.arn`.

Read files and use streams in verified programs. Try `build/arnie test-ir examples/testing.arn` or `build/arnie bench-ir examples/benchmark.arn --json` to run suites through the experimental backend. See [file I/O and runners](docs/guide.md#read-a-file-through-verified-ir).

Generate standalone C from verified graphs with `build/arnie emit-ir examples/emitter.arn > build/message.c`. Compile it with `cc -std=c17 build/message.c -o build/message`. See the [emitter guide](docs/guide.md#compile-a-verified-graph).

To translate the full compiler driver with the Arnie checker and verified IR, run `build/arnie driver-project-ir src/driver.arn > build/private.c`. See [linking both translated units](docs/guide.md#translate-the-driver). Normal builds retain the mixed host.

Compiler contributors can use `build/arnie driver-ir FILE` to emit C for scalar code using the private host ABI. See the [link example](docs/guide.md#check-private-driver-calls).

Inspect direct slot printing with `build/arnie emit-ir examples/direct.arn`. See [performance evidence](docs/performance.md) for generated C sizes and checked comparisons with handwritten C.

Try `build/arnie typecheck examples/checked.arn` for an independent [Arnie semantic pass](src/syntax/checker.arn). It compares single-file scalar calls, branches, effects and enum matches. Keep using `check` for builds. See the [comparison limits and example discrepancies](docs/spec.md#comparison-check).

Use `build/arnie resolve examples/resolution.arn` to list declarations and follow references to their source bytes. The [resolver written in Arnie](src/syntax/resolver.arn) also follows imports. Use `check` for type and member validation.

Run `build/arnie parse examples/precedence.arn` for an indexed syntax tree from the [parser written in Arnie](src/syntax/parser.arn). Parse reports up to 16 syntax errors per file. Try removing both parameter colons in a copy of [recovery.arn](examples/recovery.arn). Use `check` for semantic validation.

Run `build/arnie tokens examples/tokens.arn` to inspect source spans with the [scanner written in Arnie](src/scanner.arn). Use `make build/scanner` for a standalone executable.

## Status

Declare multiple results with `(int, PROBLEM?)` and bind both positions with `STAY HERE DATA, ERR = FETCH(OK)`. Check that the final optional enum is absent before reading the data. A wrapper with the same result types can use `TAKE IT BACK FETCH(OK)` to forward both results in one call. Run `./build/arnie run examples/functions/forward.arn` or see [multiple results](docs/guide.md#multiple-results).

For independent calls, run `./build/arnie run examples/provenance.arn`. An unsafe read identifies the error to check and the call that produced it. See [finding the right error](docs/guide.md#finding-the-right-error).

Use `T?` for a scalar or enum that may be absent. Check against `NO CHANCE` before reading its value. To multiply two optional integers, [check both together](docs/guide.md#check-two-optionals-together) with `&&` or return early with `||`. If a branch invalidates a check, E010 points to the assignment or loop. Try [flow.arn](examples/flow.arn) and see [optional values](docs/guide.md#optional-values).

Run `./build/arnie bench examples/benchmark.arn --json` for native batch timings, median, median absolute deviation and checksum.

Check 100 generated and boundary inputs with `build/arnie test examples/properties.arn --property SQUARE --seed 42`. See how to [replay and shrink a failure](docs/guide.md#replay-a-property).

Run `./build/arnie test examples/testing.arn` for a native test summary. Add `--json` for ordered results, captured output and failure locations. See [the guide](docs/guide.md) for assertions.

Record a native build with `./build/arnie build examples/manifest.arn -o build/demo --manifest > build/demo.json`. See [build manifests](docs/guide.md#build-manifests) to check the executable and its inputs.

Build [an entry and its library](examples/parallel.arn) together with `./build/arnie build examples/parallel.arn -o build/demo --jobs 2`. Omit --jobs for serial compilation.

Inspect public declarations with `./build/arnie describe examples/context.arn`. Include private declarations with `./build/arnie context examples/modules.arn --module MATHS --bytes 512`. Both return versioned JSON.

Reuse checked module bodies with `./build/arnie build examples/cached.arn -o build/demo --cache build/cache`. Inspect reuse with `./build/arnie explain examples/cached.arn --cache build/cache`. Use a private, trusted cache directory on one host. Concurrent builds need separate output paths. See [cache recovery](docs/guide.md#recover-a-build-cache) for eviction and interrupted writes.

Run `./build/arnie run examples/modules.arn` to call a [documented export](examples/MATHS/double.arn) that uses a private helper in another file. See [modules and imports](docs/guide.md#modules-and-imports).

Check [prefixes and suffixes](examples/text/affixes.arn) with `string.hasPrefix`, `string.hasSuffix`, `bytes.hasPrefix` and `bytes.hasSuffix`. Each compares exact bytes and returns a bool.

Stage zero supports enums with positional scalar payloads, equality and exhaustive matching, immutable [nested records and indexed trees](examples/tree.arn), [explicit interface dispatch](examples/interfaces.arn), typed functions, explicit returns, purity checking, direct tail recursion, a single-file formatter, one entry block, int, float, bool, immutable strings with automatic reference counting, [interpolation](examples/interpolation.arn) and [string.concat](examples/strings.arn), local bindings, checked arithmetic, comparisons, conditional and indefinite loops, branches and output. Use `./build/arnie emit-c examples/hello.arn` to inspect the translation.

Run `./build/arnie run examples/maps.arn` to resolve a symbol and traverse an updated string-keyed map in insertion order. Run `./build/arnie run examples/deletion.arn` to delete and reinsert a key.

Run `./build/arnie run examples/lists.arn` to append a token, iterate a slice and read the original list length.

Run `./build/arnie run examples/growth.arn` to build 100,000 integers and keep a snapshot. See [list storage counters](docs/guide.md#list-storage-counters) to measure copies.

Run `./build/arnie run examples/floats.arn` for binary64 arithmetic and checked conversion to an optional int. Integer arithmetic retains its overflow checks.

Build `./build/arnie build examples/arguments.arn -o build/arguments` and run `./build/arguments café`. See [arguments and byte files](docs/guide.md#arguments-and-byte-files) for checked I/O and process status.

Run `build/arnie run examples/random/replay.arn` to [replay a draw](docs/guide.md#replay-a-draw) by seed and index. Use `random.entropy()` for a fresh seed from macOS and check for failure. [Count 33 seeds](docs/guide.md#count-seeds) across two host reads.

Run `build/arnie run examples/time/zones.arn` to [resolve a local time](docs/guide.md#resolve-a-local-time) with pinned IANA zones and reject skipped or repeated times.

Run `build/arnie run examples/time/timer.arn` to [test a timer](docs/guide.md#test-a-timer) across a wall clock correction and normalize a timestamp to UTC.

Run `build/arnie run examples/binary/token.arn` to [encode a URL-safe token](docs/guide.md#encode-a-url-safe-token) from byte chunks and check invalid padding.

Run `build/arnie run examples/binary/packet.arn` to [write a mixed-endian packet](docs/guide.md#write-a-mixed-endian-packet) and read its count.

Run `build/arnie run examples/text/matches.arn` to [collect successive matches](docs/guide.md#find-successive-matches) with a result limit.

Run `build/arnie run examples/text/captures.arn` to [find Unicode capture offsets](docs/guide.md#find-capture-offsets) with a bounded regular expression.

Run `build/arnie run examples/text/routes.arn` to [find and replace a stop](docs/guide.md#edit-a-route) and join the route with commas.

Run `build/arnie run examples/text/graphemes.arn` to [walk six Unicode grapheme clusters](docs/guide.md#walk-grapheme-clusters) encoded in 41 bytes.

Run `./build/arnie run examples/bytes.arn` to compare byte offsets with code-point counts. The [example](examples/bytes.arn) checks UTF-8 decoding and signed decimal parsing before reading either result.

To check [shared string lifetimes](examples/accounting.arn), compile emitted C with `-DARNIE_ARC_STATS`. The [guide](docs/guide.md#check-string-lifetimes) shows how to read allocation counts and leak locations.

The [specification](docs/spec.md) and [EBNF](docs/grammar.ebnf) cover the wider language. See [current limits](docs/guide.md) and [compiler architecture](docs/architecture.md) before contributing.


## Development

Run `make self-check` in a full Git checkout to reproduce the [mixed compiler fixed point](docs/architecture.md#mixed-compiler-fixed-point). It builds from the frozen 0.22.1 bootstrap and runs the suite on stages 2 and 3. The C checker and emitter remain part of each stage.

Run `make self-profile` to compare compiler translation times and peak memory with the frozen bootstrap. Inspect build/self-profile.json or the [published samples](docs/self-profile.json). To profile one serial translation use `build/arnie emit-c examples/profile.arn --profile > build/profile.c`.

Follow [the test-first workflow](AGENTS.md). Run `make verify` with Python 3.9+ for regression tests, compiler checks, golden example output and documentation tests. Use `make sanitize` for a clean build with memory and undefined-behaviour instrumentation. The [Mac release checks](docs/mac-checks.md) replay the milestone test against the previous release.

[Roadmap and self-hosting](docs/roadmap.md)

[Performance and correctness](docs/performance.md) · Run `make bench` to measure the compiler and its output.

[Production roadmap](docs/production.md) · [Performance policy](docs/performance.md)

[Stream binary files](examples/stream.arn) in bounded chunks and check both closes. See [the copy walkthrough](docs/guide.md#streaming-a-file).
