CFLAGS ?= -O2 -Wall -Wextra -Wpedantic
GENERATOR ?= build/bootstrap
.PHONY: all test clean
all: build/arnie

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
	printf '#define ARNIE_VERSION "%s"\n' "$$(cat VERSION)" > build/version.inc

build/host.inc: build/ir.inc build/conformance.inc build/parity.inc build/manifest.inc $(HOST) src/host.py
	python3 src/host.py > $@

define link_roots
	$(CC) $(ROOTFLAGS) -Dmain=arnie_tokens -c $(1)/scanner.c -o $@-scanner.o
	$(CC) $(ROOTFLAGS) -include src/native.h -Dmain=arnie_driver -c $(1)/driver.c -o $@-driver.o
	$(CC) $(CFLAGS) -std=c17 src/default.c $@-scanner.o $@-driver.o -o $@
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
	$(CC) $(CFLAGS) -std=c17 -DARNIE_TOKENS src/arnie.c build/scanner.o build/driver.o -o $@

build/scanner: build/bootstrap $(SCANNER_SOURCES)
	build/bootstrap build src/scanner.arn -o $@

build/bootstrap: build/ir.inc src/arnie.c src/report.h src/io.h src/streams.h src/maps.h src/map_stats.h src/map_expr.h src/lists.h src/list_expr.h src/strings.h src/bytes.h src/arc.h src/runtime.h src/driver.h src/native.h src/context.h src/query.h src/modules.h src/cache.h src/cache_io.h build/version.inc src/jobs.h VERSION src/runner.h src/benchmark.h src/functions.h src/interfaces.h src/records.h src/storage.h src/profile.h src/format.h src/embed.awk src/inputs.h src/inventory.h src/process.h src/format_host.h src/format_write.h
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

test: build/arnie build/independent build/mixed seed-check
	sh tests/milestones/0.24.0.sh "$(CURDIR)/build/arnie"
	sh tests/milestones/0.23.15.sh "$(CURDIR)/build/independent"
	python3 tests/rebuild.py build/independent
	sh tests/milestones/0.23.14.sh "$(CURDIR)/build/arnie"
	python3 tests/independent.py build/mixed build/independent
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
	rm -rf build/stage
	rm -f build/seed build/seed-*.o build/arnie-*.o build/mixed build/ir.inc
	rm -f build/host.inc build/independent build/independent.c build/independent-scanner.[co] build/independent-driver.[co]
	rm -f build/manifest.inc build/parity.inc build/driver.c build/driver.o build/conformance.inc build/arnie build/bootstrap build/scanner build/scanner.c build/scanner.o

.PHONY: verify sanitize
verify: test
	python3 -B tools/parallel.py python3 -B -m unittest discover -s tests -p 'test_*.py'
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
	$(CC) $(CFLAGS) -std=c17 -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -Dmain=arnie_tokens -c build/independent-scanner.c -o build/independent-scanner.o
	$(CC) $(CFLAGS) -std=c17 -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -include src/native.h -Dmain=arnie_driver -c build/independent-driver.c -o build/independent-driver.o
	$(CC) $(CFLAGS) -std=c17 build/independent.c build/independent-scanner.o build/independent-driver.o -o $@

.PHONY: independent-check
independent-check: build/arnie
	python3 -B -m tools.fixedpoint
