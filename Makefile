CFLAGS ?= -O2 -Wall -Wextra -Wpedantic
.PHONY: all test clean
all: build/arnie

build/arnie: src/arnie.c src/runtime.h src/driver.h src/functions.h src/format.h src/embed.awk
	mkdir -p build
	awk -f src/embed.awk src/runtime.h > build/runtime.inc
	$(CC) $(CFLAGS) -std=c17 src/arnie.c -o $@

test: build/arnie
	sh tests/check.sh
	sh tests/functions.sh
	sh tests/format.sh

clean:
	rm -f build/arnie
