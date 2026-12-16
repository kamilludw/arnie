#!/bin/sh
set -eu
a="$PWD/build/arnie"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cat > ok.arn <<'ARN'
WHAT THE HELL ARE YOU Signal
    Ready(int)

LEARN IT WELL missing() string?
    TAKE IT BACK NO CHANCE

DO IT LEARN IT WELL nextSignal() Signal?
    TALK TO THE HAND "once"
    TAKE IT BACK Signal.Ready(42)

IT'S SHOWTIME
    STAY HERE s:string ?=""
    WHAT IF THIS IS A DREAM NO CHANCE == s
        TALK TO THE HAND "absent"
    I GUESS NOT
        TALK TO THE HAND s
    STAY HERE b:bool?=NEGATIVE
    WHAT IF THIS IS A DREAM b != NO CHANCE
        TALK TO THE HAND b
    TALK TO THE HAND missing() == NO CHANCE
    STAY HERE signal = nextSignal()
    WHAT IF THIS IS A DREAM signal != NO CHANCE
        HOW DO I LOOK signal
            Ready(value)
                TALK TO THE HAND value
    LIQUID METAL n: int? = NO CHANCE
    n = -9223372036854775808
    WHAT IF THIS IS A DREAM n != NO CHANCE
        TALK TO THE HAND n
ARN
"$a" fmt ok.arn --stdout > canonical.arn
grep -F 's: string? = ""' canonical.arn
"$a" fmt canonical.arn --check
"$a" run canonical.arn > actual
printf '\nNEGATIVE\nAFFIRMATIVE\nonce\n42\n-9223372036854775808\n' | cmp - actual
reject() {
    printf "IT'S SHOWTIME\n    LIQUID METAL n: int? = 1\n%b\n" "$2" > bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    grep -Fq "$1" err || { cat err; exit 1; }
}
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        TALK TO THE HAND n\n    TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        n = NO CHANCE\n        TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        WHAT IF THIS IS A DREAM AFFIRMATIVE\n            n = NO CHANCE\n        TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n == NO CHANCE\n        TALK TO THE HAND n'
reject E010 '    WHAT IF THIS IS A DREAM n\n        TALK TO THE HAND 1'
reject E010 '    STAY HERE x: bool? = n'
reject E010 '    STAY HERE x = NO CHANCE'
reject E010 '    STAY HERE x = n < NO CHANCE'
reject E017 '    STAY HERE x: int?? = 1'
reject E010 '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        REPEAT\n            TALK TO THE HAND n\n            n = NO CHANCE'
reject E010 '    STAY HERE valid = n != NO CHANCE\n    n = NO CHANCE\n    WHAT IF THIS IS A DREAM valid\n        TALK TO THE HAND n'

cat > paths.arn <<'ARN'
WHAT THE HELL ARE YOU Signal
    Ready
    Idle

IT'S SHOWTIME
    LIQUID METAL n: int? = 42
    TALK TO THE HAND n != NO CHANCE && n == 42
    TALK TO THE HAND n == NO CHANCE || n == 42
    WHAT IF THIS IS A DREAM n != NO CHANCE
        HOW DO I LOOK Signal.Ready
            Ready
                n = NO CHANCE
            Idle
                TALK TO THE HAND n
ARN
"$a" run paths.arn > actual
printf 'AFFIRMATIVE\nAFFIRMATIVE\n' | cmp - actual
echo '        TALK TO THE HAND n' >> paths.arn
if "$a" check paths.arn 2>err; then exit 1; fi
grep -Fq 'E010: check against NO CHANCE' err
grep -Fxq 'paths.arn:12:17: reassignment invalidated optional proof here' err

# A single optional surrounded by ordinary locals should need just one
# fact per split. Dense snapshots exhaust the shared 64 MiB budget.
python3 - <<'PY' > sparse.arn
print("IT'S SHOWTIME")
print("    STAY HERE opt: int? = 42")
for i in range(140000):
    print(f"    STAY HERE value{i} = 1")
    print(f"    STAY HERE _ = value{i}")
print("    WHAT IF THIS IS A DREAM opt != NO CHANCE")
for depth in range(2, 124):
    print("    "*depth+"WHAT IF THIS IS A DREAM AFFIRMATIVE")
print("    "*124+"TALK TO THE HAND opt")
PY
"$a" check sparse.arn

reject 'bad.arn:4:9: loop invalidated optional proof here' '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        REPEAT\n            TALK TO THE HAND n'
reject 'bad.arn:4:9: loop invalidated optional proof here' '    WHAT IF THIS IS A DREAM n != NO CHANCE\n        REPEAT NEGATIVE\n            ABORT MISSION\n        TALK TO THE HAND n'
cat > early.arn <<'ARN'
LEARN IT WELL choose(stop: bool) int
    LIQUID METAL n: int? = 1
    WHAT IF THIS IS A DREAM n == NO CHANCE
        TAKE IT BACK 0
    WHAT IF THIS IS A DREAM stop
        n = NO CHANCE
        TAKE IT BACK 2
    WHAT IF THIS IS A DREAM stop
        n += 1
    TAKE IT BACK n

IT'S SHOWTIME
    TALK TO THE HAND choose(NEGATIVE)
ARN
if "$a" check early.arn --json 2>err; then exit 1; fi
python3 - <<'PY'
import json
d = json.load(open("err"))
start = open("early.arn", "rb").read().index(b"n +=")
assert d["code"] == "E010" and d["line"] == 10
assert d["related"] == [dict(line=9, column=9, start=start, end=start+1)], d
PY

# A split must not copy two full source spans for every live optional.
python3 - <<'PY' > deep.arn
print("IT'S SHOWTIME")
for i in range(10000):
    print(f"    STAY HERE x{i}: int? = 1")
    print(f"    STAY HERE _ = x{i}")
for depth in range(1, 110):
    print("    "*depth+"WHAT IF THIS IS A DREAM AFFIRMATIVE")
print("    "*110+"TALK TO THE HAND 42")
PY
"$a" check deep.arn
