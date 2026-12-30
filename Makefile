CFLAGS ?= -O2 -Wall -Wextra -Wpedantic
NATIVE_TARGET := -target $(shell awk -F'"' '/ARNIE_TARGET / {print $$2}' src/target.h)
GENERATOR ?= build/bootstrap --legacy-names
.PHONY: all test clean
all: build/arnie

build/arnie: build/bootstrap src/driver.arn src/parity.py src/manifest.py src/conformance.py src/scanner.arn src/syntax/parser.arn src/syntax/project.arn src/syntax/resolver.arn src/syntax/checker.arn src/syntax/ir.arn src/syntax/verify.arn src/syntax/emitter.arn src/host.py src/independent.c
	python3 -c 'import pathlib; print(*pathlib.Path("src/conformance.py").read_bytes(), 0, sep=",")' > build/conformance.inc
	python3 src/host.py > build/host.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/parity.py").read_bytes(), 0, sep=",")' > build/parity.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/manifest.py").read_bytes(), 0, sep=",")' > build/manifest.inc
	$(GENERATOR) emit-c src/scanner.arn > build/scanner.c
	$(CC) $(CFLAGS) $(NATIVE_TARGET) -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -std=c17 -Dmain=arnie_tokens -c build/scanner.c -o build/scanner.o
	$(GENERATOR) driver-c src/driver.arn > build/driver.c
	$(CC) $(CFLAGS) $(NATIVE_TARGET) -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -std=c17 -include src/native.h -Dmain=arnie_driver -c build/driver.c -o build/driver.o
	$(CC) $(CFLAGS) $(NATIVE_TARGET) -std=c17 -DARNIE_TOKENS src/arnie.c build/scanner.o build/driver.o -o $@

build/scanner: build/bootstrap src/scanner.arn src/syntax/parser.arn src/syntax/project.arn src/syntax/resolver.arn src/syntax/checker.arn src/syntax/ir.arn src/syntax/verify.arn src/syntax/emitter.arn
	build/bootstrap --legacy-names build src/scanner.arn -o $@

build/bootstrap: src/frozen.py src/provenance.py tools/migrate_names.py src/bindings.py src/native_fixture.h src/target.h src/compat.py src/lsp.py src/arnie.c src/stack.h src/tasks.h src/task_trace.h src/queues.h src/toml.h src/typed_json.h src/json_text.h src/json_values.h src/logging.h src/options.h src/capture.h src/directory.h src/walk.h src/pattern.h src/glob.h src/multipart.h src/filesystem.h src/io.h src/fragments.h src/fixtures.h src/archives.h src/quoted.h src/png.h src/compression.h src/xml.h src/csv.h src/json_stream.h src/sqlite.h src/sql_pool.h src/tcp.h src/http.h src/https.h src/server.h src/streams.h src/temp_clear.h src/temporary.h src/scope.h src/maps.h src/map_stats.h src/map_expr.h src/sets.h src/set_expr.h src/lists.h src/list_reserve.h src/order.h src/list_expr.h src/strings.h src/bytes.h src/short_strings.h src/from_ints.h src/fields.h src/raster.h src/ip.h src/sha256.h src/hmac_sha256.h src/equal_constant_time.h src/password.h src/bases.h src/timers.h src/clocks.h src/random_at.h src/random.h src/zone_data.h src/zones.h src/numeric.h src/priority.h src/bits.h src/decimal.h src/next_scalar.h src/character_slice.h src/code_points.h src/text_case.h src/case_data.h src/string_ops.h src/literal.h src/quote.h src/table.h src/urls.h src/media.h src/mail.h src/cookies.h src/html.h src/regex.h src/graphemes.h src/grapheme_data.h src/arc.h src/runtime.h src/driver.h src/native.h src/context.h src/documentation.h src/modules.h src/cache.h src/jobs.h VERSION src/runner.h src/coverage.h src/benchmark.h src/functions.h src/constants.h src/interfaces.h src/records.h src/storage.h src/profile.h src/native_profile.h src/execution_trace.h src/format.h src/embed.awk src/inputs.h src/project.h src/assets.h src/versions.h src/locks.h src/new.h src/inventory.h src/process.h src/format_host.h src/layout.h
	mkdir -p build
	python3 src/bindings.py > build/bindings.h
	awk -f src/embed.awk build/bindings.h > build/bindings.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/lsp.py").read_bytes(), 0, sep=",")' > build/lsp.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/compat.py").read_bytes(), 0, sep=",")' > build/compat.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/frozen.py").read_bytes(), 0, sep=",")' > build/frozen.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/provenance.py").read_bytes(), 0, sep=",")' > build/provenance.inc
	python3 -c 'import pathlib; print(*pathlib.Path("tools/migrate_names.py").read_bytes(), 0, sep=",")' > build/migrate.inc
	printf '#define ARNIE_VERSION "%s"\n' "$$(cat VERSION)" > build/version.inc
	sed 's/\\/\\\\/g' src/literal.h src/quote.h | awk -f src/embed.awk > build/quote.inc
	sed 's/\\/\\\\/g' src/json_text.h | awk -v chunks=25 -f src/embed.awk > build/json_text.inc
	sed 's/\\/\\\\/g' src/json_values.h | awk -v chunks=25 -f src/embed.awk > build/json_values.inc
	sed 's/\\/\\\\/g' src/typed_json.h | awk -v chunks=25 -f src/embed.awk > build/typed_json.inc
	sed 's/\\/\\\\/g' src/toml.h | awk -v chunks=25 -f src/embed.awk > build/toml.inc
	sed 's/\\/\\\\/g' src/logging.h | awk -v chunks=25 -f src/embed.awk > build/logging.inc
	awk -v chunks=32 -f src/embed.awk src/options.h > build/options.inc
	awk -v chunks=32 -f src/embed.awk src/capture.h > build/capture.inc
	sed 's/\\/\\\\/g' src/xml.h | awk -v chunks=25 -f src/embed.awk > build/xml.inc
	sed 's/\\/\\\\/g' src/csv.h | awk -v chunks=25 -f src/embed.awk > build/csv.inc
	sed 's/\\/\\\\/g' src/json_stream.h | awk -v chunks=25 -f src/embed.awk > build/json_stream.inc
	awk -v chunks=25 -f src/embed.awk src/multipart.h > build/multipart.inc
	awk -v chunks=25 -f src/embed.awk src/archives.h > build/archives.inc
	awk -v chunks=25 -f src/embed.awk src/quoted.h > build/quoted.inc
	awk -v chunks=25 -f src/embed.awk src/png.h > build/png.inc
	awk -v chunks=25 -f src/embed.awk src/compression.h > build/compression.inc
	awk -f src/embed.awk src/scope.h > build/scope.inc
	sed 's/\\/\\\\/g' src/http.h | awk -v chunks=25 -f src/embed.awk > build/http.inc
	sed 's/\\/\\\\/g' src/server.h | awk -v chunks=25 -f src/embed.awk > build/server.inc
	awk -v chunks=25 -f src/embed.awk src/https.h > build/https.inc
	awk -v chunks=32 -f src/embed.awk src/sql_pool.h > build/sql_pool.inc
	awk -v chunks=25 -f src/embed.awk src/sqlite.h > build/sqlite.inc
	awk -v chunks=25 -f src/embed.awk src/tcp.h > build/tcp.inc
	awk -v chunks=25 -f src/embed.awk src/streams.h > build/streams.inc
	awk -v chunks=25 -f src/embed.awk src/temp_clear.h src/temporary.h > build/temporary.inc
	awk -v chunks=25 -f src/embed.awk src/walk.h > build/walk.inc
	sed 's/\\/\\\\/g' src/pattern.h | awk -v chunks=25 -f src/embed.awk > build/pattern.inc
	awk -f src/embed.awk src/glob.h > build/glob.inc
	awk -f src/embed.awk src/directory.h > build/directory.inc
	awk -v chunks=32 -f src/embed.awk src/filesystem.h > build/filesystem.inc
	awk -v chunks=25 -f src/embed.awk src/fixtures.h > build/fixtures.inc
	awk -f src/embed.awk src/io.h > build/io.inc
	awk -f src/embed.awk src/fragments.h > build/fragments.inc
	awk -f src/embed.awk src/map_stats.h > build/map_stats.inc
	awk -v chunks=32 -f src/embed.awk src/maps.h > build/maps.inc
	awk -f src/embed.awk src/sets.h > build/sets.inc
	sed -e '/^[[:space:]]*\/\//d' -e 's/^ *//' src/list_reserve.h | awk -f src/embed.awk > build/list_reserve.inc
	awk -f src/embed.awk src/order.h > build/order.inc
	awk -v chunks=25 -f src/embed.awk src/task_trace.h > build/task_trace.inc
	awk -f src/embed.awk src/stack.h > build/stack.inc
	awk -v chunks=25 -f src/embed.awk src/tasks.h > build/tasks.inc
	awk -v chunks=25 -f src/embed.awk src/queues.h > build/queues.inc
	sed -e '/^[[:space:]]*\/\//d' -e 's/^ *//' src/lists.h | awk -v chunks=25 -f src/embed.awk > build/lists.inc
	awk -v ir=1 -f src/embed.awk src/runtime.h src/strings.h src/bytes.h src/short_strings.h src/lists.h src/map_stats.h src/maps.h src/io.h src/streams.h src/benchmark.h > build/ir.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/native_profile.h").read_bytes(), 0, sep=",")' > build/native_profile.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/execution_trace.h").read_bytes(), 0, sep=",")' > build/execution_trace.inc
	awk -f src/embed.awk src/runtime.h > build/runtime.inc
	awk -f src/embed.awk src/table.h > build/table.inc
	awk -f src/embed.awk src/next_scalar.h > build/next_scalar.inc
	awk -f src/embed.awk src/character_slice.h > build/character_slice.inc
	awk -v chunks=32 -f src/embed.awk src/case_data.h src/text_case.h > build/text_case.inc
	awk -f src/embed.awk src/code_points.h > build/code_points.inc
	awk -v chunks=32 -f src/embed.awk src/string_ops.h > build/string_ops.inc
	awk -v chunks=25 -f src/embed.awk src/urls.h > build/urls.inc
	awk -v chunks=25 -f src/embed.awk src/media.h > build/media.inc
	awk -v chunks=25 -f src/embed.awk src/cookies.h > build/cookies.inc
	awk -v chunks=25 -f src/embed.awk src/mail.h > build/mail.inc
	awk -v chunks=25 -f src/embed.awk src/html.h > build/html.inc
	awk -v chunks=32 -f src/embed.awk src/regex.h > build/regex.inc
	awk -v chunks=32 -f src/embed.awk src/grapheme_data.h src/graphemes.h > build/graphemes.inc
	awk -f src/embed.awk src/priority.h > build/priority.inc
	awk -f src/embed.awk src/bits.h > build/bits.inc
	awk -f src/embed.awk src/decimal.h > build/decimal.inc
	awk -v chunks=25 -f src/embed.awk src/numeric.h > build/numeric.inc
	awk -f src/embed.awk src/random_at.h src/random.h > build/random.inc
	awk -f src/embed.awk src/timers.h > build/timers.inc
	awk -v chunks=32 -f src/embed.awk src/clocks.h > build/clocks.inc
	awk -v chunks=32 -f src/embed.awk src/zone_data.h src/zones.h > build/zones.inc
	awk -f src/embed.awk src/hmac_sha256.h > build/hmac_sha256.inc
	awk -f src/embed.awk src/password.h > build/password.inc
	awk -f src/embed.awk src/equal_constant_time.h > build/equal_constant_time.inc
	awk -f src/embed.awk src/sha256.h > build/sha256.inc
	awk -v chunks=32 -f src/embed.awk src/bases.h > build/bases.inc
	awk -v chunks=32 -f src/embed.awk src/raster.h > build/raster.inc
	awk -v chunks=32 -f src/embed.awk src/ip.h > build/ip.inc
	awk -f src/embed.awk src/fields.h > build/fields.inc
	awk -f src/embed.awk src/bytes.h > build/bytes.inc
	awk -f src/embed.awk src/short_strings.h > build/short_strings.inc
	awk -f src/embed.awk src/from_ints.h > build/from_ints.inc
	sed -e '/^[[:space:]]*\/\//d' -e 's/^ *//' src/strings.h | awk -v chunks=32 -f src/embed.awk > build/strings.inc
	awk -f src/embed.awk src/benchmark.h > build/benchmark.inc
	$(CC) $(CFLAGS) $(NATIVE_TARGET) -std=c17 src/arnie.c -o $@

