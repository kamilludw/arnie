---
title: Library benchmarks
section: Performance
---
# Three libraries in Arnie

How much time does it take to parse a duration, compare two versions or escape a regular expression? Each example below compiles to a native executable and runs against the same inputs as the original npm package.

[Read the Arnie source](https://github.com/kludw/arnie/tree/780aa712e664ac784324e8e08a86b21cb14ef52f/showcase) · [Download all measurements](./library-results.json)

## Where the results change

Arnie finished first on all four single-call workloads. At a million calls, **Arnie finished first on both version workloads**. Node.js finished first on duration parsing and regex escaping. The largest gap in Arnie’s favor at that batch size was version comparison, at 182 ms against 413 ms. Duration parsing was the clearest area for improvement, at 200 ms against 84 ms.

## Elapsed time per process

Each number is the median of nine measured launches. The timer includes process startup, loading the library, converting the result to text and writing a checksum. Lower is faster. The one-call rows mostly measure startup. The larger batches show how the cost changes as the process does more work.

### Duration parsing

Convert `1.5 hours` to `5400000` milliseconds. The module also formats integer milliseconds in short and long form.

[Read MS](https://github.com/kludw/arnie/tree/780aa712e664ac784324e8e08a86b21cb14ef52f/showcase/MS)

<table><thead><tr><th scope="col">Calls</th><th scope="col">Arnie</th><th scope="col">Node.js</th></tr></thead><tbody>
<tr><th scope="row">1</th><td data-sample="parse-1-arnie">1.22 ms</td><td data-sample="parse-1-node">26.90 ms</td></tr>
<tr><th scope="row">100,000</th><td data-sample="parse-100000-arnie">21.50 ms</td><td data-sample="parse-100000-node">34.31 ms</td></tr>
<tr><th scope="row">1,000,000</th><td data-sample="parse-1000000-arnie">200.11 ms</td><td data-sample="parse-1000000-node">83.98 ms</td></tr>
</tbody></table>

### Version precedence

Compare `1.4.0-rc.11` with `1.4.0-rc.2`. The result is `1` because numeric prerelease components use numeric order. The module also validates versions.

[Read SEMVER](https://github.com/kludw/arnie/tree/780aa712e664ac784324e8e08a86b21cb14ef52f/showcase/SEMVER)

<table><thead><tr><th scope="col">Calls</th><th scope="col">Arnie</th><th scope="col">Node.js</th></tr></thead><tbody>
<tr><th scope="row">1</th><td data-sample="compare-1-arnie">1.17 ms</td><td data-sample="compare-1-node">30.59 ms</td></tr>
<tr><th scope="row">100,000</th><td data-sample="compare-100000-arnie">19.22 ms</td><td data-sample="compare-100000-node">71.70 ms</td></tr>
<tr><th scope="row">1,000,000</th><td data-sample="compare-1000000-arnie">181.93 ms</td><td data-sample="compare-1000000-node">413.39 ms</td></tr>
</tbody></table>

### Range evaluation

Does `1.4.0` satisfy `>=1.0.0 <2.0.0`? Both implementations return true. The range is fixed across iterations, so any internal caching can affect this measurement.

[Read SEMVER](https://github.com/kludw/arnie/tree/780aa712e664ac784324e8e08a86b21cb14ef52f/showcase/SEMVER)

<table><thead><tr><th scope="col">Calls</th><th scope="col">Arnie</th><th scope="col">Node.js</th></tr></thead><tbody>
<tr><th scope="row">1</th><td data-sample="satisfies-1-arnie">1.21 ms</td><td data-sample="satisfies-1-node">32.69 ms</td></tr>
<tr><th scope="row">100,000</th><td data-sample="satisfies-100000-arnie">29.44 ms</td><td data-sample="satisfies-100000-node">66.99 ms</td></tr>
<tr><th scope="row">1,000,000</th><td data-sample="satisfies-1000000-arnie">286.30 ms</td><td data-sample="satisfies-1000000-node">351.60 ms</td></tr>
</tbody></table>

### Regex escaping

Escape `total (USD) + tax?` for literal use in a regex. Dense punctuation can make the current byte concatenation approach quadratic.

[Read REGEXP](https://github.com/kludw/arnie/tree/780aa712e664ac784324e8e08a86b21cb14ef52f/showcase/REGEXP)

<table><thead><tr><th scope="col">Calls</th><th scope="col">Arnie</th><th scope="col">Node.js</th></tr></thead><tbody>
<tr><th scope="row">1</th><td data-sample="escape-1-arnie">1.15 ms</td><td data-sample="escape-1-node">27.12 ms</td></tr>
<tr><th scope="row">100,000</th><td data-sample="escape-100000-arnie">25.38 ms</td><td data-sample="escape-100000-node">41.60 ms</td></tr>
<tr><th scope="row">1,000,000</th><td data-sample="escape-1000000-arnie">238.46 ms</td><td data-sample="escape-1000000-node">164.05 ms</td></tr>
</tbody></table>

## What passed

The native executable matched **1,573 reference cases**. The same cases passed again with AddressSanitizer and UndefinedBehaviorSanitizer enabled on emitted C. The checks include 500 seeded inputs, 375 version and range pairs, prerelease ordering, invalid versions, duration rounding and UTF-8 text. These are selected APIs and inputs. See the [coverage limits and license notices](https://github.com/kludw/arnie/tree/780aa712e664ac784324e8e08a86b21cb14ef52f/showcase).

## Reproduce the run

The host was an Apple M6 running macOS 27.3 on arm64, with Node.js v26.15.0 and Apple clang version 21.0.0 (clang-2100.5.3.3). The Arnie compiler used the staged uppercase grammar. The reference packages were ms 2.1.3, semver 7.7.3 and escape-string-regexp 5.0.0.

The harness discards one warm-up pair per workload and alternates launch order. Every process repeats a fixed input. Each runner sums the lengths of its ASCII results. The harness checks each sum against the expected value. Repeated input favors hot code paths. The timings include the two runtimes' different startup and optimization costs. They cannot predict performance on arbitrary inputs or in a long-running service.

The current runner uses `build/arnie` directly. New measurements go to `build/library-results.json` and leave the published samples intact.

In a separate checkout of [the measured revision](https://github.com/kludw/arnie/commit/780aa712e664ac784324e8e08a86b21cb14ef52f), run the following from the repository root.

```sh
sh showcase/run.sh --bench
cat build/library-results.json
```

The command retrieves the pinned reference packages from npm, verifies their digests and notices, and runs the checks before collecting fresh measurements.
