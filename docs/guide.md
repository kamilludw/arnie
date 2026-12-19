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

You should see `Hello, world!`. Now open examples/countdown.arn and change the initial value.

```text
IT'S SHOWTIME
    LIQUID METAL COUNT = 3
    REPEAT COUNT > 0
        TALK TO THE HAND COUNT
        COUNT -= 1
```

This prints 3, 2 and 1 on separate lines. Replace LIQUID METAL with STAY HERE and the compiler reports E013 at the reassignment.

## Rebuild the default from the seed

This candidate has a [smaller command set](./spec.html#independent-compiler). Use Python 3, Make, awk and a C17 compiler on macOS ARM64. From a clean source tree run `make`, then `build/arnie run examples/stages.arn`. Expect 5.

```text
IT'S SHOWTIME
    STAY HERE STAGES = [1, 2, 3]
    TALK TO THE HAND STAGES[1] + STAGES[2]
```

Run `make seed-check` to compare both translations and exercise recovery in an isolated directory. The seed manifest pins the reviewed source inventory and both generated C files. The prior grammar has its own seed and source inventory under `seed/legacy` and `tools/legacy`. The generator and its reviewed overlays come from revision `011881c3b23ab863076e40b392c77963c0cbde00`. To reproduce the uppercase translations in a new directory, run the reviewed self-host procedure below.

```sh
make compatibility
python3 -B tools/target.py --self-host --choices tools/target/scanner-names.json -o build/regenerated
build/regenerated/arnie emit-c src/scanner.arn | cmp seed/scanner.c -
build/regenerated/arnie driver-c src/driver.arn | cmp seed/driver.c -
```

To recover without either seed, run `make fallback` and `build/bootstrap run examples/stages.arn`. The handwritten C compiler remains supported.

Run `python3 -B tests/spelling_cost.py` after `make` to measure spelling passes and check diagnostic spans. Try `build/arnie run examples/namemode.arn` to exercise a function call inside a string. The scanner rechecks the expanded tokens so the same identifier rules apply within braces.

Run `build/arnie fmt examples/namemode.arn --check` to check canonical spacing inside an interpolation. The formatter shares the keyword list with nested expressions. To inspect allocation growth separately in formatting and resolution, run `python3 -B tests/frontend_cost.py` after `make`. The test also checks that reading a name in one sibling scope leaves an unused declaration in another scope visible as E014.

Run `build/arnie run examples/checked.arn` to print 42. The checked result becomes readable inside the successful error check. Move the print before the condition in a copy and run `build/arnie check COPY --json` to see E010 and its related sites. The body allocation tests in `python3 -B tests/frontend_cost.py` also cover integer boundaries.

## Choose the project grammar

User identifiers now use uppercase ASCII groups separated by single underscores. Built-in types, operations and `self` keep their spelling. The normal and mixed compilers accept an explicit grammar before the command. These invocations each print `items 42`.

```sh
make
build/arnie run examples/namemode.arn
build/arnie --names=uppercase run examples/namemode.arn
build/arnie --names=legacy run tools/fixtures/examples/namemode.arn
```

A project uses one grammar throughout. The compiler never retries invalid input in the other mode. Each grammar uses separate cache and manifest identities. The standalone scanner, exported independent compiler and C bootstrap use the uppercase grammar. Run `make compatibility` to build their historical counterparts in `build/compatibility/build`.

## Follow two branches

Run `build/arnie run examples/diamonds.arn`. It prints `42`.

```text
IT'S SHOWTIME
    LIQUID METAL TOTAL = 0
    REPEAT N in [1, 2, 3]
        WHAT IF THIS IS A DREAM N == 2
            TOTAL += 40
        I GUESS NOT
            TOTAL += 1
    TALK TO THE HAND TOTAL
```

Run `build/arnie ir examples/diamonds.arn` and follow the two jumps after the inner branch. Both paths reach one block, which jumps back to the loop condition. The value of `total` may differ along the two paths. The verifier requires the same live slots and operand types on both paths.

## Check a divisor

Run `build/arnie run examples/quotient.arn`. It prints `42`.

```text
IT'S SHOWTIME
    STAY HERE COUNT: int = 3
    STAY HERE DIVISOR = COUNT - 1
    TALK TO THE HAND 84 / DIVISOR
```

In a copy, change `COUNT - 1` to `COUNT - 3`. The checker can now prove that `DIVISOR` is zero and reports E012 at the end of the division. Remainder uses the same check. A mutable binding can change after initialization, so its initial value alone cannot prove a fault.

Run the edit in the build directory to leave the original intact. The JSON range for E012 starts and ends at byte 110.

```sh
sed 's/COUNT - 1/COUNT - 3/' examples/quotient.arn >build/divisor-fault.arn
build/arnie check build/divisor-fault.arn --json
```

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

Expect 45 and AFFIRMATIVE followed by apple, 30, pear and 40 on separate lines. The experimental compiler accepts string keys with scalar or record values. You can also interpolate keys and printable scalar values into a single line.

## Start an empty map

An empty map has no value to infer a type from. Here the result type of `roster` tells `map.put` to start with a map from strings to integers.

```text
LEARN IT WELL ROSTER(NAME: string) {string: int}
    TAKE IT BACK map.put({}, NAME, 1)

IT'S SHOWTIME
    STAY HERE MEMBERS = ROSTER("Sam")
    TALK TO THE HAND map.length(MEMBERS)
```

Run `build/arnie run examples/roster.arn`. It prints 1 because the map contains one member. Try removing the result type and run `build/arnie check examples/roster.arn --json` to see E017 at the missing annotation.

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

## Use two checked results

Run `build/arnie run examples/guarded.arn`. The program reconstructs 9 from the quotient and remainder. Checking `err` once makes both available inside the branch. Updating `total` leaves that check valid.

```text
WHAT THE HELL ARE YOU TROUBLE
    EMPTY

LEARN IT WELL SPLIT(N: int) (int, int, TROUBLE?)
    TAKE IT BACK N / 2, N % 2, NO CHANCE

IT'S SHOWTIME
    LIQUID METAL HALVES, SPARE, ERR = SPLIT(9)
    LIQUID METAL TOTAL = 0
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TOTAL += HALVES * 2
        TOTAL += SPARE
        ERR = NO CHANCE
    TALK TO THE HAND TOTAL
```

The final assignment to `err` breaks the link with both results. Move that assignment above `total += spare` to see E010. Even assigning `NO CHANCE` cannot certify an earlier call.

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

## Preview uppercase names

Run these checks from the repository root. The first two report the original `USER_ID` and `METER` collisions and exit 1. The preview applies the reviewed declaration choice in memory. The last two checks read the migrated files and report no issues.

```sh
make compatibility
python3 -B tools/naming.py check tools/fixtures/examples/namechoices.arn --compiler build/compatibility/build/arnie
python3 -B tools/naming.py check tools/fixtures/examples/interfaces.arn --compiler build/compatibility/build/arnie
python3 -B tools/naming.py preview tools/fixtures/examples/namechoices.arn --compiler build/compatibility/build/arnie --choices tools/example-names.json
python3 -B tools/naming.py check examples/namechoices.arn
python3 -B tools/naming.py check examples/interfaces.arn
```

The choice contains a byte range and digest for the original file. Reusing it on the migrated example produces a stale-file error.

Run `build/arnie run examples/naming.arn`. This program prints 42 under the current grammar.

```text
WHAT'S IN THIS USER
    USER_ID: int

LEARN IT WELL READ_ID(ACCOUNT: USER) int
    TAKE IT BACK ACCOUNT.USER_ID

IT'S SHOWTIME
    STAY HERE CURRENT_USER = USER(USER_ID = 42)
    TALK TO THE HAND READ_ID(CURRENT_USER)
```

The proposed spelling for `currentUser` is `CURRENT_USER`. To inspect the changes without editing the project, run these commands after `make`.

```sh
python3 tools/naming.py name HTTP_2
python3 -B tools/naming.py check tools/fixtures/examples/naming.arn --compiler build/compatibility/build/arnie
python3 -B tools/naming.py preview tools/fixtures/examples/naming.arn --compiler build/compatibility/build/arnie
python3 -B tools/naming.py preview tools/fixtures/examples/cached.arn --compiler build/compatibility/build/arnie
```

The JSON preview gives complete proposed file contents under `files` and ordered, two-step directory moves under `moves`. A move from `maths` to `MATHS` goes through a temporary sibling name so the change is visible on a case-insensitive volume. This command performs neither writes to the project nor moves. Filenames such as `double.arn` stay unchanged. The preview can contain private source text.

Run `python3 -B tools/naming.py check tools/fixtures/examples/interfaces.arn --compiler build/compatibility/build/arnie` to see two declarations that would both become `METER`. The command exits 1 and reports both byte ranges. Review each collision and supply an explicit choice for the declaration you want to disambiguate. Any issue blocks the entire preview. A clean migration check means the tool can propose edits. Use the default compiler to check the converted files. Keep the originals for comparison.

If you have a separate copy containing proposed edits, run `python3 -B tools/naming.py preview tools/fixtures/examples/naming.arn --compiler build/compatibility/build/arnie --against PATH_TO_COPY`. Use the original project as the first argument and the directory containing the copy as the second. An exact match of planned files and module paths gives empty `files` and `moves`. This comparison does not compile the copy or inspect unrelated files. Keep using ordinary `fmt` for formatting. It never proposes or applies naming changes.

## Resolve naming collisions

Run `build/arnie run examples/namechoices.arn`. The current compiler prints `user 18, account 24`.

```text
IT'S SHOWTIME
    STAY HERE USER_ID = 18
    STAY HERE ACCOUNT_ID = 24
    TALK TO THE HAND "user {USER_ID}, account {ACCOUNT_ID}"
```

In the original file both `userId` and `userID` would become `USER_ID`. Run `python3 -B tools/naming.py check tools/fixtures/examples/namechoices.arn --compiler build/compatibility/build/arnie` to see the original sites. Review `tools/example-names.json`. It chooses `ACCOUNT_ID` for the second declaration, whose original bytes occupy the half-open range 54 to 60. Verify the file digest and compare the preview with the program above.

```sh
shasum -a 256 tools/fixtures/examples/namechoices.arn
python3 -B tools/naming.py preview tools/fixtures/examples/namechoices.arn --compiler build/compatibility/build/arnie --choices tools/example-names.json
```

The interpolation reads `USER_ID` and `ACCOUNT_ID`. The source files stay untouched. To prepare a choice, copy a declaration’s `path`, `start`, `end` and `name` from the diagnostic, add the original file’s `sha256` and the intended `target`, and save the rows as a JSON array. Use the path exactly as reported. After any source edit, verify the declaration again before updating its hash. A stale choice, a duplicate declaration row or another collision blocks the whole preview.

### Review example collisions

In `tools/fixtures/examples/declarations.arn`, both the parameter and the local variable named `batch` would become `BATCH`, which is also the proposed name for the record type. Review the two byte ranges and the source digest in `tools/example-choices/declarations.json`. The parameter becomes `INPUT_BATCH` and the local becomes `SAMPLE_BATCH`. The type stays `BATCH`.

```sh
shasum -a 256 tools/fixtures/examples/declarations.arn
python3 -B tools/naming.py preview tools/fixtures/examples/declarations.arn --compiler build/compatibility/build/arnie --choices tools/example-choices/declarations.json
python3 -B tools/naming.py preview tools/fixtures/examples/selection.arn --compiler build/compatibility/build/arnie --choices tools/example-choices/selection.json --members
```

The second project has two methods named `pick`. Inspect the separate owners `First` and `Last`. Only the local `pair` needs a choice. Each of the fourteen files under `tools/example-choices/` applies to its own example and must be passed explicitly. The earlier `namechoices.arn` example keeps its separate review file.

Run `build/arnie run examples/reviewed.arn` for a smaller program that uses distinct names from the start. It prints `42`.

```text
WHAT'S IN THIS BATCH
    FIRST: int
    LAST: int

LEARN IT WELL TOTAL(INPUT_BATCH: BATCH) int
    TAKE IT BACK INPUT_BATCH.FIRST + INPUT_BATCH.LAST

IT'S SHOWTIME
    STAY HERE SAMPLE_BATCH = BATCH(FIRST = 18, LAST = 24)
    TALK TO THE HAND TOTAL(SAMPLE_BATCH)
```

Run `(cd build/compatibility && python3 -B -m unittest discover -s tests -p test_naming_examples.py)`. This stages all fourteen projects in temporary directories, checks the original hashes, verifies that a second preview is empty and checks the formatted bytes and program outputs. The uppercase compiler also runs `tools/target/reviewed.arn`.

### Review the compiler roots

The remaining migration walkthroughs reproduce historical steps from the original source tree. Run their shell commands from `build/compatibility`. The runnable program blocks show the finished spelling. Return to the repository root for **Choose a local name**.

```sh
cd build/compatibility
```

The scanner requires ten proposed choices in `tools/scanner-names.json`. For example, `enumLayout` becomes `COMPUTE_ENUM_LAYOUT` while `EnumLayout` keeps the default `ENUM_LAYOUT`. The private driver requires no choices.

```sh
python3 tools/naming.py preview src/scanner.arn --choices tools/scanner-names.json
python3 tools/naming.py preview src/driver.arn --driver
python3 -B -m unittest discover -s tests -p test_naming_roots.py
```

The test stages both proposed trees in temporary directories, requires an empty second preview with the same options and checks that the original source hashes stayed unchanged. It does not enable or compile the new grammar.

## Rehearse the uppercase default

Use the [collision example](#resolve-naming-collisions) to see why a reviewed choice matters. The identifiers `userId` and `userID` would otherwise become the same name. Run the original, inspect its proposed names and rehearse the entire collection.

```sh
make
build/arnie run examples/namechoices.arn
python3 -B tools/naming.py preview examples/namechoices.arn --choices tools/example-names.json
python3 -B tools/rehearse.py
```

The first program prints `user 18, account 24`. The preview shows `USER_ID` and `ACCOUNT_ID`. In the rehearsal, the migrated program runs without a selector. Its original runs with `--names=legacy`. Both must print the same line.

The rehearsal uses Python 3, `patch` and a C17 compiler. At this revision, a successful report contains 109 examples, 15 reviews, 16 choices, 109 empty repeat previews and 109 successful runs per grammar. It also checks formatting, opposite-grammar rejection and the exact overflow and division-by-zero reports. The compiler and both working trees are temporary. The script takes no output path and leaves the checked-in sources, seeds and installed defaults alone.

## Rebuild the uppercase roots

From the repository root, run the following to test a disposable copy of `src` and `seed` with the reviewed uppercase spellings.

```sh
make
python3 -B tools/rehearse.py --roots
```

Each compiler runs the field access example in `tools/target/read_id.arn` and must print `42`. The harness captures that output. Its JSON report shows three stages, `recovered` set to true, four successful milestone runs, two seed and two source tamper checks, and the SHA-256 of the rebuilt C bundle. An altered seed must fail comparison. An invalid root must fail before any C reaches stdout, even when the scanner already translated successfully.

The temporary selector uses unqualified `rebuild-c` from the staged directory. Each new compiler must reproduce both C files exactly. Recovery uses a separate copy of the verified handwritten C kit and uppercase sources with no seeds. The command removes its staging directories on exit. It requires the ordinary build to prepare the initial dual compiler.

## Build the uppercase compiler offline

On macOS with Command Line Tools, start in the repository root.

```sh
make
python3 -B tools/rehearse.py --offline
```

The first command provides the compiler used to prepare reviewed inputs. The second creates a disposable checkout and removes the temporary generator before invoking plain `make` there. The checkout starts with no build directory, object files or handwritten compiler. The build uses its own text files and system tools.

The disposable Makefile adds legacy objects to the seed, rebuilt and mixed links. The harness copies each executable to a fresh directory and runs the equivalent of `arnie --names=legacy run examples/namemode.arn` and `arnie run tools/target/namemode.arn` with absolute paths. Both must print `items 42`. Reversing the spellings must give `E004`. The tests repeat the checks using one filename for both programs. No selector is inferred from that name.

The seed compiler and rebuilt compiler each run `tools/target/read_id.arn` and must print `42`. They also run the unchanged 0.24.0 milestone test. Each must select all twelve uppercase conformance cases, as must a fresh link from `independent-host`. The harness then moves the build and seed directories away, restores the staged handwritten source and runs `make fallback`. The C compiler must print the same answer and reject a lowercase variable.

Look for `0.24.0+names.uppercase`, 12 uppercase source checks, 5 uppercase seed checks, 2 milestone runs and `fallback` set to true in the JSON report. Additional legacy integrity checks, grammar selection and conformance assertions run silently. The legacy corpus has 11 cases. The exported independent host, standalone scanner and handwritten bootstrap each retain a single grammar. The command leaves no installable compiler.

## Replay the historical milestones

Run the following from the repository root. The JSON report records the expanded `make test` commands in order and the compiler operand and SHA-256 digest of each successful milestone script.

```sh
make
python3 -B tools/rehearse.py --history > build/history.json
python3 -c 'import json; r=json.load(open("build/history.json")); print(r["default"], r["grammar"], len(r["make_test"]), len(r["milestones"]))'
```

The current report prints `uppercase legacy 89 62`. The first word names the default of the staged compilers. The second names the grammar selected by the historical launchers. Make issues 89 commands, including both seed comparisons, 28 Python commands, 51 shell commands and 8 formatter checks. The separate milestone count includes every shell script under `tests/milestones`, including the unchanged 0.24.0 regression. The rehearsal stops if any script fails. Compiler warnings from the scripts remain visible on stderr.

The command first completes the offline checks. It then moves a temporary checkout containing the original examples, source and tests. Its `build/arnie` and `build/mixed` launchers pass `--names=legacy` on every invocation. The underlying executables still reject legacy declarations without that switch. Running each version of `namemode.arn` in the matching grammar must print `items 42`.

The standalone scanner, handwritten bootstrap and separately linked independent host each use legacy inputs. The replay runs the original `make test` target in full. It then runs the dedicated milestone inventory even when a script already ran through Make. The replay stops before the first test if Make would rebuild a launcher. It also rejects any launcher replacement or missing recipe command after execution. It does not invoke the full release gate or recursively run test discovery.

## Run isolated discovery

From the repository root run the following commands to exercise the scheduling controls and the complete verification target.

```sh
python3 -B -m unittest discover -s tests -p test_parallel.py
make verify
ls build/discovery
```

The preflight checks that each discovered test ID belongs to exactly one selection. Five independent directories receive copies of the same source, test fixtures and compiled executables. The scheduler checks their SHA-256 digests before launching the standard Python discovery command with verbose output and the appropriate name filters. Each worker inherits the build environment. Review its standard output and error files in `build/discovery`.

Every selected test must succeed. Missing, duplicate or unexpected IDs, skips, expected failures and unsuccessful subprocesses fail verification. The runner compares the complete input inventory again afterward. The original discovery command remains available for a sequential run.

```sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
```

## Inventory the discovery tests

From the repository root, use the following commands to inspect the ordinary discovery inventory and exercise its legacy group.

```sh
make
python3 -B tools/rehearse.py --discovery > build/discovery.json
python3 -c 'import json; r=json.load(open("build/discovery.json")); print({k:len(v) for k,v in r["groups"].items()}); print(len(r["passed"]))'
```

At this revision the report accounts for 311 cases across 73 modules. The staged run executes 222 legacy cases. These include the guide programs, golden examples, diagnostics and commands that copy the compiler to a fresh directory. The JSON lists each successful case by its full test ID.

The inventory also identifies 25 checkout cases, 48 cases for separate uppercase or dual builds and 16 rehearsal cases. These remain in ordinary discovery. The staged run never starts another rehearsal. To run all groups from the ordinary checkout use `make verify`.

Review `tests/discovery_groups.json` when adding a test module. A missing, duplicated or stale assignment stops the rehearsal. Moving a rehearsal into the legacy group fails before test execution. A nested invocation of the rehearsal tool also fails before staging.

## Rehearse the runnable guide

From the repository root, run `make` and then `python3 -B tools/rehearse.py --guide`. The preview returns status 1 and stages nothing when choices are missing. Inspect the two declaration sites for each collision. The `additional` list holds any further pairs in the same program.

All 12 blocked programs match reviewed examples byte for byte. For instance, [the declaration example](#resolve-naming-collisions) keeps `USER_ID` for `userId` and assigns `ACCOUNT_ID` to `userID`. The batch example has two different declarations called `batch`. The review chooses `INPUT_BATCH` for the parameter and `SAMPLE_BATCH` for the local binding. The review list names the existing choice files explicitly. A changed digest or declaration span invalidates a choice.

To run the reviewed migration in a temporary directory, use the following commands.

```sh
python3 -B tools/rehearse.py --guide --choices tools/guide-choices.json > build/guide-report.json
python3 -c 'import json; r=json.load(open("build/guide-report.json")); print(r["staged"], r["changed"], r["choices"], r["repeat_previews"])'
```

The current report prints `87 84 13 87`. The temporary guide contains 87 runnable programs. The migration changes 84 of them using 13 reviewed declaration choices. All 87 second previews must be empty. The runner checks canonical formatting and compares the exact output of each program in the two grammars with no arguments and empty standard input. It records the original source and output hashes in guide order. The published guide stays unchanged.

### Check the shared maths module

The same report covers five `arnie` fences. Four contain the entry points for caching, manifests, parallel compilation and imports. The fifth contains the exported function in `maths/double.arn`. The rehearsal includes its private helper from `examples/maths/add.arn` in each project.

After generating `build/guide-report.json` above, run the following to check the original entry and inspect the staged projects.

```sh
build/arnie run examples/modules.arn
python3 -c 'import json; m=json.load(open("build/guide-report.json"))["modules"]; print(m["canonical"], m["repeat_previews"], m["paths"])'
```

The original prints `42`. The report shows 12 formatting checks across both grammars, four empty repeat previews and six staged files. The module directory is `MATHS`. The filenames remain `add.arn` and `double.arn`. The four entries must print `12`, `24`, `26` and `42` respectively, matching the checked-in outputs. The runner deliberately tries the uppercase imports while the directory is still named `maths`. Each must report `E007` on the module name. It then moves the directory through an intermediate name in the temporary checkout.

## Assemble the uppercase checkout

Start with a normal build. Review the [guide choices](#rehearse-the-runnable-guide) before passing them to the assembler. Allow several minutes for the offline build, execution checks, fallback rebuild and historical replay.

```sh
make
python3 -B tools/rehearse.py --assemble --choices tools/guide-choices.json > build/assembly.json
python3 -c 'import json; r=json.load(open("build/assembly.json")); a=r["assembly"]; print(len(a["roots"]), len(a["seeds"]), a["examples"]["uppercase_runs"], a["guide"]["uppercase_runs"], len(r["milestones"]))'
```

The current inventory prints `12 2 109 87 62`. The temporary checkout holds both compiler roots, both generated translations, a staged grammar and naming specification, the examples and the guide. The five additional module fences must agree with the assembled example files. The report includes the accepted and rejected spellings, source and seed digests, executed commands and milestone script hashes.

The command requires explicit choices. It removes the temporary checkout on exit. The ordinary build and the original guide retain legacy spelling. Run the separate [discovery rehearsal](#inventory-the-discovery-tests) to check discovery-only cases.

### Discover tests in the assembled checkout

Run this from the normal checkout after reviewing the guide choices.

```sh
make
python3 -B tools/rehearse.py --assembled-discovery --choices tools/guide-choices.json > build/assembled-discovery.json
python3 -c 'import json; r=json.load(open("build/assembled-discovery.json")); a=r["assembly"]; print(len(a["specification"]["headings"]),len(a["discovery"]["passed"]),len(r["passed"]),len(r["outer"]))'
```

The current inventory prints `24 35 271 9`. The staged specification includes all language sections, with the identifier, import, enum and interface rules updated. Both temporary trees discover the same 311 cases. The uppercase checkout runs the documentation, roadmap and other checkout checks. The original fixtures run with explicit legacy compatibility, including the tests that build independent uppercase compilers. Four documentation cases run in both trees. The nine tests that launch rehearsals stay in the outer `make verify` run to prevent recursion. The report lists their IDs separately from successful executions.

This command exercises discovery and the recovery drill. Use [the assembly command](#assemble-the-uppercase-checkout) for the historical scripts and shell commands.

### Verify the candidate checkout

Use a clean Git checkout with a normal build. Review the [guide choices](#rehearse-the-runnable-guide) first. The candidate test uses those choices explicitly. It runs outside discovery so the complete outer suite can run without launching itself.

```sh
make
python3 -B tests/candidate.py --plan > build/candidate-plan.json
python3 -c 'import json; p=json.load(open("build/candidate-plan.json")); print(p["grammar"], p["compatibility"], p["version"], len(p["inventory"]))'
```

The current plan prints `uppercase legacy 0.24.0 311`. It builds both grammar implementations, checks the source and seed identities, tests the two cache and manifest identities in both directions, and compares the complete test inventories. It also checks the [library showcase](./libraries.html) against the uppercase compiler.

For the complete rehearsal, run the command below. It repeats preflight before starting the long tests and may take an hour.

```sh
python3 -B tests/candidate.py > build/candidate.json
python3 -c 'import json; r=json.load(open("build/candidate.json")); print(r["root_command"], r["assembled"], r["outer"], r["legacy_commands"])'
```

The disposable candidate runs `make verify` at its root. Its own compiler runs the seed and fallback checks, milestone regression, showcase and assembled discovery selection. Its compatibility subdirectory has the original sources, examples and compiler entry points explicitly linked to the legacy implementation. The complete historical test recipe and full outer discovery run there. The two discovery counts overlap. The release metadata check runs at the candidate root. The temporary checkout is removed after the run. This rehearsal does not select a new default in the working checkout.

### Benchmark both grammars

From the repository root, build an uppercase compiler in a new directory and compare it with the current legacy build.

```sh
make
python3 -B tools/target.py --self-host --choices tools/target/scanner-names.json -o build/bench-upper
python3 -B tools/bench.py --compiler build/bench-upper/arnie --names uppercase --baseline build/arnie --baseline-names legacy --output build/names.json
python3 -c 'import json; r=json.load(open("build/names.json"))["reports"]; print(r["candidate"]["grammar"], r["baseline"]["grammar"], len(r["candidate"]["timings"]))'
```

Expect `uppercase legacy 7`. Each flag selects the spelling of generated inputs for one compiler. Both default to legacy in the ordinary harness. Each executable must already support its selected grammar. An incorrect choice fails the run. Use `--baseline-names uppercase` when the reference itself expects uppercase.

The disposable candidate's Makefile selects uppercase inputs for `make bench` and legacy inputs for the previous release. See [the optimized paired measurements](./performance.html#benchmark-inputs-for-both-grammars) for reproduction commands and timing warnings.

## Check incremental compiler builds

Start at the repository root. To run the legacy example and check both sets of compiler dependencies, use the following commands.

```sh
make
build/arnie run examples/namemode.arn
PYTHONPATH=tests python3 -B -m unittest test_incremental test_rehearsal_offline
```

The example prints `items 42`. In separate temporary checkouts, the tests inspect the paths Make records for `build/arnie`, `build/mixed` and `build/scanner`. They touch all 11 legacy inputs and 12 uppercase inputs one at a time. After each touch, a dry run must schedule both translations. Restoring the timestamp must clear that work. Temporarily removing any required syntax file must produce a missing prerequisite error.

Each checkout also touches `checker.arn` and completes a real rebuild. Both C outputs must still match the corresponding seeds. The offline test runs the uppercase field access example and checks for `42`. The tests compare literal directory spellings even when the filesystem accepts either case.

## Try the scanner and mixed compiler

The standalone scanner can check a source file directly. Its `check-arnie` command takes a module name and a file path. Use `.` for the root module. The mixed compiler uses the Arnie scanner and driver with the handwritten C checker and emitter.

```sh
make build/scanner build/mixed
build/scanner check-arnie . examples/namemode.arn
build/mixed run examples/namemode.arn
build/mixed conformance
```

The check succeeds silently. The program prints `items 42`, and conformance reports 11 cases with zero divergences. To exercise the uppercase versions, run `make` followed by `python3 -B tools/rehearse.py --offline`. Its temporary mixed compiler runs the uppercase version of the same example and checks 12 cases.

The incremental tests run these recipes twice. They touch `src/syntax/checker.arn` in the legacy checkout and `src/SYNTAX/names.arn` in the staged checkout. Both executables and both mixed compiler objects must be rebuilt. Each scanner and compiler must reject the opposite spelling with `E004`.

## Select a naming convention

The optional dual build includes both translated compilers. The default grammar still accepts the following program in `examples/namemode.arn`.

```text
LEARN IT WELL NEXT_VALUE(CURRENT_VALUE: int) int
    TAKE IT BACK CURRENT_VALUE + 1

IT'S SHOWTIME
    STAY HERE ITEM_COUNT = 41
    TALK TO THE HAND "items {NEXT_VALUE(ITEM_COUNT)}"
```

Compare it with `tools/target/namemode.arn`, where the interpolation calls `NEXT_VALUE(ITEM_COUNT)`. The string still starts with lowercase `items`. Build once using Python 3, `patch` and a C17 compiler. Choose an unused output path.

```sh
make
python3 -B tools/dual.py --choices tools/target/scanner-names.json -o build/dual
build/dual run examples/namemode.arn
build/dual --names=legacy run examples/namemode.arn
build/dual --names=uppercase run tools/target/namemode.arn
```

Each run prints `items 42`. To inspect an original spelling error, run `build/dual --names=uppercase check examples/namemode.arn --json`. Expect status 1 and E004 at `nextValue`. A mode applies to the entire project, including imports. Put it before the command. Words after the run delimiter `--` remain program arguments.

Uppercase mode supports `check`, `run`, `build`, `explain`, `fmt`, `parity`, `typecheck`, `conformance`, `emit-c`, `check-driver`, `driver-c` and `--build-info`. The two driver commands are the only routes to private calls in this mode. Use `fmt FILE --stdout` for a preview. Formatting never migrates names. Profiling remains outside this uppercase mode. The ordinary compiler and the C fallback keep their current grammar.

## Compare naming modes

The legacy program in `examples/comparegrammar.arn` uses a variable inside a string.

```text
IT'S SHOWTIME
    STAY HERE REPEAT_COUNT = 6
    TALK TO THE HAND "total {REPEAT_COUNT * 7}"
```

Its uppercase counterpart in `tools/target/comparegrammar.arn` uses `REPEAT_COUNT` in both positions. The keyword prefix stays part of the name. With the preceding dual build, compare each file under a matching grammar.

```sh
build/dual --names=legacy parity --reference-names=native build/arnie examples/comparegrammar.arn
build/dual --names=uppercase parity --reference-names=uppercase build/dual tools/target/comparegrammar.arn
build/dual --names=uppercase run tools/target/comparegrammar.arn
```

Expect two reports of `parity: 1 inputs, 0 differences`, followed by `total 42`. Replace the second command's reference option with `--reference-names=legacy`. The candidate still checks uppercase source. The reference rejects that same file. Parity reports the differing commands and fields and exits 1.

Use `--reference-names=native` for a standalone compiler, including the [standalone uppercase build](#rebuild-the-uppercase-compiler). This passes its ordinary arguments unchanged. The uppercase candidate requires an explicit reference mode. Compare only with trusted executables. A match can mean both compilers rejected the file, so run the example separately to check the result.

## Check the uppercase corpus

The optional-value case in `examples/grammarcheck.arn` is one of eleven legacy cases.

```text
IT'S SHOWTIME
    STAY HERE X: int? = 42
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TALK TO THE HAND X
```

The corresponding uppercase case in `tools/target/grammarcheck.arn` uses `X` in all three positions. Build the dual compiler as above. Use Python 3 and a C17 compiler to compare both checking paths and run the accepted programs.

```sh
build/dual --names=legacy conformance
build/dual --names=uppercase conformance
build/dual --names=uppercase run tools/target/grammarcheck.arn
```

Expect 11 cases, then 12 cases, each with an empty `divergences` array. The program prints `42`. The uppercase suite includes a deliberate legacy spelling error. Six accepted programs reach formatting and native execution, including one that overflows at runtime. Check individual failures with `check FILE --json` and `typecheck FILE` under the same selector.

To compare another dual compiler, run `build/dual --names=uppercase conformance --candidate-names=uppercase build/dual` with the second executable in the last position. Selecting `--candidate-names=legacy` instead should report differences and exit 1. Pass a standalone compiler directly, without a candidate selector. The [uppercase standalone compiler](#rebuild-the-uppercase-compiler) and its recovered counterpart choose the uppercase cases automatically.

## Share a cache across naming modes

The program in `examples/bothgrammars.arn` uses no user-defined names. Both grammars accept the same bytes and emit the same C.

```text
IT'S SHOWTIME
    TALK TO THE HAND 6 * 7
```

Use the dual executable from the preceding section and a fresh cache directory.

```sh
src=examples/bothgrammars.arn
cache=build/naming-cache
build/dual --names=legacy build "$src" -o build/pair --cache "$cache" --manifest > build/legacy.json
build/dual --names=uppercase explain "$src" --cache "$cache"
build/dual --names=uppercase build "$src" -o build/pair --cache "$cache" --manifest > build/upper.json
build/dual --names=uppercase explain "$src" --cache "$cache"
build/dual --names=legacy explain "$src" --cache "$cache"
build/dual --names=uppercase build "$src" -o build/pair --verify-manifest build/upper.json
build/pair
```

Expect `miss root`, then two lines of `hit root`, then `42`. In the verification command, replace `build/upper.json` with `build/legacy.json`. The compiler reports `manifest mismatch: toolchain` and exits 1. The same rejection applies in the opposite direction. Legacy mode shares its cache and manifests with the ordinary compiler.

## Try the uppercase compiler

Run `build/arnie run examples/dispatchkind.arn` with the default compiler. It prints `42`. The record constructor uses a field label. The function takes the record as its argument.

```text
WHAT'S IN THIS PARCEL_INFO
    PARCEL_ID: int

LEARN IT WELL FETCH(ITEM: PARCEL_INFO) int
    TAKE IT BACK ITEM.PARCEL_ID

IT'S SHOWTIME
    STAY HERE PACKAGE = PARCEL_INFO(PARCEL_ID = 42)
    TALK TO THE HAND FETCH(PACKAGE)
```

After `make`, use Python 3, `patch` and a C17 compiler to build a separate executable. Choose a fresh output path. The builder refuses to overwrite a file.

```sh
python3 tools/target.py -o build/target-arnie
build/target-arnie check tools/target/read_id.arn
build/target-arnie emit-c tools/target/read_id.arn > build/read_id.c
cc -std=c17 build/read_id.c -o build/read_id
build/read_id
```

Checking succeeds silently. The program prints `42`. Open `tools/target/read_id.arn` to compare `USER(USER_ID = 42)` with `READ_ID(CURRENT_USER)`. Both names use uppercase letters. The declared record supplies the fields and the function signature supplies the argument type.

This experiment leaves your files unchanged and reports source diagnostics as JSON on standard error. Use the migration preview for existing projects. The isolated compiler has no formatter or seed installation command.

## Check uppercase imports

Run `build/arnie run examples/dispatchmodule.arn`. This program prints `42`. The outer call doubles the result of the inner call. Here is a self-contained version that puts the same calculation in one file.

```text
LEARN IT WELL TWICE(X: int) int
    TAKE IT BACK X + X

IT'S SHOWTIME
    STAY HERE SUBTOTAL = TWICE(TWICE(10))
    TALK TO THE HAND SUBTOTAL + 2
```

Use the separate executable from the previous section to check the uppercase version. The directory `tools/target/modules/MATHS` contains the public function `TWICE` and its private helper `PLUS` in separate files.

```sh
python3 tools/naming.py preview examples/dispatchmodule.arn --against tools/target/modules
build/target-arnie check tools/target/modules
build/target-arnie emit-c tools/target/modules/dispatchmodule.arn > build/dispatchmodule.c
cc -std=c17 build/dispatchmodule.c -o build/dispatchmodule
build/dispatchmodule
```

The preview has no edits, moves or issues. The compiled program prints `42`. The spelling of every imported directory must match exactly, even on a case-insensitive volume. A file operand selects only that root file. A directory operand selects its immediate regular `.arn` files. Imports in dependencies still start at the project root. The graph limit is 128 files.

## Check private driver calls

Run `build/arnie run examples/driverboundary.arn`. The program declares its own function and prints `42`.

```text
LEARN IT WELL DRIVER_MARK(VALUE: int) int
    TAKE IT BACK VALUE + 1

IT'S SHOWTIME
    TALK TO THE HAND DRIVER_MARK(41)
```

Run `python3 tools/naming.py preview examples/driverboundary.arn`. The user function becomes `DRIVER_MARK` in the preview. In the compiler driver, `driverMark` is an external call and keeps its spelling. The public command `build/target-arnie check tools/target/driver_probe.arn` reports E019 at that call. To compile the probe for the private host, use the separate uppercase compiler built above.

```sh
build/target-arnie check-driver tools/target/driver_probe.arn
build/target-arnie driver-c tools/target/driver_probe.arn > build/driver-probe.c
cc -std=c17 -include src/native.h -Dmain=arnie_driver -c build/driver-probe.c -o build/driver-probe.o
```

This produces an object that needs the compiler host at link time. To exercise both real roots together, run the following test after `make`.

```sh
python3 -B -m unittest discover -s tests -p test_target_driver.py
```

The test stages both previews in a temporary directory, checks the scanner publicly and requests private translation only for the driver. It links the two objects with the independent host. The resulting compiler still implements the existing grammar. It runs the original module example and regenerates both C translations from the original sources for byte comparison with the seeds. The test leaves the sources and seeds in place.

## Rebuild the uppercase compiler

Run `build/arnie run examples/selfround.arn` after `make`. Two calls increment the count from 40 to 42.

```text
WHAT'S IN THIS COUNTER_VALUE
    TOTAL_COUNT: int

LEARN IT WELL ADVANCE(COUNTER: COUNTER_VALUE) COUNTER_VALUE
    TAKE IT BACK COUNTER_VALUE(TOTAL_COUNT = COUNTER.TOTAL_COUNT + 1)

IT'S SHOWTIME
    STAY HERE FIRST = COUNTER_VALUE(TOTAL_COUNT = 40)
    STAY HERE LAST = ADVANCE(ADVANCE(FIRST))
    TALK TO THE HAND LAST.TOTAL_COUNT
```

Compare the uppercase version in `tools/target/selfround.arn`. To build a compiler that accepts its own uppercase sources, review `tools/target/scanner-names.json`. It identifies declarations in the temporary scanner after the grammar changes. The choices for the original scanner have different file hashes and the builder will reject them as stale.

Use a fresh output directory. The builder requires Python 3, `patch` and a C17 compiler. It compares both C translations before copying the staged files into the new directory. The following commands repeat the comparisons using the resulting executable.

```sh
python3 -B tools/target.py --self-host --choices tools/target/scanner-names.json -o build/uppercase
build/uppercase/arnie check build/uppercase/scanner.arn
build/uppercase/arnie check-driver build/uppercase/driver.arn
build/uppercase/arnie emit-c build/uppercase/scanner.arn | cmp - build/uppercase/scanner.c
build/uppercase/arnie driver-c build/uppercase/driver.arn | cmp - build/uppercase/driver.c
build/uppercase/arnie run tools/target/selfround.arn
```

Both comparisons should be silent. The final program prints `42`. Public `check` still reports E019 on the driver at `driverMark`. This build runs in isolation. Keep using the default compiler for existing projects and the supported recovery procedure for the checked-in seeds.

## Reuse an uppercase build

Use the standalone compiler from the preceding section, the optional dual executable and a fresh cache directory. This program in `examples/resumecache.arn` needs no user-defined identifiers, so both grammars can compile it.

```text
IT'S SHOWTIME
    TALK TO THE HAND "rows {7 * 6}"
```

```sh
src=examples/resumecache.arn
cache=build/resume-cache
build/arnie build "$src" -o build/rows --cache "$cache" --manifest > build/rows-legacy.json
build/uppercase/arnie explain "$src" --cache "$cache"
build/uppercase/arnie build "$src" -o build/rows --cache "$cache" --manifest > build/rows-upper.json
build/dual --names=uppercase explain "$src" --cache "$cache"
build/dual --names=uppercase build "$src" -o build/rows --verify-manifest build/rows-upper.json
build/rows
```

Expect `miss root` on the legacy entry, then `hit root` on the uppercase entry and `rows 42`. Verifying `build/rows-legacy.json` with the uppercase compiler instead gives `manifest mismatch: toolchain` and status 1. The same isolation applies after recovery. Rebuild any pre-fix uppercase executable before sharing caches. Start with a fresh cache if an earlier compiler mixed entries.

## Recover the uppercase compiler

Run `build/arnie run examples/restore.arn` to print `42`. The entry constructs a record and calls a function declared later in the file.

```text
WHAT'S IN THIS SAVED_VALUE
    AMOUNT: int

IT'S SHOWTIME
    STAY HERE SAVED = SAVED_VALUE(AMOUNT = 41)
    TALK TO THE HAND RESTORE_VALUE(SAVED)

LEARN IT WELL RESTORE_VALUE(INPUT: SAVED_VALUE) int
    TAKE IT BACK INPUT.AMOUNT + 1
```

For the uppercase version, build a separate handwritten C compiler. Use Python 3, Make, awk, `patch` and a C17 compiler. Create the output directory first and choose fresh executable names.

```sh
mkdir -p build
python3 -B tools/target_c.py -o build/uppercase-c
build/uppercase-c --build-info
build/uppercase-c check tools/target/restore.arn
build/uppercase-c run tools/target/restore.arn
```

The four components report `c`. The program prints `42`. This build uses a temporary copy of the handwritten compiler. It requires neither generated seed nor an existing Arnie executable.

To recover a self-hosted binary, keep a trusted copy of `scanner.arn`, `driver.arn` and the complete uppercase `SYNTAX` directory from the preceding section. Recovery compiles and runs these sources. Use only a tree you trust.

```sh
python3 -B tools/target_c.py --recover build/uppercase -o build/recovered-uppercase
build/recovered-uppercase --build-info
build/recovered-uppercase run tools/target/modules
```

All four components now report `arnie`. The module program prints `42`. The builder regenerates both translations twice and compares their bytes before publishing the executable. It ignores any executable and C translations in the supplied source directory. If the uppercase source snapshot is missing, staging it again still requires the original compiler. The normal `make fallback` and `make seed-check` procedures stay unchanged.

## Inspect constant references

Use a local binding for a value that the program reads. This example prints `42`.

```text
IT'S SHOWTIME
    STAY HERE LIMIT = 41
    STAY HERE NEXT_ID = LIMIT + 1
    TALK TO THE HAND NEXT_ID
```

The separate draft example declares `LIMIT` and `NEXT_ID` with `JUDGMENT DAY IS INEVITABLE`. Inspect the link from the second initializer to the first declaration.

```sh
build/arnie run examples/constantlinks.arn
python3 -B tools/naming.py check tools/target/constantlinks.arn --constants
python3 -B tools/naming.py preview tools/target/constantlinks.arn --constants
```

The first definition spans bytes 27 through 31. Its use spans bytes 76 through 80. The JSON end offsets are exclusive. The second declaration has an empty `uses` array. Already conforming names need no edits. Imported names and interpolation references use the same declaration links.

A successful preview only confirms the migration checks. Arnie can resolve names in draft initializers without type-checking or evaluating those expressions. Executable reads remain unsupported. The uppercase C fallback checks spelling and rejects the declaration, including when asked to format the file. Keep the draft example separate from executable projects.

## Compare uppercase diagnostics

The example uses a keyword prefix in a function name and discards an unused parameter. Try it in the existing grammar.

```text
LEARN IT WELL REPEAT_COUNT(_: int) int
    TAKE IT BACK 42

IT'S SHOWTIME
    STAY HERE AFFIRMATIVE1 = REPEAT_COUNT(0)
    STAY HERE _ = AFFIRMATIVE1
    TALK TO THE HAND "userId {AFFIRMATIVE1}"
```

The uppercase version uses `REPEAT_COUNT` and `AFFIRMATIVE_1`. The literal part of the string stays unchanged. Both versions print `userId 42`. After building the two uppercase compilers above, compare their checks and run the diagnostic tests.

```sh
build/uppercase/arnie run tools/target/wordboundaries.arn
build/uppercase-c run tools/target/wordboundaries.arn
python3 -B -m unittest discover -s tests -p test_target_diagnostics.py
```

The tests exercise all 30 selected keywords as local names and loop targets. On a working copy, replacing the interpolated name with `_` produces E004 at the underscore. Bind a name when you need to read a value. For a spelling error, use the read-only migration preview on the original project to check proposed replacements and collisions. The compiler gives spelling guidance without guessing a replacement.

## Export and verify a source snapshot

After `make`, review the scanner choices and the digests in `tools/target/snapshot.json`. Keep a trusted checkout of this revision and its recovery tools separate from the snapshot. Export to fresh directories.

```sh
python3 -B tools/target.py --snapshot --choices tools/target/scanner-names.json -o build/uppercase-sources
python3 -B tools/target.py --snapshot --choices tools/target/scanner-names.json -o build/second-copy
diff -r build/uppercase-sources build/second-copy
python3 -B tools/target_c.py --verify-snapshot build/uppercase-sources
```

The comparison and verification should be silent. Each copy contains `scanner.arn`, `driver.arn` and ten source files under `SYNTAX`. Preserve these exact names and bytes. Adding a generated C file, executable or even a hidden file fails verification. Export uses the existing compiler to resolve names. Verification needs Python and the trusted checkout’s recovery inputs. It runs no compiler.

Use the following commands to recover into a fresh executable and run a case-sensitive comparison.

```sh
python3 -B tools/target_c.py --recover-snapshot build/uppercase-sources -o build/from-snapshot
build/from-snapshot run tools/target/sourcecheck.arn
```

The program prints `AFFIRMATIVE` and then `NEGATIVE`. For the default compiler, run `build/arnie run examples/sourcecheck.arn`.

```text
LEARN IT WELL SAME_NAME(EXPECTED: string, OBSERVED: string) bool
    TAKE IT BACK EXPECTED == OBSERVED

IT'S SHOWTIME
    STAY HERE MODULE_NAME = "SYNTAX"
    TALK TO THE HAND SAME_NAME(MODULE_NAME, "SYNTAX")
    TALK TO THE HAND SAME_NAME(MODULE_NAME, "syntax")
```

Use a trusted Python interpreter, compiler, Make, awk and patch tool. Choose a new filename in an existing directory outside the snapshot. The recovery command rechecks the source inventory and the checkout inputs, then builds from private copies of the verified bytes. The digests establish agreement with the trusted checkout. They cannot authenticate a replacement checkout or toolchain. The older `--recover` command accepts a trusted source tree directly and skips this inventory check. Run `python3 -B -m unittest discover -s tests -p test_target_snapshot.py` for the recovery drill without installed seeds or Arnie.

## Inspect member references

Run `build/arnie run examples/memberlinks.arn`. The program prints `3 2`. The first expression reads a record field. The second calls the list library.

```text
WHAT'S IN THIS BASKET
    LENGTH: int

WHAT'S IN THIS HOLDER
    LIST: BASKET

IT'S SHOWTIME
    STAY HERE OBJ = HOLDER(LIST = BASKET(LENGTH = 3))
    TALK TO THE HAND "{OBJ.LIST.LENGTH} {list.length([1, 2])}"
```

Run `python3 tools/naming.py preview examples/memberlinks.arn --members`. The preview shows `OBJ.LIST.LENGTH` and keeps `list.length`. The `members` array points from each original use to the corresponding declaration. Both spans use byte offsets, with an exclusive end. If the planner cannot distinguish member owners it reports the conflict and withholds the preview.

For a project that uses private driver calls, opt in for that invocation.

```sh
python3 tools/naming.py check src/driver.arn --driver
python3 tools/naming.py preview src/driver.arn --driver --members
```

The private checker validates the original inputs first. Names such as `driverMark` and `driverPeek` remain unchanged. No driver code runs and the preview never writes into the project. The same file still fails ordinary `check` at `driverMark`. This option has no effect on normal compiler commands.

## Choose a local name

```sh
build/arnie run examples/bindings.arn
sed 's/INTEGER/int/g' examples/bindings.arn > build/reserved.arn
build/arnie check build/reserved.arn --json
```

The example prints 42. Both `INTEGER` and `IN_PAIRS` are valid because the scanner matches whole words. The edited copy fails with E004 on line 2. The byte range [28, 31) covers `int`. The original file stays unchanged.

Start each local name with an uppercase ASCII letter. Use uppercase letters and digits, with single underscores between groups and a limit of 63 bytes. A lone `_` discards a value. Use different names for subsequent bindings in the same scope.

Try `build/arnie run examples/prefixes.arn`. It prints `count 8`. The scanner reads `INTEGER` as one name. The checker treats `IO_READER_COUNT` as a local.

```text
IT'S SHOWTIME
    STAY HERE INTEGER = 7
    STAY HERE IO_READER_COUNT = INTEGER + 1
    TALK TO THE HAND "count {IO_READER_COUNT}"
```

Run `build/arnie tokens examples/prefixes.arn` to inspect the fixed keywords and identifier spans. The scanner uses the same keyword index when it enters the interpolation. Run `python3 -B tests/frontend_cost.py` after building to check the full vocabulary, nested scans, declaration order and temporary storage.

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

Run `./build/arnie check examples/scopes.arn --stats` to see `{"name_probes":4,"emitted_bytes":0,"match_dispatches":0,"match_branches":0}`. With `--stats`, the independent checker searches explicit hash buckets. The `name_probes` field counts actual comparisons of local and parameter names in those buckets, including duplicate checks and collisions. Ordinary checking uses identifier strings directly as native map keys. The counter describes the instrumented bucket search only. A check opens no output file and generates no C. Choose one of `--stats` and `--json`. With `--stats`, invalid source produces the usual text diagnostic on stderr and no statistics.

To see how a reference crosses a scope boundary, run these commands from the repository root.

```sh
build/arnie resolve examples/scopes.arn
build/arnie check examples/scopes.arn
build/arnie run examples/scopes.arn
```

All three `PRICE` references point to the same declaration at byte 28. The read inside the branch uses the outer declaration. The check succeeds silently and the program prints 10 and 12 on separate lines.

Try `build/arnie check examples/reuse.arn --stats`, then `build/arnie run examples/reuse.arn`. The checker makes four name comparisons. Two reads of `START` share the same record of use. The program prints 42.

Run `build/arnie run examples/siblings.arn`. The two branches each declare `ANSWER` and print 41 and 42 in order. Each declaration ends with its own branch. The name `OUTER` remains visible in both. Change either `ANSWER` declaration to `OUTER` and the checker reports a shadowed binding.

Use `build/arnie resolve examples/siblings.arn` to inspect the two distinct declaration locations. The command `build/arnie check examples/siblings.arn --stats` reports six name comparisons.

To see how the resolver treats a field access, run the following commands.

```sh
build/arnie resolve examples/field.arn
build/arnie check examples/field.arn --stats
build/arnie run examples/field.arn
```

The reference to `STATUS_FLAG` at byte 126 points to its declaration at byte 66. The field `ACTIVE` belongs to the record. Checking reports one name comparison, and the program prints `AFFIRMATIVE`.

Inspect a constructor whose field label matches a parameter.

```sh
build/arnie resolve examples/records.arn
build/arnie check examples/records.arn --stats
build/arnie run examples/records.arn
```

In `SEAT = SEAT`, the left side selects a field of `TICKET`. Only the right side reads the parameter. Look for `ref 0:214 SEAT 0:111` in the listing. Checking reports seven comparisons. The program prints `North`, `7` and `12` on separate lines.

Follow a parameter into a nested match.

```sh
build/arnie resolve examples/nestedmatch.arn
build/arnie run examples/nestedmatch.arn
```

The inner match reads `RIGHT` at byte 198. Its reference points back to the parameter at byte 80, across a branch that declares no names. The program prints 0 and 2 on separate lines.

Run `python3 -B tests/frontend_cost.py` after `make` to exercise two colliding names, `B0` and `AQ`. The outer and inner bindings print 1, 2 and 1 in order. The explicit buckets require five comparisons. The test also compares the complete error messages with and without statistics.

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
- Call a void function as a statement. Bind a returned value, use it in an expression or explicitly discard it with `STAY HERE _ = call()`.
- A function can call a later declaration. Arguments evaluate in source order. Only direct self-calls in returned expressions get guaranteed constant-stack execution. Ordinary and mutual recursion can exhaust the host stack.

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

Run `./build/arnie run examples/enums.arn`. The order has shipped, so the first comparison prints AFFIRMATIVE. The parcel counts differ, so the second prints NEGATIVE. Use a bare variant such as `Delivery.Pending` for a unit value. Supply each payload in declaration order using int, float, bool, string or bytes. Only values of the same enum can be compared. The bootstrap supports equality and inequality. Print individual payloads instead of printing an enum directly.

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

Give each variant exactly one arm, in any order. The compiler checks coverage even for a known value. Names like `count` are immutable and visible only inside their arm. You can write `count: int` to check the declared payload type. Use a separate underscore for each unused payload.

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

### Count nested matches

Run `build/arnie check examples/nestedmatch.arn --stats`. The checker reports two name probes, zero generated bytes, two dispatches and four branches. The calls in the entry block visit different branches. The counts describe the source and stay the same if you repeat either call. Run `build/arnie run examples/nestedmatch.arn` to print 0 and then 2.

```text
WHAT THE HELL ARE YOU SWITCH
    OFF
    ON

LEARN IT WELL LIGHTS(LEFT: SWITCH, RIGHT: SWITCH) int
    HOW DO I LOOK LEFT
        OFF
            TAKE IT BACK 0
        ON
            HOW DO I LOOK RIGHT
                OFF
                    TAKE IT BACK 1
                ON
                    TAKE IT BACK 2

IT'S SHOWTIME
    TALK TO THE HAND LIGHTS(SWITCH.OFF, SWITCH.ON)
    TALK TO THE HAND LIGHTS(SWITCH.ON, SWITCH.ON)
```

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

You can also inspect an enum with only boolean payload fields.

```sh
build/arnie layout examples/flags.arn
build/arnie run examples/flags.arn
```

The layout line is `Switches size=4 align=1 tag=1 payload=3 offset=1`. The tag selects Off or Panel. Three one-byte fields follow it. The match in `middle` reads the second field and the program prints AFFIRMATIVE. A layout query checks every body before printing any results.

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
    STAY HERE EXPRESSION_TREE = TREE(NODES = [LEAF, PARENT], ROOTS = {"expr": 1})
    STAY HERE ROOT = EXPRESSION_TREE.ROOTS["expr"]
    WHAT IF THIS IS A DREAM ROOT != NO CHANCE
        TALK TO THE HAND EXPRESSION_TREE.NODES[ROOT].TOKEN.TEXT
        STAY HERE CHILD = EXPRESSION_TREE.NODES[ROOT].LEFT
        WHAT IF THIS IS A DREAM CHILD != NO CHANCE
            TALK TO THE HAND EXPRESSION_TREE.NODES[CHILD].TOKEN.TEXT
```

Records can hold other records, enums, lists, maps and optionals. Field types can be declared later. Every chain of field types must end, even through a collection or optional. Use integer links for recursive data. List access checks bounds but cannot detect a loop of valid indices. Keep large trees in lists because deep or wide records copied by value can exceed native compiler or stack limits.

## Immutable records

Declare a PascalCase type with `WHAT'S IN THIS`. Give each field a lowerCamelCase name and a parameter type. Construct a value by naming every field once. Expressions run left to right in the order written, even when the declaration uses a different order.

```text
WHAT'S IN THIS TICKET
    SEAT: int
    ZONE: string
    VALID: bool

LEARN IT WELL MOVE(INPUT_TICKET: TICKET, SEAT: int) TICKET
    TAKE IT BACK TICKET(ZONE = INPUT_TICKET.ZONE, VALID = INPUT_TICKET.VALID, SEAT = SEAT)

IT'S SHOWTIME
    STAY HERE ORIGINAL = TICKET(SEAT = 7, ZONE = "North", VALID = AFFIRMATIVE)
    STAY HERE UPDATED = MOVE(ORIGINAL, 12)
    TALK TO THE HAND UPDATED.ZONE
    TALK TO THE HAND ORIGINAL.SEAT
    TALK TO THE HAND UPDATED.SEAT
```

Run `./build/arnie run examples/records.arn`. It prints North, 7 and 12 on separate lines. The function returns a new ticket and the original keeps its seat. You can reassign a whole `LIQUID METAL` binding to another value of the same record type. Individual fields stay immutable. Select a field with a dot before printing or comparing it.

### Match a record field

A reading can be offline or carry a measured value. The record refers to an enum declared later in the file. Only the `Online` arm binds a payload.

```text
WHAT'S IN THIS READING
    SIGNAL: SIGNAL

WHAT THE HELL ARE YOU SIGNAL
    OFFLINE
    ONLINE(int)

IT'S SHOWTIME
    STAY HERE CURRENT_READING = READING(SIGNAL = SIGNAL.ONLINE(42))
    HOW DO I LOOK CURRENT_READING.SIGNAL
        OFFLINE
            TALK TO THE HAND "offline"
        ONLINE(VALUE)
            TALK TO THE HAND VALUE
```

Run `build/arnie run examples/signal.arn` to print 42. To inspect a coverage error, remove the `Offline` arm and its print statement in a copy of the example. Run `build/arnie check copy.arn --json`. E024 points to `reading.signal` and lists the declaration of the missing variant under `related`.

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

Use `build/arnie fmt --check examples/preview.arn` to check a file without writing it. For an editable copy run `cp examples/preview.arn build/preview.arn`, then `build/arnie fmt build/preview.arn`. Formatting keeps the regular file's permission bits. Invalid input leaves the file unchanged. Avoid concurrent edits during formatting.

Only preview treats `-` as standard input. Use `./-` to preview a file named `-`. Diagnostics label the stream `<stdin>`. A failed validation produces no preview. The formatter needs temporary space for the formatted candidate.

File input must be a regular file. It maps consistent space indentation to four spaces per level, normalises operator and delimiter spacing, separates declarations, preserves string contents and comments, and writes LF with a final newline. It refuses tab indentation and inconsistent dedents. It checks the formatted candidate using the compiler before writing. A type error, unused binding or incomplete program therefore blocks formatting in this bootstrap.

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

E010 points to line 5, byte column 37. With LF endings, bytes 120 through 127 spell `NEGATIVE`. In JSON, `start` is 120 and `end` is 128. The checker expected `int` and received `bool`. The related location identifies `COUNT` on line 1. In version 2 JSON, a parameter declared in an imported module also has a `file` field in its related location. Try saving the copy with CRLF line endings. Each preceding line adds a byte to the offsets while the line and column stay the same. Pass an integer to fix the call.

| Code | Meaning |
|---|---|
| E014 | Unused local or parameter |
| E017 | Missing signature type or parameter list, unknown type or unsupported field or payload type |
| E018 | Pure function attempted an effect |
| E019 | Unknown function |
| E020 | Unused result, unchecked error or void call used as a value |
| E021 | Wrong argument or result target count |
| E022 | Missing, misplaced or incorrectly typed return |
| E023 | Redundant DO IT declaration |
| E024 | Invalid variant or named construction, unknown field or unsupported method |

## Bootstrap profile

The bootstrap covers enums, immutable records, typed functions, explicit returns, effect checking, formatting, an entry block, immutable and mutable locals, int, float, bool, bytes, immutable strings, lists, string-keyed maps, arithmetic, comparisons, branches, conditional loops and console output. See the [specification](./spec.html) for the wider design.

Higher-order functions, nested patterns, decimal arithmetic, sets, concurrency and the standard library are planned work.

## Referring to later declarations

Run `./build/arnie run examples/declarations.arn`. The function can use a type declared later in the file. The constructor lists the last field first. The result is 10 because field names determine which values the function reads.

```text
LEARN IT WELL TOTAL(INPUT_BATCH: BATCH) int
    TAKE IT BACK INPUT_BATCH.FIRST + INPUT_BATCH.LAST

WHAT'S IN THIS BATCH
    FIRST: int
    SECOND: int
    THIRD: int
    FOURTH: int
    LAST: int

IT'S SHOWTIME
    STAY HERE SAMPLE_BATCH = BATCH(LAST = 8, FIRST = 2, SECOND = 3, THIRD = 4, FOURTH = 5)
    TALK TO THE HAND TOTAL(SAMPLE_BATCH)
```

To see where the checker looks for a type, run the smaller [forward reference](https://github.com/kludw/arnie/blob/main/examples/forward.arn). Remove the declaration from a temporary copy and check it again.

```sh
build/arnie resolve examples/forward.arn
build/arnie run examples/forward.arn
mkdir -p build/layout-sample
sed '/^WHAT.*BOX/,$d' examples/forward.arn >build/layout-sample/partial.arn
build/arnie check build/layout-sample/partial.arn --json
```

The resolver links both uses of `BOX` to its declaration at byte 94 in file 0. The complete program prints 42. The last command fails with E017 immediately after `BOX` in the function signature at byte 39. Even though the copy also lacks an entry point, the checker reports the missing type first.

Checking a private helper file on its own can produce E003 because the file has no entry, public declaration, test or benchmark. For example, `build/arnie check examples/MATHS/add.arn` reports a missing entry. Check `examples/modules.arn` to include both files from the imported maths module.

A public declaration allows a library to be checked on its own. Generating a native executable still requires an entry. For example, checking `examples/MATHS/double.arn` alone reports the unresolved call to `PLUS`. Running `build/arnie emit-c examples/MATHS/double.arn` reports the missing entry first and writes no C.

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

Use an optional scalar, record or enum in local annotations, parameters and results. An empty string and NEGATIVE are present values. Give a bare absence a type, as in `STAY HERE name: string? = NO CHANCE`. A guard such as `name != NO CHANCE` lets the true branch read the string. After assignment, check again.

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

### Updating an optional result

Run `build/arnie run examples/proofs.arn` to print 42. First check the error returned alongside the value. Then check the optional before reading its payload. A compound assignment reads and writes the payload, so check again before printing it.

```text
WHAT THE HELL ARE YOU FAULT
    MISSING

LEARN IT WELL READ() (int, FAULT?)
    TAKE IT BACK 40, NO CHANCE

IT'S SHOWTIME
    STAY HERE VALUE, ERR = READ()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        LIQUID METAL TOTAL: int? = VALUE
        WHAT IF THIS IS A DREAM TOTAL != NO CHANCE
            TOTAL += 2
        WHAT IF THIS IS A DREAM TOTAL != NO CHANCE
            TALK TO THE HAND TOTAL
```

In a copy, remove line 13 and leave the print indented under the preceding branch. Run `build/arnie check COPY --json` with the path to your copy. E010 points to the print operand, and the related location identifies the assignment on line 12. In a fresh copy, change the comparison on line 9 to `!=`. E010 now points to `VALUE` on line 10. The two related ranges identify `ERR` and `READ()` in that order.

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

Return one expression per position, evaluated from left to right. Bind one name or `_` per position. For example, `STAY HERE _, _ = fetch(ok)` discards both results. To keep just the error, write `STAY HERE _, err = fetch(ok)` and test or return it.

The bootstrap treats any final optional enum in a list of two or more results as an error. Keep it whenever you keep a preceding value. Test the original error directly against `NO CHANCE`. A copied error or a stored comparison cannot establish success. A check on only one branch cannot protect a read after the branches rejoin.

### Returning several values from a recursive call

Run `build/arnie run examples/tailpair.arn`. It prints `other` and then `ab`. The arguments swap 100,001 times. Parentheses around the recursive call preserve tail position, so each step reuses the same stack frame.

```text
LEARN IT WELL SWAP(N: int, LEFT: string, RIGHT: string) (string, string)
    WHAT IF THIS IS A DREAM N > 0
        TAKE IT BACK (SWAP(N - 1, RIGHT, LEFT))
    TAKE IT BACK LEFT, RIGHT

IT'S SHOWTIME
    STAY HERE FIRST, SECOND = SWAP(100001, string.concat("a", "b"), "other")
    TALK TO THE HAND FIRST
    TALK TO THE HAND SECOND
```

Only a direct call to the current function can supply the whole result list in a return. For a call to another function, bind the results first and return each position explicitly. If a path reaches the end of a function without returning or terminating, E022 points to the function name.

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

You can compare the syntax dump and the checker on the same program. This example keeps the original intact. The final command verifies the error and its byte range.

```sh
set -eu
build/arnie parse examples/provenance.arn >build/provenance.nodes
build/arnie check examples/provenance.arn
sed '11s/HAND LEFT/HAND RIGHT/' examples/provenance.arn >build/unproved.arn
build/arnie check build/unproved.arn --json 2>build/unproved.json || test "$?" -eq 1
python3 -c 'import json; e=json.load(open("build/unproved.json")); assert (e["code"],e["start"],e["end"])==("E010",297,302)'
```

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

## Return a decoded label

Run `build/arnie run examples/DECODE/label.arn`. The first byte is an underscore. The remaining bytes decode to `BLUE`, which the program prints.

```text
LEARN IT WELL INNER(DATA: bytes) string
    STAY HERE TEXT = string.decode(bytes.slice(DATA, 1, bytes.length(DATA)))
    WHAT IF THIS IS A DREAM TEXT != NO CHANCE
        TAKE IT BACK TEXT
    TAKE IT BACK "invalid"

LEARN IT WELL LABEL(DATA: bytes) string
    TAKE IT BACK INNER(DATA)

IT'S SHOWTIME
    TALK TO THE HAND LABEL(bytes.encode("_BLUE"))
```

This example assumes a nonempty input. A slice starting at byte one can split a multibyte character. Change `_BLUE` to `éBLUE` and the decoder reports absence, so the program prints `invalid`. The decoded value survives both function exits. Check the generated program's ownership counters with these commands.

```sh
build/arnie emit-c examples/DECODE/label.arn > build/label.c
cc -std=c17 -DARNIE_ARC_STATS build/label.c -o build/label
build/label
```

With the original input, expect one allocation, two retains, three releases and zero live allocations.

## Compare byte sequences

After `make`, try an alias and a second value that differs only after a zero byte.

```sh
cat >build/compare-bytes.arn <<'EOF'
IT'S SHOWTIME
    STAY HERE PREFIX = bytes.concat(bytes.encode("A"), bytes.fromInt(0))
    STAY HERE LEFT = bytes.concat(PREFIX, bytes.encode("B"))
    STAY HERE ALIAS = LEFT
    TALK TO THE HAND ALIAS == LEFT
    TALK TO THE HAND LEFT == bytes.concat(PREFIX, bytes.encode("C"))
    TALK TO THE HAND "é" == "ä"
EOF
build/arnie fmt build/compare-bytes.arn --check
build/arnie run build/compare-bytes.arn
```

The program prints `AFFIRMATIVE`, `NEGATIVE` and `NEGATIVE` on separate lines. The alias has exactly the same bytes. The second comparison reaches the final byte even though the prefix includes zero. The last two strings share their first UTF-8 byte and differ in the second.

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

Try a nested string inside an interpolation. Run these commands after `make` from the repository root. The program prints `Zoë scored 42`.

```sh
cat >build/nested-label.arn <<'ARNIE'
IT'S SHOWTIME
    STAY HERE X = 41
    TALK TO THE HAND "Zoë scored {"{X + 1}"}"
ARNIE
build/arnie fmt build/nested-label.arn --check
build/arnie check build/nested-label.arn
build/arnie run build/nested-label.arn
```

Check the interpolation example in both grammars. The braces around the name are escaped literals. The score and comparison use separate expressions whose diagnostics point back into the original string.

```sh
build/arnie check examples/interpolation.arn
build/arnie run examples/interpolation.arn
build/arnie --names=legacy run tools/fixtures/examples/interpolation.arn
```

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

Use `bytes.at(data, 0)` to read the first octet as an int. Build binary data with `bytes.concat` and `bytes.fromInt`, including zero. An index outside the data, a reversed or out-of-range slice, or an octet outside 0 through 255 stops execution with `byte range out of bounds`. Check the length before indexing.

`int.parse` accepts ASCII decimal digits with an optional leading minus. It returns `NO CHANCE` for invalid text or signed 64-bit overflow. `string.fromInt` prints the decimal digits with a minus for negative values.

## Check string lifetimes

The [accounting example](https://github.com/kludw/arnie/blob/main/examples/accounting.arn) passes a boxed string through 10,000 tail jumps and returns the payload early. Both prints use the same allocation.

```text
WHAT THE HELL ARE YOU BOX
    FULL(string)

LEARN IT WELL UNWRAP(N: int, INPUT_BOX: BOX) string
    STAY HERE COPY = INPUT_BOX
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

You can also follow the temporary string produced by a nested call in [examples/nested.arn](https://github.com/kludw/arnie/blob/main/examples/nested.arn).

```sh
build/arnie emit-c examples/nested.arn >build/nested.c
cc -std=c17 -DARNIE_ARC_STATS build/nested.c -o build/nested
build/nested
```

The program prints `é19`. The conversion allocates `19` and the concatenation allocates the result. The summary reports two allocations, two releases and no survivors. To see how a surviving reference is located, run `python3 -B -m unittest discover -s tests -p test_arc_sites.py`. This test compiles temporary copies of the generated C, each holding one extra reference. It checks that the leak points to the allocating expression, including when a two-byte character precedes the inner call.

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

Run `build/arnie run examples/rounding.arn`. The first decimal falls exactly halfway between 1 and the next representable float. It rounds to 1. Increasing its last digit by one produces 1.0000000000000002. The final line prints the minimum integer, −9223372036854775808. Removing that minus sign makes the literal too large and `check` reports E011.

The checker rejects a decimal that would round to infinity. A sufficiently small magnitude may round to zero. A negative sign still produces negative zero. These rules apply to the source literal. Runtime operations such as dividing a nonzero float by zero can produce infinity.

Write a digit on both sides of the point. Convert both operands to the same type before arithmetic. Large integers may round when converted to float. Printing, interpolation and `string.fromFloat` use up to 17 significant digits, so adding 0.1 and 0.2 prints 0.30000000000000004. Use int for exact counts and remainder.

## Lists and iteration

Run `./build/arnie run examples/lists.arn`. Appending blue leaves two tokens in the original list. The slice includes green and blue, indexed from zero again.

```text
WHAT'S IN THIS TOKEN
    TEXT: string

IT'S SHOWTIME
    STAY HERE TOKENS = [TOKEN(TEXT = "red"), TOKEN(TEXT = "green")]
    STAY HERE MORE = list.append(TOKENS, TOKEN(TEXT = "blue"))
    TALK TO THE HAND list.length(TOKENS)
    REPEAT I, CURRENT_TOKEN in MORE[1..3]
        TALK TO THE HAND "{I} {CURRENT_TOKEN.TEXT}"
    TALK TO THE HAND MORE[0].TEXT
```

Start an empty list with `LIQUID METAL tokens: [Token] = []`. Assign the result of `list.append` back to tokens to keep the new list. Use `REPEAT token in tokens` when you only need the item. The loop reads one snapshot, even if you replace tokens inside the loop. Check that each index is nonnegative and smaller than the length. Both slice bounds are required. Equal bounds give an empty list.

## Maps and symbol lookup

Run `./build/arnie run examples/maps.arn`. A symbol at address zero is present. Only the missing name compares equal to `NO CHANCE`. The updated map still prints start before end.

To count the buckets visited by this program, compile its generated C with map statistics enabled.

```sh
build/arnie emit-c examples/maps.arn > build/check-map.c
cc -std=c17 -DARNIE_MAP_STATS build/check-map.c -o build/check-map
build/check-map
```

The program prints the original address, the missing-key check and the updated entries. The current runtime also reports `growths=1 probes=9 max_probe=2` on standard error. The probe count includes insertions and rebuilding the index when a table grows. It is independent of the resolver’s `check --stats` name comparisons.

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

Start empty with `LIQUID METAL symbols: {string: int} = {}`. Assign the result of `map.put` to keep the update. Use `map.length(symbols)` to count distinct keys. A single loop binding receives the value. For record values, bind the lookup and check presence before reading a field.

## Keep a map snapshot

Run `build/arnie run examples/MAP_OWNERS/map_owners.arn`. The first loop prints `open` because `BEFORE` keeps the original map. The second prints `closed`.

```text
IT'S SHOWTIME
    LIQUID METAL LABELS = {"door": string.concat("op", "en")}
    STAY HERE BEFORE = LABELS
    LABELS = map.put(LABELS, "door", "closed")
    REPEAT VALUE in BEFORE
        TALK TO THE HAND VALUE
    REPEAT VALUE in LABELS
        TALK TO THE HAND VALUE
```

The generated program can pass ownership of the updated map directly to `LABELS`. Keeping a snapshot still requires a separate reference. To check the lifetime of the allocated string, run these commands and look for `live=0 live_bytes=0` on standard error.

```sh
build/arnie emit-c examples/MAP_OWNERS/map_owners.arn > build/map_owners.c
cc -std=c17 -DARNIE_ARC_STATS build/map_owners.c -o build/map_owners
build/map_owners
```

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

Expect `LIST copied_bytes=800000 capacity_changes=19` on stderr. Once a list has at least 256 KiB of initialized elements, the next growth reserves about half as many new slots as the list already holds. For smaller lists, a growth reserves twice the length plus one slot. Shared appends copy only the visible prefix.

The legacy example uses the original growth policy. Run the same comparison with the legacy compiler to see 18 capacity changes and the same copy count.

```sh
build/arnie --names=legacy emit-c tools/fixtures/examples/growth.arn > build/legacy-growth.c
cc -std=c17 -O2 -DARNIE_LIST_STATS build/legacy-growth.c -o build/legacy-growth
build/legacy-growth
```

The counter reports explicit copies of existing slots, including slices, and each nonempty buffer allocation or growth. It excludes writes of new elements and any bytes moved internally by realloc. Counters use size_t and can wrap. Ordinary builds omit them.

For a smaller comparison, keep the original three integers alive during the next append.

```sh
build/arnie emit-ir examples/listFork.arn > build/fork.c
cc -std=c17 -DARNIE_LIST_STATS build/fork.c -o build/fork
build/fork
```

The program prints 3 and 4. Two allocations grow the original buffer from zero to one and then three slots. The fourth append preserves the three old integers in a separate buffer, so stderr reports `LIST copied_bytes=24 capacity_changes=3`. Both `emit-c` and `emit-ir` support this flag. Compiling without it leaves stderr empty. When you also enable `ARNIE_ARC_STATS`, the list report comes first. If you embed the C by redefining `main`, your caller can read `list_copied_bytes` and `list_capacity_changes` directly without an automatic list report.

## Call a concrete method

```sh
build/arnie run examples/concrete.arn
build/arnie ir examples/concrete.arn
```

The program prints 1 and 3. `Printer.show(c)` selects the implementation for Counter. Each call to `next()` returns a new Counter, so `c.next().next()` increments the count twice and leaves `c` unchanged. The final call uses `after.show()`. Both calls to show resolve to the same function. The IR lists the concrete receiver before other arguments.

The compiler evaluates the receiver once, then evaluates arguments from left to right. A method can read `self` and cannot reassign it. If two interfaces provide the same method for a type, name the interface to select one. The independent compiler supports direct calls on records and enums. Run `build/arnie run examples/selection.arn` to see how `First.pick(pair)` and `Last.pick(pair)` select two methods with the same name. Their results add to 42.

## Call a method through an interface

Declare the operations with TRUST ME. Use YOU ARE JOHN CONNOR to supply each operation for a concrete type. The compiler checks the parameter types in order, result and DO IT marker. Parameter names may differ. Inside a method, self is the immutable receiver. A method may ignore it.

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
    STAY HERE SAMPLE_METER = METER(VALUE = 40)
    TALK TO THE HAND SAMPLE_METER.READ(2)
    TALK TO THE HAND READER.READ(SAMPLE_METER, 2)
    TALK TO THE HAND MEASURE(SAMPLE_METER)
```

All three lines print 42. The first call picks the method by receiver type. The second names Reader explicitly, which also resolves ambiguity if two interfaces define read. Both compile to a direct call. The third passes a Meter into a function that accepts any explicit Reader implementation.

Run the example and inspect its verified instructions.

```sh
build/arnie run examples/interfaces.arn
build/arnie ir-opt examples/interfaces.arn
build/arnie emit-ir examples/interfaces.arn >build/reader.c
cc -std=c17 -DARNIE_ARC_STATS build/reader.c -o build/reader
build/reader
```

Look for `pack` before the call to `measure`. It stores the Meter and a tag identifying its implementation. Inside `measure`, `dispatch` reads that tag to select the correct method. The compiler evaluates the receiver once. A copied interface value keeps any strings in the selected receiver alive.

You can also use `build` with the usual cache and job options. Use `emit-c` or `emit-ir` for standalone C. The restricted `scanner-ir` command and the legacy case runners still reject interface parameters and results.

## Test and benchmark an interface

In `examples/INTERFACE_CASES/meter.arn`, each call to `MEASURE` passes a concrete meter as a reader. The test checks the offset, the benchmark returns the same answer as its checksum and the entry prints it.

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

COME OVER AND FIND OUT "read offset"
    NO FEAR MEASURE(METER(VALUE = 40)) == 42

LET'S KICK SOME ICE "measure"
    TAKE IT BACK MEASURE(METER(VALUE = 40))

IT'S SHOWTIME
    TALK TO THE HAND MEASURE(METER(VALUE = 40))
```

```sh
build/arnie test examples/INTERFACE_CASES/meter.arn
build/arnie bench examples/INTERFACE_CASES/meter.arn --json
build/arnie run examples/INTERFACE_CASES/meter.arn
```

Look for `PASS read offset`, checksum 42 and a single line containing 42 respectively. The runners skip the entry. Try `test-ir` and `bench-ir` for the explicit forms. Both verify the interface calls before executing any case.

## Compare native programs

Save this as `examples/nativepair.arn` or use the supplied file.

```text
TRUST ME PRICE
    LEARN IT WELL TOTAL() int

WHAT'S IN THIS ORDER
    UNITS: int
    COST: int

YOU ARE JOHN CONNOR PRICE for ORDER
    LEARN IT WELL TOTAL() int
        TAKE IT BACK self.UNITS * self.COST

IT'S SHOWTIME
    STAY HERE BASKET = ORDER(UNITS = 6, COST = 7)
    TALK TO THE HAND PRICE.TOTAL(BASKET)
```

Run `make build/independent build/mixed` and then `python3 tests/parity.py`. Each compiler pair must agree on the C it produces. Across emitters the test compiles both translations and compares status, standard output and errors. Both programs print `42`. Try `build/arnie emit-c examples/interfaces.arn > build/interfaces.c` to inspect dispatch through a parameter. Compile with `cc -std=c17 build/interfaces.c -o build/interfaces` and run `build/interfaces` for three lines of `42`.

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

Use `ioRead(path)` just like `ioArgument(0)`. Bind the bytes and error together, then check the error against NO CHANCE before using the bytes. Inside the success branch, `STAY HERE failure = ioWrite(destination, data)` creates or replaces a file. Check failure before reporting success. Use `ioStderr(bytes.encode("copy failed"))` for diagnostics and `ioStatus(1)` to request failure at normal exit. These calls require DO IT inside functions.

The [copy regression](https://github.com/kludw/arnie/blob/main/tests/milestones/0.13.0.sh) runs a complete utility with temporary files. Native arguments exclude the executable name. Run supplies no arguments unless you append `--` followed by the arguments. Whole-file reads need memory for the entire result. Writes truncate immediately and may leave partial output. There is no filesystem sandbox.

## Count the bytes read

Run `build/arnie run examples/FILE_SIZE/size.arn -- VERSION` to count the bytes in the version file, including its final newline. With no argument the program prints a hint.

```text
IT'S SHOWTIME
    STAY HERE PATH, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE DATA, FAILURE = ioRead(PATH)
        WHAT IF THIS IS A DREAM FAILURE == NO CHANCE
            TALK TO THE HAND bytes.length(DATA)
        I GUESS NOT
            TALK TO THE HAND "Read failed"
            ioStatus(1)
    I GUESS NOT
        TALK TO THE HAND "Pass a file path"
```

The reader uses the size of a regular file to plan its first allocation. It still reads until EOF, so the count reflects the bytes actually read. Use streaming when the input may be larger than available memory.

## Streaming a file

Build `./build/arnie build examples/stream.arn -o build/stream`. Run `./build/stream README.md build/readme-copy` and compare with `cmp README.md build/readme-copy`. Choose a separate destination you can overwrite. Opening the writer truncates it immediately, even if it names the input through a link.

For a positive request, keep writing every nonempty chunk, including a short final one. A successful write can leave bytes buffered. Check both closes before returning success. Early error returns release open streams automatically. Returning from a callee leaves the caller’s streams open. When a recursive call reuses a frame, the current invocation closes its own streams before restarting.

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

The first explanation reports two misses. The executable prints 12. The second explanation reports hits for root and maths. The entry uses the maths directory below.

```arnie
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.TWICE(6)
```

Change the addition in examples/maths/add.arn to multiplication. Only maths should miss, and rebuilding with --cache prints 36 when you run the new program. Restore the addition afterward. Use --rebuild to ignore existing entries and refresh the current graph. Omit both options for a clean build. You can remove the dedicated cache directory between builds to reclaim space. There is no automatic eviction.

To see a partial hit without editing the project, try a different entry that uses the same maths functions.

```sh
build/arnie build examples/cached.arn -o build/demo --rebuild build/demo-cache
build/arnie explain examples/warm.arn --cache build/demo-cache
build/arnie build examples/warm.arn -o build/demo --cache build/demo-cache
build/demo
build/arnie explain examples/warm.arn --cache build/demo-cache
```

With a fresh directory the first explanation reports `miss root` and `hit maths`. The program prints 24. Both modules now hit. The independent compiler rechecks every body and verifies its IR before reusing generated C. The compatibility compiler can also skip body checking. Both regenerate the shared preamble and invoke the native compiler. For small projects the extra cache work can make builds slower. The explain command reads declarations and entries without populating the cache or type-checking changed bodies.

## Build manifests

The entry in examples/manifest.arn depends on both source files in examples/maths.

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

You can also record a parallel build and verify it with a warm cache.

```sh
build/arnie build examples/artifacts.arn -o build/demo --rebuild build/artifact-cache --jobs 2 --manifest > build/demo.json
build/arnie build examples/artifacts.arn -o build/demo --cache build/artifact-cache --jobs 2 --verify-manifest build/demo.json
build/demo
```

The program prints 42. The report covers the complete C passed to the native compiler, including any bodies read from cache. Put the reporting option last. A path immediately after `-o`, `--cache` or `--rebuild` can itself be named `--manifest`. If you include `--stats` after the job count, the compiler sends statistics to stderr separately from the manifest.

Keep the original JSON bytes. Redirect stdout to a separate file, away from sources and the executable. These options require Python 3 and a cc supporting --version and -dumpmachine. Use the same toolchain and executable name when comparing builds. Native linkers can introduce differences even when all source hashes match.

## Parallel builds

Save this entry beside the examples/maths directory as examples/parallel.arn.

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

Try a worker limit above the number of modules, then reuse the completed cache.

```sh
build/arnie build examples/workers.arn -o build/demo --rebuild build/worker-cache --jobs 4 --stats
build/arnie build examples/workers.arn -o build/demo --cache build/worker-cache --jobs 4 --stats
build/demo
```

The first build reports `{"peak_jobs":2}` for the entry and maths. Both modules hit on the second build, so it reports `{"peak_jobs":0}`. The executable prints 42. The independent compiler still verifies the graph and writes shared declarations on a warm build. Use serial mode to avoid repeated checks when the project is expensive to verify.

## Modules and imports

Run this example from the repository root.

```sh
./build/arnie check examples/maths
./build/arnie build examples/modules.arn -o build/modules
./build/modules
```

The program prints 42. [The entry file](https://github.com/kludw/arnie/blob/main/examples/modules.arn) imports the maths directory and calls its public function.

```arnie
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.TWICE(21)
```

In examples/maths/double.arn the comment documents the exported function. Its helper lives in examples/maths/add.arn. Removing TURN IT ON makes twice private. Calling maths.plus from the entry fails because plus belongs to the library.

```arnie
## Double an integer using checked addition.
TURN IT ON LEARN IT WELL TWICE(N: int) int
    TAKE IT BACK PLUS(N, N)
```

Pass a directory to check, build, run or emit-c to include all its regular .arn files. Pass a single entry file to keep unrelated programs in its directory out of the build. Put imports first in each file. For a nested directory like tools/maths use `I HAVE DETAILED FILES tools.maths` and refer to `maths.twice`. Paths always start in the root directory of the build.

## Inspect source tokens

Save this as examples/tokens.arn or use the included file.

```text
IT'S SHOWTIME
    # Count UTF-8 bytes
    STAY HERE WORD = "café"
    TALK TO THE HAND bytes.length(bytes.encode(WORD))
```

Run `build/arnie run examples/tokens.arn` to print 5. Then try `build/arnie tokens examples/tokens.arn`. The first row, `KEYWORD 0 13`, covers the whole entry phrase. Slice the original bytes from offset 0 up to but excluding 13 to recover the spelling. The comment gets its own row. Look for a seven-byte STRING span including both quotes and the two bytes of é.

The token rows show half-open byte ranges. The scanner keeps both offsets even when they exceed its compact representation. To check a UTF-8 range and verify the file survives streaming, run these commands from the project root after `make`. The example writes to `build/replayed-tokens.arn`.

```sh
build/arnie tokens examples/tokens.arn | grep '^STRING 59 66$'
build/arnie run examples/stream.arn -- examples/tokens.arn build/replayed-tokens.arn
cmp examples/tokens.arn build/replayed-tokens.arn
```

The first command prints `STRING 59 66`. The copy and comparison finish silently.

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

Save a copy and remove the colons after x and y. Run `build/arnie parse` on that copy. Each diagnostic points to the first int after a missing colon. The parser skips each damaged function’s body and resumes at the next declaration.

Parse works on one file at a time. It keeps the source and significant tokens in memory. The scanner limits still apply. The parser allows 128 nested suites and 256 recursive expression steps. Strings include their interpolation as one leaf. Lambda expressions, function types and sets are outside the current parser profile. A syntax error can leave partial rows as parsing resumes on later lines. Parsing stops at 16 syntax diagnostics per file. Check the exit status before using a tree. Use `check` to resolve imports and validate types and names.

## Follow a name to its definition

Run `build/arnie resolve examples/resolution.arn`. The row `ref 0:44 step 0:71` connects the call inside answer to step in the same file. The recursive call at byte 179 points to the same definition. Run the program with `build/arnie run examples/resolution.arn` to print Answer 42.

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

Try `build/arnie resolve examples/modules.arn` to see a call cross files. Read each file row to map its number to a path. File numbers and byte offsets start at zero. A local becomes visible after its initializer. Moving the print outside the branch in the first example makes message unknown. The command can print partial rows before an error, so always check its exit status.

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

Run `build/arnie typecheck examples/checked.arn`. Success is silent. Run `build/arnie run examples/checked.arn` to print 42. Move the print one indentation level left and run typecheck again. The print now also runs on the error path, so E010 points at answer. Compare the code, start and end with `build/arnie check examples/checked.arn --json`.

The comparison pass reads a single file and checks scalar functions and simple enum matches. Expression analysis stops after 128 recursive steps. Use the bootstrap check for all build decisions. Some valid programs are rejected and some invalid ones can pass. See [comparison limits](./spec.html#comparison-check).

## Current limits

Resolve retains source and tokens for up to 128 files and inherits parser depth limits. It reports the first name error. It shows inferred locals as `inferred` and omits member dispatch, implicit receivers and built-in definitions. It does not validate arity, type compatibility or control flow. Use `check` before building.

Choose 1 through 32 jobs. Each independent worker reads and verifies the project and uses two temporary files. Each compatibility worker has its own 64 MiB declaration budget. Total memory and disk use can grow with concurrency. The reported peak counts jobs launched before collection, including jobs already finished while waiting for earlier ones.

A build opens at most 128 source files. Keep imported paths lowercase and unique by final component. Imports have no aliases or re-exports. Format one file at a time. Files with only declarations validate alongside their siblings. Entry, test and benchmark files validate individually with their explicit imports. Standalone formatting of a library with its own imports requires those directories to be reachable relative to that file.


Request 0 through 65,536 bytes per read. A zero request consumes nothing. Keep only the current chunk to bound memory. Integer handles expire on explicit close or return from the opening function, including a tail call. Loop iterations share that lifetime, so close each file within the loop. Automatic cleanup cannot report close failures. Host file descriptor limits apply.

Interfaces accept records and enums as receivers. Use interface values in locals, parameters and results. Record fields, optional wrappers and collections require concrete types. Methods return one value or void. For a void call use a receiver name or a qualified call. An interface value reserves space for its largest implementation in the file, so large receivers can increase stack use.


In ordinary builds and public IR, map keys must be strings. Values must share one scalar or record type. Maps cannot be compared, printed directly, directly nested or used as optional types. Replacement and shared updates copy all entries. Deleting a present key rebuilds the remaining entries. Repeated deletions can be expensive. Length is bounded by signed int and available storage.

Lists hold one scalar, record or enum type. Nested lists, optional elements, whole-list comparison, direct list printing and user generics are unsupported. Slices copy. Appending to a shared buffer or shorter prefix copies the visible elements each time, even with spare capacity. A retained prefix can keep later elements alive until its buffer is released. ARC counters cover contained strings and bytes, excluding the list buffer. Length is limited by signed int and available storage.

Float literals require digits on both sides of the decimal point and have no exponent syntax. Formatted output can contain exponents. Only integers support remainder.

Slices copy their bytes. Code-point counts and decoding scan the input. No normalisation or grapheme segmentation is applied. Raw zeros are allowed in values and forbidden in source files.

ARC reporting covers heap strings and bytes on normal entry completion. Traps bypass the report. Instrumented headers take extra space and byte totals depend on the host.

Keep interpolation on one line. Test and benchmark titles accept only literal text and escapes. The formatter preserves literal bytes and normalises spacing inside interpolation expressions. Many parts increase native stack use.

Every concatenation copies both inputs. Repeatedly appending to a growing string can take quadratic time. Heap allocation failure or a size overflow terminates the program. Strings expose no pointers or manual memory management.

Tests run serially with no timeout. Processes share the host filesystem and available temporary storage limits captured output. Tests and benchmarks share the declaration budget. Benchmarks also run serially without a timeout. Batch sizes are fixed. The native optimizer can simplify constant work and tiny samples can round to zero.

Optionals cannot nest or appear in enum payloads. Check a named value directly. A saved boolean does not prove presence. Recheck mutable values inside loops and after leaving them.

Optional diagnostics identify one continuing path. A loop can invalidate a check even if its body never executes. The bootstrap checker stops at the first error. Some parser errors mark a zero-width position. Suggestions are text for readers and cannot be applied as patches.

Write one statement per line, four spaces per level, with ASCII local, field and type names of at most 63 bytes. The bootstrap limits a physical line to 65,536 bytes including its newline and expression and block nesting to 128 levels. Functions, enums, variants, payload types, records, fields, parameters and locals grow within a shared 64 MiB budget that includes indexes, spare capacity, call graph data, argument slots, result lists, binding targets, producing call spans, optional flow facts and coverage tables for active matches. If E008 reports `declaration storage exhausted`, reduce the number of declarations or keep fewer locals active at once. Layout calculations reject sizes beyond the host size_t range with E008. Host C tools can impose additional limits on native builds. It does not yet implement multiline expressions or all planned pedantic checks.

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
build/arnie context examples/modules.arn --module maths --name plus
build/arnie context examples/modules.arn --bytes 64
```

The program prints 42. Describe lists nextNumber with an int parameter and result. The third command finds the private plus helper. The last returns an empty array with truncated set to true. Increase the budget before treating an empty result as evidence that a declaration is absent.

## Filter a declaration report

```sh
build/arnie run examples/inventory.arn
build/arnie describe examples/inventory.arn
build/arnie context examples/inventory.arn --module . --name Counter --bytes 256
build/arnie context examples/inventory.arn --name Counter --bytes 128
```

The program prints 42. Only the function `initial` is public. With a 256-byte budget the root-module query shows the private record `Counter` and its `current` field. At 128 bytes the record no longer fits. Check `truncated` before concluding that a name is missing. Each command checks the current project, including private function bodies.

## Compare the two checkers

The call case in examples/conformance.arn prints 42.

```text
LEARN IT WELL TWICE(N: int) int
    TAKE IT BACK N * 2

IT'S SHOWTIME
    TALK TO THE HAND TWICE(21)
```

Run `build/arnie conformance > build/report.json` with Python 3 and cc available. Inspect the report even if the command exits 1. Each difference lists the reference value first, then the candidate, with the complete source and any generator seed. Keep the JSON to replay a failure. Save the decoded source as a .arn file and rerun the reported phase. For a check difference compare `build/arnie check FILE --json` with `build/arnie typecheck FILE`.

To compare another build, pass its executable as the last argument. It must implement typecheck, fmt and run. By default this compares the project checker with the single-file type checker in the same executable. The formatter and native backend are shared in that comparison. Agreement on these eleven single-file cases does not establish full language coverage.

## Return a string from a temporary record

The caller creates a shelf for one call. The function can read its titles while the caller keeps the shelf alive. Returning the title keeps the string alive even after the temporary shelf is gone.

```text
WHAT'S IN THIS SHELF
    TITLES: [string]

LEARN IT WELL FIRST_TITLE(SOURCE_SHELF: SHELF) string
    TAKE IT BACK SOURCE_SHELF.TITLES[0]

IT'S SHOWTIME
    STAY HERE NAME = FIRST_TITLE(SHELF(TITLES = [string.concat("North", " Star")]))
    TALK TO THE HAND NAME
```

Run `build/arnie run examples/borrow.arn` to print `North Star`. To check the string lifetime, compile the generated C with reference counters enabled.

```sh
build/arnie emit-c examples/borrow.arn > build/borrow.c
cc -std=c17 -DARNIE_ARC_STATS build/borrow.c -o build/borrow
build/borrow
```

The report shows one string allocation and zero live strings at exit. Counting retains and releases lets you compare two builds that print the same result.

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

From the repository root, run this example with the existing maths directory beside [graph.arn](https://github.com/kludw/arnie/blob/main/examples/graph.arn).

```sh
make
build/arnie ir examples/graph.arn
build/arnie emit-ir examples/graph.arn > build/graph.c
cc -std=c17 build/graph.c -o build/graph
build/graph
```

The program prints 22. The root function `twice` calls `maths.twice`, which can use the private `maths.plus` in another file of the same module. Look for `source 2:70:75 maths` just before the imported function. Those bytes spell `twice` in the third file listed by `build/arnie resolve examples/graph.arn`.

Pass a directory to include every .arn file directly inside it as the root module. The graph can include up to 128 files. All reachable bodies must fit the IR subset, even when the program never calls them.

## Check module boundaries

```sh
build/arnie check examples/terms.arn --json
build/arnie run examples/terms.arn
```

The checker reports an empty error array. The program prints 42. The call to `maths.twice` returns 20, and multiplication takes precedence over addition. The helper `maths.plus` belongs to the same library but is private. If an importer calls it directly, the checker reports E007 at the end of the helper name. An unknown imported function produces E019. Duplicate functions produce E009 and identify the first declaration in the related locations. For an error inside an imported module, both `check` and `check-arnie` print the module name and zero-based byte position after the file, line and column.

Ordinary builds, runs and C emission process flat arithmetic chains from left to right within each precedence level. Nested expressions still have a depth limit. The explicit `emit-ir` command also retains its 128-level recursive lowering limit for a long chain.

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

The default driver uses the Arnie project checker and verified IR emitter. Build and run require cc on PATH. Run uses a private directory under /tmp and removes the executable and directory after the child stops. Interrupting the driver itself can leave files behind.

## Compare two compilers

Save this as examples/parity.arn or use the supplied file.

```text
IT'S SHOWTIME
    STAY HERE TOTAL = 6 * 7
    TALK TO THE HAND "Answer: {TOTAL}"  # Keep this comment.
```

Run `build/arnie run examples/parity.arn` to print Answer: 42. Remove the spaces around the multiplication sign and try `build/arnie fmt examples/parity.arn --stdout`. The preview restores the spacing and preserves the comment.

Run `make fallback` and then `build/arnie parity build/bootstrap examples/parity.arn src/scanner.arn`. Expect two generated C differences and exit status 1. Repeat with `build/arnie` as the reference to check the same compiler against itself. That comparison should return 0. Supply a trusted reference executable and regular source files. The comparison uses Python 3, leaves the files alone and checks both successful and rejected inputs. It compares generated C, diagnostics and formatting. Use the test suite for native execution and commands that write files. To preview the compiler's own private driver use `build/arnie fmt-driver src/driver.arn`.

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

To include imported files and measure the private driver separately, run the following commands.

```sh
build/arnie emit-c examples/phase.arn --profile > build/phase.c
cc -std=c17 build/phase.c -o build/phase
build/phase
build/arnie emit-c src/scanner.arn --profile > build/scanner-profile.c
build/arnie driver-c src/driver.arn --profile > build/driver-profile.c
cmp seed/scanner.c build/scanner-profile.c
cmp seed/driver.c build/driver-profile.c
```

The first report covers three files including both maths sources. The program prints 42. The scanner report includes its imported SYNTAX files. The private driver has a single source file. Both commands write the profile to standard error. The two comparisons verify that profiling preserves every byte of generated C. Collection ends after declaration checks. The bodies phase includes checking, lowering, verification and C emission. Each phase counts successful generated-runtime allocation requests and their full requested capacities. The total requested bytes can exceed peak memory because storage is reused and released. Each RSS value is a high-water mark for the same worker, so do not add the two values.

Use `--profile` alone as the final option. A source error produces the usual diagnostic without a profile. The separate `make self-profile` comparison requires identical C output from the frozen bootstrap and still fails at that comparison.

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

This prints 42. Host calls require an effectful context. Inside a function, add `DO IT` before `LEARN IT WELL`. The command covers one scalar file. For the full compiler driver, `driver-c` reports human-readable file, line and column errors. Use `driver-project-ir` for compact body diagnostics. Both use the same private host declarations. Ordinary application code cannot invoke undeclared driver helpers.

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

Expect two passing tests and a benchmark checksum of 499500. The default compiler runs `test` and `bench` through these same verified paths. Each command selects matching cases in the root module. The entry and cases in imported modules are skipped. A validation error goes to stderr before any case report. For bounded reads, compile `examples/stream.arn` with the same two compilation steps and pass distinct input and output paths to the executable.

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
    STAY HERE STATUS_FLAG = FLAG(ACTIVE = NEGATIVE)
    TALK TO THE HAND !STATUS_FLAG.ACTIVE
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

For the full rehearsal, run `make independent-check` with the 0.23.14 commit in local Git history. The frozen compilers must agree on the stage 1 inputs. Every rebuilt compiler must reproduce both current seeds. Run `PYTHONPATH=. python3 -B tests/fixedpoint_transition.py` to repeat the rehearsal and execute the interface example with each compiler, including the offline link. Keep roots.c, independent.c and src/native.h together to repeat just the C link offline. Regenerating C also needs the compiler's Arnie source tree. See [what the comparison covers](./architecture.html#independent-fixed-point).