DIST ?= build/dist
.PHONY: package
package: build/arnie
	python3 tools/package.py "$(DIST)"

# Finish the four-worker profile corpus before starting these serial test ranges.
.PHONY: test-recent test-middle test-older test-history
test: build/arnie build/independent
	sh tests/milestones/0.89.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.89.0.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/build_profiles.py build/arnie --manifest --corpus
	python3 -B tests/build_profiles.py build/bootstrap
	build/arnie fmt examples/runtime/profiles.arn --check
	build/arnie build examples/runtime/profiles.arn -o build/profiles --release
	build/profiles | cmp - tests/output/profiles.txt
	$(MAKE) -j4 test-recent test-middle test-older test-history

# Python closes jobserver descriptors before invoking the package and legacy submakes.
test-middle test-history: export MAKEFLAGS := $(filter-out -j% --jobserver%,$(MAKEFLAGS))

.PHONY: test-build-diagnostics
test-build-diagnostics: build/arnie
	sh tests/milestones/0.99.115.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.115.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/build_diagnostics.py build/arnie build/bootstrap
	build/arnie fmt examples/distribution/build_diagnostics.arn --check
	build/arnie build examples/distribution/build_diagnostics.arn -o build/diagnostic_app --json
	build/diagnostic_app | cmp - tests/output/build_diagnostics.txt
	build/bootstrap build examples/distribution/build_diagnostics.arn -o build/diagnostic_app --json
	build/diagnostic_app | cmp - tests/output/build_diagnostics.txt

