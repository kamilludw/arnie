# Arnie library ports

These independent Arnie implementations exercise selected APIs of three npm libraries. They are examples for the uppercase default compiler. They are unaffiliated with the upstream projects.

| Module | Supported behavior | Reference and license |
| --- | --- | --- |
| [MS](MS/time.arn) | Signed decimal durations to milliseconds, short and long integer formatting | [ms 2.1.3](https://github.com/vercel/ms/tree/1c6264b795492e8fdecbc82cb8802fcfbfc08d26) · [MIT](notices/ms.txt) |
| [SEMVER](SEMVER/version.arn) | Validation, canonical precedence text, ordering and selected ranges | [semver 7.7.3](https://github.com/npm/node-semver/tree/a25789b09b1192fa8414c35f2cd679ae2e1d5192) · [ISC](notices/semver.txt) |
| [REGEXP](REGEXP/escape.arn) | Literal escaping for regex patterns, including hyphens | [escape-string-regexp 5.0.0](https://github.com/sindresorhus/escape-string-regexp/tree/ba9a4473850cb367936417e97f1f2191b7cc67dd) · [MIT](notices/escape-string-regexp.txt) |

Retain the corresponding notices when copying these ports. Reference packages are downloaded into the ignored build directory. The runner verifies each npm tarball against its pinned SHA-512 digest and checks the license files byte for byte. It runs the reference libraries with Node.js without invoking package install scripts.

## Reproduce

Use macOS on Apple silicon with the developer tools, Python 3 and Node.js 26. The current runner uses `build/arnie` directly and records its digest in `build/library-results.json`. The [published measurements](../docs/libraries.md) were collected with the staged compiler at `780aa712e664ac784324e8e08a86b21cb14ef52f`. Use that revision in a separate checkout to reproduce the historical setup. For a fresh run, use the current repository root.

```sh
sh showcase/run.sh --bench
build/demo parse '1.5 hours'
build/demo long 90000
build/demo valid 'v1.2.3+osx'
build/demo compare '1.4.0-rc.11' '1.4.0-rc.2'
build/demo escape 'total (USD) + tax?'

```

The commands print 5400000, 2 minutes, 1.2.3, 1 and the escaped pattern. Omit the benchmark flag to run only the build and checks. Both builds run the same 1,573 differential cases, including 500 deterministic generated cases. The second build uses AddressSanitizer and UndefinedBehaviorSanitizer on emitted C. The script leaves fresh timings in build/library-results.json. Run `python3 -B showcase/verify_report.py` from a checkout containing the published report. It checks the published snapshot against the documentation.

## Boundaries

- Duration parsing accepts ASCII units and at most 100 input bytes. It uses floating-point arithmetic, so very long decimals can round differently from JavaScript. Formatting takes integer milliseconds. Compare only within JavaScript's safe integer range.
- Versions use ASCII, a 256-byte limit, the optional leading v and ASCII whitespace trimming. Precedence ignores build metadata. Very large numeric prerelease components use exact digit ordering. npm can lose precision there. The supported range subset includes full-version comparators, caret and tilde with complete versions, whitespace intersections, alternatives, explicit wildcards and full-version hyphen intervals. Use well-formed ranges only. Partial bounds, arbitrary npm range syntax, coercion, increment operations and loose mode are outside this implementation.
- The regex port takes a UTF-8 string. NUL cannot travel through command-line arguments. Repeated byte concatenation can be quadratic for dense punctuation.
- Invalid parses return absence and the demo prints invalid. JavaScript exceptions for non-string arguments are outside the typed APIs. The comparisons cover selected inputs. Full upstream test suites remain outside this harness.

## Adding another port

Document the supported API, inspect the exact upstream license and retain all required notices. Pin and verify the reference. Start with failing behavioral tests, add differential and sanitizer coverage, then record paired timings, limits, source revision and raw data on the [benchmark page](../docs/libraries.md).

## Fixture provenance

[upstream.json](upstream.json) contains 75 duration inputs adapted from [ms tests](https://github.com/vercel/ms/blob/1c6264b795492e8fdecbc82cb8802fcfbfc08d26/tests.js) under the [MIT notice](notices/ms.txt) and 20 strict pairs from node-semver [comparisons](https://github.com/npm/node-semver/blob/a25789b09b1192fa8414c35f2cd679ae2e1d5192/test/fixtures/comparisons.js) and [equality](https://github.com/npm/node-semver/blob/a25789b09b1192fa8414c35f2cd679ae2e1d5192/test/fixtures/equality.js) under the [ISC notice](notices/semver.txt). The punctuation and hyphen cases in test.mjs use inputs from [the regex tests](https://github.com/sindresorhus/escape-string-regexp/blob/ba9a4473850cb367936417e97f1f2191b7cc67dd/test.js) under the [MIT notice](notices/escape-string-regexp.txt). The runner obtains expected results from the pinned packages.
