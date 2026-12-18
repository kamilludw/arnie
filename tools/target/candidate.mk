# Keep all build inputs within the ordinary src, tools, seed and Makefile kit.
# The compatibility submake writes only to the expanded working copy.
LEGACY_INPUTS := $(patsubst tools/%,%,$(wildcard tools/legacy/src/*.* tools/legacy/src/syntax/*.arn) tools/legacy/Makefile tools/legacy/VERSION tools/legacy/aliases.h)
legacy/%: tools/legacy/%
	mkdir -p $(dir $@)
	cp $< $@

seed-integrity legacy-integrity legacy/build/host.inc legacy/build/bootstrap: $(LEGACY_INPUTS)