test-recent: test-build-diagnostics
	sh tests/milestones/0.99.114.sh "$(CURDIR)/build/arnie"
	python3 -B tests/independent_json.py build/arnie build/bootstrap build/independent
	sh tests/milestones/0.99.113.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.113.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/strict_pool.py build/arnie
	python3 -B tests/strict_pool.py build/bootstrap
	build/arnie fmt examples/database/strict_pool.arn --check
	build/arnie run examples/database/strict_pool.arn | cmp - tests/output/strict_pool.txt
	build/bootstrap run examples/database/strict_pool.arn | cmp - tests/output/strict_pool.txt
	sh tests/milestones/0.99.112.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.112.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/from_ints.py build/arnie
	python3 -B tests/from_ints.py build/bootstrap
	build/arnie fmt examples/binary/octets.arn --check
	build/arnie run examples/binary/octets.arn | cmp - tests/output/octets.txt
	build/bootstrap run examples/binary/octets.arn | cmp - tests/output/octets.txt
	sh tests/milestones/0.99.111.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.111.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/bounded_append.py build/arnie
	python3 -B tests/bounded_append.py build/bootstrap
	build/arnie fmt examples/collections/fahrenheit.arn --check
	build/arnie run examples/collections/fahrenheit.arn | cmp - tests/output/fahrenheit.txt
	build/bootstrap run examples/collections/fahrenheit.arn | cmp - tests/output/fahrenheit.txt
	sh tests/milestones/0.99.110.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.110.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/entropy.py build/arnie
	python3 -B tests/entropy.py build/bootstrap
	build/arnie fmt examples/random/entropy.arn --check
	build/arnie run examples/random/entropy.arn | cmp - tests/output/entropy.txt
	build/bootstrap run examples/random/entropy.arn | cmp - tests/output/entropy.txt
	sh tests/milestones/0.99.109.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.109.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/stream_lookup.py build/arnie
	python3 -B tests/stream_lookup.py build/bootstrap
	build/arnie fmt examples/streams/cursors.arn --check
	build/arnie run examples/streams/cursors.arn | cmp - tests/output/cursors.txt
	build/bootstrap run examples/streams/cursors.arn | cmp - tests/output/cursors.txt
	sh tests/milestones/0.99.108.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.108.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/tcp_immediate.py build/arnie
	python3 -B tests/tcp_immediate.py build/bootstrap
	build/arnie fmt examples/network/check_peer.arn --check
	build/arnie run examples/network/check_peer.arn | cmp - tests/output/check_peer.txt
	build/bootstrap run examples/network/check_peer.arn | cmp - tests/output/check_peer.txt
	sh tests/milestones/0.99.107.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.107.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/literal_iteration.py build/arnie
	python3 -B tests/literal_iteration.py build/bootstrap
	build/arnie fmt examples/collections/platforms.arn --check
	build/arnie run examples/collections/platforms.arn | cmp - tests/output/platforms.txt
	build/bootstrap run examples/collections/platforms.arn | cmp - tests/output/platforms.txt
	sh tests/milestones/0.99.106.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.106.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/shared_fields.py build/arnie
	python3 -B tests/shared_fields.py build/bootstrap
	python3 -B tests/shared_fields_pair.py build/arnie
	python3 -B tests/shared_fields_pair.py build/bootstrap
	build/arnie fmt examples/tasks/timetable.arn --check
	build/arnie run examples/tasks/timetable.arn | cmp - tests/output/timetable.txt
	build/bootstrap run examples/tasks/timetable.arn | cmp - tests/output/timetable.txt
	sh tests/milestones/0.99.105.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.105.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/https_reuse.py build/arnie
	python3 -B tests/https_reuse.py build/bootstrap
	python3 -B tests/https_exit.py build/arnie
	python3 -B tests/https_exit.py build/bootstrap
	build/arnie fmt examples/network/reuse.arn --check
	build/arnie run examples/network/reuse.arn | cmp - tests/output/https_reuse.txt
	sh tests/milestones/0.99.104.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.104.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/stack_leaf.py build/arnie
	python3 -B tests/stack_leaf.py build/bootstrap
	python3 -B tests/task_branch.py build/arnie
	python3 -B tests/task_branch.py build/bootstrap
	build/arnie fmt examples/tasks/cost.arn --check
	build/arnie run examples/tasks/cost.arn | cmp - tests/output/task_cost.txt
	build/bootstrap run examples/tasks/cost.arn | cmp - tests/output/task_cost.txt
	sh tests/milestones/0.99.103.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.103.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/listener_burst.py build/arnie
	python3 -B tests/listener_burst.py build/bootstrap
	build/arnie fmt examples/network/backlog.arn --check
	build/arnie run examples/network/backlog.arn | cmp - tests/output/backlog.txt
	build/bootstrap run examples/network/backlog.arn | cmp - tests/output/backlog.txt
	sh tests/milestones/0.99.102.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.102.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/file_read.py build/arnie
	python3 -B tests/file_read.py build/bootstrap
	build/arnie fmt examples/streams/source_size.arn --check
	build/arnie run examples/streams/source_size.arn | cmp - tests/output/source_size.txt
	build/bootstrap run examples/streams/source_size.arn | cmp - tests/output/source_size.txt
	sh tests/milestones/0.99.101.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.101.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/sqlite_reset.py build/arnie
	python3 -B tests/sqlite_reset.py build/bootstrap
	build/arnie fmt examples/database/reservations.arn --check
	build/arnie run examples/database/reservations.arn | cmp - tests/output/reservations.txt
	build/bootstrap run examples/database/reservations.arn | cmp - tests/output/reservations.txt
	sh tests/milestones/0.99.100.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.100.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/character_slices.py build/arnie
	python3 -B tests/character_slices.py build/bootstrap
	build/arnie fmt examples/text/character_slices.arn --check
	build/arnie run examples/text/character_slices.arn | cmp - tests/output/character_slices.txt
	build/bootstrap run examples/text/character_slices.arn | cmp - tests/output/character_slices.txt
	sh tests/milestones/0.99.99.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.99.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/character_iteration.py build/arnie
	python3 -B tests/character_iteration.py build/bootstrap
	build/arnie fmt examples/text/initial.arn --check
	build/arnie run examples/text/initial.arn | cmp - tests/output/initial.txt
	build/bootstrap run examples/text/initial.arn | cmp - tests/output/initial.txt
	sh tests/milestones/0.99.98.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.98.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/constant_split.py build/arnie
	python3 -B tests/constant_split.py build/bootstrap
	build/arnie fmt examples/text/constant_split.arn --check
	build/arnie run examples/text/constant_split.arn | cmp - tests/output/constant_split.txt
	build/bootstrap run examples/text/constant_split.arn | cmp - tests/output/constant_split.txt
	sh tests/milestones/0.99.97.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.97.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/text_case.py build/arnie
	python3 -B tests/text_case.py build/bootstrap
	build/arnie fmt examples/text/case.arn --check
	build/arnie run examples/text/case.arn | cmp - tests/output/text_case.txt
	build/bootstrap run examples/text/case.arn | cmp - tests/output/text_case.txt
	sh tests/milestones/0.99.96.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.96.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/json_records.py build/arnie
	python3 -B tests/json_records.py build/bootstrap
	build/arnie fmt examples/json/reading.arn --check
	build/arnie run examples/json/reading.arn | cmp - tests/output/json_reading.txt
	build/bootstrap run examples/json/reading.arn | cmp - tests/output/json_reading.txt
	sh tests/milestones/0.99.95.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.95.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/append_calls.py build/arnie
	python3 -B tests/append_calls.py build/bootstrap
	build/arnie fmt examples/collections/route_copy.arn --check
	build/arnie run examples/collections/route_copy.arn | cmp - tests/output/route_copy.txt
	build/bootstrap run examples/collections/route_copy.arn | cmp - tests/output/route_copy.txt
	sh tests/milestones/0.99.94.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.94.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/small_allocations.py build/arnie
	python3 -B tests/small_allocations.py build/bootstrap
	build/arnie fmt examples/collections/gate_labels.arn --check
	build/arnie run examples/collections/gate_labels.arn | cmp - tests/output/gate_labels.txt
	build/bootstrap run examples/collections/gate_labels.arn | cmp - tests/output/gate_labels.txt
	sh tests/milestones/0.99.93.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.93.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/json_encoding.py build/arnie
	python3 -B tests/json_encoding.py build/bootstrap
	build/arnie fmt examples/json/json_label.arn --check
	build/arnie run examples/json/json_label.arn | cmp - tests/output/json_label.txt
	build/bootstrap run examples/json/json_label.arn | cmp - tests/output/json_label.txt
	sh tests/milestones/0.99.92.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.92.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/stream_writes.py build/arnie emit-c emit-ir
	python3 -B tests/stream_writes.py build/bootstrap emit-c
	build/arnie fmt examples/streams/seat_label.arn --check
	build/arnie run examples/streams/seat_label.arn | cmp - tests/output/seat_label.txt
	build/bootstrap run examples/streams/seat_label.arn | cmp - tests/output/seat_label.txt
	sh tests/milestones/0.99.91.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.91.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/output_fragments.py build/arnie
	python3 -B tests/output_fragments.py build/bootstrap
	build/arnie fmt examples/streams/gate.arn --check
	build/arnie run examples/streams/gate.arn | cmp - tests/output/gate.txt
	build/bootstrap run examples/streams/gate.arn | cmp - tests/output/gate.txt
	sh tests/milestones/0.99.90.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.90.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/buffered_readers.py build/arnie
	python3 -B tests/buffered_readers.py build/bootstrap
	build/arnie fmt examples/streams/station.arn --check
	build/arnie run examples/streams/station.arn | cmp - tests/output/station.txt
	build/bootstrap run examples/streams/station.arn | cmp - tests/output/station.txt
	sh tests/milestones/0.99.89.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.89.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/regex_first.py build/arnie
	python3 -B tests/regex_first.py build/bootstrap
	build/arnie fmt examples/text/first_gate.arn --check
	build/arnie run examples/text/first_gate.arn | cmp - tests/output/first_gate.txt
	build/bootstrap run examples/text/first_gate.arn | cmp - tests/output/first_gate.txt
	sh tests/milestones/0.99.88.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.88.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/search_from.py build/arnie
	python3 -B tests/search_from.py build/bootstrap
	python3 -B tests/search_from_pair.py build/arnie
	python3 -B tests/search_from_pair.py build/bootstrap
	build/arnie fmt examples/text/search_from.arn --check
	build/arnie run examples/text/search_from.arn | cmp - tests/output/search_from.txt
	build/bootstrap run examples/text/search_from.arn | cmp - tests/output/search_from.txt
	sh tests/milestones/0.99.87.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.87.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/substring.py build/arnie
	python3 -B tests/substring.py build/bootstrap
	build/arnie fmt examples/text/search_offsets.arn --check
	build/arnie run examples/text/search_offsets.arn | cmp - tests/output/search_offsets.txt
	build/bootstrap run examples/text/search_offsets.arn | cmp - tests/output/search_offsets.txt
	sh tests/milestones/0.99.86.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.86.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/integer_format.py build/arnie emit-c emit-ir
	python3 -B tests/integer_format.py build/bootstrap emit-c
	build/arnie fmt examples/text/stock_change.arn --check
	build/arnie run examples/text/stock_change.arn | cmp - tests/output/stock_change.txt
	build/bootstrap run examples/text/stock_change.arn | cmp - tests/output/stock_change.txt
	sh tests/milestones/0.99.85.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.85.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/short_strings.py build/arnie
	python3 -B tests/short_strings.py build/bootstrap
	build/arnie fmt examples/text/code_letters.arn --check
	build/arnie run examples/text/code_letters.arn | cmp - tests/output/code_letters.txt
	build/bootstrap run examples/text/code_letters.arn | cmp - tests/output/code_letters.txt
	sh tests/milestones/0.99.84.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.84.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/unchanged_text.py build/arnie
	python3 -B tests/unchanged_text.py build/bootstrap
	build/arnie fmt examples/text/ticket.arn --check
	build/arnie run examples/text/ticket.arn | cmp - tests/output/ticket.txt
	build/bootstrap run examples/text/ticket.arn | cmp - tests/output/ticket.txt
	sh tests/milestones/0.99.83.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.83.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/integer_shifts.py build/arnie
	python3 -B tests/integer_shifts.py build/bootstrap
	build/arnie fmt examples/binary/counter.arn --check
	build/arnie run examples/binary/counter.arn | cmp - tests/output/counter.txt
	build/bootstrap run examples/binary/counter.arn | cmp - tests/output/counter.txt
	sh tests/milestones/0.99.82.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.82.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/task_scheduling.py build/arnie
	python3 -B tests/task_scheduling.py build/bootstrap
	build/arnie fmt examples/tasks/orders.arn --check
	build/arnie run examples/tasks/orders.arn | cmp - tests/output/orders.txt
	build/bootstrap run examples/tasks/orders.arn | cmp - tests/output/orders.txt
	sh tests/milestones/0.99.81.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.81.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/shared_list_reads.py build/arnie
	python3 -B tests/shared_list_reads.py build/bootstrap
	build/arnie fmt examples/tasks/labels.arn --check
	build/arnie run examples/tasks/labels.arn | cmp - tests/output/labels.txt
	build/bootstrap run examples/tasks/labels.arn | cmp - tests/output/labels.txt
	sh tests/milestones/0.99.80.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.80.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/record_iteration.py build/arnie
	python3 -B tests/record_iteration.py build/bootstrap
	build/arnie fmt examples/collections/departures.arn --check
	build/arnie run examples/collections/departures.arn | cmp - tests/output/departures.txt
	build/bootstrap run examples/collections/departures.arn | cmp - tests/output/departures.txt
	sh tests/milestones/0.99.79.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.79.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/stream_cleanup.py build/arnie
	python3 -B tests/stream_cleanup.py build/bootstrap
	build/arnie fmt examples/streams/file_header.arn --check
	build/arnie run examples/streams/file_header.arn | cmp - tests/output/file_header.txt
	build/bootstrap run examples/streams/file_header.arn | cmp - tests/output/file_header.txt
	sh tests/milestones/0.99.78.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.78.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/adaptive_sort.py build/arnie
	python3 -B tests/adaptive_sort.py build/bootstrap
	build/arnie fmt examples/collections/parcels.arn --check
	build/arnie run examples/collections/parcels.arn | cmp - tests/output/parcels.txt
	build/bootstrap run examples/collections/parcels.arn | cmp - tests/output/parcels.txt
	sh tests/milestones/0.99.77.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.77.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/slice_iteration.py build/arnie
	python3 -B tests/slice_iteration.py build/bootstrap
	build/arnie fmt examples/collections/postcards.arn --check
	build/arnie run examples/collections/postcards.arn | cmp - tests/output/postcards.txt
	build/bootstrap run examples/collections/postcards.arn | cmp - tests/output/postcards.txt
	build/independent run examples/collections/postcards.arn | cmp - tests/output/postcards.txt
	sh tests/milestones/0.99.76.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.76.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/list_front.py build/arnie
	python3 -B tests/list_front.py build/bootstrap
	build/arnie fmt examples/collections/waiting_list.arn --check
	build/arnie run examples/collections/waiting_list.arn | cmp - tests/output/waiting_list.txt
	build/bootstrap run examples/collections/waiting_list.arn | cmp - tests/output/waiting_list.txt
	build/independent run examples/collections/waiting_list.arn | cmp - tests/output/waiting_list.txt
	sh tests/milestones/0.99.75.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.75.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/table_updates.py build/arnie
	python3 -B tests/table_updates.py build/bootstrap
	build/arnie fmt examples/collections/volunteers.arn --check
	build/arnie run examples/collections/volunteers.arn | cmp - tests/output/volunteers.txt
	build/bootstrap run examples/collections/volunteers.arn | cmp - tests/output/volunteers.txt
	sh tests/milestones/0.99.74.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.74.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/record_field_updates.py build/arnie
	python3 -B tests/record_field_updates.py build/bootstrap
	build/arnie fmt examples/collections/boarding.arn --check
	build/arnie run examples/collections/boarding.arn | cmp - tests/output/boarding.txt
	build/bootstrap run examples/collections/boarding.arn | cmp - tests/output/boarding.txt
	sh tests/milestones/0.99.73.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.73.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/nested_updates.py build/arnie
	python3 -B tests/nested_updates.py build/bootstrap
	build/arnie fmt examples/collections/reroute.arn --check
	build/arnie run examples/collections/reroute.arn | cmp - tests/output/reroute.txt
	build/bootstrap run examples/collections/reroute.arn | cmp - tests/output/reroute.txt
	sh tests/milestones/0.99.72.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.72.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/list_snapshots.py build/arnie
	python3 -B tests/list_snapshots.py build/bootstrap
	build/arnie fmt examples/collections/snapshots.arn --check
	build/arnie run examples/collections/snapshots.arn | cmp - tests/output/snapshots.txt
	build/bootstrap run examples/collections/snapshots.arn | cmp - tests/output/snapshots.txt
	build/independent run examples/collections/snapshots.arn | cmp - tests/output/snapshots.txt
	sh tests/milestones/0.99.71.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.71.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/pure_calls.py build/arnie
	python3 -B tests/pure_calls.py build/bootstrap
	build/arnie fmt examples/collections/powers.arn --check
	build/arnie run examples/collections/powers.arn | cmp - tests/output/powers.txt
	build/bootstrap run examples/collections/powers.arn | cmp - tests/output/powers.txt
	build/independent run examples/collections/powers.arn | cmp - tests/output/powers.txt
	sh tests/milestones/0.99.70.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.70.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/constant_tables.py build/arnie
	python3 -B tests/constant_tables.py build/bootstrap
	build/arnie fmt examples/collections/fares.arn --check
	build/arnie run examples/collections/fares.arn | cmp - tests/output/fares.txt
	build/bootstrap run examples/collections/fares.arn | cmp - tests/output/fares.txt
	sh tests/milestones/0.99.69.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.69.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/integer_sets.py build/arnie
	python3 -B tests/integer_sets.py build/bootstrap
	build/arnie fmt examples/collections/seats.arn --check
	build/arnie run examples/collections/seats.arn | cmp - tests/output/seats.txt
	build/bootstrap run examples/collections/seats.arn | cmp - tests/output/seats.txt
	sh tests/milestones/0.99.68.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.68.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/map_insert.py build/arnie --ir
	python3 -B tests/map_insert.py build/bootstrap
	build/arnie fmt examples/collections/rooms.arn --check
	build/arnie run examples/collections/rooms.arn | cmp - tests/output/rooms.txt
	build/bootstrap run examples/collections/rooms.arn | cmp - tests/output/rooms.txt
	build/independent run examples/collections/rooms.arn | cmp - tests/output/rooms.txt
	sh tests/milestones/0.99.67.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.67.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/list_build.py build/arnie
	python3 -B tests/list_build.py build/bootstrap
	build/arnie fmt examples/collections/roster.arn --check
	build/arnie run examples/collections/roster.arn | cmp - tests/output/roster.txt
	build/bootstrap run examples/collections/roster.arn | cmp - tests/output/roster.txt
	sh tests/milestones/0.99.66.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.66.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/scalar_cleanup.py build/arnie
	python3 -B tests/scalar_cleanup.py build/bootstrap
	build/arnie fmt examples/collections/readings.arn --check
	build/arnie run examples/collections/readings.arn | cmp - tests/output/readings.txt
	build/bootstrap run examples/collections/readings.arn | cmp - tests/output/readings.txt
	sh tests/milestones/0.99.65.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.65.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/append_ownership.py build/arnie
	python3 -B tests/append_ownership.py build/bootstrap
	build/arnie fmt examples/collections/round_trip.arn --check
	build/arnie run examples/collections/round_trip.arn | cmp - tests/output/round_trip.txt
	build/bootstrap run examples/collections/round_trip.arn | cmp - tests/output/round_trip.txt
	sh tests/milestones/0.99.64.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.64.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/small_lists.py build/arnie
	python3 -B tests/small_lists.py build/bootstrap
	build/arnie fmt examples/collections/short_list.arn --check
	build/arnie run examples/collections/short_list.arn | cmp - tests/output/short_list.txt
	build/bootstrap run examples/collections/short_list.arn | cmp - tests/output/short_list.txt
	sh tests/milestones/0.99.63.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.63.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/numeric_keys.py build/arnie
	python3 -B tests/numeric_keys.py build/bootstrap
	build/arnie fmt examples/collections/numeric_keys.arn --check
	build/arnie run examples/collections/numeric_keys.arn | cmp - tests/output/numeric_keys.txt
	build/bootstrap run examples/collections/numeric_keys.arn | cmp - tests/output/numeric_keys.txt
	sh tests/milestones/0.99.62.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.62.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/png.py build/arnie
	python3 -B tests/png.py build/bootstrap
	build/arnie fmt examples/binary/palette.arn --check
	build/arnie run examples/binary/palette.arn | cmp - tests/output/palette.txt
	build/bootstrap run examples/binary/palette.arn | cmp - tests/output/palette.txt
	sh tests/milestones/0.99.61.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.61.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/child_environments.py build/arnie
	python3 -B tests/child_environments.py build/bootstrap
	build/arnie fmt examples/processes/inherit.arn --check
	env -i PATH=/usr/bin:/bin ARNIE_SAMPLE=spring build/arnie run examples/processes/inherit.arn | cmp - tests/output/inherit.txt
	env -i PATH=/usr/bin:/bin ARNIE_SAMPLE=spring build/bootstrap run examples/processes/inherit.arn | cmp - tests/output/inherit.txt
	sh tests/milestones/0.99.60.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.60.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/partial_matches.py build/arnie
	python3 -B tests/partial_matches.py build/bootstrap
	build/arnie fmt examples/functions/platform.arn --check
	build/arnie run examples/functions/platform.arn | cmp - tests/output/platform.txt
	build/bootstrap run examples/functions/platform.arn | cmp - tests/output/platform.txt
	sh tests/milestones/0.99.59.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.59.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/record_updates.py build/arnie
	python3 -B tests/record_updates.py build/bootstrap
	build/arnie fmt examples/collections/booking.arn --check
	build/arnie run examples/collections/booking.arn | cmp - tests/output/booking.txt
	build/bootstrap run examples/collections/booking.arn | cmp - tests/output/booking.txt
	sh tests/milestones/0.99.58.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.58.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/structural_equality.py build/arnie
	python3 -B tests/structural_equality.py build/bootstrap
	build/arnie fmt examples/collections/trips.arn --check
	build/arnie run examples/collections/trips.arn | cmp - tests/output/trips.txt
	build/bootstrap run examples/collections/trips.arn | cmp - tests/output/trips.txt
	sh tests/milestones/0.99.57.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.57.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/integer_maps.py build/arnie
	python3 -B tests/integer_maps.py build/bootstrap
	build/arnie fmt examples/collections/stations.arn --check
	build/arnie run examples/collections/stations.arn | cmp - tests/output/stations.txt
	build/bootstrap run examples/collections/stations.arn | cmp - tests/output/stations.txt
	sh tests/milestones/0.99.56.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.56.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/string_order.py build/arnie
	python3 -B tests/string_order.py build/bootstrap
	build/arnie fmt examples/text/names.arn --check
	build/arnie run examples/text/names.arn | cmp - tests/output/names.txt
	build/bootstrap run examples/text/names.arn | cmp - tests/output/names.txt
	sh tests/milestones/0.99.55.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.55.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/from_code_points.py build/arnie
	python3 -B tests/from_code_points.py build/bootstrap
	build/arnie fmt examples/text/scalars.arn --check
	build/arnie run examples/text/scalars.arn | cmp - tests/output/scalars.txt
	build/bootstrap run examples/text/scalars.arn | cmp - tests/output/scalars.txt
	sh tests/milestones/0.99.54.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.54.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/float_math.py build/arnie
	python3 -B tests/float_math.py build/bootstrap
	build/arnie fmt examples/numeric/float_math.arn --check
	build/arnie run examples/numeric/float_math.arn | cmp - tests/output/float_math.txt
	build/bootstrap run examples/numeric/float_math.arn | cmp - tests/output/float_math.txt
	sh tests/milestones/0.99.53.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.53.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/float_bits.py build/arnie
	python3 -B tests/float_bits.py build/bootstrap
	build/arnie fmt examples/numeric/float_bits.arn --check
	build/arnie run examples/numeric/float_bits.arn | cmp - tests/output/float_bits.txt
	build/bootstrap run examples/numeric/float_bits.arn | cmp - tests/output/float_bits.txt
	sh tests/milestones/0.99.52.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.52.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/float_shortest.py build/arnie
	python3 -B tests/float_shortest.py build/bootstrap
	build/arnie fmt examples/numeric/shortest.arn --check
	build/arnie run examples/numeric/shortest.arn | cmp - tests/output/shortest.txt
	build/bootstrap run examples/numeric/shortest.arn | cmp - tests/output/shortest.txt
	sh tests/milestones/0.99.51.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.51.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/float_parse.py build/arnie
	python3 -B tests/float_parse.py build/bootstrap
	build/arnie fmt examples/numeric/reading.arn --check
	build/arnie run examples/numeric/reading.arn | cmp - tests/output/reading.txt
	build/bootstrap run examples/numeric/reading.arn | cmp - tests/output/reading.txt
	sh tests/milestones/0.99.50.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.50.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/record_reads.py build/arnie
	python3 -B tests/record_reads.py build/bootstrap
	build/arnie fmt examples/binary/read_frame.arn --check
	build/arnie run examples/binary/read_frame.arn | cmp - tests/output/read_frame.txt
	build/bootstrap run examples/binary/read_frame.arn | cmp - tests/output/read_frame.txt
	sh tests/milestones/0.99.49.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.49.sh "$(CURDIR)/build/bootstrap"
	python3 -B tests/owned_bytes.py build/arnie
	python3 -B tests/owned_bytes.py build/bootstrap
	build/arnie fmt examples/binary/header.arn --check
	build/arnie run examples/binary/header.arn | cmp - tests/output/header.txt
	build/bootstrap run examples/binary/header.arn | cmp - tests/output/header.txt
	sh tests/milestones/0.99.48.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.48.sh "$(CURDIR)/build/bootstrap"
	python3 tests/list_tail.py build/arnie
	python3 tests/list_tail.py build/bootstrap
	build/arnie fmt examples/collections/tail.arn --check
	build/arnie run examples/collections/tail.arn | cmp - tests/output/tail.txt
	build/bootstrap run examples/collections/tail.arn | cmp - tests/output/tail.txt
	sh tests/milestones/0.99.47.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.47.sh "$(CURDIR)/build/bootstrap"
	python3 tests/call_updates.py build/arnie
	python3 tests/call_updates.py build/bootstrap
	build/arnie fmt examples/collections/updates.arn --check
	build/arnie run examples/collections/updates.arn | cmp - tests/output/updates.txt
	build/bootstrap run examples/collections/updates.arn | cmp - tests/output/updates.txt
	sh tests/milestones/0.99.46.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.46.sh "$(CURDIR)/build/bootstrap"
	python3 tests/constant_lists.py build/arnie
	python3 tests/constant_lists.py build/bootstrap
	build/arnie fmt examples/collections/reuse.arn --check
	build/arnie run examples/collections/reuse.arn | cmp - tests/output/reuse.txt
	build/bootstrap run examples/collections/reuse.arn | cmp - tests/output/reuse.txt
	sh tests/milestones/0.99.45.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.45.sh "$(CURDIR)/build/bootstrap"
	python3 tests/large_literals.py build/arnie
	python3 tests/large_literals.py build/bootstrap
	build/arnie fmt examples/collections/literals.arn --check
	build/arnie run examples/collections/literals.arn | cmp - tests/output/literals.txt
	build/bootstrap run examples/collections/literals.arn | cmp - tests/output/literals.txt
	sh tests/milestones/0.99.44.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.44.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/time/utc.arn --check
	build/arnie run examples/time/utc.arn | cmp - tests/output/utc.txt
	build/bootstrap run examples/time/utc.arn | cmp - tests/output/utc.txt
	sh tests/milestones/0.99.43.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.43.sh "$(CURDIR)/build/bootstrap"
	python3 tests/root_tests.py build/arnie --manifest
	python3 tests/root_tests.py build/bootstrap
	build/arnie fmt examples/project_tests/main.arn --check
	build/arnie fmt examples/project_tests/double_test.arn --check
	build/arnie test examples/project_tests | cmp - tests/output/project_tests.txt
	build/bootstrap test examples/project_tests/double_test.arn | cmp - tests/output/project_tests.txt
	sh tests/milestones/0.99.42.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.42.sh "$(CURDIR)/build/bootstrap"
	python3 tests/interface_effects.py build/arnie
	python3 tests/interface_effects.py build/bootstrap
	build/arnie fmt examples/functions/pure_sinks.arn --check
	build/arnie run examples/functions/pure_sinks.arn | cmp - tests/output/pure_sinks.txt
	build/bootstrap run examples/functions/pure_sinks.arn | cmp - tests/output/pure_sinks.txt
	sh tests/milestones/0.99.41.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.41.sh "$(CURDIR)/build/bootstrap"
	python3 tests/true_loops.py build/arnie
	python3 tests/true_loops.py build/bootstrap
	build/arnie fmt examples/functions/true_loops.arn --check
	build/arnie run examples/functions/true_loops.arn | cmp - tests/output/true_loops.txt
	build/bootstrap run examples/functions/true_loops.arn | cmp - tests/output/true_loops.txt
	sh tests/milestones/0.99.40.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.40.sh "$(CURDIR)/build/bootstrap"
	python3 tests/compound_proofs.py build/arnie
	python3 tests/compound_proofs.py build/bootstrap
	build/arnie fmt examples/functions/compound_proofs.arn --check
	build/arnie run examples/functions/compound_proofs.arn | cmp - tests/output/compound_proofs.txt
	build/bootstrap run examples/functions/compound_proofs.arn | cmp - tests/output/compound_proofs.txt
	sh tests/milestones/0.99.39.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.39.sh "$(CURDIR)/build/bootstrap"
	python3 tests/builtin_calls.py build/arnie
	python3 tests/builtin_calls.py build/bootstrap
	build/arnie fmt examples/functions/builtin_calls.arn --check
	build/arnie run examples/functions/builtin_calls.arn | cmp - tests/output/builtin_calls.txt
	build/bootstrap run examples/functions/builtin_calls.arn | cmp - tests/output/builtin_calls.txt
	sh tests/milestones/0.99.38.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.38.sh "$(CURDIR)/build/bootstrap"
	python3 tests/recursion.py build/arnie
	python3 tests/recursion.py build/bootstrap
	build/arnie fmt examples/functions/recursion.arn --check
	build/arnie run examples/functions/recursion.arn | cmp - tests/output/recursion.txt
	build/bootstrap run examples/functions/recursion.arn | cmp - tests/output/recursion.txt
	sh tests/milestones/0.99.37.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.37.sh "$(CURDIR)/build/bootstrap"
	python3 tests/directory_reader.py build/arnie
	python3 tests/directory_reader.py build/bootstrap
	build/arnie fmt examples/streams/directory_reader.arn --check
	build/arnie run examples/streams/directory_reader.arn | cmp - tests/output/directory_reader.txt
	build/bootstrap run examples/streams/directory_reader.arn | cmp - tests/output/directory_reader.txt
	sh tests/milestones/0.99.36.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.36.sh "$(CURDIR)/build/bootstrap"
	python3 tests/runtime_locations.py build/arnie
	python3 tests/runtime_locations.py build/bootstrap
	build/arnie fmt examples/runtime_locations.arn --check
	build/arnie run examples/runtime_locations.arn | cmp - tests/output/runtime_locations.txt
	build/bootstrap run examples/runtime_locations.arn | cmp - tests/output/runtime_locations.txt
	sh tests/milestones/0.99.35.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.35.sh "$(CURDIR)/build/bootstrap"
	python3 tests/password.py build/arnie
	python3 tests/password.py build/bootstrap
	build/arnie fmt examples/binary/password.arn --check
	build/arnie run examples/binary/password.arn | cmp - tests/output/password.txt
	build/bootstrap run examples/binary/password.arn | cmp - tests/output/password.txt
	sh tests/milestones/0.99.34.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.34.sh "$(CURDIR)/build/bootstrap"
	python3 tests/equal_constant_time.py build/arnie
	python3 tests/equal_constant_time.py build/bootstrap
	build/arnie fmt examples/binary/equal_constant_time.arn --check
	build/arnie run examples/binary/equal_constant_time.arn | cmp - tests/output/equal_constant_time.txt
	build/bootstrap run examples/binary/equal_constant_time.arn | cmp - tests/output/equal_constant_time.txt
	sh tests/milestones/0.99.33.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.33.sh "$(CURDIR)/build/bootstrap"
	python3 tests/hmac_sha256.py build/arnie
	python3 tests/hmac_sha256.py build/bootstrap
	build/arnie fmt examples/binary/hmac_sha256.arn --check
	build/arnie run examples/binary/hmac_sha256.arn | cmp - tests/output/hmac_sha256.txt
	build/bootstrap run examples/binary/hmac_sha256.arn | cmp - tests/output/hmac_sha256.txt
	sh tests/milestones/0.99.32.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.32.sh "$(CURDIR)/build/bootstrap"
	python3 tests/sha256.py build/arnie
	python3 tests/sha256.py build/bootstrap
	build/arnie fmt examples/binary/sha256.arn --check
	build/arnie run examples/binary/sha256.arn | cmp - tests/output/sha256.txt
	build/bootstrap run examples/binary/sha256.arn | cmp - tests/output/sha256.txt
	sh tests/milestones/0.99.31.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.31.sh "$(CURDIR)/build/bootstrap"
	python3 tests/http_parallel.py build/arnie
	python3 tests/http_parallel.py build/bootstrap
	build/arnie fmt examples/network/parallel_server.arn --check
	build/arnie run examples/network/parallel_server.arn | cmp - tests/output/parallel_server.txt
	build/bootstrap run examples/network/parallel_server.arn | cmp - tests/output/parallel_server.txt
	sh tests/milestones/0.99.30.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.30.sh "$(CURDIR)/build/bootstrap"
	python3 tests/handler_traps.py build/arnie
	python3 tests/handler_traps.py build/bootstrap
	build/arnie fmt examples/network/handler_traps.arn --check
	build/arnie run examples/network/handler_traps.arn | cmp - tests/output/handler_traps.txt
	build/bootstrap run examples/network/handler_traps.arn | cmp - tests/output/handler_traps.txt
	sh tests/milestones/0.99.29.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.29.sh "$(CURDIR)/build/bootstrap"
	python3 tests/http_limits.py build/arnie
	python3 tests/http_limits.py build/bootstrap
	build/arnie fmt examples/network/body_limits.arn --check
	build/arnie run examples/network/body_limits.arn | cmp - tests/output/body_limits.txt
	build/bootstrap run examples/network/body_limits.arn | cmp - tests/output/body_limits.txt
	sh tests/milestones/0.99.28.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.28.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/network/http_errors.arn --check
	build/arnie run examples/network/http_errors.arn | cmp - tests/output/http_errors.txt
	build/bootstrap run examples/network/http_errors.arn | cmp - tests/output/http_errors.txt
	sh tests/milestones/0.99.27.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.27.sh "$(CURDIR)/build/bootstrap"
	python3 tests/listener.py build/arnie
	python3 tests/listener.py build/bootstrap
	build/arnie fmt examples/network/listener.arn --check
	build/arnie run examples/network/listener.arn | cmp - tests/output/listener.txt
	build/bootstrap run examples/network/listener.arn | cmp - tests/output/listener.txt
	sh tests/milestones/0.99.26.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.26.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/network/header_values.arn --check
	build/arnie run examples/network/header_values.arn | cmp - tests/output/header_values.txt
	build/bootstrap run examples/network/header_values.arn | cmp - tests/output/header_values.txt
	sh tests/milestones/0.99.25.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.25.sh "$(CURDIR)/build/bootstrap"
	python3 tests/process_input.py build/arnie
	python3 tests/process_input.py build/bootstrap
	build/arnie fmt examples/processes/input.arn --check
	build/arnie run examples/processes/input.arn | cmp - tests/output/process_input.txt
	build/bootstrap run examples/processes/input.arn | cmp - tests/output/process_input.txt
	sh tests/milestones/0.99.24.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.24.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/database/sql_values.arn --check
	build/arnie run examples/database/sql_values.arn | cmp - tests/output/sql_values.txt
	build/bootstrap run examples/database/sql_values.arn | cmp - tests/output/sql_values.txt
	sh tests/milestones/0.99.23.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.23.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/database/constraints.arn --check
	build/arnie run examples/database/constraints.arn | cmp - tests/output/constraints.txt
	build/bootstrap run examples/database/constraints.arn | cmp - tests/output/constraints.txt
	sh tests/milestones/0.99.22.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.22.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/database/policies.arn --check
	build/arnie run examples/database/policies.arn | cmp - tests/output/policies.txt
	build/bootstrap run examples/database/policies.arn | cmp - tests/output/policies.txt
	sh tests/milestones/0.99.21.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.21.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/database/identifiers.arn --check
	build/arnie run examples/database/identifiers.arn | cmp - tests/output/identifiers.txt
	build/bootstrap run examples/database/identifiers.arn | cmp - tests/output/identifiers.txt
	sh tests/milestones/0.99.20.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.20.sh "$(CURDIR)/build/bootstrap"
	python3 tests/live_streams.py build/arnie
	python3 tests/live_streams.py build/bootstrap
	build/arnie fmt examples/streams/live.arn --check
	build/arnie run examples/streams/live.arn | cmp - tests/output/live.txt
	build/bootstrap run examples/streams/live.arn | cmp - tests/output/live.txt
	sh tests/milestones/0.99.19.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.19.sh "$(CURDIR)/build/bootstrap"
	python3 tests/map_lists.py build/arnie
	python3 tests/map_lists.py build/bootstrap
	build/arnie fmt examples/collections/rounds.arn --check
	build/arnie run examples/collections/rounds.arn | cmp - tests/output/rounds.txt
	build/bootstrap run examples/collections/rounds.arn | cmp - tests/output/rounds.txt
	sh tests/milestones/0.99.18.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.18.sh "$(CURDIR)/build/bootstrap"
	python3 tests/task_traps.py build/arnie
	python3 tests/task_traps.py build/bootstrap
	build/arnie fmt examples/tasks/invariants.arn --check
	build/arnie run examples/tasks/invariants.arn | cmp - tests/output/task_invariants.txt
	build/bootstrap run examples/tasks/invariants.arn | cmp - tests/output/task_invariants.txt
	sh tests/milestones/0.99.17.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.17.sh "$(CURDIR)/build/bootstrap"
	python3 tests/task_stack.py build/arnie
	python3 tests/task_stack.py build/bootstrap
	build/arnie fmt examples/tasks/recursion.arn --check
	build/arnie run examples/tasks/recursion.arn | cmp - tests/output/task_recursion.txt
	build/bootstrap run examples/tasks/recursion.arn | cmp - tests/output/task_recursion.txt
	sh tests/milestones/0.99.16.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.16.sh "$(CURDIR)/build/bootstrap"
	python3 tests/task_projections.py build/arnie
	python3 tests/task_projections.py build/bootstrap
	build/arnie fmt examples/tasks/extend.arn --check
	build/arnie run examples/tasks/extend.arn | cmp - tests/output/extend.txt
	build/bootstrap run examples/tasks/extend.arn | cmp - tests/output/extend.txt
	sh tests/milestones/0.99.15.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.15.sh "$(CURDIR)/build/bootstrap"
	python3 tests/map_replace.py build/arnie
	python3 tests/map_replace.py build/bootstrap
	build/arnie fmt examples/collections/scores.arn --check
	build/arnie run examples/collections/scores.arn | cmp - tests/output/scores.txt
	build/bootstrap run examples/collections/scores.arn | cmp - tests/output/scores.txt
	sh tests/milestones/0.99.14.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.14.sh "$(CURDIR)/build/bootstrap"
	python3 tests/list_put.py build/arnie
	python3 tests/list_put.py build/bootstrap
	build/arnie fmt examples/collections/replace.arn --check
	build/arnie run examples/collections/replace.arn | cmp - tests/output/list_put.txt
	build/bootstrap run examples/collections/replace.arn | cmp - tests/output/list_put.txt
	sh tests/milestones/0.99.13.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.13.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/binary/masks.arn --check
	build/arnie run examples/binary/masks.arn | cmp - tests/output/masks.txt
	build/bootstrap run examples/binary/masks.arn | cmp - tests/output/masks.txt
	sh tests/milestones/0.99.12.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.12.sh "$(CURDIR)/build/bootstrap"
	python3 tests/traps.py build/arnie
	python3 tests/traps.py build/bootstrap
	build/arnie fmt examples/functions/trap.arn --check
	build/arnie run examples/functions/trap.arn | cmp - tests/output/trap.txt
	build/bootstrap run examples/functions/trap.arn | cmp - tests/output/trap.txt
	sh tests/milestones/0.99.11.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.11.sh "$(CURDIR)/build/bootstrap"
	python3 tests/error_match.py build/arnie
	python3 tests/error_match.py build/bootstrap
	build/arnie fmt examples/processes/errors.arn --check
	build/arnie run examples/processes/errors.arn | cmp - tests/output/error_match.txt
	build/bootstrap run examples/processes/errors.arn | cmp - tests/output/error_match.txt
	sh tests/milestones/0.99.10.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.10.sh "$(CURDIR)/build/bootstrap"
	python3 tests/forward.py build/arnie
	python3 tests/forward.py build/bootstrap
	build/arnie fmt examples/functions/forward.arn --check
	build/arnie run examples/functions/forward.arn | cmp - tests/output/forward.txt
	build/bootstrap run examples/functions/forward.arn | cmp - tests/output/forward.txt
	sh tests/milestones/0.99.9.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.9.sh "$(CURDIR)/build/bootstrap"
	python3 tests/assert_guards.py build/arnie
	python3 tests/assert_guards.py build/bootstrap
	build/arnie fmt examples/paths/guard.arn --check
	build/arnie test examples/paths/guard.arn
	build/bootstrap test examples/paths/guard.arn
	build/arnie run examples/paths/guard.arn | cmp - tests/output/guard.txt
	build/bootstrap run examples/paths/guard.arn | cmp - tests/output/guard.txt
	sh tests/milestones/0.99.8.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.8.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/streams/escape.arn --check
	build/arnie run examples/streams/escape.arn | cmp - tests/output/escape.txt
	build/bootstrap run examples/streams/escape.arn | cmp - tests/output/escape.txt
	sh tests/milestones/0.99.7.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.7.sh "$(CURDIR)/build/bootstrap"
	python3 tests/constants.py build/arnie
	python3 tests/constants.py build/bootstrap
	build/arnie fmt examples/functions/constants.arn --check
	build/arnie run examples/functions/constants.arn | cmp - tests/output/constants.txt
	build/bootstrap run examples/functions/constants.arn | cmp - tests/output/constants.txt
	sh tests/milestones/0.99.6.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.6.sh "$(CURDIR)/build/bootstrap"
	python3 tests/explicit_exit.py build/arnie
	python3 tests/explicit_exit.py build/bootstrap
	build/arnie fmt examples/cli/exit.arn --check
	build/arnie run examples/cli/exit.arn | cmp - tests/output/exit.txt
	build/bootstrap run examples/cli/exit.arn | cmp - tests/output/exit.txt
	sh tests/milestones/0.99.5.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.5.sh "$(CURDIR)/build/bootstrap"
	python3 tests/multiline.py build/arnie
	python3 tests/multiline.py build/bootstrap
	build/arnie fmt examples/functions/multiline.arn --check
	build/arnie run examples/functions/multiline.arn | cmp - tests/output/multiline.txt
	build/bootstrap run examples/functions/multiline.arn | cmp - tests/output/multiline.txt
	sh tests/milestones/0.99.4.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.4.sh "$(CURDIR)/build/bootstrap"
	python3 tests/format_nested.py build/arnie
	python3 tests/format_nested.py build/bootstrap
	build/arnie fmt examples/nested/OUTER/lib.arn --check
	build/arnie run examples/nested/main.arn | cmp - tests/output/nested.txt
	build/bootstrap run examples/nested/main.arn | cmp - tests/output/nested.txt
	sh tests/milestones/0.99.3.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.3.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/network/restart.arn --check
	build/arnie run examples/network/restart.arn | cmp - tests/output/restart.txt
	build/bootstrap run examples/network/restart.arn | cmp - tests/output/restart.txt
	sh tests/milestones/0.99.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.2.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.99.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.1.sh "$(CURDIR)/build/bootstrap"
	sh tests/loop_discards.sh "$(CURDIR)/build/arnie"
	sh tests/loop_discards.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/collections/discards.arn --check
	build/arnie run examples/collections/discards.arn | cmp - tests/output/discards.txt
	sh tests/milestones/0.99.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.99.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.99.0.sh "$(CURDIR)/build/independent"
	build/arnie fmt examples/distribution/recovery.arn --check
	build/arnie run examples/distribution/recovery.arn | cmp - tests/output/package_recovery.txt
	sh tests/milestones/0.98.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.98.0.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/distribution/candidate.arn --check
	build/arnie run examples/distribution/candidate.arn | cmp - tests/output/candidate.txt
	sh tests/milestones/0.97.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.97.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.96.0.sh "$(CURDIR)/build/arnie"
	python3 tests/provenance.py build/bootstrap
	build/arnie fmt examples/distribution/release_report.arn --check
	build/arnie run examples/distribution/release_report.arn | cmp - tests/output/release_report.txt

