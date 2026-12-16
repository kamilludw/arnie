CFLAGS ?= -O2 -Wall -Wextra -Wpedantic
GENERATOR ?= build/bootstrap
.PHONY: all test clean
all: build/arnie

ifeq ($(GENERATOR),build/bootstrap)
GENERATOR_DEP = build/bootstrap
endif

build/arnie: build/includes $(GENERATOR_DEP) src/driver.arn src/parity.py src/manifest.py src/conformance.py src/scanner.arn src/syntax/parser.arn src/syntax/resolver.arn src/syntax/checker.arn src/syntax/ir.arn src/syntax/verify.arn src/syntax/emitter.arn
	python3 -c 'import pathlib; print(*pathlib.Path("src/conformance.py").read_bytes(), 0, sep=",")' > build/conformance.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/parity.py").read_bytes(), 0, sep=",")' > build/parity.inc
	python3 -c 'import pathlib; print(*pathlib.Path("src/manifest.py").read_bytes(), 0, sep=",")' > build/manifest.inc
ifeq ($(GENERATOR),seed)
	python3 -B tools/seed.py verify seed
	cp seed/scanner.c seed/driver.c build/
else
	$(GENERATOR) emit-c src/scanner.arn > build/scanner.c
	$(GENERATOR) driver-c src/driver.arn > build/driver.c
endif
	$(CC) $(CFLAGS) -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -std=c17 -Dmain=arnie_tokens -c build/scanner.c -o build/scanner.o
	$(CC) $(CFLAGS) -Wno-unused-function -Wno-unused-label -Wno-unused-parameter -std=c17 -include src/native.h -Dmain=arnie_driver -c build/driver.c -o build/driver.o
	$(CC) $(CFLAGS) -std=c17 -DARNIE_TOKENS src/arnie.c build/scanner.o build/driver.o -o $@

build/scanner: build/bootstrap src/scanner.arn src/syntax/parser.arn src/syntax/resolver.arn src/syntax/checker.arn src/syntax/ir.arn src/syntax/verify.arn src/syntax/emitter.arn
	build/bootstrap build src/scanner.arn -o $@

build/includes: src/arnie.c src/io.h src/streams.h src/maps.h src/map_stats.h src/map_expr.h src/lists.h src/list_expr.h src/strings.h src/bytes.h src/arc.h src/runtime.h src/driver.h src/native.h src/context.h src/modules.h src/cache.h src/jobs.h VERSION src/runner.h src/benchmark.h src/functions.h src/interfaces.h src/records.h src/storage.h src/profile.h src/format.h src/embed.awk
	mkdir -p build
	printf '#define ARNIE_VERSION "%s"\n' "$$(cat VERSION)" > build/version.inc
	awk -f src/embed.awk src/streams.h > build/streams.inc
	awk -f src/embed.awk src/io.h > build/io.inc
	awk -f src/embed.awk src/map_stats.h > build/map_stats.inc
	awk -f src/embed.awk src/maps.h > build/maps.inc
	awk -f src/embed.awk src/lists.h > build/lists.inc
	awk -v ir=1 -f src/embed.awk src/runtime.h src/strings.h src/bytes.h > build/ir.inc
	awk -f src/embed.awk src/runtime.h > build/runtime.inc
	awk -f src/embed.awk src/bytes.h > build/bytes.inc
	awk -f src/embed.awk src/strings.h > build/strings.inc
	awk -f src/embed.awk src/benchmark.h > build/benchmark.inc
	touch $@

build/bootstrap: build/includes
	$(CC) $(CFLAGS) -std=c17 src/arnie.c -o $@

test: build/arnie build/bootstrap
	sh tests/milestones/0.24.0.sh "$(CURDIR)/build/arnie"
	sh tests/seed.sh
	sh tests/check.sh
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
	rm -f build/includes build/manifest.inc build/parity.inc build/driver.c build/driver.o build/conformance.inc build/arnie build/bootstrap build/scanner build/scanner.c build/scanner.o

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

.PHONY: seed-check readiness
seed-check:
	python3 -B tools/seed.py check seed

readiness: build/arnie
	sh tests/readiness.sh "$(CURDIR)/build/arnie"
