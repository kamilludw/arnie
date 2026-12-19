CFLAGS ?= -O2 -Wall -Wextra -Wpedantic
GENERATOR ?= build/bootstrap
.PHONY: all test clean
all: build/arnie
include tools/offline.mk

.DELETE_ON_ERROR:
# Enumerate the parent first. A literal directory in a glob can retain
# the wrong case on a case-insensitive volume.
SYNTAX_DIRS := $(filter src/syntax src/SYNTAX,$(wildcard src/*))
# Include new module files, but never forget a required file on deletion.
ifeq ($(SYNTAX_DIRS),)
SYNTAX_DIRS := src/syntax
endif
SYNTAX_UNITS := checker diagnostics emitter inspect ir parser project resolver verify
REQUIRED_SYNTAX := $(foreach dir,$(SYNTAX_DIRS),$(addprefix $(dir)/,$(addsuffix .arn,$(SYNTAX_UNITS))))
REQUIRED_SYNTAX += $(if $(filter src/SYNTAX,$(SYNTAX_DIRS)),src/SYNTAX/names.arn)
SCANNER_SOURCES := src/scanner.arn $(sort $(REQUIRED_SYNTAX) $(wildcard $(addsuffix /*.arn,$(SYNTAX_DIRS))))
ROOTS := $(SCANNER_SOURCES) src/driver.arn
HOST = src/independent.c src/profile.h src/usage.h src/manifest.h src/cache_io.h src/cache_host.h build/version.inc src/query.h src/comparison.h src/report.h src/runner.h src/case_host.h src/native.h src/inputs.h src/inventory.h src/process.h src/format_host.h src/format_write.h
RUNTIME = src/runtime.h src/strings.h src/bytes.h src/lists.h src/map_stats.h src/maps.h src/io.h src/streams.h src/benchmark.h
ROOTFLAGS = $(CFLAGS) -std=c17 -Wno-unused-function -Wno-unused-label -Wno-unused-parameter

.PHONY: fallback seed-check seed-integrity
fallback: build/bootstrap

seed-integrity:
	python3 tools/seed.py

build/ir.inc: src/embed.awk $(RUNTIME)
	mkdir -p build
	awk -v ir=1 -f src/embed.awk $(RUNTIME) > $@

build/conformance.inc build/parity.inc build/manifest.inc: build/%.inc: src/%.py
	mkdir -p build
	python3 -c 'import pathlib; print(*pathlib.Path("$<").read_bytes(), 0, sep=",")' > $@

build/version.inc: VERSION
	mkdir -p build
	printf '#define ARNIE_VERSION "%s"\n' "$$(cat VERSION)+names.uppercase" > build/version.inc

build/host.inc: build/ir.inc build/conformance.inc build/parity.inc build/manifest.inc $(HOST) src/host.py
	python3 src/host.py > $@

define link_roots
	$(CC) $(ROOTFLAGS) -Dmain=arnie_tokens -c $(1)/scanner.c -o $@-scanner.o
	$(CC) $(ROOTFLAGS) -include src/native.h -Dmain=arnie_driver -c $(1)/driver.c -o $@-driver.o
	$(CC) $(CFLAGS) -std=c17 src/default.c $(LEGACY_NORMAL) $@-scanner.o $@-driver.o -o $@
endef

build/seed: seed/scanner.c seed/driver.c build/host.inc src/default.c | seed-integrity
	$(call link_roots,seed)

build/arnie: build/seed $(ROOTS) tools/seed.py
	mkdir -p build/stage
	python3 tools/seed.py build/seed build/stage
	$(call link_roots,build/stage)
	python3 tools/seed.py $@

seed-check: build/arnie
	cmp seed/scanner.c build/stage/scanner.c
	cmp seed/driver.c build/stage/driver.c
	python3 tests/seed.py

build/mixed: build/host.inc build/bootstrap $(ROOTS) src/parity.py src/manifest.py src/conformance.py src/host.py src/independent.c
	$(GENERATOR) emit-c src/scanner.arn > build/scanner.c
	$(CC) $(CFLAGS) -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -std=c17 -Dmain=arnie_tokens -c build/scanner.c -o build/scanner.o
	$(GENERATOR) driver-c src/driver.arn > build/driver.c
	$(CC) $(CFLAGS) -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -std=c17 -include src/native.h -Dmain=arnie_driver -c build/driver.c -o build/driver.o
	$(CC) $(CFLAGS) -std=c17 -DARNIE_TOKENS src/arnie.c $(LEGACY_MIXED) build/scanner.o build/driver.o -o $@

build/scanner: build/bootstrap $(SCANNER_SOURCES)
	build/bootstrap build src/scanner.arn -o $@

build/bootstrap: src/fallback_names.h src/fallback_types.h src/fallback_calls.h src/keywords.inc src/exact.h build/ir.inc src/arnie.c src/report.h src/io.h src/streams.h src/maps.h src/map_stats.h src/map_expr.h src/lists.h src/list_expr.h src/strings.h src/bytes.h src/arc.h src/runtime.h src/driver.h src/native.h src/context.h src/query.h src/modules.h src/cache.h src/cache_io.h build/version.inc src/jobs.h VERSION src/runner.h src/benchmark.h src/functions.h src/interfaces.h src/records.h src/storage.h src/profile.h src/format.h src/embed.awk src/inputs.h src/inventory.h src/process.h src/format_host.h src/format_write.h
	mkdir -p build
	awk -f src/embed.awk src/streams.h > build/streams.inc
	awk -f src/embed.awk src/io.h > build/io.inc
	awk -f src/embed.awk src/map_stats.h > build/map_stats.inc
	awk -f src/embed.awk src/maps.h > build/maps.inc
	awk -f src/embed.awk src/lists.h > build/lists.inc
	awk -f src/embed.awk src/runtime.h > build/runtime.inc
	awk -f src/embed.awk src/bytes.h > build/bytes.inc
	awk -f src/embed.awk src/strings.h > build/strings.inc
	awk -f src/embed.awk src/benchmark.h > build/benchmark.inc
	$(CC) $(CFLAGS) -std=c17 src/arnie.c -o $@

.PHONY: compatibility current-test historical-test
compatibility:
	python3 -B tools/compatibility.py
	$(MAKE) -C build/compatibility build/arnie build/mixed build/independent

test: build/arnie build/independent build/mixed compatibility
	python3 -B tests/default_switch.py --complete $(if $(filter -fsanitize=%,$(CFLAGS)),--sanitized)
	python3 -B tests/migration_commands.py
	$(MAKE) current-test & current=$$!; \
	$(MAKE) historical-test; historical=$$?; \
	wait $$current && exit $$historical

current-test: seed-check build/independent
	python3 -B tests/interface_cases.py
	python3 -B tests/spelling_cost.py
	python3 -B tests/frontend_cost.py
	sh tests/milestones/0.24.0.sh "$(CURDIR)/build/arnie"
	python3 -B showcase/verify_report.py
	build/arnie check showcase/demo.arn
	python3 -B tests/discovery_replay.py --assembled

historical-test:
	$(MAKE) -C build/compatibility test

clean:
	rm -rf build/stage build/compatibility build/legacy
	rm -f build/legacy-*.o build/mixed-*.o build/legacy-scanner.c build/legacy-driver.c build/version.inc
	rm -f build/seed build/seed-*.o build/arnie-*.o build/mixed build/ir.inc
	rm -f build/host.inc build/independent build/independent.c build/independent-scanner.[co] build/independent-driver.[co]
	rm -f build/manifest.inc build/parity.inc build/driver.c build/driver.o build/conformance.inc build/arnie build/bootstrap build/scanner build/scanner.c build/scanner.o

.PHONY: verify sanitize
verify: test
	cd build/compatibility && python3 -B tools/parallel.py python3 -B -m unittest discover -s tests -p 'test_*.py'
	python3 tools/release.py

sanitize:
	$(MAKE) clean
	$(MAKE) verify CFLAGS='-O1 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all'
	$(MAKE) clean

.PHONY: bench
bench: build/arnie
	python3 tools/bench.py --names uppercase $(if $(BASELINE),--baseline "$(BASELINE)")

.PHONY: self-check
self-check: compatibility
	cd build/compatibility && python3 -B tools/selfcheck.py

.PHONY: self-profile
self-profile: build/arnie compatibility
	cd build/compatibility && python3 -B -m tools.selfprofile
	cp build/compatibility/build/self-profile.json build/

.PHONY: independent
independent: build/independent

build/independent: build/arnie
	build/arnie independent-host > build/independent.c
	build/arnie scanner-ir src/scanner.arn > build/independent-scanner.c
	build/arnie driver-project-ir src/driver.arn > build/independent-driver.c
	$(CC) $(CFLAGS) -std=c17 -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -Dmain=arnie_tokens -c build/independent-scanner.c -o build/independent-scanner.o
	$(CC) $(CFLAGS) -std=c17 -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -include src/native.h -Dmain=arnie_driver -c build/independent-driver.c -o build/independent-driver.o
	$(CC) $(CFLAGS) -std=c17 build/independent.c build/independent-scanner.o build/independent-driver.o -o $@

.PHONY: independent-check
independent-check: build/arnie seed-check compatibility
	cd build/compatibility && python3 -B -m tools.fixedpoint
