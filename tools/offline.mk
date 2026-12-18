# Keep both compiler ABIs in separate objects.
LEGACY_CC = $(CC) $(ROOTFLAGS) -include build/legacy/aliases.h
LEGACY_NORMAL = build/legacy-host.o build/legacy-scanner.o build/legacy-driver.o
LEGACY_MIXED = build/mixed-host.o build/mixed-scanner.o build/mixed-driver.o
LEGACY_HEADERS = $(patsubst tools/%,build/%,$(wildcard tools/legacy/src/*.h)) build/legacy/aliases.h

build/seed build/arnie: src/offline_selector.h $(LEGACY_NORMAL)
build/mixed: src/offline_selector.h $(LEGACY_MIXED)

build/legacy/build/host.inc: $(LEGACY_HEADERS) build/legacy/src/independent.c build/legacy/src/host.py build/legacy/VERSION $(wildcard build/legacy/src/*.py)
	$(MAKE) -s -C build/legacy build/host.inc

build/legacy-host.o: build/legacy/src/default.c build/legacy/build/host.inc $(LEGACY_HEADERS)
	mkdir -p build
	$(LEGACY_CC) -DARNIE_DUAL_NAMES='"legacy"' -c $< -o $@

build/legacy-scanner.o: seed/legacy/scanner.c $(LEGACY_HEADERS) | seed-integrity
	mkdir -p build
	$(LEGACY_CC) -Dmain=legacy_arnie_tokens -c $< -o $@

build/legacy-driver.o: seed/legacy/driver.c $(LEGACY_HEADERS) | seed-integrity
	mkdir -p build
	$(LEGACY_CC) -include build/legacy/src/native.h -Dmain=legacy_arnie_driver -c $< -o $@

# Mixed recovery starts without either seed. Translate fresh legacy roots
# using the handwritten legacy compiler and the original grammar.
.PHONY: legacy-integrity
legacy-integrity:
	python3 tools/reviewed_seed.py --legacy-sources

build/legacy/build/bootstrap: build/legacy/src/arnie.c $(LEGACY_HEADERS) build/legacy/VERSION | legacy-integrity
	$(MAKE) -s -C build/legacy build/bootstrap

build/mixed-host.o: build/legacy/src/arnie.c build/legacy/build/host.inc build/legacy/build/bootstrap $(LEGACY_HEADERS)
	mkdir -p build
	$(LEGACY_CC) -DARNIE_TOKENS -Dmain=legacy_main -DARNIE_DUAL_NAMES='"legacy"' -c $< -o $@

build/mixed-scanner.o: build/legacy/src/scanner.arn $(patsubst tools/%,build/%,$(wildcard tools/legacy/src/syntax/*.arn)) build/legacy/build/bootstrap
	mkdir -p build
	build/legacy/build/bootstrap emit-c $< > build/legacy-scanner.c
	$(LEGACY_CC) -Dmain=legacy_arnie_tokens -c build/legacy-scanner.c -o $@

build/mixed-driver.o: build/legacy/src/driver.arn build/legacy/build/bootstrap
	mkdir -p build
	build/legacy/build/bootstrap driver-c $< > build/legacy-driver.c
	$(LEGACY_CC) -include build/legacy/src/native.h -Dmain=legacy_arnie_driver -c build/legacy-driver.c -o $@
# Keep all build inputs within the ordinary src, tools, seed and Makefile kit.
# The compatibility submake writes only to the expanded working copy.
LEGACY_INPUTS := $(patsubst tools/%,build/%,$(wildcard tools/legacy/src/*.* tools/legacy/src/syntax/*.arn) tools/legacy/Makefile tools/legacy/VERSION tools/legacy/aliases.h)
build/legacy/%: tools/legacy/%
	mkdir -p $(dir $@)
	cp $< $@

seed-integrity legacy-integrity build/legacy/build/host.inc build/legacy/build/bootstrap: $(LEGACY_INPUTS)

build/legacy/src/default.c: tools/legacy/src/default.c
	mkdir -p $(dir $@)
	sed 's/^int main(/int legacy_main(/' $< > $@