test-middle:
	sh tests/milestones/0.95.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.95.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/composition.py build/arnie
	python3 tests/composition.py build/bootstrap
	build/arnie fmt examples/binary/composition.arn --check
	build/arnie run examples/binary/composition.arn | cmp - tests/output/composition.txt
	sh tests/milestones/0.95.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.95.1.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/binary/png.arn --check
	build/arnie run examples/binary/png.arn | cmp - tests/output/png.txt
	sh tests/milestones/0.95.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.95.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/distribution.py
	build/arnie fmt examples/distribution/hello.arn --check
	build/arnie run examples/distribution/hello.arn | cmp - tests/output/distribution.txt
	sh tests/milestones/0.94.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.94.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/raster.py build/arnie
	python3 tests/raster.py build/bootstrap
	sh tests/milestones/0.94.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.94.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/cookies.py build/arnie
	python3 tests/cookies.py build/bootstrap
	sh tests/milestones/0.94.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.94.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/migration.py build/arnie
	python3 tests/migration.py build/bootstrap
	build/arnie fmt examples/migration.arn --check
	build/arnie run examples/migration.arn | cmp - tests/output/migration.txt
	sh tests/milestones/0.93.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.93.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/mail.py build/arnie
	python3 tests/mail.py build/bootstrap
	sh tests/milestones/0.93.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.93.1.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.93.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.93.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/compat.py build/arnie
	python3 tests/compat.py build/bootstrap
	build/arnie fmt examples/compat/next.arn --check
	build/arnie run examples/compat/next.arn | cmp - tests/output/next.txt
	build/arnie compat examples/context.arn examples/compat/next.arn | cmp - tests/output/compat.txt
	sh tests/milestones/0.92.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.92.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/media.py build/arnie
	python3 tests/media.py build/bootstrap
	sh tests/milestones/0.92.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.92.1.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.92.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.92.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/bench_allocations.py build/arnie bench bench-ir
	python3 tests/bench_allocations.py build/bootstrap bench
	build/arnie fmt examples/reference.arn --check
	build/arnie run examples/reference.arn | cmp - tests/output/reference.txt
	build/bootstrap run examples/reference.arn | cmp - tests/output/reference.txt
	sh tests/milestones/0.91.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.91.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/fixtures.py build/arnie
	python3 tests/fixtures.py build/bootstrap
	build/arnie fmt examples/paths/fixtures.arn --check
	build/arnie test examples/paths/fixtures.arn | cmp - tests/output/fixtures.txt
	build/bootstrap test examples/paths/fixtures.arn | cmp - tests/output/fixtures.txt

	sh tests/milestones/0.91.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.91.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/path_patterns.py build/arnie
	python3 tests/path_patterns.py build/bootstrap

	build/arnie fmt examples/paths/glob.arn --check
	build/arnie run examples/paths/glob.arn | cmp - tests/output/glob.txt
	build/bootstrap run examples/paths/glob.arn | cmp - tests/output/glob.txt

	sh tests/milestones/0.91.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.91.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/reliability.py build/arnie
	python3 tests/reliability.py build/bootstrap
	build/arnie fmt examples/network/reliability.arn --check
	build/arnie run examples/network/reliability.arn | cmp - tests/output/reliability.txt
	build/bootstrap run examples/network/reliability.arn | cmp - tests/output/reliability.txt

	sh tests/milestones/0.90.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.90.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/priority.py build/arnie
	python3 tests/priority.py build/bootstrap
	build/arnie fmt examples/collections/priority.arn --check
	build/arnie run examples/collections/priority.arn | cmp - tests/output/priority.txt
	build/bootstrap run examples/collections/priority.arn | cmp - tests/output/priority.txt

	sh tests/milestones/0.90.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.90.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/bits.py build/arnie
	python3 tests/bits.py build/bootstrap
	build/arnie fmt examples/binary/bits.arn --check
	build/arnie run examples/binary/bits.arn | cmp - tests/output/bits.txt
	build/bootstrap run examples/binary/bits.arn | cmp - tests/output/bits.txt
	python3 tests/directory_limits.py build/arnie
	python3 tests/directory_limits.py build/bootstrap
	sh tests/milestones/0.90.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.90.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/module_scale.py build/arnie
	python3 tests/module_scale.py build/bootstrap

	sh tests/milestones/0.89.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.89.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/table.py build/arnie
	python3 tests/table.py build/bootstrap
	build/arnie fmt examples/text/table.arn --check
	build/arnie run examples/text/table.arn | cmp - tests/output/table.txt
	build/bootstrap run examples/text/table.arn | cmp - tests/output/table.txt
	sh tests/milestones/0.89.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.89.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/quote.py build/arnie --ir
	python3 tests/quote.py build/bootstrap
	build/arnie fmt examples/text/quote.arn --check
	build/arnie run examples/text/quote.arn | cmp - tests/output/quote.txt
	sh tests/milestones/0.88.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.88.2.sh "$(CURDIR)/build/bootstrap"
	build/arnie fmt examples/text/matches.arn --check
	build/arnie run examples/text/matches.arn | cmp - tests/output/matches.txt
	sh tests/milestones/0.88.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.88.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/read_scalar.py build/arnie
	python3 tests/read_scalar.py build/bootstrap
	build/arnie fmt examples/binary/scalar.arn --check
	build/arnie run examples/binary/scalar.arn | cmp - tests/output/scalar.txt
	sh tests/milestones/0.88.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.88.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/runtime_abi.sh build/arnie
	sh tests/runtime_abi.sh build/bootstrap
	build/arnie fmt examples/runtime/contract.arn --check
	build/arnie run examples/runtime/contract.arn | cmp - tests/output/runtime.txt
	sh tests/milestones/0.87.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.87.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/byte_search.py build/arnie
	python3 tests/byte_search.py build/bootstrap
	build/arnie fmt examples/binary/search.arn --check
	build/arnie run examples/binary/search.arn | cmp - tests/output/byte_search.txt
	sh tests/milestones/0.87.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.87.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/string_cuts.py build/arnie
	python3 tests/string_cuts.py build/bootstrap
	build/arnie fmt examples/text/cuts.arn --check
	build/arnie run examples/text/cuts.arn | cmp - tests/output/cuts.txt
	sh tests/milestones/0.87.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.87.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/native_bindings.py build/arnie
	python3 tests/native_bindings.py build/bootstrap
	build/arnie fmt examples/native/bindings.arn --check
	build/arnie run examples/native/bindings.arn | cmp - tests/output/native_bindings.txt
	sh tests/milestones/0.86.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.86.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/string_fields.py build/arnie
	python3 tests/string_fields.py build/bootstrap
	build/arnie fmt examples/text/fields.arn --check
	build/arnie run examples/text/fields.arn | cmp - tests/output/fields.txt
	sh tests/milestones/0.86.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.86.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/integer_bases.py build/arnie
	python3 tests/integer_bases.py build/bootstrap
	build/arnie fmt examples/numeric/bases.arn --check
	build/arnie run examples/numeric/bases.arn | cmp - tests/output/integer_bases.txt
	sh tests/milestones/0.86.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.86.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.86.0.sh "$(CURDIR)/build/independent"
	python3 tests/deployment.py build/arnie
	build/arnie fmt examples/deployment/main.arn --check
	build/arnie run examples/deployment/main.arn | cmp - tests/output/deployment.txt
	sh tests/milestones/0.85.2.sh "$(CURDIR)/build/arnie"
	python3 tests/assets.py build/arnie
	sh tests/milestones/0.85.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/assets.py build/bootstrap --bootstrap
	sh tests/milestones/0.85.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.85.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/xml_tokens.py build/arnie
	python3 tests/xml_tokens.py build/bootstrap
	build/arnie run examples/xml/read.arn | cmp - tests/output/xml.txt
	build/bootstrap run examples/xml/read.arn | cmp - tests/output/xml.txt
	sh tests/milestones/0.85.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.85.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/cache_ownership.py build/arnie
	python3 tests/cache_ownership.py build/bootstrap
	sh tests/milestones/0.84.2.sh "$(CURDIR)/build/arnie"
	python3 tests/handler.py build/arnie
	sh tests/milestones/0.84.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/handler.py build/bootstrap
	sh tests/milestones/0.84.1.sh "$(CURDIR)/build/arnie"
	python3 tests/multipart.py build/arnie
	sh tests/milestones/0.84.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/multipart.py build/bootstrap
	sh tests/milestones/0.84.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.84.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/execution_trace.py build/arnie
	python3 tests/execution_trace.py build/bootstrap
	sh tests/milestones/0.83.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.83.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/outbound.py build/arnie
	python3 tests/outbound.py build/bootstrap
	sh tests/milestones/0.83.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.83.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/http_requests.py build/arnie
	python3 tests/http_requests.py build/bootstrap
	sh tests/milestones/0.83.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.83.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/profiling.py build/arnie
	python3 tests/profiling.py build/bootstrap
	sh tests/milestones/0.82.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.82.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/forms.py build/arnie
	python3 tests/forms.py build/bootstrap
	sh tests/milestones/0.82.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.82.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/ip.py build/arnie
	python3 tests/ip.py build/bootstrap
	sh tests/milestones/0.82.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.82.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/deterministic.py build/arnie
	python3 tests/deterministic.py build/bootstrap
	sh tests/milestones/0.81.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.81.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/json_stream.py build/arnie
	python3 tests/json_stream.py build/bootstrap
	sh tests/milestones/0.81.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.81.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/varints.py build/arnie
	python3 tests/varints.py build/bootstrap
	sh tests/milestones/0.81.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.81.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/coverage.py build/arnie
	python3 tests/coverage.py build/bootstrap
	sh tests/milestones/0.80.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.80.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/timers.py build/arnie
	python3 tests/timers.py build/bootstrap
	sh tests/milestones/0.80.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.80.1.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.80.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.80.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/properties.py build/arnie
	python3 tests/properties.py build/bootstrap
	sh tests/milestones/0.79.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.79.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/process_deadlines.py build/arnie
	python3 tests/process_deadlines.py build/bootstrap
	sh tests/milestones/0.79.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.79.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/temporary.py build/arnie
	python3 tests/temporary.py build/bootstrap
	sh tests/milestones/0.79.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.79.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/vet.py build/arnie
	python3 tests/vet.py build/bootstrap
	sh tests/milestones/0.78.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.78.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/environment.py build/arnie
	python3 tests/environment.py build/bootstrap
	sh tests/milestones/0.78.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.78.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/walk.py build/arnie
	python3 tests/walk.py build/bootstrap
	sh tests/milestones/0.78.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.78.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.77.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.77.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/paths.py build/arnie
	python3 tests/paths.py build/bootstrap
	sh tests/milestones/0.77.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.77.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.77.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.77.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/exact.py build/arnie
	python3 tests/exact.py build/bootstrap
	python3 tests/navigation.py build/arnie
	python3 tests/navigation.py build/bootstrap

