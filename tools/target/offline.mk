# Added only to the disposable Makefile. Keep both ABIs in separate objects.
LEGACY_CC = $(CC) $(ROOTFLAGS) -include legacy/aliases.h
LEGACY_NORMAL = build/legacy-host.o build/legacy-scanner.o build/legacy-driver.o
LEGACY_MIXED = build/mixed-host.o build/mixed-scanner.o build/mixed-driver.o
LEGACY_HEADERS = $(wildcard legacy/src/*.h) legacy/aliases.h

build/seed build/arnie: src/offline_selector.h $(LEGACY_NORMAL)
build/mixed: src/offline_selector.h $(LEGACY_MIXED)

legacy/build/host.inc: $(LEGACY_HEADERS) legacy/src/independent.c legacy/src/host.py legacy/VERSION $(wildcard legacy/src/*.py)
	$(MAKE) -s -C legacy build/host.inc

build/legacy-host.o: legacy/src/default.c legacy/build/host.inc $(LEGACY_HEADERS)
	mkdir -p build
	$(LEGACY_CC) -DARNIE_DUAL_NAMES='"legacy"' -c $< -o $@

build/legacy-scanner.o: seed/legacy/scanner.c $(LEGACY_HEADERS) | seed-integrity
	mkdir -p build
	$(LEGACY_CC) -Dmain=legacy_arnie_tokens -c $< -o $@

build/legacy-driver.o: seed/legacy/driver.c $(LEGACY_HEADERS) | seed-integrity
	mkdir -p build
	$(LEGACY_CC) -include legacy/src/native.h -Dmain=legacy_arnie_driver -c $< -o $@

# Mixed recovery starts without either seed. Translate fresh legacy roots
# using the handwritten legacy compiler and the original grammar.
.PHONY: legacy-integrity
legacy-integrity:
	python3 tools/reviewed_seed.py --legacy-sources

legacy/build/bootstrap: legacy/src/arnie.c $(LEGACY_HEADERS) legacy/VERSION | legacy-integrity
	$(MAKE) -s -C legacy build/bootstrap

build/mixed-host.o: legacy/src/arnie.c legacy/build/host.inc legacy/build/bootstrap $(LEGACY_HEADERS)
	mkdir -p build
	$(LEGACY_CC) -DARNIE_TOKENS -Dmain=legacy_main -DARNIE_DUAL_NAMES='"legacy"' -c $< -o $@

build/mixed-scanner.o: legacy/src/scanner.arn $(wildcard legacy/src/syntax/*.arn) legacy/build/bootstrap
	mkdir -p build
	legacy/build/bootstrap emit-c $< > build/legacy-scanner.c
	$(LEGACY_CC) -Dmain=legacy_arnie_tokens -c build/legacy-scanner.c -o $@

build/mixed-driver.o: legacy/src/driver.arn legacy/build/bootstrap
	mkdir -p build
	legacy/build/bootstrap driver-c $< > build/legacy-driver.c
	$(LEGACY_CC) -include legacy/src/native.h -Dmain=legacy_arnie_driver -c build/legacy-driver.c -o $@
