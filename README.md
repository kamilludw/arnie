# Arnie

A functional-first language for humans and machines, with a vocabulary drawn from Arnold Schwarzenegger's movie lines. Inspired by [ArnoldC](https://github.com/lhartikk/ArnoldC).

```text
IT'S SHOWTIME
    TALK TO THE HAND "Hello, world!"
```

[Documentation](https://kludw.github.io/arnie/) · [Manifesto](docs/manifesto.md) · [Keyword reference](docs/keywords.md)

Arnie is experimental. The design targets a C17 bootstrap compiler, native executables, explicit effects and checked errors.

## Build from source

Use Make, awk and a recent Clang or GCC with C17 and checked arithmetic builtins. The native driver uses `cc` from PATH.

```sh
make
./build/arnie run examples/hello.arn
./build/arnie run examples/functions.arn
./build/arnie fmt examples/functions.arn --check
./build/arnie check examples/countdown.arn --json
./build/arnie build examples/countdown.arn -o build/countdown
./build/countdown
make test
```

## Status

Stage zero supports typed functions, explicit returns, purity checking, direct tail recursion, a single-file formatter, one entry block, int, bool, string literals, local bindings, checked arithmetic, comparisons, conditional and indefinite loops, branches and output. Use `./build/arnie emit-c examples/hello.arn` to inspect the translation.

The [specification](docs/spec.md) and [EBNF](docs/grammar.ebnf) cover the wider language. See [current limits](docs/guide.md) and [compiler architecture](docs/architecture.md) before contributing.