test-older:
	sh tests/milestones/0.76.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.76.2.sh "$(CURDIR)/build/bootstrap"
	python3 tests/lines.py build/arnie
	python3 tests/lines.py build/bootstrap
	sh tests/milestones/0.76.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.76.1.sh "$(CURDIR)/build/bootstrap"
	python3 tests/affixes.py build/arnie
	python3 tests/affixes.py build/bootstrap
	sh tests/milestones/0.76.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.76.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/editor.py build/arnie
	python3 tests/editor.py build/bootstrap
	sh tests/doc.sh "$(CURDIR)/build/arnie"
	sh tests/doc.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.75.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.75.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.74.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.74.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/vendor.py build/arnie --manifest
	python3 tests/vendor.py build/bootstrap
	build/arnie fmt examples/vendored/main.arn --check
	build/arnie run examples/vendored | cmp - tests/output/vendored.txt
	sh tests/milestones/0.73.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.73.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/locks.py build/arnie
	python3 tests/locks.py build/bootstrap
	build/arnie fmt examples/locked/main.arn --check
	build/arnie run examples/locked | cmp - tests/output/locked.txt
	sh tests/milestones/0.72.0.sh "$(CURDIR)/build/arnie" --manifest
	sh tests/milestones/0.72.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/version_example.sh build/arnie
	sh tests/version_cycles.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.71.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.71.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/module_layout.sh "$(CURDIR)/build/arnie" --manifest
	sh tests/module_layout.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.70.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.70.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.69.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.69.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/sql_pool.py build/arnie
	python3 tests/sql_pool.py build/bootstrap
	sh tests/milestones/0.68.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.68.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/sqlite_adapter.py build/arnie --manifest
	python3 tests/sqlite_adapter.py build/bootstrap
	sh tests/milestones/0.67.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.67.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/html_templates.py build/arnie
	python3 tests/html_templates.py build/bootstrap
	sh tests/milestones/0.65.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.65.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/tls.py build/arnie
	python3 tests/tls.py build/bootstrap
	sh tests/milestones/0.64.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.64.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/http_server.py build/arnie
	python3 tests/http_server.py build/bootstrap
	sh tests/milestones/0.63.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.63.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/http_client.py build/arnie
	python3 tests/http_client.py build/bootstrap
	sh tests/milestones/0.62.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.62.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.66.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.66.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/routes.py build/arnie
	python3 tests/routes.py build/bootstrap
	python3 tests/urls.py build/arnie
	python3 tests/urls.py build/bootstrap
	sh tests/milestones/0.61.0.sh "$(CURDIR)/build/arnie"
	python3 tests/tcp.py build/arnie
	sh tests/milestones/0.61.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/tcp.py build/bootstrap
	sh tests/milestones/0.60.0.sh "$(CURDIR)/build/arnie"
	python3 tests/task_trace.py build/arnie
	sh tests/milestones/0.60.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/task_trace.py build/bootstrap
	sh tests/milestones/0.59.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.59.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/sharing.py build/arnie
	python3 tests/sharing.py build/bootstrap
	sh tests/milestones/0.58.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.58.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/queues.py build/arnie
	python3 tests/queues.py build/bootstrap
	sh tests/milestones/0.57.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.57.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/workers.py build/arnie
	python3 tests/workers.py build/bootstrap
	sh tests/milestones/0.56.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.56.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/cancellation.py build/arnie
	python3 tests/cancellation.py build/bootstrap
	sh tests/milestones/0.55.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.55.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/tasks.py build/arnie
	python3 tests/tasks.py build/bootstrap
	sh tests/milestones/0.53.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.53.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.54.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.54.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/resources.py build/arnie
	python3 tests/resources.py build/bootstrap
	python3 tests/archives.py build/arnie
	python3 tests/archives.py build/bootstrap
	sh tests/milestones/0.52.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.52.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/compression.py build/arnie --manifest
	python3 tests/compression.py build/bootstrap
	sh tests/milestones/0.51.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.51.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/toml.py build/arnie
	python3 tests/toml.py build/bootstrap
	sh tests/milestones/0.50.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.50.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/csv_records.py build/arnie
	python3 tests/csv_records.py build/bootstrap
	sh tests/milestones/0.49.0.sh "$(CURDIR)/build/arnie"
	python3 tests/typed_json.py build/arnie
	sh tests/milestones/0.49.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/typed_json.py build/bootstrap
	sh tests/milestones/0.48.0.sh "$(CURDIR)/build/arnie"
	python3 tests/json_values.py build/arnie
	sh tests/milestones/0.48.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/json_values.py build/bootstrap
	sh tests/milestones/0.47.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.47.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/logging.py build/arnie
	python3 tests/logging.py build/bootstrap
	sh tests/milestones/0.46.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.46.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/options.py build/arnie
	python3 tests/options.py build/bootstrap
	sh tests/milestones/0.45.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.45.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/processes.py build/arnie
	python3 tests/processes.py build/bootstrap
	sh tests/milestones/0.44.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.44.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/stream_progress.py build/arnie
	python3 tests/stream_progress.py build/bootstrap
	python3 tests/filesystem.py build/arnie
	python3 tests/filesystem.py build/bootstrap
	sh tests/milestones/0.43.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.43.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.42.0.sh "$(CURDIR)/build/arnie"
	python3 tests/draws.py build/arnie
	sh tests/milestones/0.42.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/draws.py build/bootstrap
	sh tests/milestones/0.41.0.sh "$(CURDIR)/build/arnie"
	python3 tests/zones.py build/arnie
	sh tests/milestones/0.41.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/zones.py build/bootstrap
	sh tests/milestones/0.40.0.sh "$(CURDIR)/build/arnie"
	python3 tests/clocks.py build/arnie
	sh tests/milestones/0.40.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/clocks.py build/bootstrap
	sh tests/milestones/0.39.0.sh "$(CURDIR)/build/arnie"
	python3 tests/bases.py build/arnie
	sh tests/milestones/0.39.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/bases.py build/bootstrap
	sh tests/milestones/0.38.0.sh "$(CURDIR)/build/arnie"
	python3 tests/fields.py build/arnie
	sh tests/milestones/0.38.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/fields.py build/bootstrap
	sh tests/milestones/0.37.0.sh "$(CURDIR)/build/arnie"
	python3 tests/regex.py build/arnie
	sh tests/milestones/0.37.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/regex.py build/bootstrap
	sh tests/milestones/0.36.0.sh "$(CURDIR)/build/arnie"
	python3 tests/string_ops.py build/arnie
	sh tests/milestones/0.36.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/string_ops.py build/bootstrap
	sh tests/milestones/0.35.0.sh "$(CURDIR)/build/arnie"
	python3 tests/code_points.py build/arnie
	python3 tests/graphemes.py build/arnie
	sh tests/milestones/0.35.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/code_points.py build/bootstrap
	python3 tests/graphemes.py build/bootstrap
	sh tests/milestones/0.34.0.sh "$(CURDIR)/build/arnie"
	python3 tests/decimals.py build/arnie
	sh tests/milestones/0.34.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/decimals.py build/bootstrap
	sh tests/milestones/0.33.0.sh "$(CURDIR)/build/arnie"
	python3 tests/numeric.py build/arnie
	sh tests/milestones/0.33.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/numeric.py build/bootstrap
	sh tests/milestones/0.32.0.sh "$(CURDIR)/build/arnie"
	python3 tests/ordering.py build/arnie
	sh tests/milestones/0.32.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/ordering.py build/bootstrap
	sh tests/milestones/0.31.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.31.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/sets.sh "$(CURDIR)/build/arnie"
	sh tests/sets.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.30.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.30.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.29.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.29.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/list_chains.py build/arnie
	python3 tests/list_chains.py build/bootstrap
	sh tests/milestones/0.28.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.28.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.27.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.27.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.26.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.26.0.sh "$(CURDIR)/build/bootstrap"
	sh tests/milestones/0.25.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.25.0.sh "$(CURDIR)/build/bootstrap"
	python3 tests/callbacks.py build/arnie
	python3 tests/callbacks.py build/bootstrap

