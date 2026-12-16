---
title: Getting started
---
# Run your first program

Use macOS or Linux with Git, Make, awk and a recent GCC or Clang available as cc. No package manager or external C libraries are needed.

```sh
git clone https://github.com/kludw/arnie.git
cd arnie
make
./build/arnie run examples/hello.arn
```

You should see `Hello, world!`. Now open examples/countdown.arn and change the initial value.

```text
IT'S SHOWTIME
    LIQUID METAL count = 3
    REPEAT count > 0
        TALK TO THE HAND count
        count -= 1
```

This prints 3, 2 and 1 on separate lines. Replace LIQUID METAL with STAY HERE and the compiler reports E013 at the reassignment.

## Commands

Run these from the repository root.

```sh
./build/arnie check examples/countdown.arn --json
./build/arnie emit-c examples/countdown.arn
./build/arnie build examples/countdown.arn -o build/countdown
./build/countdown
make test
```

Check writes a success object to stdout or the first diagnostic to stderr. Locations are one-based byte columns. Exit status 1 indicates invalid source and 2 indicates a driver failure. Build defaults to a.out. Run builds a temporary executable, executes it, then removes it.

## Bootstrap profile

The first milestone covers an entry block, immutable and mutable locals, int, bool, literal strings, arithmetic, comparisons, branches, conditional loops and console output. See the [specification](./spec.html) for the wider design.

Modules, functions, user types, decimal and floating-point operations, collections, optional results, concurrency, managed storage, interpolation, the formatter and the standard library are planned work.

## Current limits

Write one statement per line, four spaces per level, with ASCII local names of at most 63 bytes. The bootstrap limits a physical line to 65,536 bytes including its newline, active bindings to 4,096 and expression and block nesting to 128 levels. It does not yet implement multiline expressions or all planned pedantic checks.
