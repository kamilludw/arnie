---
title: Getting started
---
# Run your first program

Use an Apple silicon Mac with Git, Make, awk and Apple Clang from Xcode Command Line Tools. No package manager or external C libraries are needed.

```sh
git clone https://github.com/kludw/arnie.git
cd arnie
make
./build/arnie run examples/hello.arn
```

## Diagnose a build conflict

Try examples/distribution/build_diagnostics.arn with the mixed compiler or C bootstrap.

```text
IT'S SHOWTIME
    STAY HERE COUNT: int = 7
    TALK TO THE HAND COUNT
```

Work in a temporary directory with a copy of the compiler. Give the copy a second name and use that name as the output. The first two builds below are expected to fail.

```sh
work=$(mktemp -d)
cp build/arnie "$work/compiler"
ln "$work/compiler" "$work/installed"
sample=examples/distribution/build_diagnostics.arn
sed 's/= 7/= NEGATIVE/' "$sample" > "$work/count.arn"
"$work/compiler" build "$work/count.arn" -o "$work/installed" --json
cp "$sample" "$work/count.arn"
"$work/compiler" build "$work/count.arn" -o "$work/installed" --json
"$work/compiler" build "$work/count.arn" -o "$work/count" --json
"$work/count"
```

The first build exits 1 with E010 because COUNT needs an integer. After the correction, the second exits 2 with `InvalidOutput` and reason `compiler`. Each diagnostic is one JSON object on stderr. Neither failure runs cc or changes the output. The third build succeeds silently and the program prints 7. Remove the temporary directory when finished.

## Check a program with the optional compiler

Run `make independent` from the source tree to add a separate compiler. Try examples/distribution/independent_check.arn.

```text
IT'S SHOWTIME
    STAY HERE SEATS: int = 6
    TALK TO THE HAND SEATS * 7
```

```sh
build/independent check examples/distribution/independent_check.arn --json
build/independent run examples/distribution/independent_check.arn
build/arnie conformance --frozen build/independent
```

Expect `{"version":2,"errors":[]}` on stdout, then 42 and a ten-case report with no divergences. In a copy of the program, change 6 to NEGATIVE. Checking the copy with `--json` exits 1 and sends one E010 object to stderr. Use `start` and `end` to select the bytes of NEGATIVE, excluding the byte at `end`. The related location points to SEATS.

Omit the flag to keep plain diagnostics. A bad option or unreadable input gives status 2. The [independent compiler](./spec.html#independent-compiler) checks a smaller language. Keep using build/arnie or build/bootstrap for native libraries.

## Convert a list of temperatures

Run `build/arnie run examples/collections/fahrenheit.arn` to convert four Celsius readings. Each input contributes one result in the same position.

```text
LEARN IT WELL FAHRENHEIT(READINGS: [float], FACTOR: float) [float]
    LIQUID METAL DEGREES: [float] = []
    REPEAT C in READINGS
        DEGREES = list.append(DEGREES, C * FACTOR + 32.0)
    TAKE IT BACK DEGREES

IT'S SHOWTIME
    STAY HERE CELSIUS = [0.0, 10.0, 20.0, 100.0]
    REPEAT F in FAHRENHEIT(CELSIUS, 1.8)
        TALK TO THE HAND F
```

The program prints 32, 50, 68 and 212 on separate lines. CELSIUS keeps its original values. An empty input returns an empty result.

The mixed compiler and C bootstrap can reserve space once when the entire list loop body appends to the same local. Filtering, early exits and loops with a condition keep ordinary growth. There is no need to fill the list with placeholders. A reservation can be declined, including for outputs over 64 MiB.

## Compare two readers

Run `build/arnie run examples/streams/cursors.arn` from the repository root. Open the same file twice and read the five bytes of `short` through the first reader.

```text
DO IT LEARN IT WELL POSITIONS() int
    STAY HERE PATH = "examples/streams/record.txt"
    STAY HERE FIRST, A = ioReader(PATH)
    WHAT IF THIS IS A DREAM A != NO CHANCE
        TAKE IT BACK 1
    STAY HERE SECOND, B = ioReader(PATH)
    WHAT IF THIS IS A DREAM B != NO CHANCE
        TAKE IT BACK 1
    STAY HERE _, READ = ioReadChunk(FIRST, 5)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK 1
    REPEAT HANDLE in [SECOND, FIRST]
        STAY HERE POSITION, ERR = ioOffset(HANDLE)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TAKE IT BACK 1
        WHAT IF THIS IS A DREAM ioClose(HANDLE) != NO CHANCE
            TAKE IT BACK 1
        TALK TO THE HAND POSITION
    TAKE IT BACK 0

IT'S SHOWTIME
    ioStatus(POSITIONS())
```

The second reader prints 0 because it has yet to read anything. The first prints 5. Closing the second leaves the first usable. A failed operation returns status 1 and the function closes any remaining handles on return.

Keep the ID returned by each successful open. A closed ID stays invalid even when the system reuses the file descriptor. On the mixed compiler and bootstrap, [looking up a handle](./spec.html#stream-handle-lookup) checks at most 64 IDs, even when many other readers are open.

## Announce platform stops

Run `build/arnie run examples/collections/platforms.arn`. Each route visits the next platform and returns to its start.

```text
IT'S SHOWTIME
    REPEAT BASE in [2, 6]
        REPEAT I, PLATFORM in [BASE, BASE + 1, BASE]
            TALK TO THE HAND "Stop {I + 1} at platform {PLATFORM}"
```

The first three announcements name platforms 2, 3 and 2. The next three name 6, 7 and 6. Each inner loop starts I at zero. All platform numbers are ready before the first announcement, even if the body exits early.

On the mixed compiler and bootstrap, both loops can run without creating temporary lists. A stored list still works when several loops need the same route. See the [native limits](./spec.html#direct-list-iteration).

## Test a project

In examples/project_tests, arnie.mod contains `module DEMO`. The entry in main.arn prints 42.

```text
LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N + N

IT'S SHOWTIME
    TALK TO THE HAND DOUBLE(21)
```

The file double_test.arn calls the same private function with a negative number. Its assertion is `NO FEAR DOUBLE(-3) == -6`. Run the suite, select that test file, then check formatting and run the program.

```sh
build/arnie check examples/project_tests
build/arnie test examples/project_tests
build/arnie test examples/project_tests/double_test.arn
build/arnie fmt examples/project_tests/double_test.arn --check
build/arnie run examples/project_tests
```

Both test commands print `PASS double a negative` and report one pass. The directory and main.arn select all root `*_test.arn` files in filename order after main.arn. A direct test file shares main.arn and the project imports and assets. Any tests inside main.arn run after the selected file’s cases. Keep the entry point in main.arn. Check the directory separately to catch any production reference to a test helper. Editing a test file leaves the production cache valid.

## Keep a score for each round

Run `build/arnie run examples/collections/rounds.arn`. Each round maps team names to scores. The type `[{string: int}]` tells the compiler what the empty list will hold.

```text
IT'S SHOWTIME
    LIQUID METAL ROUNDS: [{string: int}] = []
    ROUNDS = list.append(ROUNDS, {"red": 5})
    STAY HERE BEFORE = ROUNDS
    ROUNDS = list.put(ROUNDS, 0, map.put(ROUNDS[0], "red", 8))
    REPEAT SCORE in BEFORE[0]
        TALK TO THE HAND SCORE
    REPEAT SCORE in ROUNDS[0]
        TALK TO THE HAND SCORE
```

The first loop prints `5` and the second prints `8`. The inner `map.put` corrects the red team's score and `list.put` replaces the round at index zero. BEFORE keeps the original score. You can also start with `STAY HERE ROUNDS = [{"red": 5}, {}]`. The first round gives the empty second round its map type.

## Count letters in parallel

Run `build/arnie run examples/tasks/labels.arn`. Both tasks read the same list of tree labels. The first handles the labels before the midpoint and the second starts there. Each range excludes its upper bound.

```text
LEARN IT WELL WIDTH(LABELS: [string], I: int) int
    STAY HERE LABEL = LABELS[I]
    TAKE IT BACK string.length(LABEL)

LEARN IT WELL TOTAL(LABELS: [string], START: int, STOP: int) int
    LIQUID METAL I = START
    LIQUID METAL SUM = 0
    REPEAT I < STOP
        SUM += WIDTH(LABELS, I)
        I += 1
    TAKE IT BACK SUM

IT'S SHOWTIME
    STAY HERE LABELS = ["Oak", "Maple", "Ash", "Pine"]
    STAY HERE N = list.length(LABELS)
    HE HAD TO SPLIT
        STAY HERE LEFT = TOTAL(LABELS, 0, N / 2)
        STAY HERE RIGHT = TOTAL(LABELS, N / 2, N)
    TALK TO THE HAND LEFT + RIGHT
    TALK TO THE HAND LABELS[0]
```

The tasks count eight and seven letters. After both finish, the parent prints `15` and then `Oak`. Try a single label such as `["Elm"]`. The first range is empty and the second counts all three letters. The program prints `3` and `Elm`. An empty list would need a guard before printing its first label.

## Check two labels in parallel

Run `build/arnie run examples/tasks/invariants.arn`. The two calls count the letters in the labels and the parent prints `7`.

```text
LEARN IT WELL LENGTH(S: string) int
    WHAT IF THIS IS A DREAM S == ""
        trap("empty label")
    TAKE IT BACK string.length(S)

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE A = LENGTH("red")
        STAY HERE B = LENGTH("blue")
    TALK TO THE HAND A + B
```

Replace both `"red"` and `"blue"` with `""`. Run it again. You should see `invariants.arn:3:9: trap: empty label` once on stderr and exit status 1. The first task to report stops the program. If the failures differ, either can win. Use checked errors for invalid input you want to handle.

## Locate a runtime failure

Run `build/arnie run examples/runtime_locations.arn`. The example doubles 4,611,686,018,427,387,903 by calling MATHS.TWICE. You should see `9223372036854775806`.

Increase the argument by one in a temporary copy. Keep the MATHS directory beside it so the compiler can resolve the import.

```sh
project=$(mktemp -d)
cp -R examples/MATHS "$project"
sed 's/7903/7904/' examples/runtime_locations.arn > "$project/main.arn"
build/arnie run "$project/main.arn"
```

The program exits with status 1 and writes `./MATHS/add.arn:2:18: integer overflow` to stderr. Open line 2 of add.arn. Column 18 points to the start of `A + B` inside PLUS, which TWICE calls. The result exceeds the largest signed 64-bit integer by one.

For an operation in a test, use `build/arnie test FILE` to see the path. The JSON report gives file-local coordinates and byte offsets without a filename.

## Report a broken invariant

Run `build/arnie run examples/functions/trap.arn`. HALF expects an even count from its caller. The example prints `42`.

```text
LEARN IT WELL HALF(N: int) int
    WHAT IF THIS IS A DREAM N % 2 != 0
        trap("expected an even count, got {N}")
    TAKE IT BACK N / 2

IT'S SHOWTIME
    TALK TO THE HAND HALF(84)
```

Change `HALF(84)` to `HALF(83)`. The program exits with status 1 and writes `trap.arn:3:9: trap: expected an even count, got 83` to stderr. The location points to the trap inside HALF. A test that hits the trap fails and later cases still run.

Use `trap` for programmer errors on the mixed compiler and bootstrap. It accepts one string expression, even in a pure function. The expression obeys the enclosing effect rules. Outside a [live HTTP handler](#keep-serving-after-a-handler-trap), a trap stops execution immediately without unwinding. For recoverable input or I/O failures, check the error or return it to the caller.

## Match errors in a shared module

Run `build/arnie run examples/processes/errors.arn`. The negative index produces `invalid argument` even when the program has no command-line arguments.

```text
LEARN IT WELL LABEL(E: IoError) string
    HOW DO I LOOK E
        Argument
            TAKE IT BACK "invalid argument"
        Encoding
            TAKE IT BACK "invalid text"
        Path
            TAKE IT BACK "invalid path"
        Open
            TAKE IT BACK "open failed"
        Read
            TAKE IT BACK "read failed"
        Write
            TAKE IT BACK "write failed"
        Timeout
            TAKE IT BACK "deadline expired"

IT'S SHOWTIME
    STAY HERE _, ERR = ioArgument(-1)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND LABEL(ERR)
```

Include the `Timeout` arm when sharing LABEL across projects. The mixed compiler and bootstrap check all seven arms even when only six errors can occur. Programs without timed process, network or database pool calls can still use six arms. Adding a call such as `ioRunTimed` anywhere in the import graph makes the seventh arm mandatory. The arm alone does not enable the expression `IoError.Timeout`.

## Guard a result in an assertion

Run `build/arnie test examples/paths/guard.arn`. Expect `PASS relative path`. Run `build/arnie run examples/paths/guard.arn` to print `guide.md` from the entry point.

```text
COME OVER AND FIND OUT "relative path"
    STAY HERE PATH, ERR = ioRel("docs", "docs/guide.md")
    NO FEAR ERR == NO CHANCE && PATH == "guide.md"

IT'S SHOWTIME
    STAY HERE PATH, ERR = ioRel("docs", "docs/guide.md")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND PATH
```

The test compares ERR with NO CHANCE first. If the call succeeds, it checks PATH. Try changing the first argument in the test to `"/docs"`. The roots now differ, so the assertion fails without reading PATH.

On the mixed compiler and bootstrap, you can append `&& PATH != ""` to the assertion. Keep the check first and use the error from that call. A stored boolean, a check after the read or `ERR == NO CHANCE || PATH == "guide.md"` cannot protect PATH. To read PATH again in a later statement, check ERR again as the entry point does.

## Name a constant

Use `JUDGMENT DAY IS INEVITABLE` at the top level to give a fixed integer or boolean a name. SEATS can refer to ROWS and PER_ROW before their declarations.

```text
JUDGMENT DAY IS INEVITABLE SEATS = ROWS * PER_ROW

JUDGMENT DAY IS INEVITABLE ROWS = 6

JUDGMENT DAY IS INEVITABLE PER_ROW = 7

JUDGMENT DAY IS INEVITABLE HAS_ROOM = SEATS >= 40

IT'S SHOWTIME
    TALK TO THE HAND "{SEATS} seats. Room for 40? {HAS_ROOM}"
```

Run `build/arnie run examples/functions/constants.arn`. Expect `42 seats. Room for 40? AFFIRMATIVE`. Change ROWS to 5 and run again. Both SEATS and HAS_ROOM change.

Use arithmetic, comparisons and boolean operators. The compiler checks every initializer, including unused ones. Calls, cycles, overflow and division by zero are errors. You cannot reassign a constant or reuse its name for a local. Use LIQUID METAL inside a function for a value that needs to change.

To share a constant with another module, put a `##` documentation line immediately above the declaration and prefix the declaration with `TURN IT ON`. Import the module and read the value by its qualified name, such as `HALL.SEATS`.

## Exit with a status code

Use `HASTA LA VISTA, BABY` to stop the program as soon as you know its result. A status of zero signals success. This command accepts no arguments and reports a usage error with status 2.

```text
IT'S SHOWTIME
    STAY HERE WORD, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND "Unexpected argument: {WORD}"
        HASTA LA VISTA, BABY 2
    TALK TO THE HAND "Ready"
    HASTA LA VISTA, BABY 0
```

Run `build/arnie run examples/cli/exit.arn` to print Ready. Try `build/arnie run examples/cli/exit.arn -- extra`, then `echo $?`. You should see the unexpected argument and status 2. The first exit skips the Ready message. Use `ioStatus(2)` when you want execution to continue.

## Split an expression across lines

Use line breaks inside parentheses, brackets or braces. To continue a chain, put the dot at the start of the next line. The example keeps scores of at least 30, then adds them starting from zero.

```text
LEARN IT WELL ADD(TOTAL: int, X: int) int
    TAKE IT BACK TOTAL + X

IT'S SHOWTIME
    STAY HERE SCORES = [
        10, 20,
        30, 40
    ]
    TALK TO THE HAND SCORES
        .filter((X: int) bool => X >= 30)
        .fold(0, ADD)
```

Run `build/arnie run examples/functions/multiline.arn` to print 70. Preview the spacing with `build/arnie fmt examples/functions/multiline.arn --stdout`. A comment after 20 or after SCORES ends at the physical line break. Keep the first dot directly below the line with SCORES, with no intervening blank line. For a sum that wraps after a plus sign, enclose the whole sum in parentheses.

## Rehearse an upgrade and rollback

On Apple silicon running macOS 15 or newer, try the 0.99.115 compiler with this smoke test from examples/distribution/recovery.arn.

```text
IT'S SHOWTIME
    TALK TO THE HAND "Ready"
```

From the trusted candidate checkout, use a fresh directory for the previous tag. The rehearsal runs both builds and their package managers, so check both sources first.

```sh
make
build/arnie run examples/distribution/recovery.arn
previous=$(mktemp -d)
git archive v0.99.114 | tar -xf - -C "$previous"
python3 tests/recovery.py "$previous"
python3 tests/candidate.py "$previous/build/arnie" build/arnie
```

Expect `Ready`, two passing package rows and nine passing project rows. The package test checks the tar.gz and ZIP checksums and uses a private temporary home for each format. It installs and removes 0.99.115, installs 0.99.114 and checks that an install over the occupied name fails. It then removes 0.99.114, installs 0.99.115, checks that the compiler refuses to overwrite itself and restores 0.99.114. Every installed version builds and runs the same program. The project checks also need loopback sockets. Delete the disposable previous source tree when finished.

For an actual [native installation](#install-a-native-package), keep both extracted packages and the original private bin directory. Stop builds first. Run the old manager's `remove` before the new manager's `install`. For rollback, remove the new link with its manager and reinstall with the old manager. If installation failed and the bin entry is absent, reinstall the old package directly. If a receipt check fails, stop and inspect the paths. Verify `arnie --version` and run the smoke test after each switch. This procedure only switches the compiler. Back up project files and data separately.

## Test release candidate one

Please try 0.98.0 with projects you already build on 0.97.0. Compare the [proposed contracts](./spec.html#release-candidate-one) and [current limits](#current-limits) before relying on a result. Keep the previous executable and work in a disposable copy of trusted sources.

Try this argument reader from examples/distribution/candidate.arn.

```text
IT'S SHOWTIME
    STAY HERE ARG, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND ARG
    I GUESS NOT
        TALK TO THE HAND "missing"
```

```sh
make
build/arnie run examples/distribution/candidate.arn
build/arnie run examples/distribution/candidate.arn -- --check
python3 tests/candidate.py /path/to/previous/arnie build/arnie
```

Expect `missing`, then `--check`. The last command builds a CLI, a loopback HTTP service and this compiler with each tool, then repeats with the previous tool. It needs Python 3, Apple Clang and local socket access. With 0.97.0 the CLI works but the formatter reports usage for `fmt --report.arn --stdout` and `fmt --report.arn --check`. The candidate accepts both. On rollback put the flag first or use `./--report.arn`. The previous and rollback CLI rows should show the same RED message. All other rows should pass.

For your project, run the same check, formatting preview, build and tests with each executable and again with the previous one. Keep outputs separate. Please [report compatibility problems](https://github.com/kamilludw/arnie/issues/new) with a minimal source, exact commands, both `--version` and `--build-info` outputs, host and Clang versions, expected and observed status and streams, and the rollback result. Remove secrets first.

## Check a compiler against fixed results

With Python 3 and cc on PATH, run the same suite against two builds. Use trusted executables because the suite runs each compiler and the programs it builds.

```sh
make
build/arnie conformance --frozen build/arnie
build/arnie conformance --frozen build/bootstrap
```

Each should report suite 1, ten cases and an empty divergences array. To test another compiler from a source checkout, run `python3 src/frozen.py /path/to/compiler`. The runner only needs the candidate and its tools.

Try `build/arnie run examples/distribution/frozen.arn`. This is the expected formatter output for the expression case.

```text
IT'S SHOWTIME
    TALK TO THE HAND 2 + 3 * 4
```

The program prints 14. A compiler that evaluates strictly left to right would print 20. Look for a run divergence with stdout values of `["14\n", "20\n"]`. Malformed diagnostics appear verbatim in the report, even when only an optional field contains an invalid number. Exit 1 means differences. Exit 2 means the run could not finish, for example if the chosen compiler cannot run `check FILE --json`. Use the existing `arnie conformance` command for differential checks.

## Verify a release rebuild

Use the **Source code (tar.gz)** for the exact tag and the matching provenance JSON from the same [release](https://github.com/kamilludw/arnie/releases/tag/v0.99.115). Check that you trust the source and report before running any command. The build executes the supplied Makefile, generators and compilers. A matching report alone cannot establish who produced them.

Save the archive as arnie-0.99.115.tar.gz alongside provenance-0.99.115.json in a fresh directory. Use the same Apple Clang, SDK and target as the publisher on macOS ARM64.

```sh
mkdir source
tar -xzf arnie-0.99.115.tar.gz --strip-components=1 -C source
cd source
make
build/arnie provenance . --verify ../provenance-0.99.115.json
```

Success is silent. The command builds again in a fresh directory and checks the exact bytes of both compilers and the generated scanner and driver C. An input mismatch can indicate a different release. An artifact mismatch can also reflect a different linker or SDK. Recompression and the extracted directory name do not matter.

To **generate** the release attachment, use the same extraction and make steps in a new directory. Run these commands from source before attaching the JSON separately to the matching release. Keep the original downloaded report separate when reproducing a published build.

```sh
build/arnie provenance . > ../provenance-0.99.115.json
build/arnie provenance . --verify ../provenance-0.99.115.json
```

With 0.97.0 or later, try this from the source root to distinguish malformed input from a mismatch.

```sh
printf '%s\n' '{"schema":NaN}' > build/invalid-report.json
build/arnie provenance . --verify build/invalid-report.json
```

The verifier rejects the invalid number with status 2 before rebuilding. Replacing `NaN` with `2` gives a valid JSON object with a mismatched schema and status 1.

For a quick syntax check, run `build/arnie run examples/distribution/release_report.arn -- "$(cat ../provenance-0.99.115.json)"`. This example prints AFFIRMATIVE for any valid JSON value. Use `provenance . --verify` to compare the rebuild.

```text
IT'S SHOWTIME
    STAY HERE REPORT, ERROR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERROR == NO CHANCE
        STAY HERE TOKENS = string.jsonParse(REPORT)
        TALK TO THE HAND list.length(TOKENS) > 0
    I GUESS NOT
        TALK TO THE HAND "Pass a JSON report"
```

## Install a native package

Use macOS 15 or later on Apple silicon with Python 3 and Apple Clang from Xcode Command Line Tools. The archive contains the compiler and this complete example in hello.arn.

```text
IT'S SHOWTIME
    TALK TO THE HAND "Ready to run"
```

To produce both archives from a source checkout, run `make package` after a clean default build. Copy either archive and its matching .sha256 file from build/dist to an empty private directory on the destination Mac. Use a trusted source for the checksum. It detects damaged bytes but cannot prove who built the compiler. These packages have no Developer ID signature or notarization.

From that directory, verify before extracting. For ZIP use `archive="$name.zip"` and replace the tar command with `unzip "$archive"`.

```sh
name=arnie-0.95.1-macos-arm64
archive="$name.tar.gz"
shasum -a 256 -c "$archive.sha256" && tar xzf "$archive"
mkdir -p "$HOME/.local/bin"
python3 -I "$name/manage.py" install "$HOME/.local/bin"
"$HOME/.local/bin/arnie" --version
"$HOME/.local/bin/arnie" run "$name/hello.arn"
```

Expect `arnie 0.95.1 arm64-apple-macos15.0` and `Ready to run`. Keep the extracted directory intact until removal. Installation creates a hard link, so the destination must be on the same volume. Keep both directories private, at stable paths and free of concurrent changes. Each unpacked copy supports one installation. Its .installed receipt records the destination and is removed on success. No existing entry is overwritten. Editing either link changes both.

To remove the installed link from the same working directory, run

```sh
python3 -I arnie-0.95.1-macos-arm64/manage.py remove "$HOME/.local/bin"
```

The helper refuses a different file, a symbolic link or changed compiler bytes. Inspect any conflict before retrying. After successful removal you can discard the extracted package and archives. For upgrades remove the old link first and unpack the next version separately.

## Compare two releases

Suppose NEXT_NUMBER used to return a number and now you want to print it. Adding DO IT to the original function would break pure callers. Keep the original helper and add SHOW_NEXT for callers that want output. See examples/compat/next.arn.

```text
## Return the next number.
TURN IT ON LEARN IT WELL NEXT_NUMBER(N: int) int
    TAKE IT BACK N + 1

## Print the next number.
TURN IT ON DO IT LEARN IT WELL SHOW_NEXT(N: int) void
    TALK TO THE HAND NEXT_NUMBER(N)
    TAKE IT BACK

IT'S SHOWTIME
    SHOW_NEXT(41)
```

```sh
build/arnie run examples/compat/next.arn
build/arnie compat examples/context.arn examples/compat/next.arn
```

The program prints 42. The comparison prints `additive SHOW_NEXT function added` and exits 0. Swap the two paths to simulate dropping SHOW_NEXT. The report becomes `breaking SHOW_NEXT function removed` and the command exits 1. Restore the old entry point until callers have migrated.

For a project, pass the old and new source directories. Both must check with the current compiler. An added enum case can break exhaustive matches. Update every match to handle the case, or introduce a separate enum and keep the old API while callers migrate. Review dependency and asset changes even when the command exits 0. Exit 2 means the comparison failed.

## Choose a native build profile

Build the same program with and without native optimization. The last valid index selects a value one below the largest signed integer.

```text
IT'S SHOWTIME
    STAY HERE VALUES = [0, 9223372036854775806]
    TALK TO THE HAND VALUES[1] + 1
```

```sh
build/arnie build examples/runtime/profiles.arn -o build/debug --debug
build/arnie build examples/runtime/profiles.arn -o build/release --release --manifest > build/release.json
build/debug
build/release
build/arnie build examples/runtime/profiles.arn -o build/release --release --verify-manifest build/release.json
```

Both programs print 9223372036854775807. Debug selects `-O0` without adding debug symbols. Release uses the existing `-O2` default. To see a checked failure, change the index to 2 in a copy and rebuild. Both programs stop at line 3 with a list bounds error. The final command above silently checks the recorded flags, inputs and artifacts.

## Inspect a native build

Use macOS 15.0 or later on Apple silicon. The supported build configuration uses Apple Clang 21.0.0 and macOS SDK 27.3. Check your versions with `cc --version` and `xcrun --sdk macosx --show-sdk-version`. Other combinations are unverified. The SDK version describes the build tools. The deployment target sets the earliest macOS version the executable can load on.

Try [the deployment example](https://github.com/kludw/arnie/blob/main/examples/deployment/main.arn) with a fresh temporary prefix.

```text
IT'S SHOWTIME
    TALK TO THE HAND 42
```

```sh
(
    set -eu
    prefix=$(mktemp -d)
    trap 'rm -rf "$prefix"' EXIT
    mkdir "$prefix/bin"
    install -m 755 build/arnie "$prefix/bin/arnie"
    "$prefix/bin/arnie" build examples/deployment/main.arn -o "$prefix/app"
    lipo -archs "$prefix/app"
    otool -l "$prefix/app" | grep minos
    "$prefix/app"
)
```

Expect `arm64`, `minos 15.0` and `42`. The compiler pins the target even when MACOSX_DEPLOYMENT_TARGET is set. Intel and older macOS releases are unsupported. When compiling emitted C yourself, pass `-target arm64-apple-macos15.0` to Apple Clang.

## Link a runtime

Run this example from the repository root. It reads up to 64 bytes of a short record, checks read and close errors separately and prints 13 on success or -1 on failure.

```text
DO IT LEARN IT WELL SIZE() int
    STAY HERE FILE, ERR = ioReader("examples/streams/record.txt")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    STAY HERE DATA, READ = ioReadChunk(FILE, 64)
    STAY HERE CLOSED = ioClose(FILE)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK bytes.length(DATA)

IT'S SHOWTIME
    TALK TO THE HAND SIZE()
```

For an ordinary build, use `build/arnie run examples/runtime/contract.arn`. To link the same program to a separate provider, run these commands on Apple silicon.

```sh
build/arnie emit-c examples/runtime/contract.arn > build/contract.c
cc -std=c17 -target arm64-apple-macos15.0 -O2 -c src/runtime.c -o build/runtime.o
cc -std=c17 -target arm64-apple-macos15.0 -O2 -DARNIE_EXTERNAL_RUNTIME build/contract.c build/runtime.o -o build/contract
build/contract
```

The program checks the provider before opening the file. If it reports an ABI mismatch, rebuild the object from the corresponding compiler sources and relink. Compiler release 0.88.0 requires runtime ABI 1.0 and accepts later 1.x providers. Regenerate older C to use this check.

## Embed a file

Build the example with `build/arnie build examples/assets -o build/note --manifest`. The report lists a digest for `note.txt`. Run `build/note` from the repository root. It prints 6 and 72, the length of `Hello!` and the first byte. You can move the executable without copying the text file.

To make your own project, put `module ICON` and `asset note.txt` on separate lines in `arnie.mod`. End each line with LF. Create `note.txt` with `printf 'Hello!' >note.txt` and save this program beside it as `main.arn`.

```text
IT'S SHOWTIME
    STAY HERE DATA = bytes.asset("note.txt")
    WHAT IF THIS IS A DREAM DATA != NO CHANCE
        TALK TO THE HAND bytes.length(DATA)
        TALK TO THE HAND bytes.at(DATA, 0)
```

The compiler checks every listed file. An unlisted lookup returns `NO CHANCE`, even when the file exists on disk. Rebuild after editing a file. Use up to 64 explicit paths and 1 MiB total. Keep secrets out of executables.

[Go embed](https://pkg.go.dev/embed) uses source directives and patterns to populate a string, byte slice or filesystem. Arnie uses exact project paths in the root manifest and returns optional immutable bytes. It has no pattern expansion, directory traversal or runtime filesystem interface for assets.

## Read XML tokens

Run `build/arnie run examples/xml/read.arn` from the repository root. The file contains `<p:note id="7">Tea &amp; cake</p:note>`. The first list holds `start`, `p:note`, `id` and `7`. The next holds `text` and `Tea & cake`. After the end token, an empty list signals EOF.

```text
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("examples/xml/input.xml")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        REPEAT
            STAY HERE TOKEN, ERR = ioXmlRead(R)
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                STAY HERE WHY, ISSUE = ioXmlIssue(R)
                WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                    TALK TO THE HAND WHY
                ABORT MISSION
            WHAT IF THIS IS A DREAM list.length(TOKEN) == 0
                ABORT MISSION
            REPEAT FIELD in TOKEN
                TALK TO THE HAND FIELD
        TALK TO THE HAND ioClose(R) == NO CHANCE
```

Read through EOF to check the whole document. Each tag or uninterrupted text run can occupy up to 65,536 input bytes. Use a single reader for the document. On a syntax error, `ioXmlIssue` gives the zero-based byte position. The native reader preserves prefixes and rejects declarations and DTDs.

## Check an IP address

Run `build/arnie run examples/ip/network.arn`. The first 48 bits agree even though the host portions differ.

```text
IT'S SHOWTIME
    STAY HERE NET = bytes.parseCIDR("2001:db8::7/48")
    STAY HERE IP = bytes.parseIP("2001:0DB8:0:1::42")
    WHAT IF THIS IS A DREAM NET != NO CHANCE
        WHAT IF THIS IS A DREAM IP != NO CHANCE
            STAY HERE TEXT = string.formatIP(IP)
            WHAT IF THIS IS A DREAM TEXT != NO CHANCE
                TALK TO THE HAND TEXT
            STAY HERE MATCH = bytes.ipContains(NET, IP)
            WHAT IF THIS IS A DREAM MATCH != NO CHANCE
                TALK TO THE HAND MATCH
```

You should see `2001:db8:0:1::42` and `AFFIRMATIVE`. Parse a network once and reuse its bytes across lookups. A malformed address or prefix gives `NO CHANCE`. A valid address of another family gives `NEGATIVE`, even for a zero-width prefix. Use `string.formatCIDR` to print a prefix with the original host bits.

## Review advisory findings

Save this program as `main.arn` or use [the example](https://github.com/kludw/arnie/blob/main/examples/vet/main.arn).

```text
IT'S SHOWTIME
    STAY HERE LABEL = "ready"
    TALK TO THE HAND string.concat(LABEL, "")
```

Run `build/arnie vet main.arn`. V003 points to the call at line 3, column 22. Concatenating the empty string allocates a copy. Replace the last line with `    TALK TO THE HAND LABEL` and run vet again. It prints nothing. Both versions print `ready` with `build/arnie run main.arn`.

Vet also flags a discarded `ioClose` result (V001) and four or more nested conditionals (V002). Check close errors before reporting success. Consider a guard clause when branches get hard to follow. Findings are advice and leave the exit status at zero. Correct any source errors first.

## Check for handles that close on return

From the repository root, run `build/arnie vet examples/streams/escape.arn`. This example deliberately returns a reader opened by the helper.

```text
DO IT LEARN IT WELL OPEN_READER() int
    STAY HERE R, ERR = ioReader("VERSION")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK 0
    TAKE IT BACK R

IT'S SHOWTIME
    STAY HERE H = OPEN_READER()
    STAY HERE CLOSE = ioClose(H)
    WHAT IF THIS IS A DREAM CLOSE != NO CHANCE
        TALK TO THE HAND H > 0 && CLOSE == IoError.Argument
```

V004 points to R on line 5, column 18. Run `build/arnie run examples/streams/escape.arn` to see `AFFIRMATIVE`. The positive ID proves that opening VERSION succeeded. The caller's close fails with Argument because returning from OPEN_READER already closed the file.

Open the reader in the caller and pass it to a helper that reads the data. Check the read error in the helper and the close error in the caller. Alternatively, open, read and close in one function and return the data. Vet follows local aliases even when just one branch can select a local handle.

## Named function values

Pass the name `DOUBLE` without calling it. The parameter `F: (int) => int` requires a pure function taking one integer and returning one integer. Inside `APPLY`, call it with `F(X)`.

```text
LEARN IT WELL APPLY(F: (int) => int, X: int) int
    TAKE IT BACK F(X)

LEARN IT WELL DOUBLE(X: int) int
    TAKE IT BACK X * 2

IT'S SHOWTIME
    TALK TO THE HAND APPLY(DOUBLE, 21)
```

Run `build/arnie run examples/functions/apply.arn` or `build/bootstrap run examples/functions/apply.arn` to print `42`. Change the input in the callback signature to `bool` and the checker rejects the mismatch. A callback can also be forwarded to a matching parameter. Use `() => string` for a function with no arguments.

Use `DO IT(int) => int` when the callback performs I/O. Pass `DOUBLE => TRACE` to run the two functions from left to right.

```text
DO IT LEARN IT WELL APPLY(F: DO IT(int) => int, X: int) int
    TAKE IT BACK F(X)

LEARN IT WELL DOUBLE(X: int) int
    TAKE IT BACK X * 2

DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X + 1

IT'S SHOWTIME
    TALK TO THE HAND APPLY(DOUBLE => TRACE, 20)
```

Run `build/arnie run examples/functions/compose.arn`. The first line is `40` from `TRACE`. The entry prints the returned value `41`. Here both the callback type and the function calling it need `DO IT`. Removing the marker on either one produces E018. Each extra stage takes the preceding scalar result as its only argument. Use named functions from the same module for each stage.

The [native subset](./spec.html#named-function-values) accepts only scalar signatures on ordinary function parameters. The independent compiler and experimental IR do not support these signatures.

## Typed lambdas

When a callback is used in one place, write its parameter list, result type and body at the call site. In this example, `APPLY` passes 41 to the lambda as `N`. The expression after `=>` adds one.

```text
LEARN IT WELL APPLY(F: (int) => int, X: int) int
    TAKE IT BACK F(X)

IT'S SHOWTIME
    TALK TO THE HAND APPLY((N: int) int => N + 1, 41)
```

Run `build/arnie run examples/functions/lambda.arn` to print `42`. Remove the `int` after `(N: int)` to see E017. Each parameter and the result need explicit scalar types. Use `_` for an ignored parameter, keeping its type annotation.

For an effectful callback, write `DO IT(N: int) int => TRACE(N)` with an effectful `TRACE` like the one above. The expression runs only when the callback is called. A lambda cannot serve as a stage in a named chain.

## Number a batch of postcards

Run `build/arnie run examples/collections/postcards.arn` to pick two cities from the middle of a list.

```text
IT'S SHOWTIME
    LIQUID METAL CARDS = ["Lima", "Oslo", "Rome", "Kyoto"]
    REPEAT I, CITY in CARDS[1..3]
        TALK TO THE HAND I
        TALK TO THE HAND CITY
        CARDS = ["Cairo"]
    TALK TO THE HAND CARDS[0]
```

The slice starts at position 1 and stops before position 3. The loop numbers its own items from zero, so you see `0`, `Oslo`, `1` and `Rome` on separate lines. Replacing CARDS during the first visit leaves Rome in the current batch. Reading CARDS after the loop prints `Cairo`.

The mixed compiler and bootstrap can read this range directly. They keep the original list alive through the loop, even for a small batch. Both bounds must be in range and the start cannot exceed the end. Equal bounds give an empty batch.

## Serve a waiting list

Run `build/arnie run examples/collections/waiting_list.arn`. Ana goes first. Dee arrives while Bo and Cy are waiting, so the program prints Ana, Bo, Cy and Dee on separate lines.

```text
IT'S SHOWTIME
    LIQUID METAL WAITING = ["Ana", "Bo", "Cy"]
    TALK TO THE HAND WAITING[0]
    WAITING = WAITING[1..list.length(WAITING)]
    WAITING = list.append(WAITING, "Dee")
    REPEAT list.length(WAITING) > 0
        TALK TO THE HAND WAITING[0]
        WAITING = WAITING[1..list.length(WAITING)]
```

The slice starts at the second person and ends just past the last. Check the length before taking someone from a list that might be empty. The last removal leaves an empty list, ready for another append.

On the mixed compiler and bootstrap, assigning the suffix directly back to a private list can avoid copying the people still waiting. A saved copy or a loop over the original list preserves its view and can force a copy. See [list storage counters](#list-storage-counters) to measure the difference.

## Update a volunteer roster

Run `build/arnie run examples/collections/volunteers.arn`. Bo gives up the door shift, then signs up again as a reserve. Cy already has a place, so the union adds only Dee and Bo. The program prints Ana and Cy with their original roles, then Dee and Bo as reserves.

```text
IT'S SHOWTIME
    LIQUID METAL CREW = {"Ana", "Bo", "Cy"}
    LIQUID METAL ROLES = {"Ana": "desk", "Bo": "door", "Cy": "stage"}
    CREW = set.delete(CREW, "Bo")
    ROLES = map.delete(ROLES, "Bo")
    CREW = set.union(CREW, {"Cy", "Dee", "Bo"})
    REPEAT NAME in CREW
        STAY HERE ROLE = ROLES[NAME]
        WHAT IF THIS IS A DREAM ROLE != NO CHANCE
            TALK TO THE HAND "{NAME} {ROLE}"
        I GUESS NOT
            TALK TO THE HAND "{NAME} reserve"
```

Assign the result of each call back to the same local to let the native compiler reuse private storage. Keep the old roster in another binding if you need to compare versions. It keeps its original order and membership.

## Ordered sets

Who has yet to arrive? Put the invitations and arrivals in separate sets. A repeated name counts once and keeps its original place.

```text
IT'S SHOWTIME
    STAY HERE INVITED = {"Jo", "Kim", "Sam", "Jo"}
    STAY HERE ARRIVED = {"Sam", "Jo", "Pat"}
    REPEAT NAME in set.difference(INVITED, ARRIVED)
        TALK TO THE HAND NAME
    REPEAT NAME in set.intersection(INVITED, ARRIVED)
        TALK TO THE HAND NAME
    TALK TO THE HAND set.length(set.union(INVITED, ARRIVED))
```

Run `build/arnie run examples/collections/sets.arn`. The difference prints Kim, the only invited guest still missing. The intersection prints Jo then Sam in invitation order. The union includes Pat, so the final count is 4.

Start empty with `LIQUID METAL GUESTS: {string} = {}`. Assign `GUESTS = set.add(GUESTS, "Jo")` to keep the update. Test membership with `set.contains(GUESTS, "Jo")`. Use `set.delete(GUESTS, "Jo")` to get a copy without Jo. Adding Jo again after deletion puts the name last.

### Change a boarding gate

Run `build/arnie run examples/collections/boarding.arn`. The queue holds flight indices into the gate list. Flight 1 moves from B4 to C3 while it waits to board.

```text
WHAT'S IN THIS BOARD
    GATES: [string]
    WAITING: [int]
    CHANGES: int

IT'S SHOWTIME
    LIQUID METAL B = BOARD(GATES = ["A2", "B4"], WAITING = priority.new(2), CHANGES = 0)
    B = BOARD(B, WAITING = priority.push(B.WAITING, 1, 0))
    B = BOARD(B, GATES = list.put(B.GATES, 1, "C3"), CHANGES = B.CHANGES + 1)
    STAY HERE NEXT = priority.peek(B.WAITING)
    WHAT IF THIS IS A DREAM NEXT != NO CHANCE
        TALK TO THE HAND B.GATES[NEXT]
        B = BOARD(B, WAITING = priority.pop(B.WAITING))
    TALK TO THE HAND B.CHANGES
    TALK TO THE HAND priority.length(B.WAITING)
```

The program prints C3, then 1 change and 0 waiting flights. Each BOARD expression starts from B and replaces only the named fields. Check that the queue has a next flight before using its index. An earlier copy of B would still show its original gate and queue.

### Change a route in two steps

Move the park visit to the end and start at the cafe. Run `build/arnie run examples/collections/reroute.arn`.

```text
IT'S SHOWTIME
    LIQUID METAL ROUTE = ["Park", "Lake"]
    STAY HERE ORIGINAL = ROUTE
    ROUTE = list.append(list.put(ROUTE, 0, "Cafe"), ROUTE[0])
    TALK TO THE HAND ORIGINAL[0]
    REPEAT STOP in ROUTE
        TALK TO THE HAND STOP
```

The original route still starts at Park. The revised route prints Cafe, Lake and Park. The inner call replaces the first stop in a new value. The last argument of list.append reads ROUTE before the assignment takes effect, so it finds Park.

### Keep a route snapshot

Save a list before adding another stop. Run `build/arnie run examples/collections/snapshots.arn`.

```text
IT'S SHOWTIME
    LIQUID METAL ROUTE = ["Home"]
    STAY HERE START = ROUTE
    ROUTE = list.append(ROUTE, "Park")
    STAY HERE WALK = ROUTE
    ROUTE = list.append(ROUTE, "Cafe")
    STAY HERE DETOUR = list.append(WALK, "Lake")
    TALK TO THE HAND list.length(START)
    TALK TO THE HAND WALK[1]
    TALK TO THE HAND ROUTE[2]
    TALK TO THE HAND DETOUR[2]
```

START still has one stop. WALK ends at Park, even after ROUTE reaches Cafe. Append to WALK again to take a detour to Lake. The program prints `1`, `Park`, `Cafe` and `Lake` on separate lines.

The first append to a shared list copies the stops into a new buffer. As you keep more snapshots along one route, later appends can fill spare slots in that buffer. A detour from an earlier stop needs its own copy.

### Build a table of powers

Run `build/arnie run examples/collections/powers.arn` to count how many distinct values fit in a given number of bits.

```text
LEARN IT WELL POWERS() [int]
    LIQUID METAL XS = [1]
    REPEAT list.length(XS) < 8
        STAY HERE LAST = XS[list.length(XS) - 1]
        XS = list.append(XS, 2 * LAST)
    TAKE IT BACK XS

LEARN IT WELL CAPACITY(BITS: int) int
    TAKE IT BACK POWERS()[BITS]

IT'S SHOWTIME
    REPEAT BITS in [3, 7, 3]
        TALK TO THE HAND "{BITS} bits hold {CAPACITY(BITS)} values"
```

Three bits hold 8 values and seven bits hold 128. The last line repeats the first. Each CAPACITY call reads its own index. The mixed compiler and bootstrap run the loop inside POWERS on the first request and share the resulting list across all three lookups. If no lookup runs, the loop never starts.

Try changing an element in a local copy with `list.put`. Later calls still see the original powers.

### Look up a fare

Run `build/arnie run examples/collections/fares.arn`. Each stop has a fare and only some stops have express service.

```text
LEARN IT WELL FARE(ZONE: string) int
    STAY HERE PRICE = {"park": 2, "port": 5}[ZONE]
    WHAT IF THIS IS A DREAM PRICE != NO CHANCE
        TAKE IT BACK PRICE
    TAKE IT BACK 0

IT'S SHOWTIME
    REPEAT ZONE in ["park", "port", "park"]
        STAY HERE EXPRESS = set.contains({"port", "airport"}, ZONE)
        TALK TO THE HAND "{ZONE} {FARE(ZONE)} {EXPRESS}"
```

The park costs 2 and the port costs 5. Only the port prints AFFIRMATIVE on this trip. Add `"airport"` to the route. The airport has express service but no listed fare, so the guard falls through and FARE returns 0.

The mixed compiler and bootstrap build the map on the first call and the set on the first loop iteration. Both lookups still use the current zone. Adding a call or interpolated string inside either literal makes its entries run on every visit.

### Check a seat number

Seat 4 becomes available and someone takes seat 7. Run `build/arnie run examples/collections/seats.arn` to compare the two bookings.

```text
IT'S SHOWTIME
    STAY HERE TAKEN = {12, 4, 19}
    TALK TO THE HAND set.contains(TAKEN, 4)
    STAY HERE UPDATED = set.add(set.delete(TAKEN, 4), 7)
    TALK TO THE HAND set.contains(UPDATED, 4)
    REPEAT SEAT in UPDATED
        TALK TO THE HAND SEAT
```

The first check prints AFFIRMATIVE and the second prints NEGATIVE. The loop prints 12, 19 and 7 on separate lines. The remaining seats keep their booking order and the new seat comes last.

## Read a file header

Run `build/arnie run examples/streams/file_header.arn` from the repository root. The first four bytes of VERSION are enough to print `Header bytes: 4`.

```text
LEARN IT WELL LABEL(N: int) string
    TAKE IT BACK "Header bytes: {N}"

DO IT LEARN IT WELL HEADER(PATH: string) string
    STAY HERE FILE, OPEN = ioReader(PATH)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK "Cannot open"
    STAY HERE DATA, READ = ioReadChunk(FILE, 4)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK "Cannot read"
    WHAT IF THIS IS A DREAM ioClose(FILE) != NO CHANCE
        TAKE IT BACK "Cannot close"
    TAKE IT BACK LABEL(bytes.length(DATA))

IT'S SHOWTIME
    TALK TO THE HAND HEADER("VERSION")
```

HEADER owns the reader. If reading fails, returning immediately closes it. On success, HEADER checks the close result so it can report a failure. LABEL only formats a number. To see where the compiler inserts cleanup, run `build/arnie emit-c examples/streams/file_header.arn` and look for `ioCleanup(ioMark)` in HEADER.

## Read a departure board

Run `build/arnie run examples/collections/departures.arn`. The board announces Oslo first, then shows the status of each flight.

```text
WHAT THE HELL ARE YOU STATUS
    BOARDING(string)
    DELAYED

WHAT'S IN THIS FLIGHT
    CITY: string
    STATE: STATUS

IT'S SHOWTIME
    STAY HERE NUMBER = 4
    STAY HERE OSLO = FLIGHT(CITY = "Oslo", STATE = STATUS.BOARDING("A{NUMBER}"))
    STAY HERE LIMA = FLIGHT(CITY = "Lima", STATE = STATUS.DELAYED)
    STAY HERE FLIGHTS = [OSLO, LIMA]
    STAY HERE FIRST = FLIGHTS[0]
    TALK TO THE HAND string.concat("Next flight to ", FIRST.CITY)
    REPEAT TRIP in FLIGHTS
        HOW DO I LOOK TRIP.STATE
            BOARDING(GATE)
                TALK TO THE HAND string.concat(TRIP.CITY, " boards at {GATE}")
            DELAYED
                TALK TO THE HAND string.concat(TRIP.CITY, " delayed")
```

```console
Next flight to Oslo
Oslo boards at A4
Lima delayed
```

FIRST reads one flight from the immutable FLIGHTS list. TRIP reads each flight from the snapshot taken when the loop starts. The list keeps the gate string alive through the BOARDING arm, so reading the flight and matching its status need no extra references. If you return GATE from a helper, the caller can still use it after the loop ends.

## Group parcels by zone

Two deliveries arrive with one parcel for each zone. Read the zone before the first space and keep the arrival order within each group. Every label in this example has a space.

```text
LEARN IT WELL ZONE(PARCEL: string) string
    TAKE IT BACK string.cut(PARCEL, " ")[0]

IT'S SHOWTIME
    STAY HERE PARCELS = ["East 9", "West 6", "East 2", "West 1"]
    REPEAT PARCEL in PARCELS.sortby(ZONE)
        TALK TO THE HAND PARCEL
```

Run `build/arnie run examples/collections/parcels.arn`. It prints `East 9`, `East 2`, `West 6` and `West 1` on separate lines. The parcel number plays no part in the comparison. If the parcels already come grouped in ascending zone order, the sort can reuse the list. It still reads each label once.

## Stable sorting and search

Use a pure function to choose an integer key. Here three words have length four. They keep their original order when the shorter words move ahead of them.

```text
LEARN IT WELL LENGTH(WORD: string) int
    TAKE IT BACK string.length(WORD)

IT'S SHOWTIME
    STAY HERE WORDS = ["pear", "fig", "plum", "kiwi", "a"]
    STAY HERE SORTED = WORDS.sortby(LENGTH)
    REPEAT WORD in SORTED
        TALK TO THE HAND WORD
    TALK TO THE HAND SORTED.lowerbound(4, LENGTH)
```

Run `build/arnie run examples/collections/ordering.arn`. It prints `a`, `fig`, `pear`, `plum`, `kiwi`, then `2` on separate lines. Index 2 is the first position whose length is at least four. Searching for length two would give index 1, where a two-letter word could go before `fig`. Searching for five returns the list length, so check that index before reading it. Both operations preserve the original list.

## Sort names and find the first match

Use the name itself as the key. The shorter prefix `An` comes before `Ana`. Both copies of `Ana` stay together, and the search returns the index of the first one.

```text
LEARN IT WELL NAME(S: string) string
    TAKE IT BACK S

IT'S SHOWTIME
    STAY HERE NAMES = ["李", "Ana", "Zoë", "Álvaro", "An", "Ana"]
    STAY HERE SORTED = NAMES.sortby(NAME)
    REPEAT PERSON in SORTED
        TALK TO THE HAND PERSON
    TALK TO THE HAND "An" < "Ana"
    TALK TO THE HAND SORTED.lowerbound("Ana", NAME)
```

Run `build/arnie run examples/text/names.arn`. It prints `An`, `Ana`, `Ana`, `Zoë`, `Álvaro`, `李`, `AFFIRMATIVE` and `1` on separate lines. The first UTF-8 byte of `Á` is greater than that of `Z`. This order is independent of your language settings. Uppercase, lowercase and differently normalized spellings can sort separately.

Use the same key function for both calls. If the name is absent, `lowerbound` gives the insertion point. Check the index against the list length and compare the name at that index before declaring a match.

## List chains

To sum the squares of even numbers, keep the even items with `filter`, square each one with `map`, then combine them with `fold`. The first argument to `fold` is the starting total.

```text
LEARN IT WELL EVEN(X: int) bool
    TAKE IT BACK X % 2 == 0

LEARN IT WELL ADD(A: int, X: int) int
    TAKE IT BACK A + X

IT'S SHOWTIME
    STAY HERE XS = [1, 2, 3, 4]
    TALK TO THE HAND XS.filter(EVEN).map((X: int) int => X * X).fold(0, ADD)
```

Run `build/arnie run examples/functions/chains.arn`. The filter keeps 2 and 4. The map produces 4 and 16. The fold calls `ADD(0, 4)` then `ADD(4, 16)` and prints `20`. Try starting at 5 instead of 0 to get 25. If the filter keeps nothing, the result is the starting total.

Each stage visits its input in order. Results and errors follow the same order as if each stage finished before the next began. Use pure callbacks with scalar inputs and results. A map can change element type. A fold can use any scalar accumulator, provided its callback takes the accumulator first and returns that same type.

## Loop fusion

To add just the numbers greater than two, filter them and pass each survivor to a running total.

```text
LEARN IT WELL ADD(A: int, X: int) int
    TAKE IT BACK A + X

IT'S SHOWTIME
    STAY HERE XS = [1, 2, 3, 4]
    TALK TO THE HAND XS.filter((X: int) bool => X > 2).fold(0, ADD)
```

Run `build/arnie run examples/functions/fusion.arn`. The comparison skips 1 and 2. The fold adds 3 then 4 and prints `7`. Run `build/arnie emit-c examples/functions/fusion.arn` to see the single loop. Binding the filtered list to a name first gives the same answer in two passes.

## Immutable closures

A function can return a lambda that remembers a value. Here `MAKE` takes a string and returns a function of type `() => string`. Calling that function needs no arguments.

```text
LEARN IT WELL MAKE(S: string) () => string
    TAKE IT BACK () string => S

IT'S SHOWTIME
    STAY HERE F = MAKE(string.concat("O", "K"))
    STAY HERE G = F
    TALK TO THE HAND F()
    TALK TO THE HAND G()
```

Run `build/arnie run examples/functions/closure.arn`. Both calls print `OK`, even though `MAKE` has finished. The copy `G` shares the stored string with `F`. To remember the current value of a mutable variable, first bind a snapshot with `STAY HERE`. Capturing a `LIQUID METAL` variable directly or capturing another callback produces E010.

## Uppercase identifiers

Use uppercase ASCII letters, digits after the first letter and single underscores between groups. Names are case sensitive and limited to 63 bytes. Write `USER_ID`, `HTTP_2` or `X`. Keep primitives such as `int`, built-ins such as `ioRead`, implicit `self` and the discard `_` as written.

```text
WHAT'S IN THIS USER
    USER_ID: int

LEARN IT WELL READ_ID(ACCOUNT: USER) int
    TAKE IT BACK ACCOUNT.USER_ID

IT'S SHOWTIME
    STAY HERE CURRENT_USER = USER(USER_ID = 42)
    TALK TO THE HAND READ_ID(CURRENT_USER)
```

Run `build/arnie run examples/naming.arn` to print `42`. Both `build/arnie` and `build/bootstrap` require uppercase names by default. Use `build/arnie --legacy-names check tests/legacy/examples/match.arn` to check an older project. The selector precedes the command. Formatting preserves spellings.

### Preview a migration

Run from the repository root. Choose a fresh destination directory outside the input tree. The mixed compiler and bootstrap require Python 3 for this command. Keep the source stable while checking. Projects with arnie.mod require manual review because source export would omit metadata and assets.

```sh
build/arnie migrate tests/legacy/examples/match.arn
build/arnie migrate tests/legacy/examples/match.arn --output build/uppercase-match
build/arnie migrate build/uppercase-match/match.arn
```

The first command checks the source and shows a diff. The second exports the checked source graph. The third should print nothing. You can also pass a module directory. Review the diff and keep non-source assets separately. Only reachable source files are exported. The original tree stays untouched, including for case-only module changes on macOS. The tool rejects converging spellings such as `userId` and `userID` and lists their sites. The tool checks overlapping bindings, module declarations and member namespaces. Disjoint local scopes may use the same migrated name. Resolve reported conflicts before exporting. Review external consumers before adopting the result. A strict check cannot confirm that public API clients or serialized field names still match the old contract.

The migrated program in `examples/migration.arn` keeps the built-in spelling, string text and comment. Run it to print `byteCount = 6`. A second preview with `build/arnie migrate examples/migration.arn` prints nothing.

```text
LEARN IT WELL COUNT_BYTES(USER_ID: string) int
    TAKE IT BACK string.length(USER_ID)

IT'S SHOWTIME
    STAY HERE BYTE_COUNT = COUNT_BYTES("userId")
    TALK TO THE HAND "byteCount = {BYTE_COUNT}"  # byteCount
```

## Count down

The hello program prints `Hello, world!`. Now open examples/countdown.arn and change the initial value.

```text
IT'S SHOWTIME
    LIQUID METAL COUNT = 3
    REPEAT COUNT > 0
        TALK TO THE HAND COUNT
        COUNT -= 1
```

This prints 3, 2 and 1 on separate lines. Replace LIQUID METAL with STAY HERE and the compiler reports E013 at the reassignment.

## Return from a loop

Run `build/arnie run examples/functions/true_loops.arn`. Each division removes one decimal digit. The function counts zero as one digit and ignores the minus sign, so the program prints 1 and 3.

```text
LEARN IT WELL COUNT_DIGITS(N: int) int
    LIQUID METAL REST = N
    LIQUID METAL DIGITS = 1
    REPEAT AFFIRMATIVE
        REST /= 10
        WHAT IF THIS IS A DREAM REST == 0
            TAKE IT BACK DIGITS
        DIGITS += 1

IT'S SHOWTIME
    TALK TO THE HAND COUNT_DIGITS(0)
    TALK TO THE HAND COUNT_DIGITS(-120)
```

On either native driver, `REPEAT AFFIRMATIVE` keeps running until control leaves the loop. Here the only way out returns the count. Remove any spare return after this loop to avoid E015. If you add an `ABORT MISSION` that exits this loop, supply a return on the path after it. A break inside a nested loop exits only that inner loop.

## Look up a price

A sale changes the price of a pear. Check the original price before reading it and test for a missing plum. Updating a price preserves the order of the fruit.

```text
IT'S SHOWTIME
    STAY HERE PRICES = {"apple": 30, "pear": 45}
    STAY HERE SALE = map.put(PRICES, "pear", 40)
    STAY HERE ORIGINAL = PRICES["pear"]
    WHAT IF THIS IS A DREAM ORIGINAL != NO CHANCE
        TALK TO THE HAND ORIGINAL
    TALK TO THE HAND SALE["plum"] == NO CHANCE
    REPEAT FRUIT, PRICE in SALE
        TALK TO THE HAND FRUIT
        TALK TO THE HAND PRICE
```

```sh
build/arnie emit-ir examples/prices.arn > build/prices.c
cc -std=c17 build/prices.c -o build/prices
build/prices
```

Expect 45 and AFFIRMATIVE followed by apple, 30, pear and 40 on separate lines. The mixed compiler and bootstrap accept either string or integer keys with scalar or record values. You can also interpolate keys and printable scalar values into a single line.

## Discard loop values

Run `build/arnie run examples/collections/discards.arn` to print Seat 1 and Seat 2, then welcome each guest. The first loop uses only the index. The second needs only the number of visits.

```text
IT'S SHOWTIME
    STAY HERE GUESTS = ["Jo", "Kim"]
    REPEAT I, _ in GUESTS
        TALK TO THE HAND "Seat {I + 1}"
    REPEAT _ in GUESTS
        TALK TO THE HAND "Welcome!"
```

When E014 flags an unused loop variable, replace just that name with `_`. Use `REPEAT _, VALUE in PAIRS` to ignore a map key, or `REPEAT _, _ in PAIRS` to ignore both positions. The collection still runs through its entries once. An empty collection skips the body.

## Iterate over a snapshot

The loop sees the original two tickets. Each visit adds a ticket to the current line, even when GO ON skips printing. The slice includes positions 1 and 2.

```text
WHAT'S IN THIS TICKET
    NAME: string

IT'S SHOWTIME
    STAY HERE GUEST = TICKET(NAME = string.concat("A", "da"))
    LIQUID METAL LINE = [GUEST, GUEST]
    REPEAT I, CURRENT_TICKET in LINE
        LINE = list.append(LINE, CURRENT_TICKET)
        WHAT IF THIS IS A DREAM I == 0
            GO ON
        TALK TO THE HAND CURRENT_TICKET.NAME
    TALK TO THE HAND list.length(LINE)
    TALK TO THE HAND LINE[1..3][0].NAME
```

Compile [snapshot.arn](https://github.com/kludw/arnie/blob/main/examples/snapshot.arn) through verified IR. Expect Ada, 4 and Ada on separate lines. The ownership report should show zero live bytes.

```sh
build/arnie emit-ir examples/snapshot.arn > build/snapshot.c
cc -std=c17 -DARNIE_ARC_STATS build/snapshot.c -o build/snapshot
build/snapshot
```

## Check a pair

The error in the last position guards the text. The early return handles failure, so the continuing path can read the text. The first call discards both results explicitly.

```text
WHAT THE HELL ARE YOU PROBLEM
    MISSING(string)

LEARN IT WELL PAIR(OK: bool) (string, PROBLEM?)
    STAY HERE TEXT = string.concat("a", "b")
    WHAT IF THIS IS A DREAM OK
        TAKE IT BACK TEXT, NO CHANCE
    TAKE IT BACK TEXT, PROBLEM.MISSING(TEXT)

LEARN IT WELL CHOOSE(OK: bool) string?
    STAY HERE TEXT, ERR = PAIR(OK)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NO CHANCE
    TAKE IT BACK TEXT

IT'S SHOWTIME
    STAY HERE _, _ = PAIR(NEGATIVE)
    STAY HERE WORD = CHOOSE(AFFIRMATIVE)
    WHAT IF THIS IS A DREAM WORD != NO CHANCE
        TALK TO THE HAND WORD
    TALK TO THE HAND NO CHANCE == CHOOSE(NEGATIVE)
```

Compile [checkedpair.arn](https://github.com/kludw/arnie/blob/main/examples/checkedpair.arn) and check that it prints ab and AFFIRMATIVE on separate lines. The ownership report should show zero live bytes.

```sh
build/arnie emit-ir examples/checkedpair.arn > build/pair.c
cc -std=c17 -DARNIE_ARC_STATS build/pair.c -o build/pair
build/pair
```

## Commands

Run these from the repository root.

```sh
./build/arnie check examples/countdown.arn --json
./build/arnie emit-c examples/countdown.arn
./build/arnie build examples/countdown.arn -o build/countdown
./build/countdown
make test
```

Check is silent on success by default. With `--json` it writes a success object to stdout or the first diagnostic to stderr. Locations are one-based byte columns. Exit status 1 indicates invalid source and 2 indicates a driver failure. Build defaults to a.out. Run builds a temporary executable, executes it, then removes it.

## Inspect local scope

Run `./build/arnie run examples/scopes.arn` to print 10 and 12. The inner block can read `PRICE`. Its own `DISCOUNT` disappears when the block ends.

```text
IT'S SHOWTIME
    STAY HERE PRICE = 12
    WHAT IF THIS IS A DREAM PRICE > 10
        STAY HERE DISCOUNT = 2
        TALK TO THE HAND PRICE - DISCOUNT
    TALK TO THE HAND PRICE
```

Run `./build/arnie check examples/scopes.arn --stats` to see `{"name_probes":4,"emitted_bytes":0,"match_dispatches":0,"match_branches":0}`. Each probe compares a local or parameter name during lookup, including duplicate checks. A check opens no output file and generates no C. Choose one of `--stats` and `--json`. With `--stats`, invalid source produces the usual text diagnostic on stderr and no statistics.

## Functions and effects

A function is pure unless its declaration starts with `DO IT`. A pure function can change its own local variables and call other pure functions. The entry block can perform effects. A pure function cannot print or call a function marked `DO IT`, even inside a nested expression.

```text
LEARN IT WELL SUM_TO(N: int, TOTAL: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK TOTAL
    TAKE IT BACK SUM_TO(N - 1, TOTAL + N)

DO IT LEARN IT WELL REPORT(VALUE: int) void
    TALK TO THE HAND "Sum of 1 through 100"
    TALK TO THE HAND VALUE
    TAKE IT BACK

IT'S SHOWTIME
    REPORT(SUM_TO(100, 0))
```

Run `./build/arnie run examples/functions.arn`. The last line prints 5050. The recursive call replaces the current parameters and restarts the function without growing the stack.

- Declare each parameter type and every result type. The current compiler accepts int, string, bool, records, enums and a void result. Parameters are immutable. Use `_: int` for a deliberately unused argument.
- Write `TAKE IT BACK value` for a result or bare `TAKE IT BACK` for void. Both arms of a conditional must return if execution would otherwise reach the end of a function.
- Call a void function as a statement. Bind a returned value, use it in an expression or explicitly discard it with `STAY HERE _ = CALL()`.
- A function can call a later declaration. Arguments evaluate in source order. Only direct self-calls in returned expressions get guaranteed constant-stack execution. Ordinary and mutual recursion can exhaust the host stack.

## Keep recursion within the stack

Run `build/arnie run examples/functions/recursion.arn`. COUNT needs a frame for each pending addition. COUNT_FROM passes the running total into a direct self-call and reuses one frame. Expect 8 and 2000000.

```text
LEARN IT WELL COUNT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + COUNT(N - 1)

LEARN IT WELL COUNT_FROM(N: int, TOTAL: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK TOTAL
    TAKE IT BACK COUNT_FROM(N - 1, TOTAL + 1)

IT'S SHOWTIME
    TALK TO THE HAND COUNT(8)
    TALK TO THE HAND COUNT_FROM(2000000, 0)
```

Try changing COUNT(8) to COUNT(2000000) in a copy. With the default macOS ARM64 stack, the first call stops the program with status 1 and `line 1: stack exhausted` on stderr. The line identifies the function declaration. A multi-file program also reports the file and byte column. The exact depth depends on the thread and frame size. For unbounded input, use a loop or return a direct self-call with no pending work. Mutual calls and callbacks can still grow the stack.

## Enums

Use an enum when a value has several possible forms. A pending delivery needs no details. A sent delivery carries a destination and a parcel count.

```text
WHAT THE HELL ARE YOU DELIVERY
    PENDING
    SENT(string, int)

LEARN IT WELL SHIPPED(CODE: string) DELIVERY
    TAKE IT BACK DELIVERY.SENT(CODE, 2)

IT'S SHOWTIME
    STAY HERE ORDER = SHIPPED("North")
    TALK TO THE HAND ORDER != DELIVERY.PENDING
    TALK TO THE HAND ORDER == DELIVERY.SENT("North", 3)
```

Run `./build/arnie run examples/enums.arn`. The order has shipped, so the first comparison prints AFFIRMATIVE. The parcel counts differ, so the second prints NEGATIVE. Use a bare variant such as `DELIVERY.PENDING` for a unit value. Supply each payload in declaration order using int, float, bool, string or bytes. Only values of the same enum can be compared. The bootstrap supports equality and inequality. Print individual payloads instead of printing an enum directly.

### Match a delivery

Run `./build/arnie run examples/match.arn` to print 0 and 3. The first arm handles pending deliveries. The second ignores the destination with `_` and names the parcel count.

```text
WHAT THE HELL ARE YOU DELIVERY
    PENDING
    SENT(string, int)

LEARN IT WELL PARCELS(ORDER: DELIVERY) int
    HOW DO I LOOK ORDER
        PENDING
            TAKE IT BACK 0
        SENT(_, COUNT)
            TAKE IT BACK COUNT

IT'S SHOWTIME
    TALK TO THE HAND PARCELS(DELIVERY.PENDING)
    TALK TO THE HAND PARCELS(DELIVERY.SENT("London", 3))
```

Without a fallback, give each variant exactly one arm, in any order. The compiler checks coverage even for a known value. Names like `COUNT` are immutable and visible only inside their arm. You can write `COUNT: int` to check the declared payload type. Use a separate underscore for each unused payload.

### Find a train platform

Run `build/arnie run examples/functions/platform.arn`. Only a boarding train has a platform. Ignore the train number with `_` and return the track. The delayed and cancelled trains both print `-`.

```text
WHAT THE HELL ARE YOU TRAIN
    BOARDING(int, string)
    DELAYED(int)
    CANCELLED

LEARN IT WELL PLATFORM(STATUS: TRAIN) string
    HOW DO I LOOK STATUS
        BOARDING(_, TRACK)
            TAKE IT BACK TRACK
        I GUESS NOT
            TAKE IT BACK "-"

IT'S SHOWTIME
    TALK TO THE HAND PLATFORM(TRAIN.BOARDING(42, "4"))
    TALK TO THE HAND PLATFORM(TRAIN.DELAYED(15))
    TALK TO THE HAND PLATFORM(TRAIN.CANCELLED)
```

Put `I GUESS NOT` last, after at least one named arm. It handles every remaining variant without binding a payload. The compiler rejects a fallback when every variant already has an arm. Leave it out when a new variant should prompt a review of this match.

### Count match arms

Run `./build/arnie run examples/dispatch.arn`. The single line `read` shows the function ran once. Only the selected arm prints its value, 42.

```text
WHAT THE HELL ARE YOU SIGNAL
    IDLE
    READY(int)
    DONE

DO IT LEARN IT WELL READ_SIGNAL() SIGNAL
    TALK TO THE HAND "read"
    TAKE IT BACK SIGNAL.READY(42)

IT'S SHOWTIME
    HOW DO I LOOK READ_SIGNAL()
        DONE
            TALK TO THE HAND "done"
        READY(VALUE)
            TALK TO THE HAND VALUE
        IDLE
            TALK TO THE HAND "idle"
```

Use `./build/arnie check examples/dispatch.arn --stats` to see one dispatch and three branches. The counts include all arms even when the program runs only one.

### Inspect enum storage

Run `./build/arnie layout examples/layout.arn` to inspect this program without running it.

```text
WHAT THE HELL ARE YOU LIGHT
    OFF
    ON

WHAT THE HELL ARE YOU REPLY
    EMPTY
    PAIR(bool, int)
    TEXT(string)
    FLAGS(bool, bool)

IT'S SHOWTIME
    TALK TO THE HAND LIGHT.ON != LIGHT.OFF
    TALK TO THE HAND REPLY.FLAGS(AFFIRMATIVE, NEGATIVE) != REPLY.EMPTY
```

On macOS ARM64, Light needs a one-byte tag. Reply uses 24 bytes. Its tag takes one byte and seven bytes of padding place the shared payload at offset 8. Pair needs 16 bytes because its integer follows a padded boolean. Text and Flags reuse that space. Run the example with `./build/arnie run examples/layout.arn` to see both comparisons print AFFIRMATIVE.

## Indexed expression trees

Run `./build/arnie run examples/tree.arn` to visit a unary minus and its operand. The root map finds node 1. Its left index points to node 0. Each lookup or optional field needs a named guard before use. Output is `-` followed by `4` on the next line.

```text
WHAT'S IN THIS TREE
    NODES: [NODE]
    ROOTS: {string: int}

WHAT'S IN THIS NODE
    TOKEN: TOKEN
    LEFT: int?

WHAT'S IN THIS TOKEN
    TEXT: string

IT'S SHOWTIME
    STAY HERE LEAF = NODE(TOKEN = TOKEN(TEXT = "4"), LEFT = NO CHANCE)
    STAY HERE PARENT = NODE(TOKEN = TOKEN(TEXT = "-"), LEFT = 0)
    STAY HERE CURRENT_TREE = TREE(NODES = [LEAF, PARENT], ROOTS = {"expr": 1})
    STAY HERE ROOT = CURRENT_TREE.ROOTS["expr"]
    WHAT IF THIS IS A DREAM ROOT != NO CHANCE
        TALK TO THE HAND CURRENT_TREE.NODES[ROOT].TOKEN.TEXT
        STAY HERE CHILD = CURRENT_TREE.NODES[ROOT].LEFT
        WHAT IF THIS IS A DREAM CHILD != NO CHANCE
            TALK TO THE HAND CURRENT_TREE.NODES[CHILD].TOKEN.TEXT
```

Records can hold other records, enums, lists, maps and optionals. Field types can be declared later. Every chain of field types must end, even through a collection or optional. Use integer links for recursive data. List access checks bounds but cannot detect a loop of valid indices. Keep large trees in lists because deep or wide records copied by value can exceed native compiler or stack limits.

## Read a frame

A frame contains a header and a payload. Pass the whole frame to SIZE to count its bytes. BODY returns the payload so you can keep it while replacing the frame.

```text
WHAT'S IN THIS FRAME
    HEADER: bytes
    PAYLOAD: bytes

LEARN IT WELL SIZE(F: FRAME) int
    TAKE IT BACK bytes.length(F.HEADER) + bytes.length(F.PAYLOAD)

LEARN IT WELL BODY(F: FRAME) bytes
    TAKE IT BACK F.PAYLOAD

IT'S SHOWTIME
    LIQUID METAL F = FRAME(HEADER = bytes.encode("v1"), PAYLOAD = bytes.concat(bytes.encode("he"), bytes.encode("llo")))
    TALK TO THE HAND SIZE(F)
    STAY HERE SAVED = BODY(F)
    F = FRAME(HEADER = bytes.encode("v2"), PAYLOAD = bytes.encode(""))
    TALK TO THE HAND SIZE(F)
    TALK TO THE HAND SAVED == bytes.encode("hello")
```

Run `build/arnie run examples/binary/read_frame.arn`. The first frame has seven bytes. The second has two. The final line prints AFFIRMATIVE because SAVED still holds the first payload. In both native drivers SIZE can borrow the buffers from its caller. BODY keeps a reference for the payload it returns.

## Immutable records

Declare a type with `WHAT'S IN THIS`. Give each field an uppercase name and a parameter type. Construct a value by naming every field once. Expressions run left to right in the order written, even when the declaration uses a different order.

```text
WHAT'S IN THIS TICKET
    SEAT: int
    ZONE: string
    VALID: bool

LEARN IT WELL MOVE(CURRENT_TICKET: TICKET, SEAT: int) TICKET
    TAKE IT BACK TICKET(ZONE = CURRENT_TICKET.ZONE, VALID = CURRENT_TICKET.VALID, SEAT = SEAT)

IT'S SHOWTIME
    STAY HERE ORIGINAL = TICKET(SEAT = 7, ZONE = "North", VALID = AFFIRMATIVE)
    STAY HERE UPDATED = MOVE(ORIGINAL, 12)
    TALK TO THE HAND UPDATED.ZONE
    TALK TO THE HAND ORIGINAL.SEAT
    TALK TO THE HAND UPDATED.SEAT
```

Run `./build/arnie run examples/records.arn`. It prints North, 7 and 12 on separate lines. The function returns a new ticket and the original keeps its seat. You can reassign a whole `LIQUID METAL` binding to another value of the same record type. Individual fields stay immutable. Select a field with a dot to print it. You can also [compare whole records](#compare-two-trips).

## Extend a booking

To add a night, put the original booking first and name just the field that changes.

```text
WHAT'S IN THIS BOOKING
    GUEST: string
    ROOM: int
    NIGHTS: int

IT'S SHOWTIME
    STAY HERE FIRST = BOOKING(GUEST = "Ada", ROOM = 12, NIGHTS = 2)
    STAY HERE LONGER = BOOKING(FIRST, NIGHTS = FIRST.NIGHTS + 1)
    TALK TO THE HAND LONGER.GUEST
    TALK TO THE HAND FIRST.NIGHTS
    TALK TO THE HAND LONGER.NIGHTS
```

Run `build/arnie run examples/collections/booking.arn`. It prints `Ada`, `2` and `3` on separate lines. Both bookings keep the same room. To move the guest as well, use `BOOKING(FIRST, NIGHTS = FIRST.NIGHTS + 1, ROOM = 14)`.

The native drivers evaluate the original once, then each replacement once from left to right. Name at least one field and use each name at most once. To keep every field, bind the original directly.

## Format a file

```sh
./build/arnie fmt examples/functions.arn --stdout
./build/arnie fmt examples/functions.arn
./build/arnie fmt examples/functions.arn --check
```

The first command previews the result. The second replaces a changed file atomically. The last command leaves it untouched and exits with status 1 if a change is needed. Both flags also work before the file name.

To preview a buffer from standard input, run `./build/arnie fmt - --stdout < examples/preview.arn`. The preview preserves both comments. Run the program with `./build/arnie run examples/preview.arn` to print 12.

```text
# Count both rows.
IT'S SHOWTIME
    STAY HERE SEATS = 7 + 5  # front and back
    TALK TO THE HAND SEATS
```

Only preview treats `-` as standard input. Use `./-` to preview a file named `-`. Diagnostics label the stream `<stdin>`. A failed validation produces no preview. The formatter needs temporary space for the formatted candidate.

File input must be a regular file. It maps consistent space indentation to four spaces per level, normalises operator and delimiter spacing, separates declarations, preserves string contents and comments, and writes LF with a final newline. It refuses tab indentation and inconsistent dedents. It checks the formatted candidate using the compiler before writing. A type error, unused binding or incomplete program therefore blocks formatting in this bootstrap.

### Format a nested module

In examples/nested, main.arn calls OUTER.ANSWER(). The library in OUTER/lib.arn calls INNER.DOUBLE(21). Both directories sit beside main.arn.

```sh
compiler="$PWD/build/arnie"
(
    cd examples/nested || exit 1
    "$compiler" run main.arn
    "$compiler" fmt OUTER/lib.arn --stdout
    cd OUTER || exit 1
    "$compiler" fmt lib.arn --check
)
```

Expect `42`, then the source of OUTER/lib.arn. The final check succeeds silently. To format the file in place, run `build/arnie fmt examples/nested/OUTER/lib.arn` from the checkout. A missing INNER prevents both preview and replacement.

## Diagnostics

Run `./build/arnie run examples/diagnostics.arn` to print 2.

```text
LEARN IT WELL PICK(_: string, COUNT: int) int
    TAKE IT BACK COUNT

IT'S SHOWTIME
    TALK TO THE HAND PICK("🌍é", 2)
```

Replace the second argument with `NEGATIVE` in a copy and compare both views.

```sh
sed 's/, 2)/, NEGATIVE)/' examples/diagnostics.arn > build/wrong.arn
./build/arnie check build/wrong.arn
./build/arnie check build/wrong.arn --json
```

E010 points to line 5, byte column 37. With LF endings, bytes 120 through 127 spell `NEGATIVE`. In JSON, `start` is 120 and `end` is 128. The checker expected `int` and received `bool`. The related location identifies `COUNT` on line 1. Pass an integer to fix the call.

| Code | Meaning |
|---|---|
| E014 | Unused local or parameter |
| E017 | Missing signature type or parameter list, unknown type or unsupported field or payload type |
| E018 | Pure function attempted an effect |
| E019 | Unknown function or built-in call |
| E020 | Unused result, unchecked error or void call used as a value |
| E021 | Wrong argument or result target count |
| E022 | Missing, misplaced or incorrectly typed return |
| E023 | Redundant DO IT declaration |
| E024 | Invalid variant or named construction, unknown field or unsupported method |

### Diagnose a built-in call

Run `build/arnie run examples/functions/builtin_calls.arn` to print `blue`. The call to `string.cut` returns one list. Check its length before reading either part. Square brackets look up a map key and return an optional value.

```text
IT'S SHOWTIME
    STAY HERE PAIR = string.cut("team=blue", "=")
    WHAT IF THIS IS A DREAM list.length(PAIR) == 2
        STAY HERE LABELS = {PAIR[0]: PAIR[1]}
        STAY HERE TEAM = LABELS["team"]
        WHAT IF THIS IS A DREAM TEAM != NO CHANCE
            TALK TO THE HAND TEAM
```

Try one edit at a time in a copy. Use `build/arnie check build/edit.arn --json` to see the byte range and suggestion.

| Change | What to fix |
|---|---|
| Replace `LABELS["team"]` with `map.get(LABELS, "team")` | E019 underlines `map.get`. Restore the bracket lookup. |
| Replace `PAIR =` with `KEY, VALUE =` | E021 underlines `string.cut`. Use one target for the entire list. |
| Remove the second argument of `string.cut` | E021 asks for the argument count in the signature. Restore the separator. |
| Rename the binding `PAIR` to `pair` | E004 asks for a user name in SCREAMING_SNAKE_CASE. |

An unknown host call such as `ioMissing()` also gives E019. With `ioHttpServe(SERVER, 2, 10, REPLY)`, E021 identifies the call. Supply the missing timeout in milliseconds before the handler, as in `ioHttpServe(SERVER, 2, 10, 2000, REPLY)`.

## Bootstrap profile

The bootstrap covers enums, immutable records, typed functions, explicit returns, effect checking, formatting, an entry block, immutable and mutable locals, int, float, bool, bytes, immutable strings, lists, maps keyed by strings or integers, ordered sets, arithmetic, comparisons, branches, conditional loops and console output. See the [specification](./spec.html) for the wider design.

Nested patterns and concurrency are planned work. Callback parameters and returns support scalar signatures.

## Referring to later declarations

Run `./build/arnie run examples/declarations.arn`. The function can use a type declared later in the file. The constructor lists the last field first. The result is 10 because field names determine which values the function reads.

```text
LEARN IT WELL TOTAL(CURRENT_BATCH: BATCH) int
    TAKE IT BACK CURRENT_BATCH.FIRST + CURRENT_BATCH.LAST

WHAT'S IN THIS BATCH
    FIRST: int
    SECOND: int
    THIRD: int
    FOURTH: int
    LAST: int

IT'S SHOWTIME
    STAY HERE CURRENT_BATCH = BATCH(LAST = 8, FIRST = 2, SECOND = 3, THIRD = 4, FOURTH = 5)
    TALK TO THE HAND TOTAL(CURRENT_BATCH)
```

## Optional values

Run `./build/arnie run examples/optional.arn`. The first call passes a present zero. The second passes an absent value and returns early. Output is 0 followed by -1.

```text
LEARN IT WELL SCORE(VALUE: int?) int
    WHAT IF THIS IS A DREAM VALUE == NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK VALUE

IT'S SHOWTIME
    TALK TO THE HAND SCORE(0)
    TALK TO THE HAND SCORE(NO CHANCE)
```

Use an optional scalar, record or enum in local annotations, parameters and results. An empty string and NEGATIVE are present values. Give a bare absence a type, as in `STAY HERE NAME: string? = NO CHANCE`. A guard such as `NAME != NO CHANCE` lets the true branch read the string. After assignment, check again.

### Check two optionals together

Run `build/arnie run examples/functions/compound_proofs.arn`. The first rectangle has area 42. Each missing dimension gives 0.

```text
LEARN IT WELL AREA(WIDTH: int?, HEIGHT: int?) int
    WHAT IF THIS IS A DREAM WIDTH == NO CHANCE || HEIGHT == NO CHANCE
        TAKE IT BACK 0
    TAKE IT BACK WIDTH * HEIGHT

IT'S SHOWTIME
    TALK TO THE HAND AREA(6, 7)
    TALK TO THE HAND AREA(NO CHANCE, 7)
    TALK TO THE HAND AREA(6, NO CHANCE)
```

The return inside the branch handles either missing dimension. Reaching the multiplication means both checks were false, so both numbers are present. You can also multiply inside the true branch of `WIDTH != NO CHANCE && HEIGHT != NO CHANCE`. Each later operand of that conjunction can use the values checked so far.

Keep the comparisons in the condition. A stored boolean carries no proof. With `WIDTH != NO CHANCE || HEIGHT != NO CHANCE`, the first check can succeed before the second runs. Neither value is safe to read in that branch. For a call with a final optional error, check the original error separately before reading any guarded result.

### Rechecking after a branch

Run `./build/arnie run examples/flow.arn`. The first call prints 42 and the second prints 0. Only the path past the first return has a proven value. The reset branch can clear that value.

```text
LEARN IT WELL ADJUST(RESET: bool) int
    LIQUID METAL N: int? = 42
    WHAT IF THIS IS A DREAM N == NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM RESET
        N = NO CHANCE
    WHAT IF THIS IS A DREAM N == NO CHANCE
        TAKE IT BACK 0
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND ADJUST(NEGATIVE)
    TALK TO THE HAND ADJUST(AFFIRMATIVE)
```

Remove lines 7 and 8 to see E010 on the final return. The note points to the reassignment on line 6, column 9. Recheck after the branches meet, even when only one branch changed the value.

## Multiple results

Run `./build/arnie run examples/returns.arn`. The first call prints 42. In the second call, the early return produces -1 before the program can read the placeholder zero.

```text
WHAT THE HELL ARE YOU PROBLEM
    MISSING

LEARN IT WELL FETCH(OK: bool) (int, PROBLEM?)
    WHAT IF THIS IS A DREAM OK
        TAKE IT BACK 42, NO CHANCE
    TAKE IT BACK 0, PROBLEM.MISSING

LEARN IT WELL ANSWER(OK: bool) int
    STAY HERE DATA, ERR = FETCH(OK)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK DATA

IT'S SHOWTIME
    TALK TO THE HAND ANSWER(AFFIRMATIVE)
    TALK TO THE HAND ANSWER(NEGATIVE)
```

When returning separate expressions, give one per position in left-to-right order. Bind one name or `_` per position. For example, `STAY HERE _, _ = FETCH(OK)` discards both results. To keep just the error, write `STAY HERE _, ERR = FETCH(OK)` and test or return it.

The bootstrap treats any final optional enum in a list of two or more results as an error. Keep it whenever you keep a preceding value. Test the original error directly against `NO CHANCE`. A copied error or a stored comparison cannot establish success. A check on only one branch cannot protect a read after the branches rejoin.

### Forward a complete result list

Run `build/arnie run examples/functions/forward.arn`. The first path is inside the reports directory, so the program prints `today`. The second path starts at the filesystem root. Comparing it with a relative base fails, and the program prints `different roots`.

```text
LEARN IT WELL RELATIVE(PATH: string) (string, IoError?)
    TAKE IT BACK ioRel("reports", PATH)

LEARN IT WELL LABEL(PATH: string) string
    STAY HERE NAME, ERR = RELATIVE(PATH)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK "different roots"
    TAKE IT BACK NAME

IT'S SHOWTIME
    TALK TO THE HAND LABEL("reports/today")
    TALK TO THE HAND LABEL("/reports/today")
```

`RELATIVE` calls `ioRel` once and returns both results directly. The result count and each type must match in order, including the optional error. You can put parentheses around the whole call. To change a result, bind the list first and check the error before reading the data. Here `LABEL` does that check.

## Finding the right error

Run `./build/arnie run examples/provenance.arn`. It prints 11 and 20. Each underscore drops one value. Each check protects only values from its own call.

```text
WHAT THE HELL ARE YOU PROBLEM
    MISSING

LEARN IT WELL PAIR(N: int) (int, int, PROBLEM?)
    TAKE IT BACK N, N + 1, NO CHANCE

IT'S SHOWTIME
    STAY HERE _, LEFT, FIRST = PAIR(10)
    STAY HERE RIGHT, _, SECOND = PAIR(20)
    WHAT IF THIS IS A DREAM FIRST == NO CHANCE
        TALK TO THE HAND LEFT
    WHAT IF THIS IS A DREAM SECOND == NO CHANCE
        TALK TO THE HAND RIGHT
```

In a copy, change line 11 to print `RIGHT`. Run `./build/arnie check copy.arn --json`. E010 marks `RIGHT` at line 11, column 26. The two `related` entries identify `SECOND` at line 9, column 25 and then `PAIR(20)` at column 34. Move the read under the second check. If you discard the error while keeping a value, E020 marks that underscore and relates the call.

## Running tests

Save this as `examples/testing.arn` or use the copy in the repository.

```text
LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

COME OVER AND FIND OUT "positive"
    NO FEAR DOUBLE(3) == 6

COME OVER AND FIND OUT "zero"
    TALK TO THE HAND "checking zero"
    NO FEAR DOUBLE(0) == 0

IT'S SHOWTIME
    TALK TO THE HAND DOUBLE(21)
```

Run `./build/arnie test examples/testing.arn`. Both cases pass and the second prints `checking zero`. The entry runs only with an ordinary program invocation such as `./build/arnie run examples/testing.arn`, which prints 42.

Change 6 to 7 in the first assertion and add `--json` to the test command. The first case reports the value false and the expression's location. The second still runs. The command returns 1. A test file can omit the entry. Use `NO FEAR` only inside a test and supply a bool.

## Test a timeout without sleeping

Run `build/arnie test examples/tasks/deterministic.arn --deterministic`. Both cases pass. The first waits one simulated minute. Cancellation wins at exactly 60,000 ms and the test writes a file. The second starts at zero with an empty working directory.

```text
LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

COME OVER AND FIND OUT "timeout"
    HE HAD TO SPLIT
        STAY HERE A = STEP(1)
        STAY HERE B = STEP(2)
    STAY HERE Q = task.queue([A, B], 1)
    STAY HERE FIRST = task.receive(Q)
    NO FEAR FIRST != NO CHANCE && FIRST == 2
    STAY HERE H = task.deadline(60000)
    STAY HERE DONE = task.wait(H, 60000)
    NO FEAR DONE != NO CHANCE && !DONE
    STAY HERE NOW = time.monotonic()
    NO FEAR NOW != NO CHANCE && NOW == 60000
    STAY HERE ERR = ioWrite("scratch", bytes.encode("timeout"))
    NO FEAR ERR == NO CHANCE

COME OVER AND FIND OUT "fresh case"
    STAY HERE START = time.wall()
    NO FEAR START != NO CHANCE && START == 0
    STAY HERE NAMES, ISSUE = ioDirectory(".")
    WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
        NO FEAR list.length(NAMES) == 0
    I GUESS NOT
        NO FEAR NEGATIVE

IT'S SHOWTIME
    TALK TO THE HAND STEP(1)
```

Change the delay in `task.wait` to 59,999 ms (write `59999` in the program). The wait now finishes before the deadline, so the first assertion about DONE fails. The runner still cleans up and runs the second case.

Tasks run inline in launch order. Queue items arrive when requested. Use relative paths for scratch files and pass an explicit path for any fixture outside the case directory. External services and subprocesses still use real time. Run ordinary tests separately to exercise thread scheduling.

## Replay a property

A property describes a rule for every generated input. Save this as `examples/properties.arn` or use the included file.

```text
LEARN IT WELL SQUARE(N: int) bool
    TAKE IT BACK N * N >= 0

IT'S SHOWTIME
    TALK TO THE HAND SQUARE(10)
```

Run `build/arnie test examples/properties.arn --property SQUARE --seed 42`. The runner checks 100 inputs between −1000 and 1000. This bound keeps the square in range. A passing sample gives evidence for the rule within that range.

To see a failure, change `N * N >= 0` to `N * N < 100` in a copy and repeat the command on that file. Trial 1 fails for 656. The runner tries smaller values and prints `fixture=SQUARE(10)`. Evaluate that call directly or save `NO FEAR SQUARE(10)` inside a test. Restore the original comparison and run seed 42 again to check the repair on the same inputs.

Use a pure function taking one int and returning one bool. The native runner checks the whole file and executes only the selected property. Each trial starts a process and has no timeout.

## Measuring native code

Save this as `examples/benchmark.arn` or use the included example.

```text
LEARN IT WELL CHECKSUM(N: int) int
    LIQUID METAL I = 0
    LIQUID METAL SUM = 0
    REPEAT I < N
        SUM += I
        I += 1
    TAKE IT BACK SUM

LET'S KICK SOME ICE "sum to 999"
    TAKE IT BACK CHECKSUM(1000)

IT'S SHOWTIME
    TALK TO THE HAND CHECKSUM(1000)
```

Run `./build/arnie run examples/benchmark.arn` to check the answer, 499500. Then run `./build/arnie bench examples/benchmark.arn --json`. Look for the same checksum. Compare `median_ns` with `mad_ns` to see how much the batches vary. Each sample covers 64 calls. Divide the median by 64 for an estimate per call. Drop `--json` for a short report.

Use a pure block and return an int with `TAKE IT BACK`. Keep printing in the entry. The runner compiles once and skips the entry and tests. Two warmup batches precede nine measured batches. Local initialization inside the block counts towards the time.

## Compare sales and outages

Run `build/arnie run examples/reference.arn`. The first result is 114 from three two-digit sales of 12, 99 and 03 cents. The second is 4 for the longest run of missed heartbeats. Both inputs cross a chunk boundary.

Try the smaller example below. Each call joins the chunks once. Save it as `build/join.arn` and run `build/arnie bench build/join.arn --json`. Expect checksum 6 and 576 allocations over 576 measured operations.

```text
LEARN IT WELL SIZE(LEFT: string, RIGHT: string) int
    TAKE IT BACK bytes.length(bytes.encode(string.concat(LEFT, RIGHT)))

LET'S KICK SOME ICE "join"
    TAKE IT BACK SIZE("129", "903")

IT'S SHOWTIME
    TALK TO THE HAND SIZE("129", "903")
```

With Go on PATH, compare all three languages on longer inputs.

```sh
python3 tests/reference.py build/arnie
python3 tools/reference.py build/arnie build/reference.json
```

Read [the measurements](./performance.html#independent-reference-workloads) for the timing units, error cases and differences in allocation accounting.

## Join strings

Run `./build/arnie run examples/strings.arn`. The first line prints Hello, Ada! and the second prints Hello, Ada. The label keeps its original text after the function returns and after the second concatenation.

```text
WHAT'S IN THIS LABEL
    TEXT: string

LEARN IT WELL GREET(NAME: string) LABEL
    STAY HERE MESSAGE = string.concat("Hello, ", NAME)
    TAKE IT BACK LABEL(TEXT = MESSAGE)

IT'S SHOWTIME
    STAY HERE GREETING = GREET("Ada")
    TALK TO THE HAND string.concat(GREETING.TEXT, "!")
    TALK TO THE HAND GREETING.TEXT
```

Pass exactly two strings to `string.concat`. The compiler manages their lifetimes automatically.

## Interpolate values

Run `./build/arnie run examples/interpolation.arn` to print `{Zoë} scored 10. Ready? AFFIRMATIVE`.

{% raw %}
```text
IT'S SHOWTIME
    STAY HERE NAME = "Zoë"
    STAY HERE SCORE = 9
    TALK TO THE HAND "\{{NAME}\} scored {SCORE + 1}. Ready? {SCORE > 0}"
```
{% endraw %}

Use `\{` and `\}` for literal braces. Each expression runs once from left to right. Use string, int, float or bool expressions, including calls. Empty strings add no bytes. A single interpolation allocates one result even with many parts. Nested calls and interpolations can allocate their own results.

## Search and split binary data

Run `build/arnie run examples/binary/search.arn`. The frame holds a single byte with value 255 between two zero bytes. Search finds the zeros at offsets 0 and 2. Splitting keeps both empty outer fields and the binary payload in the middle.

```text
IT'S SHOWTIME
    STAY HERE ZERO = bytes.fromInt(0)
    STAY HERE FRAME = bytes.concat(ZERO, bytes.concat(bytes.fromInt(255), ZERO))
    STAY HERE FIRST = bytes.search(FRAME, ZERO)
    STAY HERE LAST = bytes.searchLast(FRAME, ZERO)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TALK TO THE HAND FIRST
    WHAT IF THIS IS A DREAM LAST != NO CHANCE
        TALK TO THE HAND LAST
    STAY HERE PARTS = bytes.split(FRAME, ZERO)
    WHAT IF THIS IS A DREAM list.length(PARTS) == 3
        TALK TO THE HAND bytes.at(PARTS[1], 0)
```

Check each optional offset for `NO CHANCE` before using it. Search includes overlapping matches. Split skips past each separator and returns a single field on a miss. An empty separator gives one field per octet, even inside a UTF-8 character. Limit large inputs before splitting because the entire list and its fields stay in memory.

## Read UTF-8 by byte offset

Run `./build/arnie run examples/bytes.arn`. The source comment occupies 19 bytes and contains 11 code points. The five bytes starting at offset 2 spell café. Changing the exclusive end from 7 to 6 cuts through é, so decoding returns `NO CHANCE` and the program skips that print.

```text
IT'S SHOWTIME
    STAY HERE SOURCE = "# café 東京 🦋"
    STAY HERE DATA = bytes.encode(SOURCE)
    TALK TO THE HAND bytes.length(DATA)
    TALK TO THE HAND string.length(SOURCE)
    STAY HERE WORD = string.decode(bytes.slice(DATA, 2, 7))
    WHAT IF THIS IS A DREAM WORD != NO CHANCE
        TALK TO THE HAND WORD
    STAY HERE N = int.parse("-42")
    WHAT IF THIS IS A DREAM N != NO CHANCE
        TALK TO THE HAND string.fromInt(N)
```

Use `bytes.at(DATA, 0)` to read the first octet as an int. Build binary data with `bytes.concat` and `bytes.fromInt`, including zero. An index outside the data, a reversed or out-of-range slice, or an octet outside 0 through 255 stops execution with `byte range out of bounds`. Check the length before indexing.

`int.parse` accepts ASCII decimal digits with an optional leading minus. It returns `NO CHANCE` for invalid text or signed 64-bit overflow. `string.fromInt` prints the decimal digits with a minus for negative values.

## Pack a pixel

Run `build/arnie run examples/binary/octets.arn` on the mixed compiler or C bootstrap. The four numbers give the red, green, blue and alpha channels of one pixel. Each channel takes one byte.

```text
IT'S SHOWTIME
    STAY HERE CHANNELS = [255, 0, 128, 255]
    STAY HERE PIXEL = bytes.fromInts(CHANNELS)
    TALK TO THE HAND bytes.length(PIXEL)
    TALK TO THE HAND bytes.at(PIXEL, 1)
    TALK TO THE HAND bytes.at(PIXEL, 3) == CHANNELS[3]
```

The program prints 4, 0 and AFFIRMATIVE on separate lines. The zero green channel stays in place. You can still read the original list after the call.

Use `bytes.fromInts([])` for empty bytes. Check that each value lies between 0 and 255 inclusive when reading untrusted input. Like `bytes.fromInt`, the bulk call stops with `byte range out of bounds` for an invalid value.

## Schedule jobs by priority

Give each job an integer ID and a priority. Smaller priorities run first. Jobs 8 and 4 tie, so the queue serves them in arrival order.

```text
IT'S SHOWTIME
    LIQUID METAL Q = priority.new(3)
    Q = priority.push(Q, 12, 5)
    Q = priority.push(Q, 8, 1)
    Q = priority.push(Q, 4, 1)
    REPEAT priority.length(Q) > 0
        STAY HERE ID = priority.peek(Q)
        WHAT IF THIS IS A DREAM ID != NO CHANCE
            TALK TO THE HAND ID
        Q = priority.pop(Q)
```

Run `build/arnie run examples/collections/priority.arn`. Expect 8, 4 and 12 on separate lines. Check the optional ID before reading it. Removing a job from an empty queue leaves it empty.

Keep the returned [int] intact. Hand-built lists and edits to the queue metadata are unsupported. Save the previous value to keep a snapshot. Updating a shared queue copies its contents.

Use priority.length to count jobs. An invalid capacity gives length -1. Compare the count before and after a push to detect a declined job. This queue has room for only one job, so the program prints `Queue full`.

```text
IT'S SHOWTIME
    LIQUID METAL Q = priority.push(priority.new(1), 8, 1)
    STAY HERE BEFORE = priority.length(Q)
    Q = priority.push(Q, 4, 1)
    WHAT IF THIS IS A DREAM priority.length(Q) == BEFORE
        TALK TO THE HAND "Queue full"
```

## Work with bit masks

Run `build/arnie run examples/binary/masks.arn`. The value 5 has the flags for 4 and 1 set. Each line starts with the original flags.

```text
IT'S SHOWTIME
    STAY HERE FLAGS = 5
    TALK TO THE HAND int.bitAnd(FLAGS, 4)
    TALK TO THE HAND int.bitOr(FLAGS, 2)
    TALK TO THE HAND int.bitXor(FLAGS, 1)
    TALK TO THE HAND int.bitAnd(FLAGS, int.bitNot(4))
```

The first line prints 4 because that flag is set. OR sets the flag for 2 and prints 7. XOR toggles the flag for 1 off and prints 4. Finally, `int.bitNot(4)` flips all 64 bits of 4, giving −5. AND with this mask clears the flag for 4 and leaves 1.

## Follow a counter across the sign bit

Run `build/arnie run examples/binary/counter.arn`. Imagine a 64-bit counter that uses every bit. Arnie prints the value as a signed int, so the number becomes negative when the top bit turns on.

```text
IT'S SHOWTIME
    STAY HERE TOP_BIT = int.shiftLeft(1, 63)
    STAY HERE BEFORE = int.wrappingSub(TOP_BIT, 1)
    STAY HERE AFTER = int.wrappingAdd(BEFORE, 1)
    TALK TO THE HAND BEFORE
    TALK TO THE HAND AFTER
    TALK TO THE HAND int.shiftRight(AFTER, 63)
    TALK TO THE HAND int.wrappingMul(AFTER, 2)
```

Shifting 1 left by 63 sets only the sign bit. Subtracting 1 with wrapping gives 9223372036854775807. Adding 1 with wrapping takes the counter to −9223372036854775808. A logical right shift brings the top bit down to bit zero and prints 1. Doubling the counter drops the top bit and prints 0.

Both shifts fill empty positions with zeros. Keep the count in 0 through 63. A count of 64 fails. Use ordinary `+`, `-` and `*` when overflow should stop the calculation.

## Count and rotate bits

Run `build/arnie run examples/binary/bits.arn`. The low four bits of 12 are 1100. The two set bits have 60 zeros before them and two after them.

```text
IT'S SHOWTIME
    STAY HERE MASK = 12
    TALK TO THE HAND int.onesCount(MASK)
    TALK TO THE HAND int.leadingZeros(MASK)
    TALK TO THE HAND int.trailingZeros(MASK)
    TALK TO THE HAND int.rotateLeft(MASK, -2)
    TALK TO THE HAND int.rotateLeft(1, -1)
```

A negative count turns the bits right. Moving 1100 right by two gives 3. Moving 1 right by one wraps the low bit into the sign position, producing −9223372036854775808. A full turn of 64 leaves the value unchanged.

## Convert integer bases

Run `build/arnie run examples/numeric/bases.arn`. The hexadecimal input represents −42. The program prints `-101010` in binary. Guard both results because either base could be invalid.

```text
IT'S SHOWTIME
    STAY HERE N = int.parseBase("-002A", 16)
    WHAT IF THIS IS A DREAM N != NO CHANCE
        STAY HERE S = string.fromIntBase(N, 2)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            TALK TO THE HAND S
```

Use bases 2 through 36. Input accepts both cases of ASCII letters, an optional minus and leading zeros. Output uses lowercase and removes padding. For example, `-000` becomes `0`. As with decimal parsing, spaces and a plus sign fail.

Compared with Go’s [strconv.ParseInt](https://pkg.go.dev/strconv#ParseInt) and [FormatInt](https://pkg.go.dev/strconv#FormatInt), Arnie fixes the width at 64 signed bits, rejects plus and has no base-zero inference or digit separators. Parsing failures give one absent value without a separate error or a saturated result. Formatting also returns an optional.

## Replay a draw

Run `build/arnie run examples/random/replay.arn`. Save the seed and index of a failing test case to reproduce it later. The loop prints three draws from seed zero. The last call repeats the second draw, 3980143261097177850.

```text
IT'S SHOWTIME
    LIQUID METAL I = 0
    REPEAT I < 3
        TALK TO THE HAND random.at(0, I)
        I += 1
    TALK TO THE HAND random.at(0, 1)
```

Use `random.entropy()` in an entry point or DO IT function for a fresh seed. Check the optional before using it. This example reports failure explicitly.

```text
IT'S SHOWTIME
    STAY HERE SEED = random.entropy()
    WHAT IF THIS IS A DREAM SEED != NO CHANCE
        TALK TO THE HAND random.at(SEED, 0)
    I GUESS NOT
        TALK TO THE HAND "No entropy available"
```

## Count seeds

Run `build/arnie run examples/random/entropy.arn`. This program prints 33 after two successful macOS reads. If either read fails, it reports the failure without printing a partial count or any seeds.

```text
DO IT LEARN IT WELL COUNT_SEEDS() int?
    LIQUID METAL I = 0
    REPEAT I < 33
        STAY HERE SEED = random.entropy()
        WHAT IF THIS IS A DREAM SEED == NO CHANCE
            TAKE IT BACK NO CHANCE
        I += 1
    TAKE IT BACK I

IT'S SHOWTIME
    STAY HERE COUNT = COUNT_SEEDS()
    WHAT IF THIS IS A DREAM COUNT != NO CHANCE
        TALK TO THE HAND COUNT
    I GUESS NOT
        TALK TO THE HAND "No entropy available"
```

The first draw fills a thread’s buffer with 32 words. Each call consumes a separate word. The 33rd call needs a refill. Equal numbers can occur by chance. A buffered draw can succeed even when the host would refuse a new read.

## Read and write durations

Run `build/arnie run examples/time/duration.arn`. The program prints 3723004 and then 1h2m3.004s. Guard the parsed value before using it. A leading minus applies to the whole duration, so `-1m30s` means −90000 milliseconds.

```text
IT'S SHOWTIME
    STAY HERE MS = time.parseDuration("1h2m3.004s")
    WHAT IF THIS IS A DREAM MS != NO CHANCE
        TALK TO THE HAND MS
        TALK TO THE HAND time.formatDuration(MS)
```

Use h, m, s or ms. Each part must represent whole milliseconds. For example, `1.5m` gives 90000, while `0.0001s` gives NO CHANCE. The formatter drops zero parts and trailing fractional zeros, so `60.000s` becomes `1m`.

## Resolve a local time

Run `build/arnie run examples/time/zones.arn`. In New York, the clock jumps past 02:00 in March and passes 01:30 twice in November. Both checks print AFFIRMATIVE. If you know which occurrence you need, supply its explicit offset to `time.parse`, for example `2024-11-03T01:30:00-04:00` for the earlier one.

```text
IT'S SHOWTIME
    STAY HERE NY = "America/New_York"
    TALK TO THE HAND time.parseLocal("2024-03-10T02:00:00", NY) == NO CHANCE
    TALK TO THE HAND time.parseLocal("2024-11-03T01:30:00", NY) == NO CHANCE
    STAY HERE INSTANT = time.parseLocal("1970-01-01T05:30:00.123", "Asia/Kolkata")
    WHAT IF THIS IS A DREAM INSTANT != NO CHANCE
        TALK TO THE HAND INSTANT
        STAY HERE OFFSET = time.offsetSeconds(INSTANT, "Asia/Kolkata")
        WHAT IF THIS IS A DREAM OFFSET != NO CHANCE
            TALK TO THE HAND OFFSET
```

Kolkata is five and a half hours east of UTC. The last two lines print 123 milliseconds since the epoch and the offset in seconds, 19800.

## Check UTC before 1970

Run `build/arnie run examples/time/utc.arn`. The last millisecond of 1969 prints as `-1`. Its UTC offset is `0` seconds. The final line prints AFFIRMATIVE because the regional table starts at the epoch, even for a city with zero offset throughout the table.

```text
IT'S SHOWTIME
    STAY HERE BEFORE = time.parseLocal("1969-12-31T23:59:59.999", "UTC")
    WHAT IF THIS IS A DREAM BEFORE != NO CHANCE
        TALK TO THE HAND BEFORE
        STAY HERE OFFSET = time.offsetSeconds(BEFORE, "Etc/UTC")
        WHAT IF THIS IS A DREAM OFFSET != NO CHANCE
            TALK TO THE HAND OFFSET
    TALK TO THE HAND time.offsetSeconds(-1, "Africa/Abidjan") == NO CHANCE
```

Use `time.offsetSeconds` with UTC for any signed 64-bit millisecond value. For `time.parseLocal`, supply a year from 0001 through 9999 and omit the Z or offset suffix. Guard both optional results when the zone name comes from input.

## Test a timer

Run `build/arnie run examples/time/timer.arn`. The local date falls on March 1, but subtracting the offset takes it back to February 29 in UTC. The two CLOCK values simulate a wall clock moving backwards while a five-millisecond timer expires.

```text
WHAT'S IN THIS CLOCK
    WALL: int
    TICK: int

IT'S SHOWTIME
    STAY HERE DATE = time.parse("2024-03-01T00:30:00+01:00")
    WHAT IF THIS IS A DREAM DATE != NO CHANCE
        STAY HERE UTC = time.format(DATE)
        WHAT IF THIS IS A DREAM UTC != NO CHANCE
            TALK TO THE HAND UTC
    TALK TO THE HAND time.parse("1900-02-29T00:00:00Z") == NO CHANCE
    STAY HERE START = CLOCK(WALL = 500, TICK = 10)
    STAY HERE NOW = CLOCK(WALL = 400, TICK = 15)
    TALK TO THE HAND NOW.WALL < START.WALL
    STAY HERE AGE = time.elapsed(START.TICK, NOW.TICK)
    WHAT IF THIS IS A DREAM AGE != NO CHANCE
        TALK TO THE HAND AGE >= 5
```

The program prints `2024-02-29T23:30:00.000Z` and three lines of `AFFIRMATIVE`. For real readings, call `time.wall()` and `time.monotonic()` in the entry point or a DO IT function. Check each result against NO CHANCE before using it. Use wall milliseconds for dates and monotonic milliseconds for TICK. Keep the samples separate so the same timer logic works with real or simulated clocks.

## Hash and verify a password

Run `build/arnie run examples/binary/password.arn`. The public fixture lets you try both operations without entering a secret.

```text
IT'S SHOWTIME
    STAY HERE SAMPLE = bytes.encode("public fixture")
    STAY HERE RECORD = bytes.passwordHash(SAMPLE, 600000)
    WHAT IF THIS IS A DREAM RECORD != NO CHANCE
        STAY HERE MATCH = bytes.passwordVerify(SAMPLE, RECORD)
        WHAT IF THIS IS A DREAM MATCH != NO CHANCE
            TALK TO THE HAND MATCH
        I GUESS NOT
            TALK TO THE HAND "Verification unavailable"
    I GUESS NOT
        TALK TO THE HAND "Hash unavailable"
```

Expect `AFFIRMATIVE`. To see `NEGATIVE`, change the first argument of `bytes.passwordVerify` to `bytes.encode("different")`. Verification returns `NO CHANCE` for invalid input or a platform failure. Only a present `AFFIRMATIVE` authenticates a match.

Hash once at registration from the entry point or a DO IT function. Each call draws a fresh salt. Store the complete 56-byte record and pass it back unchanged with the offered password at login. Rehashing with a new salt gives a different record. Keep real passwords and records out of source, command lines and logs.

## Verify an HMAC tag

Run `build/arnie run examples/binary/equal_constant_time.arn`. This example checks the public tag from RFC 4231 test case 2 against two messages using the same test key.

```text
IT'S SHOWTIME
    STAY HERE KEY = bytes.encode("Jefe")
    STAY HERE MESSAGE = bytes.encode("what do ya want for nothing?")
    STAY HERE TAG = bytes.baseDecode("5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843", "hex")
    WHAT IF THIS IS A DREAM TAG != NO CHANCE
        TALK TO THE HAND bytes.equalConstantTime(bytes.hmacSha256(KEY, MESSAGE), TAG)
        TALK TO THE HAND bytes.equalConstantTime(bytes.hmacSha256(KEY, bytes.encode("changed")), TAG)
```

Expect `AFFIRMATIVE` for the original message and `NEGATIVE` for the changed one. Decode the hex tag before comparing the raw bytes. The example uses a known valid encoding. Reject a decoding failure when accepting external input. Keep real keys out of source files and logs.

Use a fixed, public length such as the 32 bytes of a full HMAC-SHA-256 tag. Different lengths give `NEGATIVE` immediately and two empty buffers give `AFFIRMATIVE`. Only the equal-length byte comparison has a timing guarantee. Decoding, computing the tag and acting on the result can take different amounts of time.

## Compute an HMAC tag

Run `build/arnie run examples/binary/hmac_sha256.arn`. The example uses the public key bytes and message from RFC 4231 test case 2. Pass the key first and the message second. Both are byte buffers. Only the display step converts the 32 raw tag bytes to hex.

```text
IT'S SHOWTIME
    STAY HERE KEY = bytes.encode("Jefe")
    STAY HERE MESSAGE = bytes.encode("what do ya want for nothing?")
    STAY HERE TAG = bytes.hmacSha256(KEY, MESSAGE)
    STAY HERE HEX = bytes.baseEncode(TAG, "hex")
    WHAT IF THIS IS A DREAM HEX != NO CHANCE
        TALK TO THE HAND HEX
```

Expect `5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843`. Use this key only for testing. Keep real keys out of source files, generated code and logs.

## Compute a SHA-256 digest

Run `build/arnie run examples/binary/sha256.arn`. Pass the exact bytes to `bytes.sha256`. For text, use `bytes.encode` to get UTF-8 bytes. Convert the result to hex only when you need a printable string.

```text
IT'S SHOWTIME
    STAY HERE DIGEST = bytes.sha256(bytes.encode("abc"))
    STAY HERE HEX = bytes.baseEncode(DIGEST, "hex")
    WHAT IF THIS IS A DREAM HEX != NO CHANCE
        TALK TO THE HAND HEX
```

The example prints `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. Compare it with the first field of `printf abc | shasum -a 256`. A trailing newline would change the digest.

## Encode a URL-safe token

Run `build/arnie run examples/binary/token.arn`. These two bytes would encode as `+/8=` in standard Base64. Choose `base64urlraw` for a token with URL-safe characters and no padding.

```text
IT'S SHOWTIME
    STAY HERE PARTS = [bytes.fromInt(251), bytes.fromInt(255)]
    STAY HERE TOKEN = bytes.baseEncodeChunks(PARTS, "base64urlraw")
    WHAT IF THIS IS A DREAM TOKEN != NO CHANCE
        TALK TO THE HAND TOKEN
        STAY HERE DATA = bytes.baseDecode(TOKEN, "base64urlraw")
        WHAT IF THIS IS A DREAM DATA != NO CHANCE
            TALK TO THE HAND bytes.at(DATA, 0)
    TALK TO THE HAND bytes.baseDecode("Zg=", "base64") == NO CHANCE
```

Expect `-_8`, `251` and `AFFIRMATIVE` on separate lines. The last check catches a missing equals sign. Choose `base64` or `base64url` for padded output, `base64raw` for unpadded standard output or `hex` for lowercase hex. Match the option on decode. An unknown option or malformed input returns `NO CHANCE`.

Use `bytes.baseEncode` for one buffer. To decode across boundaries pass a list of strings to `bytes.baseDecodeChunks`. Both chunk calls carry unfinished groups between elements. Supply the whole list and allow room for the full result.

## Write a mixed-endian packet

Run `build/arnie run examples/binary/packet.arn`. Write the two-byte marker 16706 in big-endian order (41 42 in hex), then the count 513 in little-endian order (01 02). The program prints 513.

```text
IT'S SHOWTIME
    STAY HERE HEADER = bytes.writeBE(bytes.encode("...."), 0, 2, 16706)
    WHAT IF THIS IS A DREAM HEADER != NO CHANCE
        STAY HERE PACKET = bytes.writeLE(HEADER, 2, 2, 513)
        WHAT IF THIS IS A DREAM PACKET != NO CHANCE
            STAY HERE COUNT = bytes.readLE(PACKET, 2, 2)
            WHAT IF THIS IS A DREAM COUNT != NO CHANCE
                TALK TO THE HAND COUNT
```

Each call takes bytes, a zero-based offset and a width in octets. Writes also take the unsigned value and return a new packet. Check each optional before use. For incoming data, check the marker with `bytes.readBE` and require exactly four bytes. A three-byte packet lacks byte 3. A count above your protocol limit starts at byte 2. Any extra data starts at byte 4.

## Decode UTF-8 across chunks

Run `build/arnie run examples/binary/scalar.arn`. The euro sign arrives as E2 followed by 82 AC. The first read needs more input. The second prints 8364 (U+20AC) and 3.

```text
IT'S SHOWTIME
    STAY HERE FIRST = bytes.fromInt(226)
    STAY HERE POINT, USED = bytes.readScalar(FIRST, 0, NEGATIVE)
    WHAT IF THIS IS A DREAM POINT == NO CHANCE
        WHAT IF THIS IS A DREAM USED == 0
            STAY HERE NEXT = bytes.concat(bytes.fromInt(130), bytes.fromInt(172))
            STAY HERE FULL = bytes.concat(FIRST, NEXT)
            STAY HERE VALUE, WIDTH = bytes.readScalar(FULL, 0, AFFIRMATIVE)
            WHAT IF THIS IS A DREAM VALUE != NO CHANCE
                TALK TO THE HAND VALUE
                TALK TO THE HAND WIDTH
```

For a larger chunk, advance the offset by the consumed count after each successful read. On NO CHANCE with one byte consumed, report malformed input or skip that byte. With zero consumed at a valid position before the end, keep the suffix from that offset and prepend it to the next chunk. At EOF pass AFFIRMATIVE, even if only the saved suffix remains. Empty input consumes zero, so stop when the offset reaches the end.

## Read signed varints

Run `build/arnie run examples/binary/varints.arn`. The packet contains three bytes in hex, `81 01 0e`. The first read prints -65 and consumes two bytes. Use that count as the next offset to read and print 7.

```text
IT'S SHOWTIME
    STAY HERE PACKET = bytes.concat(bytes.writeVarint(-65), bytes.writeVarint(7))
    STAY HERE FIRST, USED = bytes.readVarint(PACKET, 0)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TALK TO THE HAND FIRST
        STAY HERE SECOND, _ = bytes.readVarint(PACKET, USED)
        WHAT IF THIS IS A DREAM SECOND != NO CHANCE
            TALK TO THE HAND SECOND
```

A signed integer takes one to ten bytes. Values from -64 through 63 fit in one byte. Bind both results, using `_` for an unused count. Check the optional value before using it. If the offset or encoding is invalid, the read returns `NO CHANCE` and zero. Stop there to avoid retrying the same byte forever.

## Find the first gate

Run `build/arnie run examples/text/first_gate.arn`. The board uses two characters per gate number. Each dot matches one character. Parentheses capture the two together.

```text
IT'S SHOWTIME
    STAY HERE LINE = "🚆 Gate 22 open, Gate 33 closed"
    STAY HERE M = string.regex(LINE, "Gate (..)")
    WHAT IF THIS IS A DREAM list.length(M) == 4
        TALK TO THE HAND "First gate starts at {M[0]}"
        TALK TO THE HAND "Number spans {M[2]} up to {M[3]}"
    I GUESS NOT
        WHAT IF THIS IS A DREAM list.length(M) == 1
            TALK TO THE HAND "Pattern error {M[0]}"
        I GUESS NOT
            TALK TO THE HAND "No gate"
```

The first gate starts at code point 2. The two digits occupy positions 7 and 8, so the capture ends at 9. The train emoji takes one position. The matcher can stop before the second gate. A pattern like `Gate (.*)` would have to read the rest of the line to find the longest match.

## Find capture offsets

Run `build/arnie run examples/text/captures.arn`. The first pair, 1 and 5, covers 東京éé. The next pairs cover 東京 (1 to 3), 京 (2 to 3) and éé (3 to 5). Count code points from zero and exclude the end. The butterfly takes one position.

```text
IT'S SHOWTIME
    STAY HERE M = string.regex("🦋東京éé!", "(東(.))(é+)")
    WHAT IF THIS IS A DREAM list.length(M) == 0
        TALK TO THE HAND "No match"
    I GUESS NOT
        WHAT IF THIS IS A DREAM list.length(M) == 1
            TALK TO THE HAND "Pattern error {M[0]}"
        I GUESS NOT
            REPEAT OFFSET in M
                TALK TO THE HAND OFFSET
```

An empty list means no match. A single negative integer reports invalid syntax (−1), more than 128 pattern code points (−2) or more than eight groups (−3). Use `.` for any scalar and `*`, `+` or `?` after one literal or dot. Group repetition, alternatives and character classes are unsupported. See [pattern rules](./spec.html#regular-expressions).

## Align a text table

Run `build/arnie run examples/text/table.arn`. Put the cells in reading order and give a count for each row. Here each of the four rows has two cells. The second column begins two spaces after the longest item.

```text
IT'S SHOWTIME
    STAY HERE CELLS = ["Item", "Count", "Pears", "3", "Tea", "12", "Total", "15"]
    STAY HERE TABLE = string.table(CELLS, [2, 2, 2, 2], 2, 128)
    WHAT IF THIS IS A DREAM TABLE != NO CHANCE
        TALK TO THE HAND TABLE
```

The last argument caps the result at 128 UTF-8 bytes, including spaces and line breaks. Check for NO CHANCE before printing. A wrong cell count, a control character or an oversized result can all cause failure. Use a zero count for a blank row and `""` for a blank cell.

Use a monospace font. Each Unicode scalar counts as one, so a combining accent adds one to the width and 猫 counts as one even on a terminal that displays it across two columns. For predictable terminal alignment use printable ASCII.

## Quote and unquote a string

Run `build/arnie run examples/text/quote.arn`. The first line shows the exact spelling you can paste into Arnie source. The second confirms that decoding kept every byte, including the zero before the braces.

```text
IT'S SHOWTIME
    STAY HERE TEXT = "猫\0\{NAME\} \"yes\""
    STAY HERE LITERAL = string.quote(TEXT)
    TALK TO THE HAND LITERAL
    STAY HERE VALUE = string.unquote(LITERAL)
    WHAT IF THIS IS A DREAM VALUE != NO CHANCE
        TALK TO THE HAND VALUE == TEXT
```

Write `\0` for one zero byte. In `"\07"` the second character is the digit 7. Use `"\\0"` for a backslash followed by 0. Raw zero bytes remain invalid in source.

Check the optional result before use. Surrounding spaces, a second expression or an unfinished escape give `NO CHANCE`. Braces inside the input are data. Decoding never evaluates code between them.

## Find successive matches

Run `build/arnie run examples/text/matches.arn`. The limit counts matches. With one group, read four numbers at a time. The first four give the range [0, 3) for 猫aa and [1, 3) for aa. The next four give [4, 6) and [5, 6). The third match exceeds the limit.

```text
IT'S SHOWTIME
    STAY HERE M = string.regexAll("猫aa 猫a 猫aaa", "猫(a+)", 2)
    WHAT IF THIS IS A DREAM list.length(M) == 1
        TALK TO THE HAND "Pattern error {M[0]}"
    I GUESS NOT
        REPEAT OFFSET in M
            TALK TO THE HAND OFFSET
```

An empty pattern finds each code-point boundary, including the end. An empty match right after a nonempty one is skipped. A negative limit reports −4. A zero limit still checks the pattern. See [pattern rules](./spec.html#regular-expressions).

## Check a prefix or suffix

Run `build/arnie run examples/text/affixes.arn`. The path starts with the requested directory. Its extension is lowercase, so the second check prints NEGATIVE. The last two checks work on raw bytes, including 255 and zero.

```text
IT'S SHOWTIME
    STAY HERE PATH = "images/café.png"
    TALK TO THE HAND string.hasPrefix(PATH, "images/")
    TALK TO THE HAND string.hasSuffix(PATH, ".PNG")
    STAY HERE DATA = bytes.concat(bytes.fromInt(255), bytes.fromInt(0))
    TALK TO THE HAND bytes.hasPrefix(DATA, bytes.fromInt(255))
    TALK TO THE HAND bytes.hasSuffix(DATA, bytes.fromInt(0))
```

An empty prefix or suffix always matches. Both arguments must have the same type. These checks compare bytes exactly, so a combining mark can match on its own at the end of a string.

## Find each separator

Run `build/arnie run examples/text/search_from.arn`. The row contains two vertical bars at byte offsets 7 and 11. Łódź takes seven UTF-8 bytes. The first bar takes one byte and 猫 takes three.

```text
IT'S SHOWTIME
    STAY HERE ROW = bytes.encode("Łódź|猫|Oslo")
    STAY HERE SEP = bytes.encode("|")
    LIQUID METAL FROM = 0
    REPEAT FROM < bytes.length(ROW)
        STAY HERE POS = bytes.searchFrom(ROW, SEP, FROM)
        WHAT IF THIS IS A DREAM POS != NO CHANCE
            TALK TO THE HAND POS
            FROM = POS + bytes.length(SEP)
        I GUESS NOT
            FROM = bytes.length(ROW)
```

Encode text once with `bytes.encode`. Each call starts at FROM and returns an offset in the original row. The loop advances past the separator on a hit and stops on a miss. To allow overlaps with a longer separator, advance by one byte instead.

FROM can be any byte position from zero through the length, even inside a UTF-8 sequence. A negative position or one past that range gives `NO CHANCE`. At the end, only an empty pattern matches. An empty pattern always returns a valid FROM unchanged, so handle it separately to avoid a loop that never advances.

## Compare search offsets

Run `build/arnie run examples/text/search_offsets.arn` to find Toruń in a route. The program prints 7 and 12. Seven code points precede the stop. The letters Ł, ó and ź take two bytes each in UTF-8, and the arrow takes three. That brings the prefix to twelve bytes.

```text
IT'S SHOWTIME
    STAY HERE ROUTE = "Łódź → Toruń"
    STAY HERE STOP = "Toruń"
    STAY HERE LETTER = string.search(ROUTE, STOP)
    STAY HERE OFFSET = bytes.search(bytes.encode(ROUTE), bytes.encode(STOP))
    WHAT IF THIS IS A DREAM LETTER != NO CHANCE
        TALK TO THE HAND LETTER
    WHAT IF THIS IS A DREAM OFFSET != NO CHANCE
        TALK TO THE HAND OFFSET
```

Both offsets start at zero. Use `string.search` to count code points and `bytes.search` for offsets into encoded data. An empty pattern returns zero. A missing stop returns `NO CHANCE`, so check each result before using it.

## Report a stock change

Run `build/arnie run examples/text/stock_change.arn`. The warehouse shipped twelve items. Convert the difference to text with `string.fromInt`, put it in a message with interpolation, then print the remaining count directly.

```text
IT'S SHOWTIME
    STAY HERE BEFORE = 100
    STAY HERE AFTER = 88
    STAY HERE CHANGE = AFTER - BEFORE
    TALK TO THE HAND string.fromInt(CHANGE)
    TALK TO THE HAND "Stock change: {CHANGE}"
    TALK TO THE HAND AFTER
```

The lines read `-12`, `Stock change: -12` and `88`. If the counts match, the change reads `0`. A positive change has no plus sign.

## Read a booking code

Run `build/arnie run examples/text/code_letters.arn`. The first line spells out the code as `A · 7 · A`. Removing both letters leaves `7`. The last line prints `3` because é counts as one Unicode scalar even though it takes two UTF-8 bytes.

```text
IT'S SHOWTIME
    STAY HERE CODE = string.trim(" A7A ")
    STAY HERE LETTERS = string.split(CODE, "")
    TALK TO THE HAND string.join(LETTERS, " · ")
    TALK TO THE HAND string.replace(CODE, "A", "")
    TALK TO THE HAND list.length(string.split("é7A", ""))
```

An empty separator splits text into Unicode scalars. The native runtime can reuse storage for both copies of A and for the digit. Each field has its own value and can outlive the code.

## Print a train ticket

Run `build/arnie run examples/text/ticket.arn`. It prints Łódź, then Łódź → Kutno, then the original Łódź again.

```text
IT'S SHOWTIME
    STAY HERE CITY = string.concat("Łó", "dź")
    STAY HERE NAME = string.replace(string.trim(CITY), "_", " ")
    STAY HERE LABEL = string.join([NAME], " → ")
    STAY HERE DATA = bytes.encode(LABEL)
    STAY HERE COPY = bytes.slice(DATA, 0, bytes.length(DATA))
    STAY HERE STOP = string.decode(COPY)
    WHAT IF THIS IS A DREAM STOP != NO CHANCE
        TALK TO THE HAND STOP
    TALK TO THE HAND string.join([LABEL, "Kutno"], " → ")
    TALK TO THE HAND CITY
```

The name has no surrounding spaces or underscores. Trimming and replacing can reuse its storage. Joining one stop adds no separator, and the slice covers the entire encoded label. Even though these results share storage, each can outlive the original binding. The two-stop route needs a new string. The decoder still returns an optional string, so check it before printing.

## Edit a route

Run `build/arnie run examples/text/routes.arn`. The first line prints 9, the zero-based code-point index of Ł. If the stop is absent, the search returns `NO CHANCE` and the program skips that line. The second line prints Gdańsk, Toruń, Kraków.

```text
IT'S SHOWTIME
    STAY HERE ROUTE = string.trim("  Gdańsk → Łódź → Kraków  ")
    STAY HERE STOP = string.search(ROUTE, "Łódź")
    WHAT IF THIS IS A DREAM STOP != NO CHANCE
        TALK TO THE HAND STOP
    STAY HERE UPDATED = string.replace(ROUTE, "Łódź", "Toruń")
    TALK TO THE HAND string.join(string.split(UPDATED, " → "), ", ")
```

Matching is case-sensitive. Searching for ł misses Ł. Split and replace consume matches from the left without overlap, so replacing aa in aaa with X gives Xa. An empty separator splits into code points. Use `string.graphemes` to keep combining accents with their base letters.

## Call the audited C fixture

Run `build/arnie run examples/native/bindings.arn`. The program prints -1 for the sign, 1 for the number of zero bytes and 255 for the byte at index one. Reading index two reports an error and prints “past end”.

```text
IT'S SHOWTIME
    STAY HERE S, FIRST = ioNativeSign(-42)
    WHAT IF THIS IS A DREAM FIRST == NO CHANCE
        TALK TO THE HAND S
    STAY HERE DATA = bytes.concat(bytes.fromInt(0), bytes.fromInt(255))
    STAY HERE N, SECOND = ioNativeCount(DATA, 0)
    WHAT IF THIS IS A DREAM SECOND == NO CHANCE
        TALK TO THE HAND N
    STAY HERE B, THIRD = ioNativeAt(DATA, 1)
    WHAT IF THIS IS A DREAM THIRD == NO CHANCE
        TALK TO THE HAND B
    STAY HERE _, LAST = ioNativeAt(DATA, 2)
    WHAT IF THIS IS A DREAM LAST != NO CHANCE
        TALK TO THE HAND "past end"
```

Each call needs an effectful context. Check the second result before using the first. The buffer stays yours, so you can use DATA again after either call. See the [ownership rules](./spec.html#restricted-native-bindings).

## Cut at the first or last separator

Run `build/arnie run examples/text/cuts.arn`. The first cut keeps the equals sign in the path. The last cut extracts the filename `a=b.jpg`.

```text
IT'S SHOWTIME
    STAY HERE PAIR = string.cut("path=images/a=b.jpg", "=")
    WHAT IF THIS IS A DREAM list.length(PAIR) == 2
        TALK TO THE HAND PAIR[1]
        STAY HERE FILE = string.cutLast(PAIR[1], "/")
        WHAT IF THIS IS A DREAM list.length(FILE) == 2
            TALK TO THE HAND FILE[1]
```

Check for two fields before indexing. A missing separator returns an empty list. A separator can match at either edge, so either field can be empty. An empty separator matches at the start for `cut` and at the end for `cutLast`.

## Slice a name by code point

Run `build/arnie run examples/text/character_slices.arn`. Count from zero and stop just before the second position you supply.

```text
IT'S SHOWTIME
    STAY HERE NAME = "Zoë😀"
    TALK TO THE HAND string.slice(NAME, 1, 3)
    TALK TO THE HAND string.slice(NAME, 3, 4)
    TALK TO THE HAND string.length(string.slice(NAME, 4, 4))
```

The first slice prints `oë`. The emoji occupies position 3 and takes four UTF-8 bytes. The second slice prints that emoji. Both endpoints of the last slice are at the end of the name, so its length is 0.

Check that `0 <= LO`, `LO <= HI` and `HI <= string.length(NAME)` before using positions from input. A bad range stops the program with a checked error. A combining accent has its own position. Use `string.graphemes` to keep the base letter and accent together.

## Read a name one code point at a time

Run `build/arnie run examples/text/initial.arn`. Use `string.split` with an empty separator to get each letter as text. Use `string.codePoints` for the corresponding integer values.

```text
LEARN IT WELL INITIAL(NAME: string) string
    REPEAT LETTER in string.split(NAME, "")
        TAKE IT BACK LETTER
    TAKE IT BACK "?"

IT'S SHOWTIME
    STAY HERE NAME = "Łódź"
    TALK TO THE HAND INITIAL(NAME)
    REPEAT I, POINT in string.codePoints(NAME)
        TALK TO THE HAND "{I} {POINT}"
```

The first line is Ł. The next four lines pair positions 0 through 3 with 321, 243, 100 and 378. INITIAL returns as soon as it finds one code point. For an empty name it returns the question mark. A combining accent occupies its own position. Use `string.graphemes` when you need the whole cluster.

## Reuse a route with an empty stop

Run `build/arnie run examples/text/constant_split.arn`. The two colons leave room for an extra stop. Fill it in one copy and call ROUTE again to see what the next traveler receives.

```text
LEARN IT WELL ROUTE() [string]
    TAKE IT BACK string.split("north::south", ":")

IT'S SHOWTIME
    STAY HERE ORIGINAL = ROUTE()
    TALK TO THE HAND string.join(ORIGINAL, "|")
    STAY HERE DETOUR = list.put(ORIGINAL, 1, "east")
    TALK TO THE HAND string.join(DETOUR, "|")
    TALK TO THE HAND string.join(ROUTE(), "|")
```

The program prints `north||south`, then `north|east|south`, then `north||south`. An empty separator instead gives one field per Unicode code point. For example, splitting `"é猫"` on `""` gives two fields.

## Convert text case

Run `build/arnie run examples/text/case.arn`. The program prints `STRASSE`, `ος` and `οσα`. Uppercasing ß produces two letters. Lowercasing Greek Σ produces ς at the end of ΟΣ and σ before Α.

```text
IT'S SHOWTIME
    TALK TO THE HAND string.upper("Straße")
    TALK TO THE HAND string.lower("ΟΣ")
    TALK TO THE HAND string.lower("ΟΣΑ")
```

Both calls are pure and leave the original string available. Check the result of `string.decode` against `NO CHANCE` before converting bytes. Empty strings stay empty and embedded U+0000 survives. Unicode 17.0.0 default casing ignores the host locale. Lowercasing İ produces i followed by a combining dot above. Converting back can lose the original spelling.

## Split text on Unicode whitespace

Run `build/arnie run examples/text/fields.arn`. The program prints Gdańsk, Łódź, 東京. A nonbreaking space separates the first two cities. The line break and ideographic space together form one separator.

```text
IT'S SHOWTIME
    STAY HERE CITIES = string.fields("  Gdańsk Łódź\r\n　東京 ")
    TALK TO THE HAND string.join(CITIES, ", ")
```

`string.fields` skips leading and trailing whitespace and returns an empty list for empty or all-whitespace text. A zero-width space (U+200B) stays in the field. Use `string.split` with a literal separator when empty columns matter.

## Walk grapheme clusters

Run `build/arnie run examples/text/graphemes.arn`. The first three lines count 41 UTF-8 bytes, 13 code points and 6 extended grapheme clusters. The loop prints each cluster on its own line. The first combines an e with an acute accent. The next keeps the emoji, skin tone and laptop together.

```text
IT'S SHOWTIME
    STAY HERE S = "é👩🏽‍💻東京क्ष🇵🇱"
    STAY HERE PARTS = string.graphemes(S)
    TALK TO THE HAND bytes.length(bytes.encode(S))
    TALK TO THE HAND string.length(S)
    TALK TO THE HAND list.length(PARTS)
    REPEAT PART in PARTS
        TALK TO THE HAND PART
    STAY HERE FIRST = PARTS[0]
    REPEAT CP in string.codePoints(FIRST)
        TALK TO THE HAND CP
    STAY HERE DATA = bytes.encode(FIRST)
    TALK TO THE HAND bytes.at(DATA, 0)
    TALK TO THE HAND bytes.at(DATA, 1)
    TALK TO THE HAND bytes.at(DATA, 2)
```

The second loop prints 101 and 769, the two Unicode scalar values in the first cluster. Its three bytes are 101, 204 and 129. Use `string.codePoints` for an ordered list of integer scalar values and `bytes.at` for individual octets.

Use `string.graphemes` when a cursor should step over a cluster at a time. It builds a list and copies clusters shorter than the input, so keep the list for repeated traversal. Empty input returns an empty list. Unicode 17.0.0 supplies the default boundaries. Display width still depends on the renderer.

## Build text from Unicode scalars

Run `build/arnie run examples/text/scalars.arn`. The first two numbers describe a lowercase e and a combining acute accent. The third adds a smiling face. The loop prints the same three numbers, so you can see that the accent remains separate.

```text
IT'S SHOWTIME
    STAY HERE TEXT = string.fromCodePoints([101, 769, 128512])
    WHAT IF THIS IS A DREAM TEXT != NO CHANCE
        TALK TO THE HAND TEXT
        REPEAT CP in string.codePoints(TEXT)
            TALK TO THE HAND CP
    TALK TO THE HAND string.fromCodePoints([55296]) == NO CHANCE
```

The last line prints AFFIRMATIVE. The number 55296 starts the surrogate range, so `string.fromCodePoints` returns `NO CHANCE` for the entire list. An empty list gives a present empty string. Zero represents an embedded NUL and leaves the following text intact.

## Check string lifetimes

The [accounting example](https://github.com/kludw/arnie/blob/main/examples/accounting.arn) passes a boxed string through 10,000 tail jumps and returns the payload early. Both prints use the same allocation.

```text
WHAT THE HELL ARE YOU BOX
    FULL(string)

LEARN IT WELL UNWRAP(N: int, CURRENT_BOX: BOX) string
    STAY HERE COPY = CURRENT_BOX
    WHAT IF THIS IS A DREAM N == 0
        HOW DO I LOOK COPY
            FULL(VALUE)
                TAKE IT BACK VALUE
    TAKE IT BACK UNWRAP(N - 1, COPY)

IT'S SHOWTIME
    STAY HERE SHARED = string.concat("a", "b")
    TALK TO THE HAND UNWRAP(10000, BOX.FULL(SHARED))
    TALK TO THE HAND SHARED
```

```sh
./build/arnie emit-c examples/accounting.arn >build/accounting.c
cc -std=c17 -DARNIE_ARC_STATS build/accounting.c -o build/accounting
./build/accounting
```

Expect `ab` twice on stdout. The stderr summary should show one allocation, zero live objects and zero live bytes. Each allocation starts with one reference, so releases should equal retains plus allocations when every string has been freed. A leak line identifies the original call by line, byte column and byte range. Omit the define to disable accounting.

## Splitting a total

Run `./build/arnie run examples/floats.arn`. The two shares are 3.5 each. Converting one share to an integer drops its fractional part and prints 3. Check the result first because infinity, NaN and out-of-range values produce `NO CHANCE`.

```text
IT'S SHOWTIME
    STAY HERE TOTAL = float.fromInt(7)
    STAY HERE SHARE: float = TOTAL / 2.0
    TALK TO THE HAND "Each share is {SHARE}"
    STAY HERE WHOLE = int.fromFloat(SHARE)
    WHAT IF THIS IS A DREAM WHOLE != NO CHANCE
        TALK TO THE HAND WHOLE
```

Write a digit on both sides of the point. Convert both operands to the same type before arithmetic. Large integers may round when converted to float. Printing, interpolation and `string.fromFloat` use up to 17 significant digits, so adding 0.1 and 0.2 prints 0.30000000000000004. Use int for exact counts and remainder.

## Decimal arithmetic

For a $10.10 invoice, store 1010 cents. The scale counts digits after the decimal point. Multiplying cents by a five percent rate (5 at scale 2) gives 5050 at scale 4. Round once to cents to get 51 cents of tax and a total of 1061 cents.

```text
IT'S SHOWTIME
    STAY HERE CENTS = int.parseDecimal("10.10", 2)
    WHAT IF THIS IS A DREAM CENTS != NO CHANCE
        STAY HERE TAX = int.roundDecimal(CENTS * 5, 4, 2)
        WHAT IF THIS IS A DREAM TAX != NO CHANCE
            TALK TO THE HAND TAX
            TALK TO THE HAND CENTS + TAX
```

Run `build/arnie run examples/numeric/invoice.arn`. A credit of the same amount gives −51 cents of tax because ties round away from zero. Use `int.rescaleExact` when losing any nonzero digit should give `NO CHANCE`. Check that ordinary integer products fit before using this pattern with larger values. See [decimal limits](./spec.html#decimal-arithmetic).

## Parse a decimal reading

Run `build/arnie run examples/numeric/reading.arn`. The first string represents −1.25 times 100. The second includes a unit, so the program prints `-125` and then `AFFIRMATIVE`.

```text
IT'S SHOWTIME
    STAY HERE READING = float.parse("-1.25e2")
    WHAT IF THIS IS A DREAM READING != NO CHANCE
        TALK TO THE HAND READING
    TALK TO THE HAND float.parse("12C") == NO CHANCE
```

Use `float.parse` for text such as `+.5`, `1.` and `007e-3`. It reads the whole string, including any spaces. A space anywhere makes the conversion fail. The point stays the same in every locale. Source literals still require digits on both sides of the point and omit the exponent.

## Write shortest float text

Run `build/arnie run examples/numeric/shortest.arn` to compare two ways to save a reading. The first line is `0.3`. The second is `0.29999999999999999`. The last line is `AFFIRMATIVE` because the shorter text parses to the original float.

```text
IT'S SHOWTIME
    STAY HERE READING = 0.3
    STAY HERE TEXT = string.fromFloatShortest(READING)
    TALK TO THE HAND TEXT
    TALK TO THE HAND string.fromFloat(READING)
    STAY HERE COPY = float.parse(TEXT)
    WHAT IF THIS IS A DREAM COPY != NO CHANCE
        TALK TO THE HAND COPY == READING
```

Use `string.fromFloatShortest` when you want the fewest significant digits that preserve a finite float. The call preserves `-0` and can use an exponent. It prints infinities and NaN as `inf`, `-inf` and `nan`. Guard the result of `float.parse` because it rejects those three strings.

## Inspect float bits

Run `build/arnie run examples/numeric/float_bits.arn`. The program prints `-9223372036854775808`, `-0` and `AFFIRMATIVE`.

```text
IT'S SHOWTIME
    STAY HERE ZERO = float.toBits(-0.0)
    TALK TO THE HAND ZERO
    TALK TO THE HAND float.fromBits(ZERO)
    STAY HERE PAYLOAD = 9221120237041090626
    STAY HERE SAMPLE = float.fromBits(PAYLOAD)
    TALK TO THE HAND float.toBits(SAMPLE) == PAYLOAD
```

The sign bit of negative zero becomes the sign bit of an int. All other bits are zero. Positive zero gives 0. The last two lines restore a quiet NaN with payload 66 and check the bits because a NaN compares unequal to itself. For a numeric conversion use `float.fromInt` or `int.fromFloat`.

## Measure an angle and find a cube root

Run `build/arnie run examples/numeric/float_math.arn`. The point (−4, 3) lies in the second quadrant. Pass the vertical coordinate first to `float.atan2`. The angle from the positive horizontal axis is about 2.50 radians.

```text
IT'S SHOWTIME
    STAY HERE ANGLE = float.atan2(3.0, -4.0)
    WHAT IF THIS IS A DREAM ANGLE != NO CHANCE
        TALK TO THE HAND ANGLE > 2.0
    STAY HERE ROOT = float.cbrt(-8.0)
    WHAT IF THIS IS A DREAM ROOT != NO CHANCE
        TALK TO THE HAND ROOT
    TALK TO THE HAND float.pow(-8.0, 0.5) == NO CHANCE
```

The program prints `AFFIRMATIVE`, `-2` and `AFFIRMATIVE`. A negative number has a real cube root. Raising it to a fractional power with `float.pow` gives `NO CHANCE`, even for an approximation to one third. Use `float.cbrt` for that root.

The mixed compiler and bootstrap also support `float.asin`, `float.acos`, `float.atan` and `float.tan`. Angles use radians. Guard each result because invalid inputs and overflow give `NO CHANCE`. See [domains and precision](./spec.html#checked-numeric-operations).

## Checked numeric operations

Run `build/arnie run examples/numeric/distance.arn`. A three-by-four triangle has a hypotenuse of five. Round up to count whole steps, then check that the result fits an integer.

```text
IT'S SHOWTIME
    STAY HERE DISTANCE = float.hypot(3.0, 4.0)
    WHAT IF THIS IS A DREAM DISTANCE != NO CHANCE
        STAY HERE STEPS = int.fromFloatExact(float.ceil(DISTANCE))
        WHAT IF THIS IS A DREAM STEPS != NO CHANCE
            TALK TO THE HAND STEPS
    TALK TO THE HAND float.sqrt(-1.0) == NO CHANCE
```

This prints `5` and then `AFFIRMATIVE` because a negative number has no real square root. Use `float.fromIntExact` for the reverse conversion when every digit matters. For example, 9007199254740993 rounds to 9007199254740992 with `float.fromInt` and gives `NO CHANCE` with `float.fromIntExact`. See [numeric domains and precision](./spec.html#checked-numeric-operations) for the other calls.

## Lists and iteration

Run `./build/arnie run examples/lists.arn`. Appending blue leaves two tokens in the original list. The slice includes green and blue, indexed from zero again.

```text
WHAT'S IN THIS TOKEN
    TEXT: string

IT'S SHOWTIME
    STAY HERE TOKENS = [TOKEN(TEXT = "red"), TOKEN(TEXT = "green")]
    STAY HERE MORE = list.append(TOKENS, TOKEN(TEXT = "blue"))
    TALK TO THE HAND list.length(TOKENS)
    REPEAT I, ITEM in MORE[1..3]
        TALK TO THE HAND "{I} {ITEM.TEXT}"
    TALK TO THE HAND MORE[0].TEXT
```

Start an empty list with `LIQUID METAL TOKENS: [TOKEN] = []`. Assign the result of `list.append` back to TOKENS to keep the new list. Use `REPEAT ITEM in TOKENS` when you only need the item. The loop reads one snapshot, even if you replace TOKENS inside the loop. Check that each index is nonnegative and smaller than the length. Both slice bounds are required. Equal bounds give an empty list.

## Build a byte buffer

Run `build/arnie run examples/binary/header.arn`. Start with eight zero bytes and store 258 in the first two. Big-endian order puts the high byte first, so the program prints 1 then 2. Change writeBE to writeLE to reverse the order.

```text
IT'S SHOWTIME
    LIQUID METAL FRAME = bytes.encode("")
    REPEAT bytes.length(FRAME) < 8
        FRAME = bytes.concat(FRAME, bytes.fromInt(0))
    STAY HERE HEADER = bytes.writeBE(FRAME, 0, 2, 258)
    WHAT IF THIS IS A DREAM HEADER != NO CHANCE
        FRAME = HEADER
        TALK TO THE HAND bytes.at(FRAME, 0)
        TALK TO THE HAND bytes.at(FRAME, 1)
    I GUESS NOT
        TALK TO THE HAND "Header did not fit"
```

Assign each concatenation back to FRAME. The native drivers can keep spare room for the next append. A field write returns optional bytes. Check for success and assign the result back first in the success block. That lets the runtime update a buffer with one owner. If you read FRAME before assigning the result, you still see the original bytes. Saving a snapshot or keeping a previous successful result in scope can require another copy.

## Remove the last list item

Run `build/arnie run examples/collections/tail.arn`. To undo a series of steps, read the last step and keep everything before it.

```text
IT'S SHOWTIME
    LIQUID METAL STEPS = ["cut", "sand", "paint"]
    REPEAT list.length(STEPS) > 0
        STAY HERE LAST = list.length(STEPS) - 1
        TALK TO THE HAND STEPS[LAST]
        STEPS = STEPS[0..LAST]
    TALK TO THE HAND list.length(STEPS)
```

The loop prints paint, sand and cut, then the program prints 0. The upper bound is exclusive, so a single remaining step gives the empty slice `STEPS[0..0]`. Check the length before subtracting one. A negative upper bound stops the program with a bounds error.

On both native drivers, assigning the shorter prefix back to STEPS can reuse its buffer. Keep a copy of STEPS before the loop if you need the original sequence. That copy keeps all its items and the first removal copies the remaining steps.

## Collect readings across calls

Run `build/arnie run examples/collections/updates.arn`. Keep all the readings for a day in a list and the latest reading for each station in a map.

```text
WHAT'S IN THIS LOG
    READINGS: [int]

LEARN IT WELL RECORD(LOGBOOK: LOG, N: int) LOG
    TAKE IT BACK LOG(READINGS = list.append(LOGBOOK.READINGS, N))

LEARN IT WELL SAVE(LATEST: {string: int}, N: int) {string: int}
    TAKE IT BACK map.put(LATEST, "north", N)

IT'S SHOWTIME
    LIQUID METAL TODAY = LOG(READINGS = [])
    LIQUID METAL STATIONS: {string: int} = {}
    REPEAT N in [12, 16, 15]
        TODAY = RECORD(TODAY, N)
        STATIONS = SAVE(STATIONS, N)
    STAY HERE MORNING = TODAY
    TODAY = RECORD(TODAY, 19)
    TALK TO THE HAND list.length(MORNING.READINGS)
    TALK TO THE HAND TODAY.READINGS[3]
    REPEAT NAME, TEMP in STATIONS
        TALK TO THE HAND "{NAME} {TEMP}"
```

The program prints `3`, `19` and `north 15`. The first three calls to RECORD build the morning log. The last call adds a reading to TODAY alone. MORNING keeps the first three readings. SAVE updates the same map entry each time through the loop.

To let either native compiler reuse storage, put the value you are updating first and assign the result straight back to it, as in `TODAY = RECORD(TODAY, N)`. This works for a list by itself too. A saved copy such as MORNING keeps its contents, even when this means copying the list during an update.

## Reuse a price list

Run `build/arnie run examples/collections/reuse.arn`. The second item costs 20. Mark it down to 18 for a sale and keep the regular price for later.

```text
LEARN IT WELL PRICES() [int]
    TAKE IT BACK [15, 20, 35]

IT'S SHOWTIME
    LIQUID METAL SALE = PRICES()
    STAY HERE REGULAR = SALE
    SALE = list.put(SALE, 1, 18)
    TALK TO THE HAND SALE[1]
    TALK TO THE HAND REGULAR[1]
    TALK TO THE HAND PRICES()[1]
```

The program prints 18, 20 and 20. Both native drivers reuse the storage for the three prices on each call. `list.put` copies the prices before replacing one, so REGULAR and the next call to PRICES still show the original price. An append also gets its own storage.

## Build a table of squares

Run `build/arnie run examples/collections/literals.arn`. The table holds the squares of 0 through 63. Appending the square of 64 leaves the original length at 64. The last two lines print 3969 and 4096.

```text
IT'S SHOWTIME
    STAY HERE SQUARES = [0, 1, 4, 9, 16, 25, 36, 49,
        64, 81, 100, 121, 144, 169, 196, 225,
        256, 289, 324, 361, 400, 441, 484, 529,
        576, 625, 676, 729, 784, 841, 900, 961,
        1024, 1089, 1156, 1225, 1296, 1369, 1444, 1521,
        1600, 1681, 1764, 1849, 1936, 2025, 2116, 2209,
        2304, 2401, 2500, 2601, 2704, 2809, 2916, 3025,
        3136, 3249, 3364, 3481, 3600, 3721, 3844, 3969]
    STAY HERE MORE = list.append(SQUARES, 4096)
    TALK TO THE HAND list.length(SQUARES)
    TALK TO THE HAND SQUARES[63]
    TALK TO THE HAND MORE[64]
```

Inspect `build/arnie emit-c examples/collections/literals.arn`. The 64 entries appear together in a C array. Only the explicit append extends a list. This entry block copies the array into fresh list storage.

## Replace a list element

Run `build/arnie run examples/collections/replace.arn`. Kim gives up the second spot to Sam. The original roster still prints Kim. The new roster prints Jo, Sam and Lou in order.

```text
IT'S SHOWTIME
    STAY HERE ROSTER = ["Jo", "Kim", "Lou"]
    STAY HERE UPDATED = list.put(ROSTER, 1, "Sam")
    TALK TO THE HAND ROSTER[1]
    REPEAT NAME in UPDATED
        TALK TO THE HAND NAME
```

Use `list.put(XS, I, X)` for an existing position. Count from zero and check `I >= 0 && I < list.length(XS)` first if the index comes from input. An invalid index stops the program with the same bounds error as `XS[I]`. To add a new position at the end, use `list.append`.

For repeated edits, declare XS with `LIQUID METAL` and write `XS = list.put(XS, I, X)`. Keeping another copy of XS makes each such edit copy the visible elements.

## Compare two trips

A route has an ordered list of stops and a set of operating days. Two routes can describe the same trip even if their days appear in a different order.

```text
WHAT'S IN THIS ROUTE
    STOPS: [string]
    DAYS: {string}

IT'S SHOWTIME
    STAY HERE OUTBOUND = ROUTE(STOPS = ["Pier", "Park"], DAYS = {"Sat", "Sun"})
    STAY HERE WEEKEND = ROUTE(DAYS = {"Sun", "Sat"}, STOPS = ["Pier", "Park"])
    STAY HERE RETURN_TRIP = ROUTE(STOPS = ["Park", "Pier"], DAYS = WEEKEND.DAYS)
    TALK TO THE HAND OUTBOUND == WEEKEND
    TALK TO THE HAND OUTBOUND == RETURN_TRIP
```

Run `build/arnie run examples/collections/trips.arn`. The first line is `AFFIRMATIVE` because both routes visit Pier before Park on the same days. The second is `NEGATIVE` because the return trip reverses the stops. Use `!=` to ask whether any field differs.

## Look up readings by station number

Run `build/arnie run examples/collections/stations.arn`. Each station has a numeric ID. A new reading for station 42 replaces its temperature and keeps its place before station 7.

```text
IT'S SHOWTIME
    LIQUID METAL TEMPERATURES: {int: int} = {42: 18, 7: 20}
    TEMPERATURES = map.put(TEMPERATURES, 42, 19)
    REPEAT STATION, DEGREES in TEMPERATURES
        TALK TO THE HAND "{STATION} {DEGREES}"
    STAY HERE READING = TEMPERATURES[7]
    WHAT IF THIS IS A DREAM READING != NO CHANCE
        TALK TO THE HAND READING
```

The loop prints `42 19` and `7 20`. The lookup prints `20` after checking that station 7 has a reading. For an empty table, start with `LIQUID METAL TEMPERATURES: {int: int} = {}`. All keys in this map must be integers. A string such as `"7"` is a type error.

## Maps and symbol lookup

Run `./build/arnie run examples/maps.arn`. A symbol at address zero is present. Only the missing name compares equal to `NO CHANCE`. The updated map still prints start before end.

```text
IT'S SHOWTIME
    STAY HERE SYMBOLS = {"start": 0, "end": 12}
    STAY HERE UPDATED = map.put(SYMBOLS, "start", 4)
    STAY HERE ADDRESS = SYMBOLS["start"]
    WHAT IF THIS IS A DREAM ADDRESS != NO CHANCE
        TALK TO THE HAND ADDRESS
    TALK TO THE HAND SYMBOLS["missing"] == NO CHANCE
    REPEAT NAME, OFFSET in UPDATED
        TALK TO THE HAND "{NAME} {OFFSET}"
```

Run `./build/arnie run examples/deletion.arn`. Assign the returned map to keep a deletion. Removing a missing key leaves the map unchanged. Reinserting start places it after end. The original still has two entries.

```text
IT'S SHOWTIME
    STAY HERE ORIGINAL = {"start": 0, "end": 12}
    LIQUID METAL SYMBOLS = map.delete(ORIGINAL, "start")
    TALK TO THE HAND SYMBOLS["start"] == NO CHANCE
    SYMBOLS = map.put(SYMBOLS, "start", 4)
    REPEAT NAME, ADDRESS in SYMBOLS
        TALK TO THE HAND "{NAME} {ADDRESS}"
    TALK TO THE HAND map.length(ORIGINAL)
```

Start empty with `LIQUID METAL SYMBOLS: {string: int} = {}`. Assign the result of `map.put` to keep the update. Use `map.length(SYMBOLS)` to count distinct keys. A single loop binding receives the value. For record values, bind the lookup and check presence before reading a field.

## Update a room directory

Keep the morning directory while you add a room and move group i. Run `build/arnie run examples/collections/rooms.arn`.

```text
IT'S SHOWTIME
    LIQUID METAL ROOMS = {"a": 10, "i": 20, "q": 30, "y": 40}
    STAY HERE MORNING = ROOMS
    ROOMS = map.put(ROOMS, "e", 50)
    ROOMS = map.put(ROOMS, "i", 25)
    TALK TO THE HAND map.length(MORNING)
    REPEAT CODE, ROOM in ROOMS
        TALK TO THE HAND "{CODE} {ROOM}"
```

The morning directory still has four entries. The new directory prints a, i, q, y and e in that order. Group i moves to room 25 and keeps second place. Growth and collisions leave the order intact.

## Fill open places on a roster

Two teammates have signed up for a team of four. Use `list.fill` to make two open places, then join the lists with `list.concat`. Run `build/arnie run examples/collections/roster.arn`.

```text
IT'S SHOWTIME
    STAY HERE TEAM = ["Ada", "Leo"]
    STAY HERE OPEN = list.fill(2, "open")
    LIQUID METAL ROSTER = list.concat(TEAM, OPEN)
    ROSTER = list.put(ROSTER, 2, "Kai")
    TALK TO THE HAND string.join(ROSTER, ", ")
    TALK TO THE HAND OPEN[0]
```

The first line prints `Ada, Leo, Kai, open`. The second prints `open` because the change affects only ROSTER. Both lists must have the same element type. A count of zero still evaluates the item once and returns an empty list. Check a user-supplied count before calling `list.fill`. A negative count stops execution with `list range out of bounds`.

## Correct a sensor reading

Run `build/arnie run examples/collections/readings.arn`. The last sensor reading was 16. Keep the original log while correcting that reading to 22 in a three-sample window.

```text
IT'S SHOWTIME
    STAY HERE READINGS = [14, 18, 20, 16]
    LIQUID METAL WINDOW = READINGS[1..4]
    WINDOW = WINDOW[0..2]
    WINDOW = list.append(WINDOW, 22)
    TALK TO THE HAND READINGS[3]
    TALK TO THE HAND WINDOW[2]
```

The first slice takes positions 1 through 3. Its upper bound is exclusive. Keep the first two samples from that window and append the corrected value. The program prints `16` from READINGS and `22` from WINDOW. The mixed compiler and bootstrap copy the integers without visiting each one for reference counting.

## Plan a round trip

Run `build/arnie run examples/collections/round_trip.arn`. Save the outbound itinerary, then add the first stop to the end of the route.

```text
IT'S SHOWTIME
    LIQUID METAL STOPS: [string] = []
    REPEAT NAME in ["Park", "Mill", "Pier"]
        STOPS = list.append(STOPS, NAME)
    STAY HERE OUTBOUND = STOPS
    STOPS = list.append(STOPS, STOPS[0])
    TALK TO THE HAND string.join(OUTBOUND, " -> ")
    TALK TO THE HAND string.join(STOPS, " -> ")
```

The first line reads `Park -> Mill -> Pier`. The second reads `Park -> Mill -> Pier -> Park`. Each assignment in the loop gives the new list back to STOPS. The last append reads STOPS[0] before replacing STOPS, so OUTBOUND still ends at the pier.

## Save a short list

Keep a copy of the work schedule before adding a day. Run `build/arnie run examples/collections/short_list.arn`.

```text
IT'S SHOWTIME
    LIQUID METAL DAYS: [string] = []
    DAYS = list.append(DAYS, "Mon")
    DAYS = list.append(DAYS, "Tue")
    STAY HERE ORIGINAL = DAYS
    DAYS = list.append(DAYS, "Wed")
    TALK TO THE HAND string.join(ORIGINAL, ",")
    TALK TO THE HAND string.join(DAYS, ",")
```

The first line is `Mon,Tue` and the second is `Mon,Tue,Wed`. The empty list needs the type annotation because it has no first item. Once you save ORIGINAL, appending to DAYS preserves the two days in ORIGINAL. The native runtime can reserve spare slots for short lists. This first shared append copies both days. Later versions can [share spare slots](#keep-a-route-snapshot).

## Keep leading zeros in route codes

Run `build/arnie run examples/collections/numeric_keys.arn`. Store route codes as strings when `7` and `007` identify different routes. The map and set compare every byte, so both codes survive even when they share a table bucket.

```text
IT'S SHOWTIME
    LIQUID METAL ROUTES = {"7": "east", "007": "north"}
    STAY HERE CODES = {"7", "007", "7"}
    ROUTES = map.delete(ROUTES, "7")
    ROUTES = map.put(ROUTES, "7", "west")
    REPEAT CODE, DESTINATION in ROUTES
        TALK TO THE HAND "{CODE} {DESTINATION}"
    TALK TO THE HAND set.length(CODES)
```

Removing and reinserting `7` puts it last. The map prints `007 north` followed by `7 west`. The set counts the repeated `7` once and prints `2`. Use integer keys when leading zeros carry no information.

## Update a score

Run `build/arnie run examples/collections/scores.arn`. The red team has 5 points at halftime and 8 at the end. Both scoreboards list red before blue because replacing a value keeps the key in its original position.

```text
IT'S SHOWTIME
    LIQUID METAL SCORES = {"red": 0, "blue": 0}
    REPEAT POINTS in [1, 3, 5]
        SCORES = map.put(SCORES, "red", POINTS)
    STAY HERE HALFTIME = SCORES
    SCORES = map.put(SCORES, "red", 8)
    REPEAT TEAM, SCORE in HALFTIME
        TALK TO THE HAND "half {TEAM} {SCORE}"
    REPEAT TEAM, SCORE in SCORES
        TALK TO THE HAND "final {TEAM} {SCORE}"
```

In the loop, the mixed compiler and bootstrap can reuse the table for each direct update to SCORES. Once HALFTIME holds the same table, the next update copies the entries so the halftime scores stay available.

## List storage counters

Run `./build/arnie run examples/growth.arn`. The loop grows a single list. Keeping old makes the final append copy its 100,000 integers. The sum stays 4999950000 and only the new list ends in -1.

```text
IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 100000
        XS = list.append(XS, list.length(XS))
    STAY HERE OLD = XS
    XS = list.append(XS, -1)
    LIQUID METAL SUM = 0
    REPEAT X in OLD
        SUM += X
    TALK TO THE HAND SUM
    TALK TO THE HAND list.length(OLD)
    TALK TO THE HAND OLD[99999]
    TALK TO THE HAND XS[100000]
```

```sh
./build/arnie emit-c examples/growth.arn > build/growth.c
cc -std=c17 -O2 -DARNIE_LIST_STATS build/growth.c -o build/growth
./build/growth
```

Expect `LIST copied_bytes=800000 capacity_changes=18` on stderr. This counts explicit copies of existing slots, including slices and moves back to the start of a buffer, and each initial nonempty capacity or logical increase. Short lists can grow within reserved space without calling the allocator. It excludes writes of new elements and any bytes moved internally by realloc. Counters use size_t and can wrap. Ordinary builds omit them.

## Call a method through an interface

Declare the operations with TRUST ME. Use YOU ARE JOHN CONNOR to supply each operation for a concrete type. Match the parameter types in order and the result exactly. A pure requirement needs a pure method. A DO IT requirement allows either kind. Parameter names may differ. Inside a method, self is the immutable receiver. A method may ignore it.

```text
TRUST ME READER
    LEARN IT WELL READ(OFFSET: int) int

WHAT'S IN THIS METER
    VALUE: int

YOU ARE JOHN CONNOR READER for METER
    LEARN IT WELL READ(N: int) int
        TAKE IT BACK self.VALUE + N

LEARN IT WELL MEASURE(SOURCE: READER) int
    TAKE IT BACK SOURCE.READ(2)

IT'S SHOWTIME
    STAY HERE CURRENT_METER = METER(VALUE = 40)
    TALK TO THE HAND CURRENT_METER.READ(2)
    TALK TO THE HAND READER.READ(CURRENT_METER, 2)
    TALK TO THE HAND MEASURE(CURRENT_METER)
```

All three lines print 42. The first call picks the method by receiver type. The second names READER explicitly, which also resolves ambiguity if two interfaces define read. Both compile to a direct call. The third passes a METER into a function that accepts any explicit READER implementation.

## Use a silent sink

Run `build/arnie run examples/functions/pure_sinks.arn`. SEND delivers messages to either sink. SILENT discards the first message and CONSOLE prints the only line, `> visible`.

```text
TRUST ME SINK
    DO IT LEARN IT WELL WRITE(MESSAGE: string) void

WHAT'S IN THIS SILENT
    ID: int

WHAT'S IN THIS CONSOLE
    PREFIX: string

YOU ARE JOHN CONNOR SINK for SILENT
    LEARN IT WELL WRITE(_: string) void
        TAKE IT BACK

YOU ARE JOHN CONNOR SINK for CONSOLE
    DO IT LEARN IT WELL WRITE(TEXT: string) void
        TALK TO THE HAND string.concat(self.PREFIX, TEXT)
        TAKE IT BACK

DO IT LEARN IT WELL SEND(OUT: SINK, TEXT: string) void
    OUT.WRITE(TEXT)
    TAKE IT BACK

IT'S SHOWTIME
    SEND(SILENT(ID = 0), "hidden")
    SEND(CONSOLE(PREFIX = "> "), "visible")
```

Keep `DO IT` on SEND because OUT has type SINK and WRITE may print. Removing the marker from SEND gives E018 even if every caller passes SILENT. Adding it to the empty WRITE gives E023. A caller that knows the receiver has type SILENT can call WRITE directly in pure code.

## Arguments and byte files

Build the example with `./build/arnie build examples/arguments.arn -o build/arguments`. Run `./build/arguments café` to print café. With no arguments the program prints a hint.

```text
IT'S SHOWTIME
    STAY HERE WORD, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE _ = ioStdout(bytes.encode("{WORD}\n"))
    I GUESS NOT
        TALK TO THE HAND "Pass a word"
```

Use `ioRead(PATH)` just like `ioArgument(0)`. Bind the bytes and error together, then check the error against NO CHANCE before using the bytes. Inside the success branch, `STAY HERE FAILURE = ioWrite(DESTINATION, DATA)` creates or replaces a file. Check `FAILURE` before reporting success. Use `ioStderr(bytes.encode("copy failed"))` for diagnostics and `ioStatus(1)` to request failure at normal exit. These calls require DO IT inside functions.

The [copy regression](https://github.com/kludw/arnie/blob/main/tests/milestones/0.13.0.sh) runs a complete utility with temporary files. Native arguments exclude the executable name. Run supplies no arguments unless you append `--` followed by the arguments. Whole-file reads keep a temporary buffer and a full copy in memory. Writes truncate immediately and may leave partial output. There is no filesystem sandbox.

## Parse command arguments

Save this as greet.arn. Run `build/arnie run greet.arn -- --wave` to print a wave. Try `--help` in place of `--wave` to print usage. The first `--` separates compiler options from program arguments.

```text
IT'S SHOWTIME
    STAY HERE _, SEEN, USAGE, KIND, ITEM, ERR = ioOptions("greet", ["--wave"])
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        WHAT IF THIS IS A DREAM KIND == "ok"
            WHAT IF THIS IS A DREAM SEEN[0]
                TALK TO THE HAND "👋"
            TALK TO THE HAND "Hello!"
        I GUESS NOT
            WHAT IF THIS IS A DREAM KIND != "help"
                TALK TO THE HAND "{KIND} {ITEM}"
                ioStatus(2)
            TALK TO THE HAND USAGE
    I GUESS NOT
        ioStatus(1)
```

For a required name, run `build/arnie run examples/cli/greet.arn -- --wave Ada`. The example declares `["--wave", "NAME"]`. On success, SEEN[0] tells you whether the switch appeared and VALUES[1] holds the name, even if the switch came last. Declare `"--out=FILE"` for an optional flag that requires a value when present. Check ERR first, then KIND before indexing either list. See [command arguments](./spec.html#command-arguments) for the failure kinds.

## Capture a child process

Run `build/arnie run examples/processes/capture.arn` on macOS. The space in the final argument stays inside one string. The empty second list gives the program an empty environment. To pass a variable, replace it with `["LANG=C"]`.

```text
IT'S SHOWTIME
    STAY HERE STATUS, DATA, CUT, ERR = ioRun(["/usr/bin/printf", "%s", "hello world"], [], 5)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND STATUS
        TALK TO THE HAND CUT
        TALK TO THE HAND bytes.length(DATA)
    I GUESS NOT
        ioStatus(1)
```

Expect 0, AFFIRMATIVE and 5 on separate lines. The child exited successfully and only the first five bytes of hello world fit. The capture combines standard output and error. A nonzero status also counts as a completed call. Check ERR before reading any of the three values. Use a trusted executable path. The call waits for the pipe to close and the child to finish, even after reaching the limit.

## Inherit a child environment

Use `ioRunInherit` only when you trust the child with **every setting** in the parent environment. That includes any secrets. To pass just a few values, keep using `ioRun` with an explicit list.

Try the example with a synthetic parent environment on macOS. The first launch inherits `ARNIE_SAMPLE=spring`. The second sets it to `summer` for one child and limits the run to five seconds.

```sh
env -i PATH=/usr/bin:/bin ARNIE_SAMPLE=spring build/arnie run examples/processes/inherit.arn
```

```arnie
IT'S SHOWTIME
    STAY HERE COMMAND = ["/usr/bin/printenv", "ARNIE_SAMPLE"]
    STAY HERE STATUS, DATA, CUT, ERR = ioRunInherit(COMMAND, [], 32)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND STATUS == 0 && !CUT && DATA == bytes.encode("spring\n")
    I GUESS NOT
        ioStatus(1)
    STAY HERE CODE, RESULT, MORE, FAILURE = ioRunTimedInherit(COMMAND, ["ARNIE_SAMPLE=summer"], 32, 5000)
    WHAT IF THIS IS A DREAM FAILURE == NO CHANCE
        TALK TO THE HAND CODE == 0 && !MORE && RESULT == bytes.encode("summer\n")
    I GUESS NOT
        ioStatus(1)
```

Expect two lines of `AFFIRMATIVE`. Each checks the exit status, the truncation flag and the bytes from printenv. In either call an empty list keeps every setting. An entry such as `"ARNIE_SAMPLE="` sets an empty value. Names are case-sensitive and must be unique within the list.

## Send bytes to a child

Run `build/arnie run examples/processes/input.arn` on macOS. The program sends six bytes to cat, closes its input and prints 0, NEGATIVE and hello on separate lines.

```text
IT'S SHOWTIME
    STAY HERE DATA = bytes.encode("hello\n")
    STAY HERE STATUS, OUTPUT, CUT, ERR = ioRunTimedInput(["/bin/cat"], [], DATA, 6, 5000)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND STATUS
        TALK TO THE HAND CUT
        WHAT IF THIS IS A DREAM ioStdout(OUTPUT) != NO CHANCE
            ioStatus(1)
    I GUESS NOT
        ioStatus(1)
```

The last two arguments allow six bytes of combined output and five seconds for the whole call. For a trusted child that always finishes, use `ioRunInput(["/bin/cat"], [], DATA, 6)` without a deadline. Both calls accept binary data, including zero bytes. A child can close its input early. Check its status and any application response before assuming it processed every byte.

## Cancel a slow child

Run `build/arnie run examples/processes/deadline.arn`. The final argument allows 20 milliseconds for a five-second sleep. Expect AFFIRMATIVE when the deadline cancels the direct child.

```text
IT'S SHOWTIME
    STAY HERE STATUS, _, _, ERR = ioRunTimed(["/bin/sleep", "5"], [], 0, 20)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND STATUS
    I GUESS NOT
        TALK TO THE HAND ERR == IoError.Timeout
```

Set the third argument to keep up to 65,536 bytes of combined output on success. A timeout discards the prefix. A zero budget cancels before launch. Descendants can keep running, so choose programs that manage their own workers.

Like [Go’s CommandContext](https://pkg.go.dev/os/exec#CommandContext), this call passes literal arguments and can kill the direct child. Go supports caller cancellation through a context, configurable cancellation and a separate WaitDelay. Arnie uses one fixed time budget, requires an explicit path and environment, and reports a nonzero exit as a status with no error.

## Read an exact record

Run `build/arnie run examples/streams/exact.arn` from the project root. The program checks the five bytes at the start of the sample and prints AFFIRMATIVE and 5.

```text
DO IT LEARN IT WELL HEADER() int
    STAY HERE R, OPEN = ioReader("examples/streams/record.txt")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE DATA, FOUND, ERR = ioReadExact(R, 5)
    STAY HERE CLOSED = ioClose(R)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM FOUND
        TALK TO THE HAND DATA == bytes.encode("short")
        TAKE IT BACK bytes.length(DATA)
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND HEADER()
```

For a positive request, an empty file gives FOUND equal to NEGATIVE. A truncated header gives IoError.Read. Zero requests a complete empty record. The maximum is 65,536 bytes.

To copy the following payload, call `ioCopy(R, W, LIMIT)` before closing the reader, with an open writer W and a nonnegative byte limit. Bind the count and error, then check the error before using the count. A smaller count means EOF. Check both closes, especially the final flush. On failure, inspect `ioOffset` on each handle before closing.

Go’s [ReadFull](https://pkg.go.dev/io#ReadFull) uses a caller buffer and reports EOF or ErrUnexpectedEOF with a count. Arnie returns owned bytes and a presence flag on success. Unlike Go’s [CopyN](https://pkg.go.dev/io#CopyN), ioCopy takes the reader first and accepts early EOF as success. Both Arnie calls use file handles and retry positive short transfers.

## Write a seat label

Run `build/arnie run examples/streams/seat_label.arn` in a writable checkout. Expect `Seat 12A` on one line. The callback writes the label and seat number to a temporary file. It waits for a successful close before reading the completed label.

```text
DO IT LEARN IT WELL PRINT_TICKET(PATH: string) int
    STAY HERE W, OPEN = ioWriter(PATH)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK 1
    STAY HERE FIRST = ioWriteChunk(W, bytes.encode("Seat "))
    STAY HERE LAST = ioWriteChunk(W, bytes.encode("12A\n"))
    STAY HERE CLOSE = ioClose(W)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE || LAST != NO CHANCE || CLOSE != NO CHANCE
        TAKE IT BACK 2
    STAY HERE TICKET, ERR = ioRead(PATH)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK 3
    WHAT IF THIS IS A DREAM ioStdout(TICKET) != NO CHANCE
        TAKE IT BACK 4
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE STATUS, CLEANUP, CREATED = ioWithTempFile(".", PRINT_TICKET)
    WHAT IF THIS IS A DREAM CREATED != NO CHANCE
        HASTA LA VISTA, BABY 5
    WHAT IF THIS IS A DREAM CLEANUP != NO CHANCE
        HASTA LA VISTA, BABY 6
    ioStatus(STATUS)
```

Check every write and the close. A broken pipe can first surface as `IoError.Write` when `ioClose` flushes buffered bytes. For larger records, `ioWriteSome` accepts up to 65,536 bytes per call. After success, advance by the returned count and submit the remaining bytes. Stop on error. See [stream writers](./spec.html#stream-writers).

## Print a gate in parts

When a label arrives in pieces, write each piece with `ioStdoutFragment`. Call `ioStdoutFlush` before waiting for a reply or reporting success. Check both calls because a broken pipe can first show up at the flush.

```text
IT'S SHOWTIME
    REPEAT PART in ["Gate ", "B", "12", "\n"]
        WHAT IF THIS IS A DREAM ioStdoutFragment(bytes.encode(PART)) != NO CHANCE
            HASTA LA VISTA, BABY 1
    WHAT IF THIS IS A DREAM ioStdoutFlush() != NO CHANCE
        ioStatus(1)
```

Run `build/arnie run examples/streams/gate.arn`. Expect `Gate B12` followed by the newline supplied in the list. For an immediate prompt, keep using `ioStdout`. It drains any pending fragments first. See the [output rules](./spec.html#buffered-stdout).

## Read a station list

Run `build/arnie run examples/streams/station.arn` from the repository root. It prints `Łódź, Central`. The station name contains a comma, so the CSV file quotes the whole field.

```text
DO IT LEARN IT WELL FIRST_STATION() string
    STAY HERE R, OPEN = ioReader("examples/streams/stations.csv")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK "Open failed"
    STAY HERE HEADER, PRESENT, FIRST = ioReadLine(R, 64)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK "Header failed"
    WHAT IF THIS IS A DREAM PRESENT == NEGATIVE || HEADER != bytes.encode("station,zone")
        TAKE IT BACK "Unexpected header"
    STAY HERE ROW, SECOND = ioCsvRead(R)
    STAY HERE CLOSED = ioClose(R)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK "Read failed"
    WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
        TAKE IT BACK "Close failed"
    WHAT IF THIS IS A DREAM list.length(ROW) != 2
        TAKE IT BACK "Expected two fields"
    TAKE IT BACK ROW[0]

IT'S SHOWTIME
    TALK TO THE HAND FIRST_STATION()
```

The first call checks the header as raw bytes. The next call starts at the first station, even when both lines arrived together. The CSV reader handles quotes and UTF-8 across buffer boundaries. The returned fields remain valid after close.

## Read a bounded line

Run `build/arnie run examples/streams/lines.arn` from the repository root. It prints 12 for the first line, excluding the newline. A blank line gives 0, EOF gives −2 and an error gives −1.

```text
DO IT LEARN IT WELL FIRST_LENGTH() int
    STAY HERE R, OPEN = ioReader("examples/streams/record.txt")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE LINE, FOUND, ERR = ioReadLine(R, 80)
    STAY HERE CLOSED = ioClose(R)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM FOUND
        TAKE IT BACK bytes.length(LINE)
    TAKE IT BACK -2

IT'S SHOWTIME
    TALK TO THE HAND FIRST_LENGTH()
```

Use FOUND to decide whether to read again. LF and CRLF end a line. A lone CR is data. [Go’s bufio.Reader.ReadLine](https://pkg.go.dev/bufio#Reader.ReadLine) can return borrowed fragments with isPrefix. Arnie returns owned bytes for a complete line. On overflow it discards the whole line and reports IoError.Argument. With a valid reader and limit, you can continue with the next line.

## Read a prefix from a pipe

Run `printf hi | build/arnie run examples/streams/live.arn -- /dev/stdin`. The program prints 2. Even if the writer stays open, `ioReadSome(R, 8)` returns the available prefix. Without a path the example reads the first eight bytes of record.txt and prints 8. It returns −1 on an open, read or close failure.

```text
DO IT LEARN IT WELL PREFIX(PATH: string) int
    STAY HERE R, OPEN = ioReader(PATH)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE DATA, ERR = ioReadSome(R, 8)
    STAY HERE CLOSED = ioClose(R)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK bytes.length(DATA)

IT'S SHOWTIME
    STAY HERE PATH, MISSING = ioArgument(0)
    WHAT IF THIS IS A DREAM MISSING == NO CHANCE
        TALK TO THE HAND PREFIX(PATH)
    I GUESS NOT
        TALK TO THE HAND PREFIX("examples/streams/record.txt")
```

For a positive request, zero bytes on success means EOF. A short prefix can be followed by more data. To wait for a complete record, use [ioReadExact](#read-an-exact-record). Run `sh tests/milestones/0.99.20.sh "$PWD/build/arnie"` to check that the reader finishes while the writer stays open.

## Check a reader open error

Run `build/arnie run examples/streams/directory_reader.arn`. The program prints `Open` because `.` is a directory. Replace `.` with `VERSION` in the program to see `opened`.

```text
DO IT LEARN IT WELL TRY_READER(PATH: string) string
    STAY HERE R, ERR = ioReader(PATH)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        WHAT IF THIS IS A DREAM ERR == IoError.Open
            TAKE IT BACK "Open"
        TAKE IT BACK "invalid path"
    WHAT IF THIS IS A DREAM ioClose(R) != NO CHANCE
        TAKE IT BACK "close failed"
    TAKE IT BACK "opened"

IT'S SHOWTIME
    TALK TO THE HAND TRY_READER(".")
```

Check the error before using the handle. A symbolic link to a directory also gives `IoError.Open`. An empty file opens normally and the first positive-length read reaches EOF. If you use `ioWithStream` with `NEGATIVE`, a directory produces the same open error and skips the callback.

## Track stream progress

Run `build/arnie run examples/streams/progress.arn` from the repository root. The last read with data returns just one byte. Keep reading until an empty result confirms EOF. The program prints 13 including the newline, or −1 on failure.

```text
DO IT LEARN IT WELL COUNT() int
    STAY HERE R, OPEN = ioReader("examples/streams/record.txt")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    REPEAT
        STAY HERE PART, ERR = ioReadSome(R, 4)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TAKE IT BACK -1
        WHAT IF THIS IS A DREAM bytes.length(PART) == 0
            ABORT MISSION
    STAY HERE N, BAD = ioOffset(R)
    STAY HERE DONE = ioClose(R)
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM DONE != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND COUNT()
```

For output, call `ioWriteSome(W, DATA)` and check the error before using the count N. Retry with `bytes.slice(DATA, N, bytes.length(DATA))` until the record is complete. Keep records small to bound copying. Stop on error and query `ioOffset(W)` for the accepted byte count, even when the last call failed. Check `ioClose(W)` separately because buffered writes can fail during flush. A pipe write can block until the reader makes space.

## Compare file paths

Run `build/arnie run examples/paths/main.arn`. It prints `guide.md`, `.md` and `../docs/guide.md` on separate lines. None of the directories need to exist.

```text
IT'S SHOWTIME
    STAY HERE FILE = ioClean("/work/tmp/../docs//guide.md")
    TALK TO THE HAND ioBase(FILE)
    TALK TO THE HAND ioExt(FILE)
    STAY HERE PATH, ERR = ioRel("/work/src", FILE)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND PATH
```

Use `ioClean` explicitly to collapse repeated separators and resolve parents. The existing `ioJoin` keeps them. Check the error from `ioRel` before reading the path. For example, an absolute base and relative target yield `IoError.Path`.

A symbolic link under your base can point elsewhere. Cleaning never follows it, so even a cleaned path that starts with the base cannot prove containment. Avoid using this comparison to authorize file access.

## Inspect a directory

Run `build/arnie run examples/filesystem/inspect.arn` from the repository root. In a clean checkout the program prints inspect.arn and file on separate lines.

```text
IT'S SHOWTIME
    STAY HERE DIR = "examples/filesystem"
    STAY HERE NAMES, ERR = ioDirectory(DIR)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        REPEAT NAME in NAMES
            TALK TO THE HAND NAME
            STAY HERE KIND, BAD = ioKind(ioJoin(DIR, NAME))
            WHAT IF THIS IS A DREAM BAD == NO CHANCE
                TALK TO THE HAND KIND
            I GUESS NOT
                ioStatus(1)
    I GUESS NOT
        ioStatus(1)
```

`ioDirectory` returns sorted names one level deep. Use `ioSize` like `ioKind` to read the byte count of a regular file. Each lookup observes the directory at a different time.

To publish new bytes, bind `STAY HERE ERR = ioReplace(PATH, DATA)` and check `ERR == NO CHANCE`. The parent must exist. Other readers opening the path see the old contents until the rename succeeds. An interrupted write can leave a temporary file. Use a trusted parent directory.

## Read an environment variable

Run `ARNIE_LABEL= build/arnie run examples/environment/main.arn`. An empty value prints AFFIRMATIVE. A nonempty value prints NEGATIVE. Run `env -u ARNIE_LABEL build/arnie run examples/environment/main.arn` to see `missing`. The program never prints the value.

```text
IT'S SHOWTIME
    STAY HERE VALUE, FOUND, ERR = ioLookupEnv("ARNIE_LABEL")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        WHAT IF THIS IS A DREAM FOUND
            TALK TO THE HAND VALUE == ""
        I GUESS NOT
            TALK TO THE HAND "missing"
    I GUESS NOT
        ioStatus(1)
```

Check ERR before using either result. Like [Go's os.LookupEnv](https://pkg.go.dev/os#LookupEnv), ioLookupEnv returns a presence flag. Arnie also requires an effectful context and returns a checked error for invalid names or invalid UTF-8 values. To forward a setting to ioRun, include it explicitly in the child environment.

## Test files in memory

Run `build/arnie test examples/paths/fixtures.arn`. The file supplies at most one byte to each partial transfer. The exact reader retries until it has all three bytes.

```text
COME OVER AND FIND OUT "short reads"
    NO FEAR ioFixture("notes/a", bytes.encode("abc"), 1, -1, NEGATIVE) == NO CHANCE
    STAY HERE R, OPEN = ioReader("notes/a")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE DATA, OK, ERR = ioReadExact(R, 3)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            NO FEAR OK && DATA == bytes.encode("abc")
        I GUESS NOT
            NO FEAR NEGATIVE
        NO FEAR ioClose(R) == NO CHANCE
    I GUESS NOT
        NO FEAR NEGATIVE

IT'S SHOWTIME
    TALK TO THE HAND "Run arnie test to exercise short reads."
```

Call ioFixture first in the test to isolate file lookups. Add one file per call. Parent directories appear automatically. The third argument sets the short read limit, with zero disabling it. Change −1 to 2 to trigger Read at byte offset two and make the assertion fail. Set the last argument to AFFIRMATIVE to simulate a close error. Each test starts fresh.

## Match filesystem paths

Run `build/arnie run examples/paths/glob.arn` from the repository root. The pure check prints AFFIRMATIVE. The directory search prints inspect.arn.

```text
IT'S SHOWTIME
    STAY HERE HIT, ISSUE = ioMatch("[a-z]*.arn", "inspect.arn")
    WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
        TALK TO THE HAND HIT
    I GUESS NOT
        ioStatus(1)
    STAY HERE PATHS, ERR = ioGlob("examples/filesystem", "*.arn", 1, 100)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        REPEAT NAME in PATHS
            TALK TO THE HAND NAME
    I GUESS NOT
        ioStatus(1)
```

Use `?` for one Unicode scalar and `*` for zero or more within a path component. Both match leading dots. Use `[a-z]` for a range and `[^0-9]` to exclude digits. A backslash quotes the next character. Double the backslash inside a source string. Use `*/*.arn` and depth 2 to search one level below the immediate entries.

Check the error before reading either result. A malformed pattern gives Argument. No matches gives an empty list. Every entry visited counts toward the final argument, including directories and names that fail the pattern. The result covers only the visited part of the tree.

## Walk a directory tree

Run `build/arnie run examples/walk/main.arn` from the repository root. The visitor prints each relative path, then skips the contents of any directory it encounters. The sample directory contains one file, so the program prints `inspect.arn` and then `1`.

```text
DO IT LEARN IT WELL SHOW(PATH: string, KIND: string) int
    TALK TO THE HAND PATH
    WHAT IF THIS IS A DREAM KIND == "directory"
        TAKE IT BACK 1
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE COUNT, ERR = ioWalk("examples/filesystem", 4, 100, SHOW)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND COUNT
    I GUESS NOT
        ioStatus(1)
```

Return 0 to continue, 1 to skip descent or 2 to stop the whole walk successfully. Change the first return to 0 to explore up to four levels. The second limit stops the walk after 100 visits. A count equal to the limit can mean more entries remain. Check the error before using the count. An unreadable directory can fail the walk after earlier visits have printed output.

Hidden names participate in byte order. Links appear as `link` entries and the walker never descends through them. Supply a directory path free of symlinks, including its parent components.

## Streaming a file

Build `./build/arnie build examples/stream.arn -o build/stream`. Run `./build/stream README.md build/readme-copy` and compare with `cmp README.md build/readme-copy`. Choose a separate destination you can overwrite. Opening the writer truncates it immediately, even if it names the input through a link.

For a positive request, keep writing every nonempty chunk, including a short final one. A successful write can leave bytes buffered. Check both closes before returning success. Early error returns release open streams automatically.

```text
DO IT LEARN IT WELL COPY(SOURCE: string, DESTINATION: string) int
    STAY HERE READER, FIRST = ioReader(SOURCE)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK 2
    STAY HERE WRITER, SECOND = ioWriter(DESTINATION)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK 3
    REPEAT
        STAY HERE DATA, FAILURE = ioReadChunk(READER, 65536)
        WHAT IF THIS IS A DREAM FAILURE != NO CHANCE
            TAKE IT BACK 4
        WHAT IF THIS IS A DREAM bytes.length(DATA) == 0
            ABORT MISSION
        WHAT IF THIS IS A DREAM ioWriteChunk(WRITER, DATA) != NO CHANCE
            TAKE IT BACK 5
    STAY HERE SENT = ioClose(WRITER)
    STAY HERE RECEIVED = ioClose(READER)
    WHAT IF THIS IS A DREAM SENT != NO CHANCE || RECEIVED != NO CHANCE
        TAKE IT BACK 6
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE SOURCE, FIRST = ioArgument(0)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TALK TO THE HAND "Pass two distinct file paths"
    I GUESS NOT
        STAY HERE DESTINATION, SECOND = ioArgument(1)
        WHAT IF THIS IS A DREAM SECOND != NO CHANCE
            TALK TO THE HAND "Pass two distinct file paths"
        I GUESS NOT
            ioStatus(COPY(SOURCE, DESTINATION))
```

## Incremental builds

Use a private cache directory you control. Entries contain source and generated C. From the repository root try this sequence with a fresh directory.

```sh
./build/arnie explain examples/cached.arn --cache build/cache
./build/arnie build examples/cached.arn -o build/demo --cache build/cache
./build/demo
./build/arnie explain examples/cached.arn --cache build/cache
./build/arnie build examples/cached.arn -o build/demo --rebuild build/cache
```

The first explanation reports two misses. The executable prints 12. The second explanation reports hits for root and MATHS. The entry uses the MATHS directory below.

```arnie
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.TWICE(6)
```

Change the addition in examples/MATHS/add.arn to multiplication. Only MATHS should miss, and rebuilding with --cache prints 36 when you run the new program. Restore the addition afterward. Use --rebuild to ignore existing entries and refresh the current graph. Omit both options for a clean build. You can remove the dedicated cache directory between builds to reclaim space. There is no automatic eviction.

A hit saves body checking and C emission. Discovery, signatures and the final native compile still run. The explain command inspects declarations and entries without populating the cache or validating changed bodies.

## Measure large module graphs

Start with examples/scale.arn. The entry calls a function in examples/MATHS and counts one root and two groups of three.

```arnie
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND 1 + MATHS.TWICE(3)
```

```sh
build/arnie build examples/scale.arn -o build/count --cache build/count-cache --jobs 2
build/count
build/arnie explain examples/scale.arn --cache build/count-cache
python3 tests/module_scale.py build/arnie --measure
```

Expect 7 and hits for root and MATHS. The Python command creates separate temporary trees with 100, 1,000 and 10,000 modules. It times native builds with an empty cache, a populated cache, a single changed leaf and four workers without caching. Each executable must print the correct count. See the [review budgets](./performance.html#0900-large-module-graphs) before comparing results across machines.

## Recover a build cache

Save this as examples/rebuild.arn or use the included copy.

```text
IT'S SHOWTIME
    TALK TO THE HAND 6 * 7
```

Use a dedicated directory on one machine. This example evicts the only entry and starts two builders with distinct outputs. Both executables print 42.

```sh
cache=$(mktemp -d) || exit 1
build/arnie build examples/rebuild.arn -o build/seed --cache "$cache"
rm "$cache"/*.body
build/arnie build examples/rebuild.arn -o build/left --cache "$cache" &
first=$!
build/arnie build examples/rebuild.arn -o build/right --cache "$cache"
wait "$first"
build/left
build/right
build/arnie explain examples/rebuild.arn --cache "$cache"
rm -r "$cache"
```

After an interruption, rerun the build. Missing or incomplete entries are misses. The next build attempts to remove unfinished writes whose owner has exited. The final explanation above should print `hit root`. Clear old unowned temporary files only while all builds are idle.

## Build manifests

The entry in examples/manifest.arn depends on both source files in examples/MATHS.

```arnie
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.TWICE(12)
```

```sh
./build/arnie build examples/manifest.arn -o build/demo --manifest > build/demo.json
./build/demo
./build/arnie build examples/manifest.arn -o build/demo --verify-manifest build/demo.json
```

The program prints 24. Verification succeeds silently and leaves the executable in place. Add a comment to the entry and repeat the last command. The compiler reports `manifest mismatch: inputs` even if the generated C stays the same. Undo the edit to restore the match.

Keep the original JSON bytes. Redirect stdout to a separate file, away from sources and the executable. These options require Python 3 and Apple Clang on PATH as cc. Use the same toolchain and executable name when comparing builds. Native linkers can introduce differences even when all source hashes match.

## Parallel builds

Save this entry beside the examples/MATHS directory as examples/parallel.arn.

```arnie
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.TWICE(8) + MATHS.TWICE(5)
```

```sh
./build/arnie build examples/parallel.arn -o build/demo --jobs 2 --stats
./build/demo
./build/arnie emit-c examples/parallel.arn --jobs 2 >build/demo.c
```

The compiler reports two outstanding jobs on stderr. The program prints 26. Use --jobs 1 or omit the option to build serially. Place --jobs after any cache option. Small builds can take longer with extra workers.

## Create an offline project

From the repository root, choose a new directory or an empty one. The last argument names your module.

```sh
build/arnie new demo DEMO
build/arnie build demo -o build/demo-app
build/demo-app
```

The executable prints Hello, world! The directory matches [examples/starter](https://github.com/kludw/arnie/tree/main/examples/starter). Its arnie.mod contains one line, `module DEMO`. Its only root source, main.arn, contains this program.

```text
IT'S SHOWTIME
    TALK TO THE HAND "Hello, world!"
```

To reuse the MATHS example, copy its sources into a subdirectory and declare the full identity. Replace the starter with the existing import example.

```sh
cp -R examples/MATHS demo/MATHS
printf 'module DEMO.MATHS\n' > demo/MATHS/arnie.mod
cp examples/modules.arn demo/main.arn
build/arnie run demo
```

Expect 42. The import still spells MATHS. If you rename DEMO, update both manifests. The compiler reads local files only. Run `arnie new` inside an empty directory for the default name APP. Even a hidden file prevents initialization.

## Resolve package versions offline

Run the [version example](https://github.com/kludw/arnie/tree/main/examples/versions) from the repository root.

```sh
build/arnie check examples/versions/main.arn
build/arnie run examples/versions
build/arnie build examples/versions -o build/versions --manifest
```

The program prints 10. Open examples/versions/arnie.mod to see why. The line `require MATHS >=1.0.0 <2.0.0` admits both releases under registry/MATHS. Each has an arnie.mod declaring `module MATHS`. The compiler compares the three numbers separately, so 1.10.0 wins over 1.9.0. Change the upper bound to `<1.10.0` and run again to print 9. The build report lists the selected paths.

A release can require other packages. If two packages need the same library, one installed version must satisfy both. The compiler tries older releases when necessary. When a conflict names two requirements, compare their bounds and check which releases are installed. Adding a release can change a later build. Keep the same registry to reproduce a selection.

Use at most 64 packages and 256 active requirements. Each searched package can have 128 releases. Search stops after 4096 attempts. See the [resolution rules](./spec.html#local-version-resolution) for manifest limits and selection order.

## Modules and imports

Run this example from the repository root.

```sh
./build/arnie check examples/MATHS
./build/arnie build examples/modules.arn -o build/modules
./build/modules
```

The program prints 42. [The entry file](https://github.com/kludw/arnie/blob/main/examples/modules.arn) imports the MATHS directory and calls its public function.

```arnie
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.TWICE(21)
```

In examples/MATHS/double.arn the comment documents the exported function. Its helper lives in examples/MATHS/add.arn. Removing TURN IT ON makes TWICE private. Calling MATHS.PLUS from the entry fails because PLUS belongs to the library.

```arnie
## Double an integer using checked addition.
TURN IT ON LEARN IT WELL TWICE(N: int) int
    TAKE IT BACK PLUS(N, N)
```

Pass a directory to check, build, run or emit-c to include all its regular .arn files. Pass a single entry file to keep unrelated programs in its directory out of the build. Put imports first in each file. For a nested directory like TOOLS/MATHS use `I HAVE DETAILED FILES TOOLS.MATHS` and refer to `MATHS.TWICE`. Paths always start in the root directory of the build.

## Inspect source tokens

Save this as examples/tokens.arn or use the included file.

```text
IT'S SHOWTIME
    # Count UTF-8 bytes
    STAY HERE WORD = "café"
    TALK TO THE HAND bytes.length(bytes.encode(WORD))
```

Run `build/arnie run examples/tokens.arn` to print 5. Then try `build/arnie tokens examples/tokens.arn`. The first row, `KEYWORD 0 13`, covers the whole entry phrase. Slice the original bytes from offset 0 up to but excluding 13 to recover the spelling. The comment gets its own row. Look for a seven-byte STRING span including both quotes and the two bytes of é.

Run `make build/scanner` and `build/scanner src/scanner.arn` to inspect the scanner itself. It keeps the full input in memory and limits nested strings and paired delimiters to 128 levels each. A failed scan can leave partial output. Use `check` for syntax, scope and type errors.

## Read a syntax tree

```text
IT'S SHOWTIME
    TALK TO THE HAND 1 + 2 * 3
```

Run `build/arnie run examples/precedence.arn` for 7. Then run `build/arnie parse examples/precedence.arn`. Read each row as node number, kind, start byte, end byte and first node in the subtree. Node 3 is the multiplication covering bytes 39 through 43. Its subtree begins at node 1. Node 4 adds that product to node 0.

Run `build/arnie run examples/recovery.arn` to print 41.

```text
LEARN IT WELL TWICE(X: int) int
    TAKE IT BACK X * 2

LEARN IT WELL NEXT(Y: int) int
    TAKE IT BACK Y + 1

IT'S SHOWTIME
    TALK TO THE HAND NEXT(TWICE(20))
```

Save a copy and remove the colons after X and Y. Run `build/arnie parse` on that copy. Each diagnostic points to the first int after a missing colon. The parser skips each damaged function’s body and resumes at the next declaration.

Parse works on one file at a time. It keeps the source and significant tokens in memory. The scanner limits still apply. The parser allows 128 nested suites and 256 recursive expression steps. Strings include their interpolation as one leaf. Lambda expressions, function types and sets are outside the current parser profile. A syntax error can leave partial rows as parsing resumes on later lines. Parsing stops at 16 syntax diagnostics per file. Check the exit status before using a tree. Use `check` to resolve imports and validate types and names.

## Follow a name to its definition

Run `build/arnie resolve examples/resolution.arn`. The row `ref 0:44 STEP 0:71` connects the call inside ANSWER to STEP in the same file. The recursive call at byte 179 points to the same definition. Run the program with `build/arnie run examples/resolution.arn` to print Answer 42.

```text
LEARN IT WELL ANSWER() int
    TAKE IT BACK STEP(2, 40)

LEARN IT WELL STEP(N: int, TOTAL: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK TOTAL
    TAKE IT BACK STEP(N - 1, TOTAL + 1)

IT'S SHOWTIME
    STAY HERE RESULT: int = ANSWER()
    WHAT IF THIS IS A DREAM RESULT > 0
        STAY HERE MESSAGE: string = "Answer {RESULT}"
        TALK TO THE HAND MESSAGE
```

Try `build/arnie resolve examples/modules.arn` to see a call cross files. Read each file row to map its number to a path. File numbers and byte offsets start at zero. A local becomes visible after its initializer. Moving the print outside the branch in the first example makes MESSAGE unknown. The command can print partial rows before an error, so always check its exit status.

## Compare a guarded read

Save this program as `examples/checked.arn` or use the copy in the repository.

```text
WHAT THE HELL ARE YOU FAULT
    EMPTY

LEARN IT WELL READ() (int, FAULT?)
    TAKE IT BACK 42, NO CHANCE

IT'S SHOWTIME
    STAY HERE ANSWER, ERR = READ()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND ANSWER
```

Run `build/arnie typecheck examples/checked.arn`. Success is silent. Run `build/arnie run examples/checked.arn` to print 42. Move the print one indentation level left and run typecheck again. The print now also runs on the error path, so E010 points at ANSWER. Compare the code, start and end with `build/arnie check examples/checked.arn --json`.

The comparison pass reads a single file and checks scalar functions and simple enum matches. Expression analysis stops after 128 recursive steps. Use the bootstrap check for all build decisions. Some valid programs are rejected and some invalid ones can pass. See [comparison limits](./spec.html#comparison-check).

## Check a running service and editor

Run `build/arnie run examples/network/reliability.arn`. The handler starts two tasks and joins them before building the response. The example sends one request in memory and prints AFFIRMATIVE when the body ends in 42.

```text
LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    HE HAD TO SPLIT
        STAY HERE A = STEP(19)
        STAY HERE B = STEP(21)
    WHAT IF THIS IS A DREAM PATH == "/busy"
        STAY HERE _, ERR = ioHttpUnavailable(ID)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TAKE IT BACK bytes.encode("error")
    TAKE IT BACK bytes.encode("{A + B}")

IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("GET /ok HTTP/1.1\r\nHost: test\r\n\r\n")
    STAY HERE RESPONSE, ERR = ioHttpTest(REQUEST, NEGATIVE, REPLY)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.hasSuffix(RESPONSE, bytes.encode("\r\n\r\n42"))
```

Run `python3 tests/reliability.py build/arnie --measure` on macOS to repeat the work over loopback. The client alternates /ok and /busy and checks both the HTTP status and body. A separate editor session alternates valid and ill-typed revisions of the example. Look for stable idle file descriptor counts and resident memory in the JSON output. Compare median response times across batches on an idle machine.

A malformed editor change containing a non-string replacement discards the entire batch. The next edit can reuse that version and starts from the last accepted text.

## Connect an editor

Set your editor’s language server command to the absolute path of `build/arnie`, pass `lsp` as its only argument and select stdio transport. Open `examples/editor/main.arn`.

```text
LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

IT'S SHOWTIME
    TALK TO THE HAND "😀 {DOUBLE(21)}"
```

Hover over the call to see `DOUBLE(N: int) int`. Ask for completion with the cursor just after `DOU` inside that name. Delete the final E in the call to get E019. Restore the E to clear it. Run `build/arnie run examples/editor/main.arn` to print `😀 42`. To replay the edit without an editor, use `sh tests/milestones/0.76.0.sh "$PWD/build/arnie"`.

### Navigate a checked file

Open `examples/navigation.arn` with the server connected. Run `build/arnie run examples/navigation.arn` to print 9.

```text
WHAT'S IN THIS LEFT
    VALUE: int

WHAT'S IN THIS RIGHT
    VALUE: int

LEARN IT WELL READ(A: LEFT) int
    TAKE IT BACK A.VALUE

IT'S SHOWTIME
    STAY HERE A = LEFT(VALUE = 4)
    STAY HERE B = RIGHT(VALUE = 5)
    TALK TO THE HAND READ(A) + B.VALUE
```

Go to definition from `A.VALUE` to reach the field of `LEFT`. Find references with declarations included to see that field, its constructor label and its read. Preview a rename to `COUNT`. The declaration in `RIGHT`, its constructor label and the read through B stay unchanged. Apply the edits in your client and run the file again to check the result. Open incoming calls on `READ` to see the call from `IT'S SHOWTIME`.

### Preview a quick fix

Open `examples/fixes.arn` in your connected editor.

```text
IT'S SHOWTIME
    TALK TO THE HAND "😀"
```

Add a semicolon after the closing quote. At E003, preview **Remove trailing semicolon**. Only that character should disappear. Accept the edit and save. The diagnostic clears and the action disappears. Run `build/arnie run examples/fixes.arn` to print 😀. To replay the exchange, run `sh tests/milestones/0.78.0.sh "$PWD/build/arnie"`.

## Current limits

For [build diagnostics](#diagnose-a-build-conflict), use a final `--json` alone or after `-o PATH`. Keep paths stable and private throughout compilation. Only source diagnostics and output identity checks use JSON. Operating system and linker errors can still be plain text. The optional independent build omits this flag.

When you [measure a source file](#measure-a-source-file) with `ioRead`, the entire input must fit in memory. A growing file or pipe may require resizing the buffer and can keep the call waiting for EOF. Use `ioReader` with `ioReadChunk` and close the handle to process at most 65,536 bytes per call.

When you [reuse a SQLite statement](#reuse-a-sqlite-statement), keep its connection open and bind every slot from 1 through the highest index, up to 64, for each execution. Reset accepts only a live statement handle. The mixed compiler and bootstrap use system SQLite. Public IR and the independent compiler omit these calls.

When you [slice a name by code point](#slice-a-name-by-code-point), each call scans from the start through the upper boundary. Repeated calls near the end of a long string can be expensive. A direct loop visits successive characters in one pass. Slicing needs constant extra space beyond the result. Public IR and the independent compiler omit this call.

When you [read a name one code point at a time](#read-a-name-one-code-point-at-a-time), the mixed compiler and bootstrap keep the original string alive until the loop finishes. A direct `string.codePoints(S)` or `string.split(S, "")` loop needs constant extra space apart from values saved by your code. Each visited multibyte string can allocate. Saving the list before the loop or computing the separator at runtime can still require space proportional to the input.

When you [reuse a route with an empty stop](#reuse-a-route-with-an-empty-stop), the mixed compiler and bootstrap can store a precomputed list for each `string.split` call with two plain literals in a function or loop. Calls outside functions and loops still split at runtime. Parentheses are fine. Names, interpolation and calls keep runtime splitting. Static fields cost space in the program for the lifetime of the process. The first update can copy the whole list. Public IR and the independent compiler omit this operation.

When you [convert text case](#convert-text-case), allow up to three times the input byte count for scratch space plus the input and result. The mixed compiler and bootstrap support both calls. Public IR and the independent compiler omit them. Locale tailoring, normalization and case folding are outside these operations.

When you [decode a station reading](#decode-a-station-reading), keep the whole input in memory. The mixed compiler and bootstrap also need space for decoded strings, their positions, duplicate key checks and the result. Nest at most 64 objects and arrays along any path. Public IR and the independent compiler exclude typed JSON.

When you [print gate labels](#print-gate-labels), the native runtime can keep up to 4,356 bytes of released blocks per active entry or task worker call, plus 72 pointer slots. More workers can retain more memory. Large payloads and growing byte buffers bypass reuse. See [small allocations](./architecture.html#small-allocations) for the exact limits.

When you [encode a JSON label](#encode-a-json-label), the tokens and compact output must fit in memory. Nest at most 64 arrays and objects in total along any path. Repeated keys in one object fail even if their values differ. The mixed compiler and bootstrap support this call. Public IR and the independent compiler exclude it.

When you [write a seat label](#write-a-seat-label), a failed write can leave a partial file. Automatic cleanup discards close errors. Use a separate file or FIFO for each writer. On macOS, opening `/dev/fd/N` can share broken-pipe suppression with the original descriptor even after the Arnie handle closes.

When you [print a gate in parts](#print-a-gate-in-parts), stdout can hold up to 8,192 bytes before a write. Newlines have no special meaning. The mixed compiler and bootstrap share one buffer across tasks and handlers. Any of them can flush it. A failed write can leave a prefix visible. A crash can lose pending bytes.

When you [read a station list](#read-a-station-list), the line limit applies to the header alone. A line can hold at most 65,536 payload bytes. A CSV record must fit in memory and can span several lines. Reading from a pipe can block until the reader has enough input to recognize a complete record or reaches EOF.

When you [report a stock change](#report-a-stock-change), the calculation must fit a signed 64-bit integer. All values from −9223372036854775808 to 9223372036854775807 fit in at most 20 decimal characters including the sign. Interpolation and conversion can still allocate result strings. Use `string.fromIntBase` for other bases.

When you [read a booking code](#read-a-booking-code), splitting still needs list storage. Only empty and single-byte fields fit the fixed table. Multibyte fields can each require a separate allocation. Joining or replacing text can also need temporary arrays even when the result fits the table.

When you [count letters in parallel](#count-letters-in-parallel), the mixed compiler and bootstrap can borrow the shared list and the indexed string until their owners leave scope. A returned or captured value still survives its caller. Growing a shared list can copy its contents. Tasks may run inline, and splitting small inputs can cost more than one loop. The independent build and public IR keep their existing limits.

When you [read a departure board](#read-a-departure-board), the mixed compiler and bootstrap still copy records by value. Programs using tasks or parallel servers keep extra references for records containing collections. An indexed binding from a temporary or mutable list also keeps its own references. Replacing the source during iteration can require copying list storage. Public IR and the independent build retain their existing limits.

When you [read a file header](#read-a-file-header), the native drivers keep cleanup in the function that can open the reader. A conditional open still costs a mark on every invocation. Automatic cleanup ignores close errors. Use ioClose explicitly when the result matters. Ordinary traps outside a live HTTP handler do not unwind streams. Public IR and the independent build keep their existing subsets.

When you [change a route in two steps](#change-a-route-in-two-steps), the mixed compiler and bootstrap can reuse temporary storage between nested calls to list.append, list.put, map.put, set.add, priority.push and priority.pop. A later argument that reads the destination keeps its old value available. Aliases, shorter views, static storage and growth can require copies. Repeated updates with a fresh saved input each time can still copy a quadratic number of elements. Independent builds and public IR keep their existing behavior.

When you [build a table of powers](#build-a-table-of-powers), the first completed list stays in memory until the program ends. Updating a copy can require copying the whole list. Reuse is limited to certain pure functions without parameters that contain a loop and return int, bool, [int] or {int: int}. Calls to other functions, callbacks and task operations inside that loop or elsewhere in the function prevent reuse. Listener programs and instrumented profile, trace, test and benchmark runs keep ordinary evaluation.

When you [look up a fare](#look-up-a-fare), each constant table stays in memory from first use until the process ends. An update can copy the whole table. Equal literals at different sites can occupy separate storage. This optimization applies to direct scalar literals in functions and loops. Public IR and the independent compiler keep their existing construction rules.

When you [update a room directory](#update-a-room-directory), saving the old map can require a copy of every visible entry. Larger string maps and sets reserve one extra machine word per capacity slot for cached hashes. A collision chain can still take linear time to search. The independent compiler and public IR support only string keys and omit sets.

Only the mixed compiler and bootstrap support [child environment inheritance](#inherit-a-child-environment). Supply up to 256 overrides. The host limits the total argument and environment size. There is no deletion operation. The calls with a standard input pipe still take the entire environment.

Only the mixed compiler and bootstrap support [a final match fallback](#find-a-train-platform). Use a named arm for each variant whose payload you need. The independent compiler and public IR still require explicit variant names.

The mixed compiler and bootstrap [compare lists, records and sets](#compare-two-trips) of the same type with `==` and `!=`. Two record declarations define distinct types even when their fields match. A map anywhere inside a record or list prevents comparison. Ordered comparisons remain unavailable for all three types. Public IR and independent builds omit structural equality for these types.

The mixed compiler and bootstrap [build text from Unicode scalars](#build-text-from-unicode-scalars) in linear time. Each integer must be between 0 and 1,114,111 inclusive, excluding 55,296 through 57,343. The encoder temporarily holds a second copy of the output bytes. Public IR and the independent compiler omit this call.

Only the mixed compiler and bootstrap provide [float bit conversion](#inspect-float-bits). The integer carries all 64 bits, including the sign. The [unsigned field helpers](#write-a-mixed-endian-packet) reject negative writes and eight-byte reads with the high bit set, so a single field cannot carry every bit pattern through these calls.

The mixed compiler and bootstrap round decimal text to the nearest binary64 value. A very small magnitude can round to signed zero. Overflow, infinity and NaN give `NO CHANCE`. For exact amounts use [decimal arithmetic](#decimal-arithmetic). The independent build and public IR omit `float.parse` and `string.fromFloatShortest`. Shortest refers to the count of significant digits. Fixed notation can use extra zeros.

Native record calls still pass structures by value. Wide records can cost stack space and copying time. Borrowing skips reference counts for eligible parameters. Records containing lists, maps or sets at any depth and first parameters eligible for ownership transfer still use the existing ownership rules. Direct tail jumps take new references for their argument snapshots.

In functions, the mixed compiler and bootstrap reuse storage for nonempty lists of plain literals of one type, int, float or bool. Each literal site has its own storage. An empty list needs none. In entry and test blocks, lists of at least 64 such literals still use a bulk copy and smaller ones use appends. A minus sign on a number is fine. A name, call, parenthesized value or arithmetic expression anywhere in the list keeps the whole list on the ordinary append path. The independent compiler and public IR retain their existing lowering.

Only the single literal `AFFIRMATIVE` receives the same native return analysis as bare `REPEAT`. Parenthesized expressions, named constants and computed conditions still need a path for a skipped loop.

Native built-in diagnostics cover direct calls. A host spelling begins with `io` and an uppercase letter. A qualified built-in member starts with a lowercase letter. Misspelled namespaces, malformed expressions and earlier type errors can still produce other diagnostics. The independent compiler and experimental comparison checker have their own diagnostics.

A directory and a missing file both yield `IoError.Open` from `ioReader`. The error alone cannot tell you which path problem occurred. Pipes can still block during open or read.

Native arithmetic and bounds diagnostics in multi-file programs use one-based lines and byte columns. Single-file runs and builds retain `line N`. No stack trace is available. The independent compiler and public IR keep their own reporting rules.

Native child input accepts up to 1,048,576 bytes. Capture retains at most 65,536 bytes across standard output and error. An untimed call can wait indefinitely if the child or a descendant holds a pipe open. Timed cancellation targets only the direct child.

Parallel suites and worker stripes report a single fatal error. Other tasks can stop before they finish. Tests and benchmarks keep the failure local to the case and suppress scheduler trace records on the private diagnostic stream.

V004 in the mixed compiler and bootstrap follows scalar copies inside one function. It does not follow data through other functions, collections, records or arithmetic. It checks each loop body once and cannot establish that a handle is live.

Explicit exit takes one int in 0 through 255. An out-of-range value reports a runtime error and exits with status 1. Use the mixed compiler or bootstrap. Exit requires an effectful context such as the entry or a DO IT function. Handle pending errors before exiting. Cleanup runs in the caller too, but you cannot inspect cleanup errors after exit. Close resources explicitly to check for failure.

The mixed compiler and bootstrap accept one or two untyped targets in a collection loop. A discarded target cannot be read. Use SCREAMING_SNAKE_CASE for each named target. Loop discards are outside the optional independent compiler profile.

Release candidate two targets Apple silicon with macOS 15 or newer. Check, run, build, emit-c and explain support up to 10,000 reachable files and 10,000 modules. Other graph commands retain a 128-file limit. Declaration storage is limited to 64 MiB. Both native compilers share the C checker and emitter. Agreement on the samples cannot establish compatibility for every project. `tests/candidate.py` switches build tools with fresh project state. `tests/recovery.py` tests installation, upgrade and rollback of both native package formats in private temporary homes. Neither test covers existing databases or a downgrade of persisted data.

Password calls on the mixed compiler and bootstrap accept 1–1,024 bytes and 600,000–1,000,000 PBKDF2-HMAC-SHA256 rounds. The lower bound follows the [OWASP guidance for this algorithm](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#pbkdf2). These synchronous calls bound work per invocation. Limit concurrent attempts separately. ARC does not guarantee secret erasure. The independent compiler and public IR omit these calls.

The mixed compiler and bootstrap use macOS `timingsafe_bcmp` for `bytes.equalConstantTime`. Lengths and the result are public. Ordinary equality has no such timing guarantee. The independent compiler and public IR omit this call.

On macOS the mixed compiler and bootstrap support `bytes.hmacSha256` for in-memory keys and messages. This call computes a tag. It provides no streaming interface, tag verification or secure key erasure. The independent compiler and public IR omit it.

The mixed compiler and bootstrap support `bytes.sha256` on macOS. The entire input must fit in memory. There is no streaming digest API. The independent compiler and public IR omit this call.

Mailbox lists on the mixed compiler and bootstrap allow 1–2,048 entries. Input and canonical output each fit in 16,384 bytes of printable ASCII. Reject groups, comments, header folding, quoted local parts and encoded display names. The result is an unfolded value. Mail transport line limits still apply.

Quoted-printable streams support MIME bodies on the mixed compiler and bootstrap. Use at most 76 bytes per encoded line before CRLF. Header encoded words, bare line endings and automatic text conversion are outside this profile.

Use relative paths of up to 128 components and short read limits of 0–65,536 bytes. Fixtures cover regular files and implicit directories. Host handles opened earlier and subprocesses remain outside the tree. See the [fixture contract](./spec.html#in-memory-file-tests).

Priority queues accept capacities from 1 to 65,536. Each queue accepts at most 2^63 − 1 insertions between empty states. Only the native mixed compiler and bootstrap support these calls.

Bit operations always use all 64 bits of an int, including the sign bit. Masks accept negative values and return a signed int. Both zero counts return 64 on zero. The independent compiler and public IR omit these operations.

The mixed compiler and bootstrap decode one scalar per `bytes.readScalar` call. Callers track byte offsets and retain up to three prefix bytes. Joining a suffix and a chunk with bytes.concat copies both inputs.

Separate runtime linking covers ordinary program C from the mixed compiler and bootstrap on macOS ARM64. Only version lookup, checked integer arithmetic and resource ID allocation cross this boundary. Use a trusted provider. Stream state and cleanup stay in the program. The independent compiler and IR tools have no linked runtime mode.

Only the three built-in fixture calls are available as restricted native bindings on the mixed compiler and bootstrap. Programs cannot select C symbols, supply native libraries or retain pointers.

Quick fixes require a client that returns diagnostic data and checks versioned document edits. Only an unexpected semicolon at the end of a statement qualifies. If the edited file fails checking, including for an unhandled error or unused result, no fix appears.

Lexical paths use slash and compare exact bytes on the mixed compiler and bootstrap. Temporary memory can grow linearly with input length. No filesystem length checks, Unicode normalization, case folding or link resolution apply.

Line reads accept 0–65,536 payload bytes on the native compiler and bootstrap. Draining an oversized line bounds storage but can block indefinitely on an open pipe.

Glob patterns accept at most 4,096 UTF-8 bytes. Depth ranges from 0 through 128. The visit limit is nonnegative. Each entered directory is read and sorted in full. Large directories can require substantial memory even with a small limit. The independent compiler and public IR omit ioMatch and ioGlob.

The editor command requires Python 3.9 or later. Each open buffer is a standalone file. Imports from your workspace are unavailable. A failing check clears the symbol list. Completion and hover cover top-level names. Navigation stays within the current document. Rename excludes methods, and incoming calls cover direct calls to named functions. See the [protocol limits](./spec.html#editor-protocol).

Ordered form fields require the mixed compiler or bootstrap. The codec accepts UTF-8 and uses memory proportional to input bytes and field count.

URL references use ASCII. Encode non-ASCII query keys and values individually. The parser checks component structure only. Applications must validate acceptable schemes, hosts and port ranges separately.

Loopback servers accept GET, HEAD, POST, PUT, PATCH, DELETE and OPTIONS. Allow up to 32 concurrent exchanges, 8,192 request header bytes and by default 65,536 bytes each for request and response bodies. You can [set HTTP body limits](#set-http-body-limits) independently. Handlers run one at a time by default. With [parallel service](#serve-two-requests-in-parallel), each occupied slot can use an 8 MiB thread stack plus request storage and handler allocations. Time limits require cooperation from the handler. Check [server limits](./spec.html#serving-loopback-http) before choosing a budget.

The HTTP client supports loopback HTTP/1.1 GET only. Keep the target within 4,096 bytes and response headers within 8,192 bytes. Simple chunked responses are supported without extensions or trailers. A deadline covers the whole exchange after connecting. Cancellation takes effect between calls.

TCP is synchronous and limited to 127.0.0.1 in the native mixed compiler and bootstrap. There is no name resolution, TLS or remote access. A restart cannot reserve a port between close and rebind. Handle Open if another listener gets there first. Budget each call separately and bound any retry loop. Request 0 through 65,536 bytes. A [zero millisecond read](#check-a-connection-without-waiting) makes at most one receive attempt. Adding TCP requires a Timeout arm in every IoError match without a fallback.

Task tracing is opt-in for native programs built by the mixed compiler or bootstrap. It writes synchronously to stderr and can change scheduling. Drain redirected output while the program runs. A crash can leave an incomplete trace.

Archives are in memory and limited to 256 MiB encoded and 65,534 entries. Only canonical USTAR and stored ZIP regular files with simple ASCII names are supported. See [archive details](./spec.html#host-io).

The mixed compiler and bootstrap support macOS filesystem calls. Public IR and the independent compiler omit these additions. Directory lists require memory for every name and reject invalid UTF-8. Path joining does no normalization or containment checks. Replacement creates a fresh private file and preserves neither previous permissions nor other metadata. It gives no guarantee of persistence across power loss.

Seeded draws are predictable. Never use them for secrets. Each draw and each successful entropy reading contains 63 bits. Only macOS supplies entropy here. Other hosts, failed fork protection setup and failed reads give NO CHANCE. At most 31 unused words remain after a draw. They can persist across jobs until consumed or the thread exits. A forked child discards inherited words before drawing. The independent compiler and public IR omit both calls.

Named zones use IANA 2026f, including backward links. Use exact capitalization. UTC, UCT, Universal, Zulu and their `Etc/` forms follow the [UTC rules](#check-utc-before-1970). For all other names, including GMT, both the local input and UTC result must fall in 1970–2037. Future rules can change after this snapshot. The independent compiler and public IR omit named zones.

Resolve retains source and tokens for up to 128 files and inherits parser depth limits. It reports the first name error. It shows inferred locals as `inferred` and omits member dispatch, implicit receivers and built-in definitions. It does not validate arity, type compatibility or control flow. Use `check` before building.

Choose 1 through 32 jobs. Each worker has its own 64 MiB declaration budget and uses two temporary files. Total memory and disk use can grow with concurrency. The reported peak counts jobs launched before collection, including jobs already finished while waiting for earlier ones.

Native builds accept up to 10,000 source files including the root. Keep files stable through every pass. Keep imported paths uppercase and unique by final component. Imports have no aliases or re-exports. Format one file at a time. Files with only declarations validate alongside their siblings. Entry, test and benchmark files validate individually with their explicit imports. Standalone formatting of a library with its own imports requires those directories to be reachable relative to that file.


Request 0 through 65,536 bytes per read. A zero request consumes nothing. On macOS ARM64, `ioReadSome` uses Darwin stdio read-ahead on pipes. It can block for the first byte, EOF or an error and has no timeout. It may return fewer bytes than the pipe holds. Chunk and exact reads can wait for the full request. Keep only the current chunk to bound memory. Integer handles expire on explicit close or return from the opening function, including a tail call. Loop iterations share that lifetime, so close each file within the loop. Automatic cleanup cannot report close failures. Host file descriptor limits apply.

Interfaces accept records and enums as receivers. Use interface values in locals, parameters and results. Record fields, optional wrappers and collections require concrete types. Methods return one value or void. Only an interface method declared with DO IT permits a choice of implementation effect. Callback effects must still match exactly. For a void call use a receiver name or a qualified call. An interface value reserves space for its largest implementation in the file, so large receivers can increase stack use.


In the mixed compiler and bootstrap, sets hold int, bool, string or bytes. Sets cannot be nested, optional, indexed or printed directly. Length is limited by signed int and available storage. Integer and boolean membership checks need no temporary strings. Creating and growing a table still needs storage. A private deletion can leave a gap, and union can append new members to a private left input. Sharing a set or compacting its storage can require a copy. The independent compiler and experimental IR do not support sets.

The mixed compiler and bootstrap accept one key type per map, either string or signed 64-bit int. Public IR and independent builds support only string keys. Values must share one scalar or record type. Maps cannot be compared, printed directly, directly nested or used as optional types. On the mixed compiler and bootstrap, direct assignment back to the same local can replace an existing value without copying a uniquely owned, fully visible table. Other replacements and shared insertions copy the visible entries. Public IR still copies on replacement. A direct deletion on a private, fully visible map can release just the removed entry. The first such deletion can allocate one flag byte per slot plus a count. Shrinking, compaction, aliases and active iteration can still require copying the survivors. Public IR keeps copying on successful deletion. Length is bounded by signed int and available storage.

Sorting and lower-bound search require a scalar list and a pure key function returning int or string. The search target must have that same type. Sort uses linear extra storage plus the retained keys. An ordered result can share its input storage, so updating one list while keeping the other may copy the entire list. Only strictly decreasing keys allow direct reversal. String comparisons can inspect the entire shared prefix, including embedded zero bytes. Search assumes keys already ascend under the supplied function. It does no validation pass. Both operations run separately from fused stages and are unavailable in the independent compiler and public IR.

List chains in the mixed compiler and bootstrap support scalar elements only. The compiler can combine up to eight adjacent stages per pass. Before the final stage it needs inline lambdas using just names, integer or boolean literals, comparisons and boolean operators without grouping. A following stage must use a direct name or lambda and any fold seed there must be a nonnegative decimal integer literal. Arithmetic, indexing and calls in an earlier callback force a pass boundary. Intermediate lists at boundaries can stay alive through the statement. Use a `REPEAT` loop for records, enums, maps or effectful work. The independent compiler and experimental IR do not implement list chains.

The mixed compiler and bootstrap support `list.fill` and `list.concat`. The independent compiler and public IR omit both. Each nonempty result needs storage proportional to its length. Repeatedly concatenating a growing list can copy a quadratic number of slots. Prefer `list.append` in a loop that adds one item per step. A length or storage size outside the signed 64-bit range fails before allocation. A representable size can still exhaust available memory.

Lists hold one scalar, record or enum type. The mixed compiler and bootstrap also accept lists of maps with string or integer keys and non-optional scalar or record values. The independent compiler and public IR omit lists of maps. Nested lists, optional elements, direct list printing and user generics are unsupported. Slices copy except when the mixed compiler or bootstrap reuses an exclusively owned buffer for a shorter prefix or suffix assigned directly back to the same local. Reuse requires no hidden initialized slots and keeps the allocated capacity even at length zero. A suffix can advance the first slot by up to 2,147,483,647 positions in total before the next copy or move back to the start. An append at the end of the array may move the remaining slots and grow the buffer. For elements without owned references, an exclusive prefix trim updates the length and initialized count in constant time. Copying still takes time proportional to the bytes copied. Removing managed elements releases each removed slot and any contents it owns. Repeated removals with a fresh alias each time can still cost quadratic work. On the mixed compiler and bootstrap, list.put requires an existing slot and an exact element type. Direct replacement of a uniquely owned local or a dying update result can reuse its storage. The independent compiler and public IR omit list.put. On the mixed compiler and bootstrap, a complete assignment such as `XS = list.append(XS, X)` can transfer the list owner after evaluating X. The new slot still owns its item. The first shared append creates a copy. Further appends to the longest version can use spare slots in that copy. A shared buffer at capacity, a shorter version or a competing writer that loses the last slot requires another copy. Repeated branches from older versions can still copy a quadratic number of elements. A retained prefix can keep later elements alive until its buffer is released. ARC counters cover contained strings and bytes, excluding the list buffer. Length is limited by signed int and available storage.

Explicit integer bases require the mixed compiler or bootstrap. Signed 64-bit binary output takes at most 65 bytes including the sign. Parsing checks the entire string for success and allows any number of leading zeros within the string limit.

Decimal coefficients must fit a signed 64-bit integer. Scales range from 0 through 18. The independent compiler and public IR do not support the decimal calls.

Float literals require digits on both sides of the decimal point and have no exponent syntax. Formatted output can contain exponents. Only integers support remainder.

Only the mixed compiler and bootstrap support `string.regex` and `string.regexAll`. Each parses its pattern once per call. A single search uses the same scan as a limit of one. Both can stop early, but a miss or a longer competing match can require the entire input.

The mixed compiler and bootstrap support `hasPrefix` and `hasSuffix` for strings and bytes. The independent compiler and public IR omit them. There is no case folding or Unicode normalization.

The mixed compiler and bootstrap provide `string.search`, `string.cut`, `string.cutLast`, `string.fields`, `string.split`, `string.replace`, `string.trim` and `string.join`. The independent compiler and public IR lack these operations. Trim removes only ASCII whitespace at the ends. Fields uses Unicode 17.0.0. Fields and split can share a field that spans the entire input. Joining two or more items needs temporary storage proportional to the item count. Building the input list can still allocate.

First searches in text and bytes take linear time in the combined byte lengths. Patterns up to 16 bytes need no temporary table. A longer pattern that fits in the input uses one machine word per pattern byte. Split and replacement can also need space for fields, matched spans and output. A byte match can start inside a UTF-8 sequence.

On the mixed compiler and bootstrap, `bytes.searchFrom` skips the prefix and borrows the original input. Each call builds a fresh table only for a pattern longer than 16 bytes that fits in the remaining input. The independent compiler and public IR omit this operation.

A full `bytes.slice` shares its input. Shorter slices use static storage for zero or one byte and copy longer ranges. Code-point counts and decoding scan the input. Only `string.graphemes` segments clusters. Both traversal calls require the mixed compiler or bootstrap. No operation normalises text. Raw zeros are allowed in values and forbidden in source files.

ARC reporting covers heap strings and bytes on normal entry completion. Traps bypass the report. Instrumented headers take extra space and byte totals depend on the host.

Keep interpolation on one line. Test and benchmark titles accept literal text and escapes except `\0`. The formatter preserves literal bytes and normalises spacing inside interpolation expressions. Many parts increase native stack use.

Every concatenation copies both inputs. Repeatedly appending to a growing string can take quadratic time. Heap allocation failure or a size overflow terminates the program. Strings expose no pointers or manual memory management.

Benchmark allocation counts cover direct allocation requests in generated C. They exclude warmups and calls inside libraries. Instrumentation adds work, especially when several tasks allocate at once. The sales and outage examples accept at most 8,192 bytes. They return −1 on invalid input, including an incomplete sales pair.

Tests run serially with no timeout. Processes share the host filesystem and available temporary storage limits captured output. Tests and benchmarks share the declaration budget. Benchmarks also run serially without a timeout. Batch sizes are fixed. The native optimizer can simplify constant work and tiny samples can round to zero.

Optionals cannot nest or appear in enum payloads. Check a named value directly. A saved boolean does not prove presence. Recheck mutable values inside loops and after leaving them.

Optional diagnostics identify one continuing path. A loop can invalidate a check even if its body never executes. The bootstrap checker stops at the first error. Some parser errors mark a zero-width position. Suggestions are text for readers and cannot be applied as patches.

Native named functions check for room for another similar frame and a 256 KiB reserve. In task programs a [small integer helper](#price-two-shipments) with no calls can omit this check. Low space normally stops the process with `stack exhausted`. Programs with task calls or worker stripes retain `task stack exhausted`. This applies to ordinary and inline calls too. Parallel suites and worker stripes share up to 32 threads. Each can reserve 8 MiB of virtual address space until process exit. A nested group with only one child runs inline. Queue producers and HTTP handlers have separate limits. Frame sizes depend on the C compiler and local values. Very large frames or host calls can exhaust the stack before the check.

Write one statement per logical line, four spaces per level, with ASCII local, field and type names of at most 63 bytes. The bootstrap limits a physical line to 65,536 bytes including its newline and expression and block nesting to 128 levels. Functions, enums, variants, payload types, records, fields, parameters and locals grow within a shared 64 MiB budget that includes indexes, spare capacity, call graph data, argument slots, result lists, binding targets, producing call spans, optional flow facts, compound guard lists and coverage tables for active matches. If E008 reports `declaration storage exhausted`, reduce the number of declarations or keep fewer locals active at once. Layout calculations reject sizes beyond the host size_t range with E008. Only a direct call can forward a complete result list on the mixed compiler and bootstrap. Only direct self-calls guarantee constant stack space. Host C tools can impose additional limits on native builds. The C checker caps a logical line at 64 MiB including line endings. Continuation offsets share the declaration budget. Some planned pedantic checks remain unimplemented.

## Find a declaration

Save this as examples/context.arn or use the included copy.

```text
## Return the next number.
TURN IT ON LEARN IT WELL NEXT_NUMBER(N: int) int
    TAKE IT BACK N + 1

IT'S SHOWTIME
    TALK TO THE HAND NEXT_NUMBER(41)
```

```sh
build/arnie run examples/context.arn
build/arnie describe examples/context.arn
build/arnie context examples/modules.arn --module MATHS --name PLUS
build/arnie context examples/modules.arn --bytes 64
```

The program prints 42. Describe lists NEXT_NUMBER with an int parameter and result. The third command finds the private PLUS helper. The last returns an empty array with truncated set to true. Increase the budget before treating an empty result as evidence that a declaration is absent.

## Compare the two checkers

The call case in examples/conformance.arn prints 42.

```text
LEARN IT WELL TWICE(N: int) int
    TAKE IT BACK N * 2

IT'S SHOWTIME
    TALK TO THE HAND TWICE(21)
```

Run `build/arnie conformance > build/report.json` with Python 3 and cc available. Inspect the report even if the command exits 1. Each difference lists the reference value first, then the candidate, with the complete source and any generator seed. Keep the JSON to replay a failure. Save the decoded source as a .arn file and rerun the reported phase. For a check difference compare `build/arnie check FILE --json` with `build/arnie typecheck FILE`.

To compare another build, pass its executable as the last argument. It must implement typecheck, fmt and run. Both paths currently share the Arnie formatter and native backend in a single build. Agreement on these eleven single-file cases does not establish full language coverage.

## Follow a string through two exits

Run `build/arnie ir examples/ownership.arn` to inspect this program.

```text
LEARN IT WELL PICK(A: string, B: string, N: int) string
    STAY HERE COPY = A
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK COPY
    TAKE IT BACK PICK(B, A, N - 1)

IT'S SHOWTIME
    STAY HERE SHARED = string.concat("a", "b")
    TALK TO THE HAND PICK(SHARED, "other", 3)
    TALK TO THE HAND SHARED
```

Run `build/arnie run examples/ownership.arn` to print other and then ab. Each step swaps the first two arguments. Look for `retain b` followed by `retain a` before either parameter is released. The tail jump takes those staged arguments into the next iteration. At zero, `retain copy` keeps the result alive across the releases. The caller still owns shared when it prints the second line.

The experimental dump covers functions across modules, including strings and bytes. Try string interpolation, direct calls and conditional loops. See [IR limits](./spec.html#typed-ir) for the supported operations.

## Inspect a UTF-8 byte

A butterfly takes four bytes in UTF-8. The first byte is 240. Slicing just that byte leaves an incomplete character, so decoding returns NO CHANCE.

```text
IT'S SHOWTIME
    STAY HERE DATA = bytes.encode("🦋")
    STAY HERE FIRST = bytes.at(DATA, 0)
    STAY HERE PART = bytes.slice(DATA, 0, 1)
    TALK TO THE HAND "First byte {FIRST} of {bytes.length(DATA)}"
    WHAT IF THIS IS A DREAM string.decode(PART) == NO CHANCE
        TALK TO THE HAND "Incomplete character"
```

```sh
make
build/arnie ir examples/octet.arn
build/arnie emit-ir examples/octet.arn > build/octet.c
cc -std=c17 -DARNIE_ARC_STATS build/octet.c -o build/octet
build/octet
```

The program prints `First byte 240 of 4` and `Incomplete character`. Look for two allocations on stderr. The slice copies its bytes and the interpolation joins all five parts in one allocation. Encoding shares the literal. Keep interpolations on one line and use only expressions supported by [public IR](./spec.html#typed-ir).

## Compare the two IR dumps

Run `build/arnie run examples/optimized.arn`. The program prints ab and then 42.

```text
IT'S SHOWTIME
    LIQUID METAL X = string.concat("a", "b")
    X = X
    STAY HERE _ = X
    STAY HERE _ = !(2 < 3)
    TALK TO THE HAND X
    LIQUID METAL N = 41
    N += 0
    TALK TO THE HAND N + 1
```

Compare `build/arnie ir examples/optimized.arn` with `build/arnie ir-opt examples/optimized.arn`. The self-assignment would retain x, release its old reference and store the same value. All three operations disappear. Reading x just to discard it also disappears, along with the unused comparison and negation. Find the remaining retain before printing x. Both additions remain because checked arithmetic can trap.

## Compile a verified graph

Save this program as examples/emitter.arn or use the copy in the repository.

```text
LEARN IT WELL DOUBLED(TEXT: string) string
    TAKE IT BACK string.concat(TEXT, TEXT)

IT'S SHOWTIME
    STAY HERE MESSAGE = DOUBLED("go")
    TALK TO THE HAND MESSAGE
    TALK TO THE HAND bytes.length(bytes.encode(MESSAGE))
```

```sh
build/arnie emit-ir examples/emitter.arn > build/message.c
cc -std=c17 -O2 -DARNIE_ARC_STATS build/message.c -o build/message
build/message
```

The program prints gogo and 4. The allocation report on stderr shows one allocation and zero live objects. Encoding shares storage with the string. Omit the macro for ordinary output. This experimental command accepts the [IR subset](./spec.html#typed-ir).

## Lower imported functions

From the repository root, run this example with the existing MATHS directory beside [graph.arn](https://github.com/kludw/arnie/blob/main/examples/graph.arn).

```sh
make
build/arnie ir examples/graph.arn
build/arnie emit-ir examples/graph.arn > build/graph.c
cc -std=c17 build/graph.c -o build/graph
build/graph
```

The program prints 22. The root function `TWICE` calls `MATHS.TWICE`, which can use the private `MATHS.PLUS` in another file of the same module. Look for `source 2:70:75 MATHS` just before the imported function. Those bytes spell `TWICE` in the third file listed by `build/arnie resolve examples/graph.arn`.

Pass a directory to include every .arn file directly inside it as the root module. The graph can include up to 128 files. All reachable bodies must fit the IR subset, even when the program never calls them.

## Match a record field

The envelope holds a message. The constructor evaluates the number first even though the body is the first field. Only the Text arm can read the string.

```text
WHAT THE HELL ARE YOU MESSAGE
    EMPTY
    TEXT(string)

WHAT'S IN THIS ENVELOPE
    BODY: MESSAGE
    NUMBER: int

IT'S SHOWTIME
    STAY HERE LETTER = ENVELOPE(NUMBER = 7, BODY = MESSAGE.TEXT(string.concat("hi", "!")))
    HOW DO I LOOK LETTER.BODY
        TEXT(NOTE)
            TALK TO THE HAND NOTE
            TALK TO THE HAND LETTER.NUMBER
        EMPTY
            TALK TO THE HAND "empty"
```

```sh
build/arnie ir examples/envelope.arn
build/arnie emit-ir examples/envelope.arn > build/envelope.c
cc -std=c17 -DARNIE_ARC_STATS build/envelope.c -o build/envelope
build/envelope
```

Expect hi! and 7 on separate lines. The report on stderr should show zero live allocations. Imported records and enums work the same way with a module prefix on the type name. Use scalar variant payloads. Record fields can also contain nested records and enums.

## Inspect scalar output

Save this as examples/direct.arn or use the checked-in copy.

```text
IT'S SHOWTIME
    STAY HERE RESULT = 42
    TALK TO THE HAND RESULT
```

```sh
build/arnie emit-ir examples/direct.arn > build/direct.c
cc -std=c17 -O0 -Werror=unused-function build/direct.c -o build/direct
build/direct
```

The program prints 42. Find printf in build/direct.c. Its argument reads the local directly. This translation needs no checked arithmetic helper. For size and operation counts, run `python3 tests/quality.py /path/to/0.20.0/arnie build/arnie`. The JSON includes nine run times at each optimization level. The record case uses emit-c for comparison with older compilers.


## Passing arguments through run

Save this as `examples/driver.arn` or use the included copy.

```text
IT'S SHOWTIME
    STAY HERE NAME, ERROR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERROR == NO CHANCE
        TALK TO THE HAND "Hello, {NAME}!"
    I GUESS NOT
        TALK TO THE HAND "Hello, traveller!"
```

Run `build/arnie run examples/driver.arn -- "Ada Lovelace"` for Hello, Ada Lovelace! The shell quotes keep the two words together. Run without the delimiter and name for Hello, traveller! Everything after the delimiter goes to the program, including empty strings and words beginning with a dash.

The driver still uses the bootstrap checker and C emitter. Build and run require cc on PATH. Run uses a private directory under /tmp and removes the executable and directory after the child stops. Interrupting the driver itself can leave files behind.

## Compare two compilers

Save this as examples/parity.arn or use the supplied file.

```text
IT'S SHOWTIME
    STAY HERE TOTAL = 6 * 7
    TALK TO THE HAND "Answer: {TOTAL}"  # Keep this comment.
```

Run `build/arnie run examples/parity.arn` to print Answer: 42. Remove the spaces around the multiplication sign and try `build/arnie fmt examples/parity.arn --stdout`. The preview restores the spacing and preserves the comment.

After make, run `build/arnie parity build/bootstrap examples/parity.arn src/scanner.arn`. Expect two inputs and zero differences. Supply a trusted reference executable and regular source files. The comparison uses Python 3, leaves the files alone and checks both successful and rejected inputs. It compares generated C, diagnostics and formatting. Use the test suite for native execution and commands that write files. To preview the compiler's own private driver use `build/arnie --legacy-names fmt-driver src/driver.arn`.

## Checking a fixed point

Rounding 43 down to an even integer gives 42. Repeating the operation leaves 42 unchanged, so this program prints AFFIRMATIVE.

```text
IT'S SHOWTIME
    STAY HERE FIRST = 43 / 2 * 2
    STAY HERE SECOND = FIRST / 2 * 2
    TALK TO THE HAND FIRST == SECOND
```

Run `build/arnie run examples/fixed.arn`. To check the compiler itself, run `make self-check` from a Git checkout with the 0.22.1 commit available. This uses Python 3, Make, tar and the host C17 toolchain. It compares generated C and diagnostics, then runs verify twice. The C host still checks and emits full programs, so both stages can share a bug.

## Profiling a translation

Use this small sum in examples/profile.arn to separate compiler output from program output.

```text
IT'S SHOWTIME
    STAY HERE DECLARATIONS = 17
    STAY HERE BODIES = 25
    TALK TO THE HAND DECLARATIONS + BODIES
```

Run `build/arnie emit-c examples/profile.arn --profile > build/profile.c`. The terminal shows a JSON profile of the two compiler passes. Compile the saved file with `cc -std=c17 build/profile.c -o build/profile` and run `build/profile` to print 42. The numbers in the example are illustrative.

Run `make self-profile` from a full Git checkout to measure the compiler sources. Open build/self-profile.json to see individual samples, including the imported syntax files in the scanner profile. The frozen bootstrap supplies the reference results. Each process reports a high-water mark, so adding the two phase RSS values would count some memory twice.

## Identify the compiler components

Run these commands after `make`. The first executable uses Arnie for its driver and scanner and C for checking and emission. The bootstrap reports `c` for all four.

```sh
build/arnie --build-info
build/bootstrap --build-info
build/arnie run examples/identity.arn -- "$(build/arnie --build-info)"
```

The quotes pass the entire report to this program as one argument.

```text
IT'S SHOWTIME
    STAY HERE REPORT, ERROR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERROR == NO CHANCE
        TALK TO THE HAND REPORT
    I GUESS NOT
        TALK TO THE HAND "Pass the output of arnie --build-info"
```

The first and third commands both print `driver=arnie scanner=arnie checker=c emitter=c`. The query identifies components only. For compiler versions and hashes, use a build manifest.

## Check private driver calls

A function declared in your own file takes precedence over a compiler host name. Save this example as `examples/private.arn` and run `build/arnie run examples/private.arn`. The local function prints 43.

```text
LEARN IT WELL DRIVER_MARK(OFFSET: int) int
    TAKE IT BACK OFFSET + 1

IT'S SHOWTIME
    TALK TO THE HAND DRIVER_MARK(42)
```

Remove the declaration in a copy to test the private ABI. The ordinary checker will reject that copy. The experimental command can compile it with a test implementation of the host function.

```sh
tail -n 2 examples/private.arn > build/mark.arn
build/arnie driver-ir build/mark.arn > build/mark.c
echo 'int64_t driverMark(int64_t n) { return n; }' > build/host.c
cc -std=c17 -include src/native.h build/mark.c build/host.c -o build/mark
build/mark
```

This prints 42. Host calls require an effectful context. Inside a function, add `DO IT` before `LEARN IT WELL`. The command covers one scalar file. The full compiler driver still needs `driver-c`.

## Read a file through verified IR

From the repository root, try `examples/readfile.arn`. The path is relative to the program's working directory. A successful read prints AFFIRMATIVE for a nonempty file. Failure selects status 1.

```text
IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("examples/hello.arn")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.length(DATA) > 0
    I GUESS NOT
        ioStatus(1)
```

```sh
make
build/arnie emit-ir examples/readfile.arn > build/readfile.c
cc -std=c17 build/readfile.c -o build/readfile
build/readfile
build/arnie test-ir examples/testing.arn --json
build/arnie bench-ir examples/benchmark.arn --json
```

Expect two passing tests and a benchmark checksum of 499500. Each experimental runner selects only matching root cases. The ordinary test and bench commands still use native emission. For bounded reads, compile `examples/stream.arn` with the same two compilation steps and pass distinct input and output paths to the executable.

## Check a project in Arnie

Save this as `independent.arn` or use `examples/independent.arn`.

```text
LEARN IT WELL TWICE(N: int) int
    TAKE IT BACK N * 2

IT'S SHOWTIME
    STAY HERE NUMBERS = [20, 21]
    TALK TO THE HAND TWICE(NUMBERS[1])
```

Run `build/arnie check-arnie examples/independent.arn`. Success is silent. Change the index to `NEGATIVE` to see a type error. Restore the integer and run `build/arnie run examples/independent.arn` to print 42. Pass a directory to check all its root files together. The experimental checker has [limits](./spec.html#experimental-project-check).

## Translate the scanner

Save this as `field.arn` or use `examples/field.arn`. The program reads the field before negating it and prints `AFFIRMATIVE`.

```text
WHAT'S IN THIS FLAG
    ACTIVE: bool

IT'S SHOWTIME
    STAY HERE CURRENT_FLAG = FLAG(ACTIVE = NEGATIVE)
    TALK TO THE HAND !CURRENT_FLAG.ACTIVE
```

Run these commands from the repository root. The experimental scanner prints each token and its byte range. Compare its output with the compiler's token stream.

```sh
make
build/arnie run examples/field.arn
build/arnie scanner-ir src/scanner.arn > build/translated.c
cc -std=c17 build/translated.c -o build/translated
build/translated examples/field.arn > build/field.tokens
build/arnie tokens examples/field.arn | cmp - build/field.tokens
```

This path shares the [experimental checker limits](./spec.html#experimental-project-check). Normal builds still use the bootstrap.

## Translate the driver

The compiler driver reads a command with `ioArgument(0)`. Try the same pattern in `examples/choosecommand.arn`. With no argument the program prints `Choose a command`. Passing `check` prints `Running check`.

```text
IT'S SHOWTIME
    STAY HERE ACTION, MISSING = ioArgument(0)
    WHAT IF THIS IS A DREAM MISSING != NO CHANCE
        TALK TO THE HAND "Choose a command"
    I GUESS NOT
        TALK TO THE HAND "Running {ACTION}"
```

From the repository root, run the example and translate both compiler units. The host provides private functions declared in src/native.h. Use separate filenames to keep the default build intact.

```sh
make
build/arnie run examples/choosecommand.arn -- check
build/arnie driver-project-ir src/driver.arn > build/private.c
build/arnie scanner-ir src/scanner.arn > build/public.c
cc -std=c17 -include src/native.h -Dmain=arnie_driver -c build/private.c -o build/private.o
cc -std=c17 -Dmain=arnie_tokens -c build/public.c -o build/public.o
cc -std=c17 -DARNIE_TOKENS src/arnie.c build/private.o build/public.o -o build/linked
build/linked run examples/choosecommand.arn -- check
python3 tests/driver_project_ir.py build/arnie
```

The last command checks that the generated scanner can reproduce both C units without linking the bootstrap checker or emitter. The linked compiler still uses the mixed host for ordinary native commands. See the [remaining limits](./architecture.html#remaining-compiler-work).

## Build the independent compiler

The example in examples/linked.arn calls a pure function and prints 42.

```text
LEARN IT WELL AREA(WIDTH: int, HEIGHT: int) int
    TAKE IT BACK WIDTH * HEIGHT

IT'S SHOWTIME
    TALK TO THE HAND AREA(6, 7)
```

```sh
make independent
build/independent --build-info
build/independent fmt examples/linked.arn --check
build/independent build examples/linked.arn -o build/area
build/area
```

Use `build/independent emit-c examples/linked.arn` to inspect the generated C. Plain `make` still selects build/arnie. See the [independent commands and limits](./spec.html#independent-compiler).

## Rebuild the independent compiler

A fixed point is a value that stays the same after another application of a function. Starting at 100, examples/settle.arn prints 42.

```text
LEARN IT WELL SETTLE(N: int) int
    TAKE IT BACK (N + 42) / 2

IT'S SHOWTIME
    LIQUID METAL VALUE = 100
    REPEAT SETTLE(VALUE) != VALUE
        VALUE = SETTLE(VALUE)
    TALK TO THE HAND VALUE
```

From the repository root, generate one C file containing both compiler roots. Compile each branch separately and link the saved host.

```sh
make independent
build/independent rebuild-c > build/roots.c
cc -std=c17 -O2 -DARNIE_SCANNER -Dmain=arnie_tokens -c build/roots.c -o build/s.o
cc -std=c17 -O2 -include src/native.h -Dmain=arnie_driver -c build/roots.c -o build/d.o
cc -std=c17 -O2 build/independent.c build/s.o build/d.o -o build/next
build/next run examples/settle.arn
build/next rebuild-c > build/next.c
cmp build/roots.c build/next.c
```

The full rehearsal, `make independent-check`, needs the 0.23.14 commit in local Git history. On 0.99.114 and 0.99.115 it stops at the first [comparison of runtime fragments](./performance.html#099114-independent-diagnostics). It uses temporary directories and leaves the default mixed compiler in place. Keep roots.c, independent.c and src/native.h together to repeat just the C link offline. Regenerating C also needs the compiler's Arnie source tree. See [what the comparison covers](./architecture.html#independent-fixed-point).

## Write a structured log

Run `build/arnie run examples/logging/event.arn -- 42`. The clock takes a timestamp from the command line, falling back to a fixed value for missing or malformed input. For live events, supply a clock function that checks `time.wall()` and chooses how to handle an unavailable reading.

```text
DO IT LEARN IT WELL CLOCK() int
    STAY HERE TEXT, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE MS = int.parse(TEXT)
        WHAT IF THIS IS A DREAM MS != NO CHANCE
            TAKE IT BACK MS
    TAKE IT BACK 1700000000000

DO IT LEARN IT WELL WRITE(LINE: string) bool
    STAY HERE ERR = ioStdout(bytes.encode(LINE))
    TAKE IT BACK ERR == NO CHANCE

IT'S SHOWTIME
    STAY HERE ERR = ioLog("info", "info", CLOCK, WRITE, "imported", "file", "sales.csv", "rows", 12, "complete", AFFIRMATIVE)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        ioStatus(1)
```

The first two arguments set the minimum and event levels. Change the minimum to `"warn"` to silence the info event. Field expressions still run, so guard expensive work separately. The sink receives one complete JSON line, including the newline. It reports a failed write with NEGATIVE. The caller checks the returned error and sets the process status.

## Read streaming JSON

Run `build/arnie run examples/json/stream.arn` from the project root. The object contributes five tokens, the array contributes five and `null` contributes one. The program prints 11. A value may span lines and two values may share a line.

```text
DO IT LEARN IT WELL COUNT_TOKENS(R: int) int
    LIQUID METAL TOTAL = 0
    REPEAT
        STAY HERE TOKENS, FOUND, ERR = ioJsonRead(R, 65536)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            STAY HERE WHY, ISSUE = ioJsonIssue(R)
            WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                TALK TO THE HAND WHY
            TAKE IT BACK -1
        WHAT IF THIS IS A DREAM FOUND == NEGATIVE
            ABORT MISSION
        TOTAL += list.length(TOKENS)
    TAKE IT BACK TOTAL

IT'S SHOWTIME
    STAY HERE COUNT, CLOSED, OPENED = ioWithStream("examples/json/values.txt", NEGATIVE, COUNT_TOKENS)
    WHAT IF THIS IS A DREAM OPENED == NO CHANCE
        WHAT IF THIS IS A DREAM CLOSED == NO CHANCE
            TALK TO THE HAND COUNT
```

Check ERR before using either result. FOUND is NEGATIVE only at clean EOF, including after trailing whitespace. The limit counts bytes from the first token through the last. Lower it to 4 to see a size error at byte 4 in the first object. Stop after an error because the stream may be inside a value. The scoped reader closes even on early return.

## Keep the original route

Run `build/arnie run examples/collections/route_copy.arn`. Save the list before adding a stop, then read the first stop to plan the return trip.

```text
IT'S SHOWTIME
    STAY HERE DEPOT = string.concat("Gate ", "9")
    LIQUID METAL ROUTE = [DEPOT]
    STAY HERE ORIGINAL = ROUTE
    ROUTE = list.append(ROUTE, "Market")
    ROUTE = list.append(ROUTE, ROUTE[0])
    TALK TO THE HAND string.join(ORIGINAL, " -> ")
    TALK TO THE HAND string.join(ROUTE, " -> ")
```

The first line prints `Gate 9`. The second prints `Gate 9 -> Market -> Gate 9`. The saved list keeps its original length. The last append reads the departure gate before assigning the longer route. The runtime can use a spare slot for this step.

## Print gate labels

Run `build/arnie run examples/collections/gate_labels.arn`. Each pass builds a label, puts it in a list and indexes a map by gate number.

```text
IT'S SHOWTIME
    REPEAT N in [9, 10, 9, 10]
        STAY HERE LABEL = string.concat("Gate ", string.fromInt(N))
        STAY HERE ROW = [LABEL]
        STAY HERE GATES = {N: ROW[0]}
        STAY HERE FOUND = GATES[N]
        WHAT IF THIS IS A DREAM FOUND != NO CHANCE
            TALK TO THE HAND FOUND
```

Expect Gate 9 and Gate 10 twice, each on its own line. A map lookup returns an optional string. Try looking up `GATES[11]` instead. The guard skips the print when the key is missing.

## Encode a JSON label

Run `build/arnie run examples/json/json_label.arn`. Each brace, comma and colon gets its own token. Use `s:` for keys and string values. Keep the price as a number token to preserve the final zero.

```text
IT'S SHOWTIME
    STAY HERE TOKENS = ["\{", "s:label", ":", "s:雪\0A\nB", ",", "s:price", ":", "1.20", "\}"]
    STAY HERE LABEL = string.jsonEncode(TOKENS)
    WHAT IF THIS IS A DREAM LABEL != NO CHANCE
        TALK TO THE HAND LABEL
    I GUESS NOT
        TALK TO THE HAND "Invalid tokens"
        ioStatus(1)
```

Expect `{"label":"雪\u0000A\u000aB","price":1.20}` on one line. The encoder escapes the zero byte and newline while checking the tokens. Try replacing `"1.20"` with two tokens `"1", ".20"`. The encoder returns NO CHANCE and the program prints `Invalid tokens` and exits with status 1.

## Round-trip JSON

Run `build/arnie run examples/json/roundtrip.arn`. The program decodes a surrogate pair and keeps every digit of the large integer.

```text
IT'S SHOWTIME
    STAY HERE SOURCE = "\{ \"items\": [\"\\uD83D\\uDE00\", 9007199254740993, null] \}"
    STAY HERE PARTS = string.jsonParse(SOURCE)
    WHAT IF THIS IS A DREAM list.length(PARTS) == 0
        STAY HERE ERR = string.jsonError(SOURCE)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TALK TO THE HAND ERR
    I GUESS NOT
        STAY HERE ENCODED = string.jsonEncode(PARTS)
        WHAT IF THIS IS A DREAM ENCODED != NO CHANCE
            TALK TO THE HAND ENCODED
```

A successful parse returns a nonempty list of tokens. In this example the second token is `s:items`. Prefix decoded strings with `s:` to distinguish them from numbers, punctuation and literals. To construct a value directly, `string.jsonEncode(["[", "s:null", ",", "null", "]"])` yields `["null",null]` after the presence check. Invalid lists return NO CHANCE.

If the list is empty, call `string.jsonError` on the original string for a zero-based UTF-8 byte offset and reason. For example, `[01]` fails with `byte 2: leading zero`. Keep nesting within 64 arrays and objects and use unique keys within each object.

## Decode a station reading

Run `build/arnie run examples/json/reading.arn`. The first object puts the fields in reverse order. The second omits the level.

```text
WHAT'S IN THIS READING
    STATION: string
    LEVEL: int

DO IT LEARN IT WELL SHOW(SOURCE: string) void
    STAY HERE R = string.jsonDecode(SOURCE, READING)
    WHAT IF THIS IS A DREAM R != NO CHANCE
        TALK TO THE HAND R.STATION
        TALK TO THE HAND R.LEVEL
    I GUESS NOT
        STAY HERE ERR = string.jsonIssue(SOURCE, READING)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TALK TO THE HAND ERR
    TAKE IT BACK

IT'S SHOWTIME
    SHOW("\{\"LEVEL\":42,\"STATION\":\"North\"\}")
    SHOW("\{\"STATION\":\"South\"\}")
```

Expect `North`, `42` and `$.LEVEL: missing` on separate lines. Check the optional result before reading a field. Call `string.jsonIssue` on failure to locate the problem. The native decoder reads numbers directly from the validated input and keeps decoded strings alive for the result.

## Decode a typed ticket

Run `build/arnie run examples/json/typed.arn`. Put the variant name first in its JSON array, followed by its payloads. Every field must appear. Use `null` to clear the optional note.

```text
WHAT THE HELL ARE YOU STATUS
    OPEN
    CLOSED(int)

WHAT'S IN THIS TICKET
    STATE: STATUS
    NOTE: string?

IT'S SHOWTIME
    STAY HERE SOURCE = "\{\"NOTE\":null,\"STATE\":[\"CLOSED\",42]\}"
    STAY HERE ITEM = string.jsonDecode(SOURCE, TICKET)
    WHAT IF THIS IS A DREAM ITEM != NO CHANCE
        STAY HERE OUT = string.jsonWrite(ITEM)
        WHAT IF THIS IS A DREAM OUT != NO CHANCE
            TALK TO THE HAND OUT
    I GUESS NOT
        STAY HERE ERR = string.jsonIssue(SOURCE, TICKET)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TALK TO THE HAND ERR
```

The result is `{"STATE":["CLOSED",42],"NOTE":null}` in declaration order. Remove the NOTE member to see `$.NOTE: missing`. Replace 42 with false to see `$.STATE[1]: expected int`. Call `string.jsonIssue` only on failure to avoid parsing a valid ticket twice.

## Read CSV records

Run `build/arnie run examples/csv/rows.arn` from the repository root. The first name contains a comma, its note spans two lines and its last field is empty. Each call returns a whole row even when a quote pair crosses a buffer boundary.

```text
DO IT LEARN IT WELL PRINT_ROWS() int
    STAY HERE R, OPEN = ioReader("examples/csv/notes.csv")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK 1
    REPEAT
        STAY HERE ROW, ERR = ioCsvRead(R)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            STAY HERE WHY, ISSUE = ioCsvIssue(R)
            WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                TALK TO THE HAND WHY
            TAKE IT BACK 1
        WHAT IF THIS IS A DREAM list.length(ROW) == 0
            ABORT MISSION
        TALK TO THE HAND "{ROW[0]} ({list.length(ROW)} fields)"
    STAY HERE DONE = ioClose(R)
    WHAT IF THIS IS A DREAM DONE != NO CHANCE
        TAKE IT BACK 1
    TAKE IT BACK 0

IT'S SHOWTIME
    ioStatus(PRINT_ROWS())
```

The program prints `Ada, A. (3 fields)` and `Lin (2 fields)`. An empty list means EOF. A blank line has one empty string. Stop on an error and call `ioCsvIssue` before closing the reader to get the physical line and field number.

To copy rows, open a separate handle with `ioWriter` and call `ioCsvWrite(W, ROW)` for each nonempty list. Check each returned error and both closes. The writer quotes every field and terminates each row with CRLF. Memory use for reads depends on the largest record and on rows you keep.

## Read a project manifest

Run `build/arnie run examples/config/project.arn` from the repository root. The example reads [arnie.toml](https://github.com/kludw/arnie/blob/main/examples/config/arnie.toml). The record defines the required keys. For example, `jobs = 4` supplies the integer JOBS.

```text
WHAT'S IN THIS PROJECT
    NAME: string
    VERSION: string
    JOBS: int
    DEBUG: bool

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("examples/config/arnie.toml")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE SOURCE = string.decode(DATA)
        WHAT IF THIS IS A DREAM SOURCE != NO CHANCE
            STAY HERE P = string.tomlDecode(SOURCE, PROJECT)
            WHAT IF THIS IS A DREAM P != NO CHANCE
                TALK TO THE HAND "{P.NAME} {P.VERSION}"
                TALK TO THE HAND P.JOBS
                TALK TO THE HAND P.DEBUG
            I GUESS NOT
                STAY HERE WHY = string.tomlIssue(SOURCE, PROJECT)
                WHAT IF THIS IS A DREAM WHY != NO CHANCE
                    TALK TO THE HAND WHY
        I GUESS NOT
            TALK TO THE HAND "Invalid UTF-8"
    I GUESS NOT
        TALK TO THE HAND "Cannot read manifest"
```

The program prints `atlas 1.2.0`, `4` and `NEGATIVE` on separate lines. A second `jobs` assignment produces a byte range covering the second key, counting from zero and excluding the end. Inside the successful decode branch, bind `STAY HERE OUT = string.tomlWrite(P)` and check OUT against NO CHANCE before using the normalized text. Writing preserves values and drops comments.

Use flat lowercase keys, double-quoted strings, decimal integers and lowercase booleans. All fields are required. Tables, arrays and optional fields are outside this subset.

## Compress a stream

Run `build/arnie run examples/compression/gzip.arn` from the repository root. It prints 13, the input byte count. The example sends gzip data to /dev/null so it leaves no archive behind. To keep it, replace /dev/null with a fresh output path. Opening a writer truncates its file.

```text
DO IT LEARN IT WELL PACK() int
    STAY HERE R, OPEN = ioReader("examples/streams/record.txt")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE W, START = ioWriter("/dev/null")
    WHAT IF THIS IS A DREAM START != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ioGzip(R, W, 16777216, 17000000) != NO CHANCE
        TAKE IT BACK -1
    STAY HERE N, BAD = ioOffset(R)
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ioClose(W) != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ioClose(R) != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND PACK()
```

The last two arguments cap the bytes read and written. Give the encoder room for headers and a trailer even for empty input. To decompress, open a single gzip member as input and use ioGunzip with a limit on expanded bytes. For raw DEFLATE use ioDeflate and ioInflate. Check the call and both closes. A damaged trailer can fail after all bytes have been written. Discard the output on failure.

## Encode a MIME body

Run `build/arnie run examples/compression/quoted.arn` from the repository root. The input is a 13-byte record ending in LF. The space becomes =20 and LF becomes =0A, so `short=20record=0A` fits exactly in the 17-byte output budget. The example prints AFFIRMATIVE after both streams close successfully.

```text
DO IT LEARN IT WELL ENCODE() bool
    STAY HERE R, OPEN = ioReader("examples/streams/record.txt")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE W, START = ioWriter("/dev/null")
    WHAT IF THIS IS A DREAM START != NO CHANCE
        STAY HERE _ = ioClose(R)
        TAKE IT BACK NEGATIVE
    STAY HERE ERR = ioQuotedEncode(R, W, 13, 17)
    STAY HERE FINISH = ioClose(W)
    STAY HERE DONE = ioClose(R)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM FINISH != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK DONE == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND ENCODE()
```

Replace /dev/null with a fresh output path to keep the encoded body. To reverse the transfer, open that file as R, open a separate destination as W and call `ioQuotedDecode(R, W, 17, 13)`. Always check the transfer and both closes. Discard the destination on any error, since earlier lines may have been written.

## Use a zlib wrapper

Run `build/arnie run examples/compression/zlib.arn` from the repository root. It prints AFFIRMATIVE after compressing the 13-byte record and closing both streams. The writer discards the result. To save it, use a fresh file path in place of /dev/null.

```text
DO IT LEARN IT WELL PACK() bool
    STAY HERE R, OPEN = ioReader("examples/streams/record.txt")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE W, START = ioWriter("/dev/null")
    WHAT IF THIS IS A DREAM START != NO CHANCE
        STAY HERE _ = ioClose(R)
        TAKE IT BACK NEGATIVE
    STAY HERE ERR = ioZlib(R, W, 13, 64)
    STAY HERE FINISH = ioClose(W)
    STAY HERE DONE = ioClose(R)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM FINISH != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK DONE == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND PACK()
```

To read that file, open it with ioReader and pass a separate writer to `ioUnzlib(R, W, 64, 13)`. This allows at most 64 compressed bytes and 13 expanded bytes. An exceeded limit returns Argument. The decoder requires EOF after one stream. Extra bytes, a preset dictionary or a bad checksum return Encoding. Check both closes and discard failed output even if the byte count looks right.

Go's [compress/zlib](https://pkg.go.dev/compress/zlib) offers streaming readers and writers, preset dictionaries and a choice of compression levels. Arnie handles one whole stream per call at the default level and requires both byte limits. It exposes no dictionary, reset or intermediate flush operation.

## Build a deterministic archive

Run `build/arnie run examples/archives/bundle.arn` to print note.txt, 420 and 5 on separate lines.

```text
IT'S SHOWTIME
    STAY HERE DATA = bytes.encode("hello")
    STAY HERE ZIP, ERR = ioZip(["note.txt"], [DATA], [420], 1, 5)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE NAMES, FILES, MODES, ISSUE = ioUnzip(ZIP, 1, 5)
        WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
            TALK TO THE HAND NAMES[0]
            TALK TO THE HAND MODES[0]
            TALK TO THE HAND bytes.length(FILES[0])
        I GUESS NOT
            ioStatus(1)
    I GUESS NOT
        ioStatus(1)
```

Supply one name, payload and Unix permission value per file in matching order. Decimal 420 means octal 0644. The last two arguments cap the entry count and total payload bytes. Both limits fit exactly here. Swap ioZip and ioUnzip for ioTar and ioUntar to use USTAR. Both formats use fixed timestamps and preserve input order, including duplicate names. Check every error before using results. Readers return data in memory and never extract paths. Treat names and modes as untrusted when saving files.

## Scope a stream

From the repository root, run `build/arnie run examples/resources/scoped.arn`. This prints 1 for the first byte of VERSION. Pass NEGATIVE to read or AFFIRMATIVE to create or truncate a file. The callback borrows the handle. Returning early also closes the file.

```text
DO IT LEARN IT WELL FIRST(H: int) int
    STAY HERE DATA, ISSUE = ioReadChunk(H, 1)
    WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
        TAKE IT BACK bytes.length(DATA)
    TAKE IT BACK -1

IT'S SHOWTIME
    STAY HERE COUNT, CLOSED, OPENED = ioWithStream("VERSION", NEGATIVE, FIRST)
    WHAT IF THIS IS A DREAM OPENED == NO CHANCE
        TALK TO THE HAND COUNT
        WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
            TALK TO THE HAND "close failed"
    I GUESS NOT
        TALK TO THE HAND "open failed"
```

Check OPENED first. A failed open skips FIRST. On success, check both COUNT and CLOSED. FIRST uses −1 for a failed read and 0 for an empty file. A close failure remains visible even when FIRST reports failure. A callback can also return an agreed cancellation code after checking a stop condition. This is cooperative and cannot interrupt blocked reads.

## Read a shared timetable

Run `build/arnie run examples/tasks/timetable.arn` or use build/bootstrap. A route lists the minutes past each hour when a bus leaves. Both calls read the same route. Each checks its own zero-based index before looking up a departure.

```text
WHAT'S IN THIS ROUTE
    MINUTES: [int]

LEARN IT WELL DEPARTURE(ROUTES: [ROUTE], I: int) int
    STAY HERE COUNT = list.length(ROUTES[0].MINUTES)
    WHAT IF THIS IS A DREAM I < 0 || I >= COUNT
        TAKE IT BACK -1
    TAKE IT BACK ROUTES[0].MINUTES[I]

IT'S SHOWTIME
    STAY HERE ROUTES = [ROUTE(MINUTES = [5, 25, 45])]
    HE HAD TO SPLIT
        STAY HERE FIRST = DEPARTURE(ROUTES, 0)
        STAY HERE LAST = DEPARTURE(ROUTES, 2)
    TALK TO THE HAND FIRST
    TALK TO THE HAND LAST
```

This prints `5` and `45` on separate lines. Try index 3 in the second call. The guard returns −1 because index 2 is the last departure. For an empty timetable, keep a route in ROUTES and set its MINUTES to `[]`. Both calls then return −1. The example assumes there is at least one route.

The parent keeps ROUTES alive until both calls finish. The native compilers can read the length and the item without changing the reference count of MINUTES. Each task still sees the original list if another task builds an updated copy.

## Extend a shared list in two tasks

Run `build/arnie run examples/tasks/extend.arn` with the mixed compiler or use build/bootstrap. Both calls read the same row. Each appends its own number and returns the element at index 2.

```text
WHAT'S IN THIS ROW
    XS: [int]

LEARN IT WELL EXTEND(P: [ROW], X: int) int
    STAY HERE NEXT = list.append(P[0].XS, X)
    TAKE IT BACK NEXT[2]

IT'S SHOWTIME
    STAY HERE P = [ROW(XS = [1, 2])]
    HE HAD TO SPLIT
        STAY HERE A = EXTEND(P, 11)
        STAY HERE B = EXTEND(P, 22)
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND list.length(P[0].XS)
    TALK TO THE HAND P[0].XS[1]
```

The first two lines are `11` and `22` in binding order, even if the second task finishes first. The last two lines are both `2`, the length and last element of the original list. The same rule protects a map or set held in a record. Updating a shared field can copy its contents, so for repeated appends keep the intermediate list in a local variable.

## Join parallel tasks

Run `build/arnie run examples/tasks/ordered.arn`. The first call succeeds and the second reports a missing value. The program prints 42 followed by AFFIRMATIVE whichever child finishes first.

```text
WHAT THE HELL ARE YOU PROBLEM
    MISSING

LEARN IT WELL FETCH(N: int) (int, PROBLEM?)
    WHAT IF THIS IS A DREAM N < 0
        TAKE IT BACK 0, PROBLEM.MISSING
    TAKE IT BACK N, NO CHANCE

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE A, E = FETCH(42)
        STAY HERE B, F = FETCH(-1)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND A
    WHAT IF THIS IS A DREAM F == NO CHANCE
        TALK TO THE HAND B
    I GUESS NOT
        TALK TO THE HAND F == PROBLEM.MISSING
```

Put one to 32 bindings inside HE HAD TO SPLIT. Each child calls a pure function in this module. Use results that need no reference counting. The parent takes snapshots of inputs before launching children. Read results after the suite and check each error separately. A failure leaves the other children running until they finish.

## Count orders in parallel

Run `build/arnie run examples/tasks/orders.arn`. Each warehouse ships an equal number of small and large boxes. A small box holds six items and a large one holds twelve. On the first day the east warehouse ships one of each and the west ships two of each. The program prints the daily totals 54, 90 and 126.

```text
LEARN IT WELL COUNT(BOXES: int, PER_BOX: int) int
    TAKE IT BACK BOXES * PER_BOX

LEARN IT WELL PACK(BOXES: int) int
    HE HAD TO SPLIT
        STAY HERE SMALL = COUNT(BOXES, 6)
        STAY HERE LARGE = COUNT(BOXES, 12)
    TAKE IT BACK SMALL + LARGE

IT'S SHOWTIME
    LIQUID METAL DAY = 1
    REPEAT DAY <= 3
        HE HAD TO SPLIT
            STAY HERE EAST = PACK(DAY)
            STAY HERE WEST = PACK(DAY + 1)
        TALK TO THE HAND EAST + WEST
        DAY += 1
```

Run again with `ARNIE_TASK_TRACE=1 build/arnie run examples/tasks/orders.arn`. Find each outer call with parent 0. Its ID links it to two inner calls. A `thread` record can refer to a reused worker. If all workers are busy, the caller executes the child inline. The parent always waits for both counts before adding them. For small jobs the scheduling itself can cost more than the arithmetic.

## Price two shipments

Each box holds one more item than the last, starting with one item. Each item costs 12 cents. Run `build/arnie run examples/tasks/cost.arn`. The eastern shipment costs 72 cents and the western shipment costs 120. The program prints their sum, 192.

```text
LEARN IT WELL COST(QUANTITY: int) int
    TAKE IT BACK QUANTITY * 12

LEARN IT WELL TOTAL(BOXES: int) int
    LIQUID METAL SUM = 0
    LIQUID METAL N = 1
    REPEAT N <= BOXES
        SUM += COST(N)
        N += 1
    TAKE IT BACK SUM

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE EAST = TOTAL(3)
        STAY HERE WEST = TOTAL(4)
    TALK TO THE HAND EAST + WEST
```

TOTAL checks the available stack when each task starts. COST only multiplies two integers and returns. The mixed compiler and bootstrap can skip its stack check on every trip around the loop. Multiplication and addition still check for overflow. Use `build/arnie emit-c examples/tasks/cost.arn` to compare the two function bodies.

## Compare recursion in a task and its parent

Run `build/arnie run examples/tasks/recursion.arn`. The parent and its child each add the integers from 1 through 1,000 and print 500500. Each return has an addition left to do, so the recursive call consumes stack space.

```text
LEARN IT WELL TRIANGLE(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK N + TRIANGLE(N - 1)

IT'S SHOWTIME
    TALK TO THE HAND TRIANGLE(1000)
    HE HAD TO SPLIT
        STAY HERE SUM = TRIANGLE(1000)
    TALK TO THE HAND SUM
```

Use `ARNIE_TASK_TRACE=1` to see whether a task used a thread or ran inline. A new thread requests 8 MiB. An inline task uses the caller’s remaining stack, including after a failed launch. For input of unknown depth, use a loop or pass the running total to a direct self-call in tail position.

## Trace a task graph

Run `ARNIE_TASK_TRACE=1 build/arnie run examples/tasks/trace.arn 2>build/tasks.log`. The two branches sum 2 + 1 and 4 + 3. The program prints 10. Open build/tasks.log to see how the branches ran.

```text
LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

LEARN IT WELL BRANCH(N: int) int
    HE HAD TO SPLIT
        STAY HERE A = STEP(N)
    STAY HERE Q = task.queue([A, N], 1)
    LIQUID METAL SUM = 0
    REPEAT AFFIRMATIVE
        STAY HERE ITEM = task.receive(Q)
        WHAT IF THIS IS A DREAM ITEM == NO CHANCE
            ABORT MISSION
        SUM += ITEM
    TAKE IT BACK SUM

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE LEFT = BRANCH(1)
        STAY HERE RIGHT = BRANCH(3)
    TALK TO THE HAND LEFT + RIGHT
```

Find the two `task start` lines whose parent is 0. Each ID appears as the parent of an inline call and a producer. Follow one producer ID through finish, join and queue. The first four numbers after the ID in its queue record are 1, 2, 2 and 1. Each queue held one item at a time, sent two, delivered both and reached its capacity. The next two numbers count waits for space and give their combined duration in nanoseconds. The last pair covers waits for data. See the [trace format](./spec.html#scheduler-traces).

## Share a list between tasks

Run `build/arnie run examples/tasks/sharing.arn`. Both calls receive the same list. The first returns the length of Hello Ada, which is 9. The second sees the cancelled deadline at tick zero and returns 0 before reading the word.

```text
LEARN IT WELL SIZE(WORDS: [string], LIMIT: int) int
    WHAT IF THIS IS A DREAM LIMIT <= 0
        TAKE IT BACK 0
    TAKE IT BACK string.length(WORDS[0])

IT'S SHOWTIME
    STAY HERE NAME = "Ada"
    STAY HERE WORDS = ["Hello {NAME}"]
    STAY HERE STOP = task.deadline(10)
    YOU'RE FIRED STOP
    HE HAD TO SPLIT
        STAY HERE A = SIZE(WORDS, 10)
        STAY HERE B = SIZE(WORDS, task.snapshot(STOP))
    TALK TO THE HAND A
    TALK TO THE HAND B
```

The parent keeps WORDS alive until both calls finish. You can pass the current value of a mutable binding as an argument. Changes to a child’s local copy leave the original intact. Keep callbacks local and bind an immutable snapshot before capturing a value in a closure.

## Wait for a cancellable timer

Run `build/arnie run examples/tasks/wait.arn`. The first five-millisecond timer expires and prints AFFIRMATIVE. Cancelling the scope makes the second wait return NEGATIVE immediately.

```text
IT'S SHOWTIME
    STAY HERE H = task.deadline(9223372036854775807)
    STAY HERE DONE = task.wait(H, 5)
    WHAT IF THIS IS A DREAM DONE != NO CHANCE
        TALK TO THE HAND DONE
    YOU'RE FIRED H
    STAY HERE AGAIN = task.wait(H, 5)
    WHAT IF THIS IS A DREAM AGAIN != NO CHANCE
        TALK TO THE HAND AGAIN
```

The largest signed int keeps the scope open for this example. To limit the wait, pass an absolute cutoff in the units of `time.monotonic()` to `task.deadline`. Guard the clock reading and check for overflow before adding a budget. Cancellation wins if both deadlines have passed when the thread wakes up. Handle NO CHANCE separately for invalid delays and host failures.

## Cancel one child

Run `build/arnie run examples/tasks/cancellation.arn`. The three lines count completed ticks. SHORT stops at 3, STOP is cancelled before tick zero and ROOT completes all 10.

```text
LEARN IT WELL COUNT(LIMIT: int) int
    LIQUID METAL NOW = 0
    REPEAT NOW < 10
        WHAT IF THIS IS A DREAM NOW >= LIMIT
            TAKE IT BACK NOW
        NOW += 1
    TAKE IT BACK NOW

IT'S SHOWTIME
    STAY HERE ROOT = task.deadline(10)
    STAY HERE SHORT = task.child(ROOT, 3)
    STAY HERE STOP = task.child(ROOT, 8)
    YOU'RE FIRED STOP
    HE HAD TO SPLIT
        STAY HERE A = COUNT(task.snapshot(SHORT))
        STAY HERE B = COUNT(task.snapshot(STOP))
        STAY HERE C = COUNT(task.snapshot(ROOT))
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND C
```

Use one clock for all cutoffs and readings. COUNT advances a fake clock and checks before each tick. A child inherits the earliest cutoff on its path. Cancelling STOP leaves SHORT and ROOT alone. Take snapshots after any cancellation request. Each worker receives a fixed integer, so later requests cannot stop a running worker. A worker can return a checked error when callers need to distinguish cancellation from success.

## Drain a bounded queue

Run `build/arnie run examples/tasks/queue.arn`. The program prints 3, 5 and 8 on separate lines. The one-slot queue makes the producer wait until the receiver takes each item before sending the next.

```text
IT'S SHOWTIME
    STAY HERE Q = task.queue([3, 5, 8], 1)
    REPEAT AFFIRMATIVE
        STAY HERE ITEM = task.receive(Q)
        WHAT IF THIS IS A DREAM ITEM == NO CHANCE
            ABORT MISSION
        TALK TO THE HAND ITEM
    task.close(Q)
```

Use a list of unmanaged items and a constant capacity from 1 to 1024. The producer reads the original list even if you later append to it. Each call to task.receive returns an optional item. After the last item, every call returns NO CHANCE. Call task.close early to discard unread items and join the producer. Leaving the block closes the queue automatically.

## Process a list with bounded workers

Run `build/arnie run examples/tasks/workers.arn`. Two workers double three inputs. The middle input fails, and the program prints 6, negative input -1 and 16 on separate lines.

```text
WHAT THE HELL ARE YOU OUTCOME
    OK(int)
    NEGATIVE_INPUT(int)

LEARN IT WELL DOUBLE(N: int) OUTCOME
    WHAT IF THIS IS A DREAM N < 0
        TAKE IT BACK OUTCOME.NEGATIVE_INPUT(N)
    TAKE IT BACK OUTCOME.OK(N * 2)

IT'S SHOWTIME
    STAY HERE RESULTS = task.workers([3, -1, 8], 2, DOUBLE)
    LIQUID METAL I = 0
    REPEAT I < list.length(RESULTS)
        HOW DO I LOOK RESULTS[I]
            OK(VALUE)
                TALK TO THE HAND VALUE
            NEGATIVE_INPUT(N)
                TALK TO THE HAND "negative input {N}"
        I += 1
```

Choose a constant count from 1 to 32. DOUBLE is a pure function in this module. Give each success or failure a separate variant so that only the success arm has a doubled value. The list keeps the original order, even if the last call finishes first. Items may contain strings, bytes and other reference-counted data. Outcomes must still need no reference counting.

## Check a connection without waiting

Run `build/arnie run examples/network/check_peer.arn`. The client stays connected without sending a byte, so the server prints `waiting`. The final argument to `ioTcpRead` gives the wait budget in milliseconds.

```text
DO IT LEARN IT WELL CHECK_PEER() string
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK "listen failed"
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK "port unavailable"
    STAY HERE _, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK "connect failed"
    STAY HERE PEER, ACCEPT = ioTcpAccept(SERVER, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK "accept failed"
    STAY HERE DATA, ISSUE = ioTcpRead(PEER, 1, 0)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        WHAT IF THIS IS A DREAM ISSUE == IoError.Timeout
            TAKE IT BACK "waiting"
        TAKE IT BACK "read failed"
    WHAT IF THIS IS A DREAM bytes.length(DATA) == 0
        TAKE IT BACK "closed"
    TAKE IT BACK "received"

IT'S SHOWTIME
    TALK TO THE HAND CHECK_PEER()
```

Request at least one byte to detect an orderly close. A successful empty result then means end of stream. With zero time to wait, an idle or interrupted read returns `IoError.Timeout`. You can do other work and try again while the handle remains open. This function releases all three handles on return.

## Echo a byte over loopback

Run `build/arnie run examples/network/echo.arn`. Port zero asks the operating system to choose a free port. The listener queues a local connection so one thread can connect and then accept. A successful round trip prints AFFIRMATIVE.

```text
DO IT LEARN IT WELL ECHO() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PEER, ACCEPT = ioTcpAccept(SERVER, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, bytes.encode("!"), 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DATA, READ = ioTcpRead(PEER, 1, 2000)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE N, ISSUE = ioTcpWrite(PEER, DATA, 2000)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE BACK, RECEIVE = ioTcpRead(CLIENT, 1, 2000)
    WHAT IF THIS IS A DREAM RECEIVE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE A = ioClose(PEER)
    STAY HERE B = ioClose(CLIENT)
    STAY HERE C = ioClose(SERVER)
    TAKE IT BACK A == NO CHANCE && B == NO CHANCE && C == NO CHANCE && SENT == 1 && N == 1 && BACK == bytes.encode("!")

IT'S SHOWTIME
    TALK TO THE HAND ECHO()
```

The last argument of each connect, accept, read and write is a wait budget in milliseconds. A timeout leaves an existing handle open. An empty read for a positive request means the peer finished sending. This example sends just one byte. For larger messages, check each write count and retry only the unsent suffix. A read can return any available prefix. Check ioClose to detect close failures. Early returns release remaining sockets automatically.

## Queue an HTTP burst

Run `build/arnie run examples/network/backlog.arn`. Expect 32 on a host that can queue the entire burst. The client loop opens a new connection for each request and leaves every socket open. Only then does the server begin accepting connections.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE CANCELLED, ISSUE = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        trap("request")
    WHAT IF THIS IS A DREAM CANCELLED != 0
        TAKE IT BACK bytes.encode("")
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL BURST() int
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE GET = bytes.encode("GET /ready HTTP/1.1\r\nHost: localhost\r\n\r\n")
    LIQUID METAL I = 0
    REPEAT I < 32
        STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 1000)
        WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
            TAKE IT BACK -3
        STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, GET, 1000)
        WHAT IF THIS IS A DREAM WRITE != NO CHANCE
            TAKE IT BACK -4
        WHAT IF THIS IS A DREAM SENT != bytes.length(GET)
            TAKE IT BACK -5
        I += 1
    STAY HERE N, SERVE = ioHttpServe(SERVER, 2, I, 2000, REPLY)
    WHAT IF THIS IS A DREAM SERVE != NO CHANCE
        TAKE IT BACK -6
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND BURST()
```

The result counts responses submitted by the server. The two slots limit active exchanges. This handler runs serially. Returning from BURST releases the listener and all client handles, including on the negative error paths.

Both native drivers request SOMAXCONN for the TCP backlog. The kernel can cap the queue and delay, refuse or reset excess connections. On macOS, check `sysctl kern.ipc.somaxconn` for the host limit. A successful connect alone does not confirm that the application accepted the request.

## Restart a loopback listener

Run `build/arnie run examples/network/restart.arn`. Expect AFFIRMATIVE. Save the assigned port before closing the listener. Here the server sends one byte and closes its end first. The client reads until it sees EOF, then closes. The listener can now restart on the same port even while the operating system retains the completed connection in TIME_WAIT.

```text
DO IT LEARN IT WELL RESTART() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PEER, ACCEPT = ioTcpAccept(SERVER, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE SENT, WRITE = ioTcpWrite(PEER, bytes.encode("!"), 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DATA, READ = ioTcpRead(CLIENT, 1, 2000)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM SENT != 1 || DATA != bytes.encode("!")
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ioClose(PEER) != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE END, FIN = ioTcpRead(CLIENT, 1, 2000)
    WHAT IF THIS IS A DREAM FIN != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM bytes.length(END) != 0 || ioClose(CLIENT) != NO CHANCE || ioClose(SERVER) != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE NEXT, BIND = ioTcpListen(PORT)
    WHAT IF THIS IS A DREAM BIND != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, BUSY = ioTcpListen(PORT)
    WHAT IF THIS IS A DREAM BUSY == NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK BUSY == IoError.Open && ioClose(NEXT) == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND RESTART()
```

The last ioTcpListen call tries to claim the port while NEXT still owns it. Expect IoError.Open. The failed call leaves NEXT open for its owner to close.

## Resolve a URL

Run `build/arnie run examples/network/urls.arn`. Encode each key or value before adding the separators. The two tags stay in order and the ampersand in the first tag becomes `%26`.

```text
IT'S SHOWTIME
    STAY HERE TAG = string.queryEncode("C++ & café")
    STAY HERE LINK = string.urlResolve("https://example.org/a/b", "../find?tag={TAG}&tag=books")
    WHAT IF THIS IS A DREAM LINK != NO CHANCE
        STAY HERE PARTS = string.urlParse(LINK)
        WHAT IF THIS IS A DREAM list.length(PARTS) == 5
            TALK TO THE HAND PARTS[3]
            TALK TO THE HAND string.join(PARTS, "")
```

The five fields are scheme, authority, path, query and fragment. They keep their delimiters, so joining with an empty separator restores the exact spelling. An empty list indicates a parse failure. Split the query at literal separators before calling `string.queryDecode` on each key and value. Check for `NO CHANCE` on malformed escapes or invalid UTF-8. A literal plus stays a plus.

## Read ordered form fields

Run `build/arnie run examples/network/forms.arn`. The two tags are `C++` and `red fox`. The sort key between them has an empty value. The last line prints the original URL, including the lowercase escapes.

```text
IT'S SHOWTIME
    STAY HERE PARTS = string.urlParse("/find?tag=C%2b%2b&sort&tag=red+fox")
    WHAT IF THIS IS A DREAM list.length(PARTS) == 5
        STAY HERE FIELDS = string.formDecode(PARTS[3])
        WHAT IF THIS IS A DREAM list.length(FIELDS) > 0
            TALK TO THE HAND string.join(FIELDS, "|")
            STAY HERE QUERY = string.formEncode(FIELDS)
            WHAT IF THIS IS A DREAM QUERY != NO CHANCE
                TALK TO THE HAND QUERY
            TALK TO THE HAND string.join(PARTS, "")
```

Pass the query from slot 3 of a parsed URL or a form body. Check for an empty list before reading any fields. An empty list signals invalid input. Slot 0 holds the leading `?` or an empty string. Read keys at 1, 3, 5 and so on, each followed by its value. An absent query gives `[""]` and an explicit empty query gives `["?"]`.

For a new form body, pass a list such as `["", "tag", "C++", "tag", "red fox"]` to `string.formEncode` and check for `NO CHANCE`. Spaces become pluses and literal pluses become `%2B`. The encoder writes an equals sign even for empty values. Keep the raw URL when exact spelling matters. Both operations hold the entire form in memory. Limit input size before decoding untrusted data.

## Blend two RGBA images

Run `build/arnie run examples/binary/composition.arn`. Place red with alpha 128 over opaque blue at the top left. The four-byte header puts the first red and blue samples at offsets 4 and 6. The program prints 128 and 127.

```text
IT'S SHOWTIME
    STAY HERE BLUE = bytes.concat(bytes.encode("\0\0"), bytes.concat(bytes.fromInt(255), bytes.fromInt(255)))
    STAY HERE RED = bytes.concat(bytes.fromInt(255), bytes.concat(bytes.encode("\0\0"), bytes.fromInt(128)))
    STAY HERE D = bytes.raster(BLUE, 1, 1, 4)
    STAY HERE S = bytes.raster(RED, 1, 1, 4)
    WHAT IF THIS IS A DREAM D != NO CHANCE
        WHAT IF THIS IS A DREAM S != NO CHANCE
            STAY HERE RESULT = bytes.rasterOver(D, S, 0, 0)
            WHAT IF THIS IS A DREAM RESULT != NO CHANCE
                TALK TO THE HAND bytes.at(RESULT, 4)
                TALK TO THE HAND bytes.at(RESULT, 6)
```

Both inputs remain available. A negative X or Y clips the left or top of the source. To draw just part of an image, crop it first with `bytes.rasterCrop`. Check for NO CHANCE after each call. A valid source placed entirely outside the destination succeeds and leaves every pixel unchanged.

## Read and write a PNG

Run `build/arnie run examples/binary/png.arn` from the repository root. The example reads a one-pixel image, prints its red channel and encodes the image to a discard stream. Replace /dev/null with a fresh path to keep the PNG.

```text
DO IT LEARN IT WELL COPY_PIXEL() bool
    STAY HERE R, OPEN = ioReader("examples/binary/pixel.png")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE IMAGE, ERR = ioPngRead(R, 100)
    STAY HERE CLOSED = ioClose(R)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND bytes.at(IMAGE, 4)
    STAY HERE W, START = ioWriter("/dev/null")
    WHAT IF THIS IS A DREAM START != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE RESULT = ioPngWrite(W, IMAGE, 100)
    STAY HERE DONE = ioClose(W)
    WHAT IF THIS IS A DREAM RESULT != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK DONE == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND COPY_PIXEL()
```

Expect 82 and AFFIRMATIVE. The pixel keeps its red channel even though its alpha is zero. Both calls borrow file handles and allow up to 100 wire bytes here. Check close errors too and discard incomplete output. Choose a larger budget for bigger images. The writer always produces RGBA8. The reader accepts noninterlaced images with sides from 1 to 4,096 pixels.

## Read a transparent palette

Run `build/arnie run examples/binary/palette.arn` from the repository root. The two pixels use one bit each. The first palette entry supplies an alpha value of 96. The second has no stored alpha and defaults to 255.

```text
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("examples/binary/palette.png")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE IMAGE, ERR = ioPngRead(R, 256)
        STAY HERE CLOSED = ioClose(R)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND bytes.at(IMAGE, 4)
            TALK TO THE HAND bytes.at(IMAGE, 7)
            TALK TO THE HAND bytes.at(IMAGE, 11)
        TALK TO THE HAND CLOSED == NO CHANCE
```

Expect 210, 96, 255 and AFFIRMATIVE on separate lines. The first four raster bytes store dimensions. Byte 4 gives the first red channel, and bytes 7 and 11 give the alpha channels. All [supported PNG inputs](./spec.html#png-files) give the same straight RGBA8 layout. Choose a wire budget that includes metadata even though the decoder discards it. A small compressed file can still expand to a large raster.

## Crop an RGBA image

Run `build/arnie run examples/binary/raster.arn`. Each pixel takes four bytes. The stride of five counts the padding byte `!` between row starts. Crop the bottom pixel and read its red and alpha channels.

```text
IT'S SHOWTIME
    STAY HERE DATA = bytes.encode("abcd!RGB\0")
    STAY HERE IMAGE = bytes.raster(DATA, 1, 2, 5)
    WHAT IF THIS IS A DREAM IMAGE != NO CHANCE
        STAY HERE TILE = bytes.rasterCrop(IMAGE, 0, 1, 1, 1)
        WHAT IF THIS IS A DREAM TILE != NO CHANCE
            STAY HERE ROW = bytes.rasterRow(TILE, 0)
            WHAT IF THIS IS A DREAM ROW != NO CHANCE
                TALK TO THE HAND bytes.at(ROW, 0)
                TALK TO THE HAND bytes.at(ROW, 3)
```

The red channel stays 82 (ASCII R) even with alpha zero. Rows start at zero in each crop. Use `bytes.rasterWidth(IMAGE)` and `bytes.rasterHeight(IMAGE)` to query dimensions. Guard each optional before use. Invalid shapes, missing pixels and crops outside the image return NO CHANCE.

## Parse HTTP cookies

Run `build/arnie run examples/network/cookies.arn`. Pass the value of one header at a time. Keep repeated Set-Cookie lines separate because the date itself contains a comma.

```text
IT'S SHOWTIME
    STAY HERE R = string.parseCookie("id=a; id=b")
    WHAT IF THIS IS A DREAM list.length(R) > 0
        TALK TO THE HAND string.join(R, "|")
    STAY HERE S = string.parseSetCookie("id=x; Expires=Wed, 09 Jun 2021 10:18:14 GMT; Secure; HttpOnly; SameSite=Lax")
    WHAT IF THIS IS A DREAM list.length(S) > 0
        TALK TO THE HAND string.join(S, "|")
```

Both calls return alternating names and values. The first line prints `id|a|id|b`, preserving both request values. The second starts with the response cookie and continues with its attributes. Secure and HttpOnly each have an empty value. Check for an empty list before reading pairs. It means the whole field failed validation, including for unknown attributes. The parser neither stores cookies nor enforces origin or expiry rules. Avoid printing real cookie secrets.

## Parse a mailbox list

Run `build/arnie run examples/network/mail.arn`. The comma inside the quotes belongs to Jo’s name. The second mailbox has no display name, so the first output line contains two adjacent bars.

```text
IT'S SHOWTIME
    STAY HERE F = string.parseAddressList("\"Doe, Jo\" <jo@example.org>,a@b.net")
    TALK TO THE HAND string.join(F, "|")
    STAY HERE S = string.formatAddressList(F)
    WHAT IF THIS IS A DREAM S != NO CHANCE
        TALK TO THE HAND S
```

Check for an empty list before using the pairs. Any invalid entry rejects the entire input. To build a list yourself, supply alternating display names and bare addresses. The formatter checks the fields again, quotes each nonempty name and escapes double quotes and backslashes. Guard its optional result before printing it. Neither call contacts a mail server.

## Parse a media type

Run `build/arnie run examples/network/media.arn`. The semicolon inside the quoted filename belongs to the value. The first line prints `text/plain`. The second prints `text/plain; charset=UTF-8; name="a;b.txt"`.

```text
IT'S SHOWTIME
    STAY HERE FIELDS = string.parseMediaType("Text/Plain; Name=\"a;b.txt\"; Charset=UTF-8")
    WHAT IF THIS IS A DREAM list.length(FIELDS) > 0
        TALK TO THE HAND FIELDS[0]
        STAY HERE HEADER = string.formatMediaType(FIELDS)
        WHAT IF THIS IS A DREAM HEADER != NO CHANCE
            TALK TO THE HAND HEADER
```

An empty list means parsing failed. A valid list always has a type at index zero, even with no parameters. The parser returns an ordinary list, so check its length before indexing. Each following pair holds a lowercase parameter name and its decoded value. To build a header, pass the same layout with unquoted values and check the optional result. Both calls sort names and reject duplicates. Use printable ASCII values and at most 64 parameters. Input headers and canonical output each have a 16,384-byte limit.

## Read part of an HTTP response

Run `build/arnie run examples/network/http.arn`. The local peer queues a two-byte response in advance so the example can run on one thread. The client requests a health check, reads the first byte and closes the connection to cancel the rest. Expect `AFFIRMATIVE`.

```text
DO IT LEARN IT WELL FETCH() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PEER, ACCEPT = ioTcpAccept(SERVER, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE REPLY = bytes.encode("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK")
    STAY HERE N, SEND = ioTcpWrite(PEER, REPLY, 2000)
    WHAT IF THIS IS A DREAM SEND != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM N != bytes.length(REPLY)
        TAKE IT BACK NEGATIVE
    STAY HERE CODE, GET = ioHttpGet(CLIENT, "/health", 2000)
    WHAT IF THIS IS A DREAM GET != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE FIRST, READ = ioHttpRead(CLIENT, 1)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CANCEL = ioClose(CLIENT)
    TAKE IT BACK CANCEL == NO CHANCE && CODE == 200 && FIRST == bytes.encode("O")

IT'S SHOWTIME
    TALK TO THE HAND FETCH()
```

For a redirect, check the status and read `ioHttpLocation(CLIENT)`. Set a hop limit and validate the target before issuing another GET. To reuse a persistent connection, call `ioHttpRead` until it returns empty bytes without an error. A short read alone does not establish EOF. Close on failure. The [loopback test](https://github.com/kludw/arnie/blob/v0.63.0/tests/milestones/0.63.0.sh) follows one redirect on a single connection.

## Serve a loopback request

Run `build/arnie run examples/network/server.arn`. The client queues a request before the server starts. The handler returns the target as bytes and asks the server to stop accepting connections. The program prints `AFFIRMATIVE` after one complete response.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE _, ISSUE = ioHttpStop(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK bytes.encode("stop failed")
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL SERVE() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE GET = bytes.encode("GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n")
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, GET, 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM SENT != bytes.length(GET)
        TAKE IT BACK NEGATIVE
    STAY HERE N, ERR = ioHttpServe(SERVER, 2, 10, 2000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK N == 1

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
```

The server allows two active connections, ten accepts and 2,000 milliseconds per exchange. A stop request lets accepted work finish within its original deadline. A queued connection still waiting for accept is outside that guarantee. For longer computations call `ioHttpCancelled(ID)` between units of work. Check its error before using the result and return promptly on a value of one.

## Serve two requests in parallel

Run `build/arnie run examples/network/parallel_server.arn`. Expect `2`. The example opens two clients before starting the server. Both requests can run at once. The server stops accepting after two connections and counts both submitted responses.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE DONE, ISSUE = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK bytes.encode("error")
    WHAT IF THIS IS A DREAM DONE == 1
        TAKE IT BACK bytes.encode("")
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL SEND(CLIENT: int, PATH: string) bool
    STAY HERE GET = bytes.encode("GET {PATH} HTTP/1.1\r\nHost: localhost\r\n\r\n")
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, GET, 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK SENT == bytes.length(GET)

DO IT LEARN IT WELL SERVE() int
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -1
    STAY HERE A, FIRST = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK -1
    STAY HERE B, SECOND = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM !SEND(A, "/one") || !SEND(B, "/two")
        TAKE IT BACK -1
    STAY HERE N, ERR = ioHttpServeParallel(SERVER, 2, 2, 2000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
```

Pass the listener, slot count, total accepts, milliseconds per exchange and handler to `ioHttpServeParallel`. A slow request occupies one slot until the callback returns and its response finishes or is discarded. At capacity, new connections wait in the system backlog and can fail under load. For an overlap check run `python3 tests/http_parallel.py build/arnie`. It holds two handlers at a barrier, releases one and checks the next request can run.

Open files or database handles inside the callback. Each parallel invocation has its own handle stack and ioStatus. Use distinct output paths when writes could collide. Poll ioHttpCancelled during long work and return promptly. A successful stop takes effect when the server collects the callback result. Accepted work drains, so a handler that never returns can block shutdown. Keep `ioHttpServe` or `ioHttpServeLimited` for serial callbacks.

## Keep serving after a handler trap

Run `build/arnie run examples/network/handler_traps.arn`. Expect AFFIRMATIVE. The first request stages a stop and traps. The server discards that stop and sends an empty 500. The second request uses the same listener and receives 200 and the body `ok`. The example checks the complete wire bytes, EOF and each completed count.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    WHAT IF THIS IS A DREAM PATH == "/bad"
        STAY HERE _, _ = ioHttpStop(ID)
        trap("bad request invariant")
    TAKE IT BACK bytes.encode("ok")

DO IT LEARN IT WELL MATCH_REPLY(CLIENT: int, LEFT: bytes) bool
    STAY HERE DATA, READ = ioTcpRead(CLIENT, 128, 2000)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE N = bytes.length(DATA)
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK bytes.length(LEFT) == 0
    WHAT IF THIS IS A DREAM N > bytes.length(LEFT) || DATA != bytes.slice(LEFT, 0, N)
        TAKE IT BACK NEGATIVE
    TAKE IT BACK MATCH_REPLY(CLIENT, bytes.slice(LEFT, N, bytes.length(LEFT)))

DO IT LEARN IT WELL EXCHANGE(SERVER: int, PATH: string, EXPECTED: bytes, COUNT: int) bool
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE REQUEST = bytes.encode("GET {PATH} HTTP/1.1\r\nHost: a\r\n\r\n")
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, REQUEST, 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM SENT != bytes.length(REQUEST)
        TAKE IT BACK NEGATIVE
    STAY HERE N, ERR = ioHttpServe(SERVER, 1, 1, 2000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE OK = N == COUNT && MATCH_REPLY(CLIENT, EXPECTED)
    STAY HERE CLOSED = ioClose(CLIENT)
    TAKE IT BACK CLOSED == NO CHANCE && OK

DO IT LEARN IT WELL SERVE() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE FAILED = bytes.encode("HTTP/1.1 500 Internal Server Error\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")
    STAY HERE OK = bytes.encode("HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 2\r\n\r\nok")
    TAKE IT BACK EXCHANGE(SERVER, "/bad", FAILED, 0) && EXCHANGE(SERVER, "/ok", OK, 1)

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
```

Use checked errors for expected failures. Both live serving calls contain explicit traps, arithmetic and bounds errors and the task stack guard. The server cleans up local resources but cannot undo earlier writes or other external effects. Parallel suites and worker stripes run inline in a live handler. Cleanup joins queue producers. A stalled callback can still delay other clients. The original deadlines apply. An explicit HASTA LA VISTA, BABY still ends the program. The in-memory recorder keeps ordinary trap behavior.

## Set HTTP body limits

Run `build/arnie run examples/network/body_limits.arn`. The first call allows three bytes in and two bytes out. The second permits only two bytes in, so the recorder rejects the upload before calling REPLY. Expect `/upload received 3 bytes` once and `AFFIRMATIVE` twice.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE BODY, READ = ioHttpBody(ID)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK bytes.encode("")
    TALK TO THE HAND "{PATH} received {bytes.length(BODY)} bytes"
    TAKE IT BACK bytes.encode("ok")

IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("POST /upload HTTP/1.1\r\nHost: test\r\nContent-Length: 3\r\n\r\nabc")
    STAY HERE RESPONSE, ERR = ioHttpTestLimited(REQUEST, NEGATIVE, 3, 2, REPLY)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE EXPECTED = bytes.encode("HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 2\r\n\r\nok")
        TALK TO THE HAND RESPONSE == EXPECTED
    STAY HERE _, SMALL = ioHttpTestLimited(REQUEST, NEGATIVE, 2, 2, REPLY)
    WHAT IF THIS IS A DREAM SMALL != NO CHANCE
        TALK TO THE HAND SMALL == IoError.Argument
```

For a live listener, use `ioHttpServeLimited(SERVER, 2, 10, 2000, 3, 2, REPLY)` with the same handler. The two byte limits go immediately before REPLY. Each must be an integer from 0 through 1,048,576. Zero allows only an empty body. Invalid limits return Argument. Excess input can receive 413 and excess handler output can receive 500. The recorder returns Argument for either.

The server buffers the whole request before calling REPLY, even if bytes arrive in small pieces. Each slot reserves space for the larger limit plus roughly 16 KiB for headers and state. Budget separately for copies held by your handler. The original `ioHttpServe` and `ioHttpTest` use 65,536 bytes in both directions.

## Check an automatic HTTP error

Run `build/arnie run examples/network/http_errors.arn`. Expect AFFIRMATIVE. The client declares 65,537 bytes and sends only the headers. The server can reject the upload immediately. Check that the handler never prints the path, the count stays zero and the client sees the exact 413 reply followed by EOF. Each read can return just part of the reply.

```text
DO IT LEARN IT WELL REPLY(PATH: string, _: int) bytes
    TALK TO THE HAND PATH
    TAKE IT BACK bytes.encode("ok")

DO IT LEARN IT WELL MATCH_REPLY(CLIENT: int, LEFT: bytes) bool
    STAY HERE DATA, READ = ioTcpRead(CLIENT, 128, 2000)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE N = bytes.length(DATA)
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK bytes.length(LEFT) == 0
    WHAT IF THIS IS A DREAM N > bytes.length(LEFT) || DATA != bytes.slice(LEFT, 0, N)
        TAKE IT BACK NEGATIVE
    TAKE IT BACK MATCH_REPLY(CLIENT, bytes.slice(LEFT, N, bytes.length(LEFT)))

DO IT LEARN IT WELL SERVE() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE REQUEST = bytes.encode("POST /upload HTTP/1.1\r\nHost: a\r\nContent-Length: 65537\r\n\r\n")
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, REQUEST, 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM SENT != bytes.length(REQUEST)
        TAKE IT BACK NEGATIVE
    STAY HERE N, ERR = ioHttpServe(SERVER, 1, 1, 2000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE EXPECTED = bytes.encode("HTTP/1.1 413 Content Too Large\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")
    STAY HERE OK = N == 0 && MATCH_REPLY(CLIENT, EXPECTED)
    STAY HERE CLOSED = ioClose(CLIENT)
    TAKE IT BACK ioClose(SERVER) == NO CHANCE && CLOSED == NO CHANCE && OK

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
```

Malformed requests can receive 400. If the handler returns more than 65,536 bytes, the server discards its headers and returns 500. All three automatic replies have empty bodies. A handler that deliberately sets an error status and returns a valid body still counts on full submission. Check for early closure too. A deadline or broken connection can prevent delivery. See the [wire format and limits](./spec.html#serving-loopback-http).

## Reuse an HTTP listener

Run `build/arnie run examples/network/listener.arn`. Expect AFFIRMATIVE. The first call waits five milliseconds on an empty queue and returns Timeout. The second call uses the same listener to serve one request. The caller closes the two handles it owns.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE CANCELLED, ISSUE = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK bytes.encode("")
    WHAT IF THIS IS A DREAM CANCELLED != 0
        TAKE IT BACK bytes.encode("")
    TAKE IT BACK bytes.encode(PATH)

DO IT LEARN IT WELL LISTEN() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, IDLE = ioHttpServe(SERVER, 1, 1, 5, REPLY)
    WHAT IF THIS IS A DREAM IDLE == NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM IDLE != IoError.Timeout
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE GET = bytes.encode("GET /ready HTTP/1.1\r\nHost: localhost\r\n\r\n")
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, GET, 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM SENT != bytes.length(GET)
        TAKE IT BACK NEGATIVE
    STAY HERE N, ERR = ioHttpServe(SERVER, 1, 1, 2000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK N == 1 && ioClose(CLIENT) == NO CHANCE && ioClose(SERVER) == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND LISTEN()
```

A dropped connection or temporary shortage of descriptors can interrupt an accept. The server retries up to three times after delays of 10, 20 and 40 milliseconds. If descriptors run out while a request is active, it also waits for a slot to close. Your handler can still ask for a stop during that wait. Treat Open as an admission failure and check resources before starting another call. An idle budget can expire first. See the [server limits](./spec.html#serving-loopback-http).

## Echo a POST body

Run `build/arnie run examples/network/requests.arn`. A local client sends the two bytes `ok`. The handler reads a tag, sets status 201, echoes the tag in a response field and returns the original bytes. Expect `POST /echo demo 201` followed by `AFFIRMATIVE`.

Existing handlers now receive other methods too. For a GET-only endpoint, call `ioHttpMethod(ID)` first. Check its error, then compare the returned string with `"GET"` before doing any work. For other methods set status 405 with `ioHttpStatus`, add `Allow` with value `GET` using `ioHttpAddHeader`, check both errors and return an empty body.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE METHOD, M = ioHttpMethod(ID)
    WHAT IF THIS IS A DREAM M != NO CHANCE
        TAKE IT BACK bytes.encode("method failed")
    STAY HERE TAG, H = ioHttpHeader(ID, "X-Tag")
    WHAT IF THIS IS A DREAM H != NO CHANCE
        TAKE IT BACK bytes.encode("header failed")
    STAY HERE BODY, B = ioHttpBody(ID)
    WHAT IF THIS IS A DREAM B != NO CHANCE
        TAKE IT BACK bytes.encode("body failed")
    STAY HERE CODE, S = ioHttpStatus(ID, 201)
    WHAT IF THIS IS A DREAM S != NO CHANCE
        TAKE IT BACK bytes.encode("status failed")
    STAY HERE _, R = ioHttpAddHeader(ID, "X-Tag", TAG)
    WHAT IF THIS IS A DREAM R != NO CHANCE
        TAKE IT BACK bytes.encode("response failed")
    TALK TO THE HAND "{METHOD} {PATH} {TAG} {CODE}"
    TAKE IT BACK BODY

DO IT LEARN IT WELL SERVE() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE REQUEST = bytes.encode("POST /echo HTTP/1.1\r\nHost: localhost\r\nX-Tag: demo\r\nContent-Length: 2\r\n\r\nok")
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, REQUEST, 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM SENT != bytes.length(REQUEST)
        TAKE IT BACK NEGATIVE
    STAY HERE N, ERR = ioHttpServe(SERVER, 1, 1, 2000, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK N == 1

IT'S SHOWTIME
    TALK TO THE HAND SERVE()
```

The server dispatches only complete requests. It handles one request per connection and buffers up to 65,536 binary bytes by default. HEAD sends only the headers, including the length the handler would have sent. Use the ID only during the callback. See [server limits](./spec.html#serving-loopback-http).

## Read repeated request headers

Run `build/arnie run examples/network/header_values.arn`. The handler prints `/items [red, blue]`, `/items []` and `/items [gold]`. The final `AFFIRMATIVE` confirms that the response body contains the count 3. The comma stays inside the first value. The empty field still takes a place in the list.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE TAGS, ERR = ioHttpHeaderValues(ID, "X-Tag")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK bytes.encode("header error")
    REPEAT TAG in TAGS
        TALK TO THE HAND "{PATH} [{TAG}]"
    TAKE IT BACK bytes.encode("{list.length(TAGS)}")

IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("GET /items HTTP/1.1\r\nHost: test\r\nX-Tag: red, blue\r\nx-tag:\r\nX-TAG: gold\r\n\r\n")
    STAY HERE RESPONSE, ERR = ioHttpTest(REQUEST, NEGATIVE, REPLY)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.hasSuffix(RESPONSE, bytes.encode("\r\n\r\n3"))
```

Use `ioHttpHeader(ID, "X-Tag")` when only the first value matters. It returns an empty string for both a missing field and an empty first field. With `ioHttpHeaderValues`, a missing name gives an empty list. Check the error before using either result. Both calls accept the current handler ID and compare names without regard to ASCII case. Treat forwarding headers as client input. The server makes no trust decision about proxies.

## Test an HTTP handler

Run `build/arnie run examples/network/handler.arn`. Expect `AFFIRMATIVE`. Pass one complete request to `ioHttpTest` and compare the returned bytes, including the status line, ordered headers and blank line. This works with the same handler you pass to `ioHttpServe`.

```text
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE CANCELLED, ISSUE = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK bytes.encode("error")
    WHAT IF THIS IS A DREAM CANCELLED == 1
        TAKE IT BACK bytes.encode("")
    TAKE IT BACK bytes.encode(PATH)

IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("GET /ok HTTP/1.1\r\nHost: test\r\n\r\n")
    STAY HERE RESPONSE, ERR = ioHttpTest(REQUEST, NEGATIVE, REPLY)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE EXPECTED = bytes.encode("HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 3\r\n\r\n/ok")
        TALK TO THE HAND RESPONSE == EXPECTED
```

Set the second argument to `AFFIRMATIVE` to simulate peer closure. The callback still runs and can return an empty body. In this example the last header then becomes `Content-Length: 0` and the response ends at the blank line. Keep request headers within 8,192 bytes and each body within 65,536 bytes. Check the error before using the recording.

## Send an HTTPS request

Run `build/arnie run examples/network/outbound.arn`. Without arguments the zero deadline exercises the timeout branch offline and prints `AFFIRMATIVE` followed by `0`. To send four bytes to a server you control, pass its HTTPS URL after `--`. The empty CA path selects system libcurl trust defaults. A completed exchange prints its status, including 3xx and 4xx. A redirect never sends the POST to another URL.

```text
DO IT LEARN IT WELL SEND(URL: string, MS: int) int
    STAY HERE STATUS, _, ERR = ioHttpsRequest("POST", URL, ["Content-Type: text/plain"], bytes.encode("ping"), "", MS, 1024)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Timeout
        TAKE IT BACK 0
    TAKE IT BACK STATUS

IT'S SHOWTIME
    STAY HERE URL, MISSING = ioArgument(0)
    WHAT IF THIS IS A DREAM MISSING == NO CHANCE
        TALK TO THE HAND SEND(URL, 3000)
    I GUESS NOT
        TALK TO THE HAND SEND("https://127.0.0.1/", 0)
```

The final two arguments allow three seconds and 1,024 response bytes in the live branch. Check ERR before reading STATUS or a named body. See [outbound limits](./spec.html#outbound-https).

## Check two HTTPS paths

Run `build/arnie run examples/network/reuse.arn`. Without arguments it prints `Timed out` and `0` without opening a socket. To check a local HTTP/1.1 service on port 8443, append `-- ca.pem`. Use a certificate covering 127.0.0.1 and put its issuing CA in ca.pem. Each path gets three seconds and up to 1,024 response bytes. A healthy service answering both requests with 200 prints 200 twice.

```text
DO IT LEARN IT WELL CHECK_PATH(URL: string, CA: string, MS: int) int
    STAY HERE STATUS, _, ERR = ioHttpsRequest("GET", URL, [], bytes.encode(""), CA, MS, 1024)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        WHAT IF THIS IS A DREAM ERR == IoError.Timeout
            TALK TO THE HAND "Timed out"
        I GUESS NOT
            TALK TO THE HAND "Request failed"
        TAKE IT BACK 0
    TAKE IT BACK STATUS

IT'S SHOWTIME
    STAY HERE CA, MISSING = ioArgument(0)
    WHAT IF THIS IS A DREAM MISSING == NO CHANCE
        TALK TO THE HAND CHECK_PATH("https://127.0.0.1:8443/health", CA, 3000)
        TALK TO THE HAND CHECK_PATH("https://127.0.0.1:8443/ready", CA, 3000)
    I GUESS NOT
        TALK TO THE HAND CHECK_PATH("https://127.0.0.1:8443/health", "ca.pem", 0)
```

The second GET can reuse the first connection if the server keeps it open and the CA file is unchanged. Each call checks its own error. To count handshakes locally, run `python3 -B tests/https_reuse.py build/arnie`. The first nine reads use two handshakes because the client retires the first connection after eight transfers. See [outbound limits](./spec.html#outbound-https).

## Verify a loopback HTTPS peer

Run `build/arnie run examples/network/https.arn`. Without a CA argument the example uses a zero budget and prints `Timed out` before opening a socket. For a local HTTPS server on port 8443 with a certificate covering IP address 127.0.0.1, run `build/arnie run examples/network/https.arn -- ca.pem`. Supply the issuing CA certificate in PEM format. A 2xx response containing exactly the two bytes `ok` prints `Healthy`.

```text
DO IT LEARN IT WELL HEALTH(CA: string, BUDGET: int) string
    STAY HERE BODY, ISSUE = ioHttpsGet(8443, "/health", CA, BUDGET)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        WHAT IF THIS IS A DREAM ISSUE == IoError.Timeout
            TAKE IT BACK "Timed out"
        TAKE IT BACK "Request failed"
    WHAT IF THIS IS A DREAM BODY == bytes.encode("ok")
        TAKE IT BACK "Healthy"
    TAKE IT BACK "Unexpected body"

IT'S SHOWTIME
    STAY HERE CA, MISSING = ioArgument(0)
    WHAT IF THIS IS A DREAM MISSING == NO CHANCE
        TALK TO THE HAND HEALTH(CA, 2000)
    I GUESS NOT
        TALK TO THE HAND HEALTH("ca.pem", 0)
```

The native build links system libcurl. The client checks the certificate chain, validity dates and IP identity before sending the request. It never follows redirects. Use `sh tests/milestones/0.65.0.sh "$PWD/build/arnie"` for a complete local exchange with a temporary CA and three rejection cases. The fixture uses the OpenSSL command line and Python's ssl module. It leaves system trust unchanged.

## Route a request

Run `build/arnie run examples/network/routing.arn`. The first request prints `outer(inner(42:a/b))`. Its first capture passes the signed integer check, and the escaped slash stays inside the second capture. The next three requests print `create`, `missing` and `invalid`.

```text
LEARN IT WELL HANDLE(ID: int, NAME: string) string
    TAKE IT BACK "{ID}:{NAME}"

LEARN IT WELL WRAP(TAG: string, NEXT: (int, string) => string, ID: int, NAME: string) string
    TAKE IT BACK "{TAG}({NEXT(ID, NAME)})"

LEARN IT WELL INNER(ID: int, NAME: string) string
    TAKE IT BACK WRAP("inner", HANDLE, ID, NAME)

LEARN IT WELL DISPATCH(PATH: string) string
    STAY HERE HIT = string.route(PATH, ["/users/:int/:string", "/users/new"])
    WHAT IF THIS IS A DREAM list.length(HIT) == 0
        TAKE IT BACK "invalid"
    WHAT IF THIS IS A DREAM HIT[0] == ""
        TAKE IT BACK "missing"
    WHAT IF THIS IS A DREAM HIT[0] == "/users/new"
        TAKE IT BACK "create"
    STAY HERE ID = int.parse(HIT[1])
    WHAT IF THIS IS A DREAM ID != NO CHANCE
        TAKE IT BACK WRAP("outer", INNER, ID, HIT[2])
    TAKE IT BACK "invalid"

IT'S SHOWTIME
    TALK TO THE HAND DISPATCH("/users/0042/a%2Fb?q")
    TALK TO THE HAND DISPATCH("/users/new")
    TALK TO THE HAND DISPATCH("/users/bad/name")
    TALK TO THE HAND DISPATCH("/users/1/%ff")
```

Check the list length before reading the matched pattern. Invalid input gives an empty list. This includes a repeated definition such as `["/users/new", "/users/new"]`. A valid miss gives one empty string. On success the pattern comes first, followed by decoded captures in path order. The matcher checks the range of `:int` and preserves the spelling. Use `int.parse` and prove presence before passing an actual int to the handler.

The outer wrapper calls INNER, which delegates to HANDLE through the inner wrapper. Each wrapper decides when to invoke NEXT and what to return. For a loopback service pass the original target to DISPATCH inside the existing effectful REPLY function and encode its answer with `bytes.encode`. Routing itself performs no I/O.

## Render an HTML link

Run `build/arnie run examples/network/html.arn`. Pass a trusted template as the first argument. Put user data in the two lists. Interpolating it into the template itself would let it change the markup.

```text
LEARN IT WELL LINK(NAME: string, ID: int) string?
    TAKE IT BACK string.html("<a title='%s' href='/find?q=%s'>%s %d</a>", [NAME, NAME, NAME], [ID])

IT'S SHOWTIME
    STAY HERE PAGE = LINK("A&B's tea", 42)
    WHAT IF THIS IS A DREAM PAGE != NO CHANCE
        TALK TO THE HAND PAGE
```

Each `%s` takes the next string and each `%d` takes the next integer. The same apostrophe becomes `&#39;` in the title and `%27` in the query. It stays an apostrophe in the link text. Write `%%` for a literal percent sign in text or a title.

Check for `NO CHANCE` before reading the result. The lists must supply exactly the required values. Only a fixed local path with one query value is available for links. Entire user-supplied URLs, scripts, event handlers and raw insertion are unsupported. See the [fragment rules](./spec.html#html-templates) for all limits.

## Add a checked column

Run `build/arnie run examples/database/schema.arn` with the mixed compiler or use build/bootstrap. The program prints `AFFIRMATIVE` and leaves no file behind.

```text
DO IT LEARN IT WELL MIGRATE() bool
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "CREATE TABLE stock(id INTEGER PRIMARY KEY) STRICT")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE INSERT = ioSqlExec(DB, "INSERT INTO stock VALUES(1)")
    WHAT IF THIS IS A DREAM INSERT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ADD = ioSqlExec(DB, "ALTER TABLE stock ADD COLUMN units INTEGER NOT NULL DEFAULT 0 CHECK(units >= 0)")
    WHAT IF THIS IS A DREAM ADD != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK ioClose(DB) == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND MIGRATE()
```

The existing item reads as zero units. SQLite validates the default against the check when adding the column. Change `DEFAULT 0` to `DEFAULT -1` to see the program print `NEGATIVE`. SQLite rejects the change and `ioSqlExec` reports `IoError.Write`.

Pass one statement per call. Use [a prepared statement](#commit-a-sqlite-transaction) to bind values or read rows. A write with `RETURNING` passed to `ioSqlExec` yields `IoError.Argument` before execution.

## Reuse a SQLite statement

Run `build/arnie run examples/database/reservations.arn`. The program reserves seats 1 through 3 in an in-memory table and prints `AFFIRMATIVE` on success. It prepares the insert once outside the loop.

```text
DO IT LEARN IT WELL RESERVE() bool
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ioSqlExec(DB, "CREATE TABLE seats(id INTEGER PRIMARY KEY)") != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE S, PREP = ioSqlPrepare(DB, "INSERT INTO seats VALUES(?)")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE
    LIQUID METAL SEAT = 1
    REPEAT SEAT <= 3
        WHAT IF THIS IS A DREAM ioSqlBindInt(S, 1, SEAT) != NO CHANCE
            TAKE IT BACK NEGATIVE
        STAY HERE _, STEP = ioSqlStep(S)
        WHAT IF THIS IS A DREAM STEP != NO CHANCE
            TAKE IT BACK NEGATIVE
        WHAT IF THIS IS A DREAM ioSqlReset(S) != NO CHANCE
            TAKE IT BACK NEGATIVE
        SEAT += 1
    WHAT IF THIS IS A DREAM ioClose(S) != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK ioClose(DB) == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND RESERVE()
```

Each `ioSqlReset(S)` clears every parameter. Bind all slots again, including any values that stay the same. For a query, reset discards unread rows. Text and bytes you already copied remain valid.

Check the reset result even after reading a row. A write with `RETURNING` can still fail when SQLite tries to commit. Reset can also repeat an earlier step error. In either case the live statement has rewound. Decide whether another execution is appropriate before binding new values. Reset never retries a write or rolls back a transaction for you. See the [SQLite error rules](./spec.html#local-sqlite).

## Read SQLite values

Run `build/arnie run examples/database/sql_values.arn`. It prints `null`, `1.25`, `3` and `0` on separate lines. The blob holds three bytes, including a zero between A and B.

```text
IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE Q, PREP = ioSqlPrepare(DB, "SELECT 1.25, x'410042', NULL")
        WHAT IF THIS IS A DREAM PREP == NO CHANCE
            STAY HERE ROW, STEP = ioSqlStep(Q)
            WHAT IF THIS IS A DREAM STEP == NO CHANCE
                WHAT IF THIS IS A DREAM ROW == 1
                    STAY HERE KIND, TYPE_ERR = ioSqlType(Q, 2)
                    WHAT IF THIS IS A DREAM TYPE_ERR == NO CHANCE
                        TALK TO THE HAND KIND
                    STAY HERE PRICE, REAL_ERR = ioSqlReal(Q, 0)
                    WHAT IF THIS IS A DREAM REAL_ERR == NO CHANCE
                        TALK TO THE HAND PRICE
                    STAY HERE DATA, BLOB_ERR = ioSqlBlob(Q, 1)
                    WHAT IF THIS IS A DREAM BLOB_ERR == NO CHANCE
                        TALK TO THE HAND bytes.length(DATA)
                        TALK TO THE HAND bytes.at(DATA, 1)
```

For a column whose type can vary between rows, call `ioSqlType` after each successful row. Match `integer`, `real`, `text` or `blob` with `ioSqlInt`, `ioSqlReal`, `ioSqlText` or `ioSqlBlob`. Handle `null` separately. An empty blob returns zero bytes. A typed read of NULL or the wrong class returns `IoError.Encoding`. The copied bytes remain valid after the next step or close. See the [SQLite rules](./spec.html#local-sqlite).

## Identify SQLite constraint failures

Run `build/arnie run examples/database/constraints.arn`. The program prints `AFFIRMATIVE` if it recognizes the duplicate name and registers a different one.

```text
DO IT LEARN IT WELL REGISTER() bool
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "CREATE TABLE names(name TEXT UNIQUE)")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE FIRST = ioSqlExec(DB, "INSERT INTO names VALUES('Lee')")
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE AGAIN = ioSqlExec(DB, "INSERT INTO names VALUES('Lee')")
    WHAT IF THIS IS A DREAM AGAIN == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE KIND, DETAIL = ioSqlConstraint(DB)
    WHAT IF THIS IS A DREAM DETAIL != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM AGAIN != IoError.Write || KIND != "unique"
        TAKE IT BACK NEGATIVE
    TAKE IT BACK ioSqlExec(DB, "INSERT INTO names VALUES('Lee2')") == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND REGISTER()
```

After `ioSqlExec`, ask the database for the detail. After `ioSqlStep`, ask the prepared statement before closing it. The next execution on that handle replaces the detail. After a failed step, check the result of either `ioClose` or [`ioSqlReset`](#reuse-a-sqlite-statement). Both can repeat the error. Reset preserves the detail until the next step attempt.

SQLite reports `unique` for a UNIQUE constraint, `foreign_key` for a missing reference with enforcement enabled, `check` for a CHECK failure and `other` for remaining constraint codes, including PRIMARY KEY. An empty string means there was no reported constraint. For example, a busy writer can give the same `IoError.Write` with an empty detail. Check the detail for either `IoError.Read` or `IoError.Write`. SQLite classifies COMMIT as read-only, so a deferred foreign key violation can return `IoError.Read` with `foreign_key`. Check the commit result and roll back before abandoning that transaction. See the [SQLite rules](./spec.html#local-sqlite).

## Choose SQLite connection policies

Run `build/arnie run examples/database/policies.arn`. The program prints `AFFIRMATIVE` when SQLite rejects a book with a missing author and accepts it after the author is added.

```text
DO IT LEARN IT WELL CHECK_PARENT() bool
    STAY HERE DB, OPEN = ioSqlOpenWith(":memory:", AFFIRMATIVE, 250, AFFIRMATIVE)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PARENT = ioSqlExec(DB, "CREATE TABLE authors(id INTEGER PRIMARY KEY)")
    WHAT IF THIS IS A DREAM PARENT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CHILD = ioSqlExec(DB, "CREATE TABLE books(author INTEGER REFERENCES authors)")
    WHAT IF THIS IS A DREAM CHILD != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ORPHAN = ioSqlExec(DB, "INSERT INTO books VALUES(7)")
    WHAT IF THIS IS A DREAM ORPHAN == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ADD = ioSqlExec(DB, "INSERT INTO authors VALUES(7)")
    WHAT IF THIS IS A DREAM ADD != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK ORPHAN == IoError.Write && ioSqlExec(DB, "INSERT INTO books VALUES(7)") == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND CHECK_PARENT()
```

The arguments after the path enable foreign keys, set a 250 ms lock wait and enable [strict quoting](#catch-misspelled-sqlite-columns). Use `NEGATIVE` for the first switch to disable foreign keys or for the last switch to keep SQLite's default quoting. Choose these settings each time you open the database. Turning on enforcement does not repair old rows.

The private in-memory example has no competing writer. For a shared file, choose a wait from 0 through 2,147,483,647 milliseconds. Zero disables waiting. SQLite can give up early to avoid deadlock. The wait covers lock contention and can recur during a statement. Check each operation's result. For example, a blocked insert can still return `IoError.Write` after waiting.

With `ioSqlOpen`, `ioSqlOpenStrict`, `ioSqlPool` and `ioSqlPoolStrict`, foreign key enforcement starts at the system SQLite default (often off) and there is no initial busy wait. A pooled connection can retain session changes across leases. Pool checkout deadlines do not limit SQL execution.

## Catch misspelled SQLite columns

Run `build/arnie run examples/database/identifiers.arn`. The program prints `AFFIRMATIVE` when SQLite rejects the misspelled column at prepare time.

```text
DO IT LEARN IT WELL CHECK_NAME() bool
    STAY HERE DB, OPEN = ioSqlOpenStrict(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "CREATE TABLE people(\"full name\" TEXT)")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE INSERT = ioSqlExec(DB, "INSERT INTO people VALUES('Ada')")
    WHAT IF THIS IS A DREAM INSERT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, TYPO = ioSqlPrepare(DB, "SELECT \"full naem\" FROM people")
    WHAT IF THIS IS A DREAM TYPO == NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK TYPO == IoError.Open

IT'S SHOWTIME
    TALK TO THE HAND CHECK_NAME()
```

With `ioSqlOpen` and `ioSqlPool`, the system SQLite library decides whether an unresolved double-quoted name can stand for a string. On permissive builds, the query above can return the text `full naem` for every row. To migrate, use single quotes for string literals, bind user data with `?` parameters and keep double quotes for identifiers such as `"full name"`. Then use `ioSqlOpenStrict` each time you open the database. This choice applies to the connection, including schema changes. It is independent of the table's `STRICT` type checks.

Correct the spelling to `"full name"` and preparation succeeds, so this particular test prints `NEGATIVE`. See the [SQLite error rules](./spec.html#local-sqlite).

## Commit a SQLite transaction

Run `build/arnie run examples/database/ledger.arn`. This example starts with a private in-memory database, deposits 42 and prints the balance. A failed operation returns −1. Returning closes remaining statements and the database. Closing the database rolls back an unfinished transaction.

```text
DO IT LEARN IT WELL BALANCE() int
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE BEGIN = ioSqlExec(DB, "begin")
    WHAT IF THIS IS A DREAM BEGIN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE CREATE = ioSqlExec(DB, "create table ledger(amount integer)")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE
        TAKE IT BACK -1
    STAY HERE WRITE, PREP = ioSqlPrepare(DB, "insert into ledger values(?)")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK -1
    STAY HERE BIND = ioSqlBindInt(WRITE, 1, 42)
    WHAT IF THIS IS A DREAM BIND != NO CHANCE
        TAKE IT BACK -1
    STAY HERE _, INSERT = ioSqlStep(WRITE)
    WHAT IF THIS IS A DREAM INSERT != NO CHANCE
        TAKE IT BACK -1
    STAY HERE END = ioClose(WRITE)
    WHAT IF THIS IS A DREAM END != NO CHANCE
        TAKE IT BACK -1
    STAY HERE COMMIT = ioSqlExec(DB, "commit")
    WHAT IF THIS IS A DREAM COMMIT != NO CHANCE
        TAKE IT BACK -1
    STAY HERE QUERY, SELECT = ioSqlPrepare(DB, "select sum(amount) from ledger")
    WHAT IF THIS IS A DREAM SELECT != NO CHANCE
        TAKE IT BACK -1
    STAY HERE ROW, READ = ioSqlStep(QUERY)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ROW == 0
        TAKE IT BACK -1
    STAY HERE TOTAL, GET = ioSqlInt(QUERY, 0)
    WHAT IF THIS IS A DREAM GET != NO CHANCE
        TAKE IT BACK -1
    STAY HERE CLOSE = ioClose(QUERY)
    STAY HERE FINISH = ioClose(DB)
    WHAT IF THIS IS A DREAM CLOSE != NO CHANCE || FINISH != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK TOTAL

IT'S SHOWTIME
    TALK TO THE HAND BALANCE()
```

Use fixed SQL and bind each value separately. The first parameter is 1, while the first result column is 0. Use `ioSqlBindText` for strings and `ioSqlBindNull` for SQL NULL. Test a column with `ioSqlNull` before reading a nullable value. A successful step yields 1 for a row or 0 for completion. Copy the fields you need before stepping again.

To keep the database open after cancelling a deposit, call `ioSqlExec(DB, "rollback")` and check its error. Close statements before the database. See the [SQLite limits and error rules](./spec.html#local-sqlite).

## Borrow a pooled connection

Run `build/arnie run examples/database/pool.arn`. A single connection keeps this in-memory database available until the pool closes. The request has one second for checkout and release.

```text
DO IT LEARN IT WELL USE_POOL() bool
    STAY HERE POOL, OPEN = ioSqlPool(":memory:", 1)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE TICKET, REQUEST = ioSqlRequest(POOL, 1000)
    WHAT IF THIS IS A DREAM REQUEST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DB, CHECKOUT = ioSqlCheckout(TICKET)
    WHAT IF THIS IS A DREAM CHECKOUT != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM DB == 0
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "create table notes(body text)")
    STAY HERE RELEASE = ioClose(DB)
    STAY HERE CLOSE = ioClose(POOL)
    TAKE IT BACK CREATE == NO CHANCE && RELEASE == NO CHANCE && CLOSE == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND USE_POOL()
```

A successful checkout of zero means the request is waiting. Here an early return cancels it through automatic cleanup. With several requests, release earlier leases before polling again, or cancel a request with `ioClose(TICKET)`. A late release returns the connection and reports Timeout. Check [pool limits and session state](./spec.html#sqlite-connection-pools) before sharing a database.

## Use strict quoting in a pool

Run `build/arnie run examples/database/strict_pool.arn`. It prints `AFFIRMATIVE` when SQLite accepts the column `"stop name"` and the value `'Central'`, then rejects the misspelling `"stop naem"` with `IoError.Open`.

```text
DO IT LEARN IT WELL CHECK_LABEL() bool
    STAY HERE POOL, OPEN = ioSqlPoolStrict(":memory:", 1)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE TICKET, REQUEST = ioSqlRequest(POOL, 10000)
    WHAT IF THIS IS A DREAM REQUEST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DB, CHECKOUT = ioSqlCheckout(TICKET)
    WHAT IF THIS IS A DREAM CHECKOUT != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM DB == 0
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "CREATE TABLE stops(\"stop name\" TEXT)")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ADD = ioSqlExec(DB, "INSERT INTO stops(\"stop name\") VALUES('Central')")
    WHAT IF THIS IS A DREAM ADD != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, TYPO = ioSqlPrepare(DB, "SELECT \"stop naem\" FROM stops")
    WHAT IF THIS IS A DREAM TYPO == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE RELEASE = ioClose(DB)
    STAY HERE CLOSE = ioClose(POOL)
    TAKE IT BACK TYPO == IoError.Open && RELEASE == NO CHANCE && CLOSE == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND CHECK_LABEL()
```

Before switching a legacy pool, review queries, writes and schema expressions such as `CHECK`. Change a data literal like `"Central"` to `'Central'` and bind variable data with `?`. Keep double quotes around column names. Test the corrected SQL with `ioSqlOpenStrict`, return all leases, cancel pending requests and close the old pool. Reopen with `ioSqlPoolStrict` using the same path and capacity.

Each of the 1–32 connections keeps strict quoting across checkouts. Each `:memory:` connection has its own database. The setting belongs to the connection and leaves the file and other openers unchanged. The usual [release and rollback rules](./spec.html#sqlite-connection-pools) apply.

## Run a local visit service

[The service](https://github.com/kludw/arnie/blob/v0.70.0/examples/network/service.arn) counts visits in a SQLite table. Build from the repository root, then run in a fresh directory so the sample owns its database.

```sh
work=$(mktemp -d)
build/arnie build examples/network/service.arn -o "$work/service"
cd "$work"
printf 'slots = 2\nbudget = 60000\n' > settings.toml
./service settings.toml
```

Read the port from the ready JSON event. From another terminal, substitute that port for PORT in `curl -i http://127.0.0.1:PORT/visit`. Each successful GET adds one row to visits.db. A locked database gives 503 and an error event. Try again after releasing the lock. Use `curl -i http://127.0.0.1:PORT/stop` to drain accepted requests, then run `./service settings.toml` again from the same directory. The database persists across launches.

The settings are integers. Choose 1 through 32 slots and a budget of 1 through 2147483647 milliseconds for idle waiting and each exchange. The service accepts at most 10000 connections per launch. An idle timeout exits with status one. Unknown targets return 503. Keep this demonstration local. Any local client can stop it, and repeating a GET can record another visit even when the client lost the first reply.

Run `sh tests/milestones/0.70.0.sh "$PWD/build/arnie"` from the repository root for a repeatable load, lock, recovery and restart test.

## Document a public API

Save this program as `demo.arn`. The comment above DOUBLE explains its contract. The test shows what happens at zero.

```text
## Double a small integer.
TURN IT ON LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

COME OVER AND FIND OUT "double zero"
    NO FEAR DOUBLE(0) == 0

IT'S SHOWTIME
    TALK TO THE HAND DOUBLE(21)
```

```sh
build/arnie run demo.arn
build/arnie doc demo.arn > api.html
```

The program prints 42. Open api.html to see the public signature, its pure effect and the passing example. Change the expected zero to 1 and run the documentation command again. It reports the failed assertion and emits no page. Shell redirection truncates the old file even on failure.

Use trusted sources. The command compiles and executes all root tests with your permissions. It checks imported tests without running or displaying them. A library may have no tests. Each public declaration still needs a nonempty `##` line directly above it.

### Vendor dependencies

A lock identifies the exact package bytes a build needs. Use `vendor` to copy them into the project for a machine without the registry. This example prints 9 with an empty build cache. The build report names arnie.vendor/MATHS/1.9.0/version.arn and records its digest.

```sh
make
project=$(mktemp -d)
cp -R examples/locked/. "$project/"
build/arnie vendor "$project"
mv "$project/registry" "$project/unused"
mkdir "$project/cache"
build/arnie build "$project/main.arn" -o "$project/app" --cache "$project/cache" --manifest
"$project/app"
```

Commit arnie.vendor alongside arnie.mod, arnie.lock and your local sources. The compiler checks the locked bytes on every build. Repeating `vendor` verifies an existing copy. If a file is stale, restore the trusted copy. To refresh deliberately, move arnie.vendor aside, restore the registry, run `upgrade`, review the new lock and run `vendor` again. Keep a trusted copy of the lock to verify provenance.

### Lock dependencies

Use `build/arnie lock PROJECT` to record the versions and contents of every selected dependency in arnie.lock. Commit the file with arnie.mod and keep the selected registry releases available locally. A teammate who installs another compatible release can still build the same selection offline.

Try the pinned example in a temporary copy. The first run prints 9 because the lock selects MATHS 1.9.0. The second prints 10 because the upgrade selects 1.10.0.

```sh
make
project=$(mktemp -d)
cp -R examples/locked/. "$project/"
build/arnie lock "$project"
build/arnie run "$project/main.arn"
build/arnie upgrade "$project"
build/arnie run "$project"
diff -u examples/locked/arnie.lock "$project/arnie.lock" || true
```

Running `lock` again verifies the existing selection. If a release disappears or its bytes change, restore the original files before rebuilding. To change requirements or intentionally refresh the selection, review the registry first. The `upgrade` command trusts the currently installed files, resolves the entire graph again and replaces the lock after a successful check. Review its diff before committing. A digest detects a change relative to a trusted lockfile. It cannot establish who published a package.

## Use a temporary directory

Run `build/arnie run examples/temporary/main.arn` from a writable checkout. The callback writes a note in a fresh directory and returns zero on success. Check creation before reading the other two results. Even when SAVE returns -1, Arnie tries to remove the tree.

```text
DO IT LEARN IT WELL SAVE(PATH: string) int
    STAY HERE ISSUE = ioWrite(ioJoin(PATH, "note"), bytes.encode("draft"))
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE STATUS, CLEANUP, CREATED = ioWithTempDir(".", SAVE)
    WHAT IF THIS IS A DREAM CREATED == NO CHANCE
        TALK TO THE HAND STATUS
        WHAT IF THIS IS A DREAM CLEANUP != NO CHANCE
            TALK TO THE HAND "cleanup failed"
    I GUESS NOT
        TALK TO THE HAND "creation failed"
```

For a single empty file, use `ioWithTempFile` with the same callback signature and write directly to PATH. Choose a stable, trusted parent. Keep the temporary root in place until the callback returns. Cleanup unlinks symlinks inside the directory and leaves their targets alone.

## Measure test coverage

Run `build/arnie test examples/coverage.arn --coverage` to see which parts of SCORE the positive case visits.

```text
LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

LEARN IT WELL SCORE(N: int) int
    WHAT IF THIS IS A DREAM N > 0
        TAKE IT BACK DOUBLE(N)
    I GUESS NOT
        TAKE IT BACK 0

COME OVER AND FIND OUT "positive"
    NO FEAR SCORE(3) == 6

IT'S SHOWTIME
    TALK TO THE HAND SCORE(3)
```

The test passes and reaches three of four function statements. DOUBLE runs in full. SCORE takes only the true branch, so the false outcome and the return on line 8 have `hit` set to false. Add `NO FEAR SCORE(0) == 0` below the first assertion at the same indentation and run the command again to cover both outcomes.

The JSON report combines all ordinary test cases, including failures. It counts each point once. Entry, test and benchmark bodies, expression branches and generated helpers are outside these totals. Use the [coverage specification](./spec.html) for byte positions and limits.

## Profile a native program

This example separates a long calculation from a short function called repeatedly. Save it as `sample.arn` or use `examples/profiling/main.arn`.

```text
LEARN IT WELL HOT(N: int) int
    LIQUID METAL I = 0
    LIQUID METAL SUM = 1
    REPEAT I < N
        SUM = (SUM * 3 + I) % 1000003
        I += 1
    TAKE IT BACK SUM

LEARN IT WELL LABEL(TEXT: string) string
    TAKE IT BACK string.concat(TEXT, "!")

IT'S SHOWTIME
    TALK TO THE HAND HOT(20000000)
    LIQUID METAL I = 0
    REPEAT I < 100000
        STAY HERE _ = LABEL("hello")
        I += 1
    TALK TO THE HAND I
```

```sh
make
build/arnie build examples/profiling/main.arn -o build/measured --profile
build/measured 2>build/profile.json
python3 -m json.tool build/profile.json
```

The program prints 597948 and 100000. Look for CPU samples in HOT and 100,000 allocations in LABEL. Each label is discarded before the next iteration, so its peak on a 64-bit build is just 31 bytes (24 bytes of header, six bytes of text and a terminator). Short calls can receive zero samples. Repeat runs and compare an ordinary build to [estimate overhead](./performance.html#native-profiling-costs). Use a program with quiet stderr to capture a standalone JSON file.

## Trace a native program

Follow two independent calls through their joins and the print that uses both results. This program is in `examples/tasks/execution.arn`.

```text
LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE LEFT = STEP(18)
        STAY HERE RIGHT = STEP(22)
    TALK TO THE HAND LEFT + RIGHT
```

```sh
make
build/arnie build examples/tasks/execution.arn -o build/traced --trace
build/traced 2>build/trace.json
python3 -m json.tool build/trace.json
```

The program prints 42. Check that `dropped` is zero before reconstructing the graph. Find each `call` with parent 0, then match its ID to a `finish` and a `join`. Both joins precede `print`. Siblings can finish in either order. The first four events show where translation ended and execution began. To capture a standalone JSON file, leave ARNIE_TASK_TRACE unset and use a program with quiet stderr. See the [trace format](./spec.html#execution-tracing).

## Read a multipart form

Run `build/arnie run examples/network/multipart.arn` from the repository root. The fixture contains a title and a three-byte binary upload. The callback prints chunk sizes and marks the final chunk of each part. Treat the supplied filename as untrusted text. Never use it as an output path.

```text
DO IT LEARN IT WELL SHOW(NAME: string, FILE: string, DATA: bytes, LAST: bool) int
    STAY HERE SIZE = bytes.length(DATA)
    TALK TO THE HAND "{NAME} [{FILE}] {SIZE} bytes"
    WHAT IF THIS IS A DREAM LAST
        TALK TO THE HAND "end of part"
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("examples/network/form.bin")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE N, ERR = ioMultipart(R, "demo", 4096, 512, 16384, SHOW)
        STAY HERE CLOSED = ioClose(R)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND N
        I GUESS NOT
            ioStatus(1)
        WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
            ioStatus(1)
    I GUESS NOT
        ioStatus(1)
```

The limits allow 4,096 bytes per payload, 512 bytes per header block and 16,384 bytes overall. Check ERR before accepting the upload. Earlier chunks may already have arrived when a later part fails. See the [multipart profile](./spec.html#multipart-forms).

## Measure a source file

From the repository root, run `build/arnie run examples/streams/source_size.arn`. The program prints `51`, counting every byte in the sample including its final newline.

```text
IT'S SHOWTIME
    STAY HERE SOURCE, ERR = ioRead("examples/hello.arn")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.length(SOURCE)
    I GUESS NOT
        ioStatus(1)
```

Check ERR before using SOURCE. An empty file succeeds with length zero. The bytes can contain zeros or invalid UTF-8. The native runtime reads into the result buffer and waits for EOF even if the file size changes. For size metadata alone, use `ioSize`. It reports the size of a symbolic link itself, while `ioRead` follows the link.