test-history:
	python3 tests/historical.py "$(MAKE)" "$(CFLAGS)"
	sh tests/milestones/0.24.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.24.0.sh "$(CURDIR)/build/bootstrap"
	ARNIE_NAMES=compat python3 tests/independent.py build/arnie build/independent

.PHONY: historical
historical:
	sh tests/milestones/0.23.15.sh "$(CURDIR)/build/independent"
	python3 tests/rebuild.py build/independent
	sh tests/milestones/0.23.14.sh "$(CURDIR)/build/arnie"
	python3 tests/independent.py build/arnie build/independent
	sh tests/milestones/0.23.13.sh "$(CURDIR)/build/arnie"
	python3 tests/driver_project_ir.py build/arnie $(filter -fsanitize=% -fno-sanitize-recover=%,$(CFLAGS))
	sh tests/milestones/0.23.12.sh "$(CURDIR)/build/arnie"
	python3 tests/scanner_ir.py build/arnie
	sh tests/milestones/0.23.11.sh "$(CURDIR)/build/arnie"
	python3 tests/project.py build/arnie
	build/arnie fmt src/syntax/project.arn --check
	sh tests/milestones/0.23.10.sh "$(CURDIR)/build/arnie"
	python3 tests/runtime_ir.py build/arnie
	python3 tests/runtime_names.py build/arnie
	sh tests/milestones/0.23.9.sh "$(CURDIR)/build/arnie"
	python3 tests/strings_ir.py build/arnie
	sh tests/milestones/0.23.8.sh "$(CURDIR)/build/arnie"
	python3 tests/maps_ir.py build/arnie
	sh tests/milestones/0.23.7.sh "$(CURDIR)/build/arnie"
	python3 tests/lists_ir.py build/arnie
	sh tests/milestones/0.23.6.sh "$(CURDIR)/build/arnie"
	python3 tests/results_ir.py build/arnie
	sh tests/milestones/0.23.5.sh "$(CURDIR)/build/arnie"
	python3 tests/aggregate_ir.py build/arnie
	sh tests/milestones/0.23.4.sh "$(CURDIR)/build/arnie"
	python3 tests/module_ir.py build/arnie
	sh tests/milestones/0.23.3.sh "$(CURDIR)/build/arnie"
	python3 tests/driver_ir.py build/arnie
	sh tests/check.sh
	sh tests/milestones/0.23.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.23.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.23.0.sh "$(CURDIR)/build/arnie"
	sh tests/manifest.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.22.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.22.0.sh "$(CURDIR)/build/arnie"
	python3 tests/parity.py
	sh tests/milestones/0.21.0.sh "$(CURDIR)/build/arnie"
	python3 tests/driver.py build/arnie
	sh tests/milestones/0.14.1.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.14.2.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.14.3.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.15.0.sh "$(CURDIR)/build/arnie"
	python3 tests/scanner.py build/arnie
	sh tests/milestones/0.16.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.16.1.sh "$(CURDIR)/build/arnie"
	python3 tests/parser.py build/arnie
	sh tests/milestones/0.17.0.sh "$(CURDIR)/build/arnie"
	python3 tests/resolve.py build/arnie
	sh tests/milestones/0.18.0.sh "$(CURDIR)/build/arnie"
	python3 tests/checker.py build/arnie
	sh tests/milestones/0.19.0.sh "$(CURDIR)/build/arnie"
	python3 tests/ir.py build/arnie
	sh tests/milestones/0.20.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.20.1.sh "$(CURDIR)/build/arnie"
	python3 tests/emitter.py build/arnie
	build/arnie fmt src/syntax/emitter.arn --check
	sh tests/milestones/0.19.1.sh "$(CURDIR)/build/arnie"
	build/arnie fmt src/syntax/ir.arn --check
	build/arnie fmt src/syntax/verify.arn --check
	python3 tests/conformance.py build/arnie
	build/arnie fmt src/syntax/checker.arn --check
	build/arnie fmt src/syntax/resolver.arn --check
	build/arnie fmt src/syntax/parser.arn --check
	build/arnie fmt src/scanner.arn --check
	sh tests/functions.sh
	sh tests/format.sh
	sh tests/records.sh
	sh tests/interfaces.sh
	sh tests/enums.sh
	sh tests/match.sh
	sh tests/optional.sh
	sh tests/returns.sh
	sh tests/arc.sh
	sh tests/accounting.sh
	sh tests/interpolation.sh
	sh tests/bytes.sh
	sh tests/io.sh
	sh tests/floats.sh
	sh tests/lists.sh
	sh tests/maps.sh
	python3 tests/map_cycles.py build/arnie --small
	python3 tests/dispatch.py build/arnie
	sh tests/storage.sh

clean:
	rm -f build/bindings.h build/bindings.inc build/native_calls.inc
	rm -f build/frozen.inc build/provenance.inc build/migrate.inc build/compat.inc build/lsp.inc build/host.inc build/independent build/independent.c build/independent-scanner.[co] build/independent-driver.[co]
	rm -f build/manifest.inc build/parity.inc build/driver.c build/driver.o build/conformance.inc build/arnie build/bootstrap build/scanner build/scanner.c build/scanner.o

.PHONY: verify sanitize
verify: test
	python3 -B -m unittest discover -s tests -p 'test_*.py'
	python3 tools/release.py

sanitize:
	$(MAKE) clean
	$(MAKE) verify CFLAGS='-O1 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all'
	$(MAKE) clean

.PHONY: bench
bench: build/arnie
	python3 tools/bench.py $(if $(BASELINE),--baseline "$(BASELINE)")

.PHONY: self-check
self-check:
	python3 -B tools/selfcheck.py

.PHONY: self-profile
self-profile: build/arnie
	python3 -B -m tools.selfprofile

.PHONY: independent
independent: build/independent

build/independent: build/arnie
	build/arnie independent-host > build/independent.c
	build/arnie scanner-ir src/scanner.arn > build/independent-scanner.c
	build/arnie driver-project-ir src/driver.arn > build/independent-driver.c
	$(CC) $(CFLAGS) $(NATIVE_TARGET) -std=c17 -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -Dmain=arnie_tokens -c build/independent-scanner.c -o build/independent-scanner.o
	$(CC) $(CFLAGS) $(NATIVE_TARGET) -std=c17 -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -include src/native.h -Dmain=arnie_driver -c build/independent-driver.c -o build/independent-driver.o
	$(CC) $(CFLAGS) $(NATIVE_TARGET) -std=c17 build/independent.c build/independent-scanner.o build/independent-driver.o -o $@

.PHONY: independent-check
independent-check: build/arnie
	python3 -B -m tools.fixedpoint
