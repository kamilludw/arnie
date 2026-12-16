#!/bin/sh
set -eu
a=$PWD/build/arnie
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
cat >input.arn <<'ARN'
WHAT'S IN THIS Point
    x: float

WHAT THE HELL ARE YOU Reading
    Value(float)

DO IT LEARN IT WELL mark(x: float) float
    TALK TO THE HAND x
    TAKE IT BACK x

IT'S SHOWTIME
    LIQUID METAL n = Point(x = 0.5)
    n = Point(x = n.x / 2.0)
    TALK TO THE HAND Reading.Value(n.x) == Reading.Value(0.25)
    STAY HERE f: float? = mark(1.0) + mark(2.0)
    WHAT IF THIS IS A DREAM f != NO CHANCE
        TALK TO THE HAND "{f} {f > 2.0}"
    TALK TO THE HAND string.fromFloat(-0.0)
    TALK TO THE HAND 1.0 / -0.0
    TALK TO THE HAND 0.0 / 0.0
    TALK TO THE HAND int.fromFloat(0.0 / 0.0) == NO CHANCE
    TALK TO THE HAND int.fromFloat(1.0 / 0.0) == NO CHANCE
    TALK TO THE HAND int.fromFloat(-9223372036854777856.0) == NO CHANCE
    STAY HERE minimum = int.fromFloat(-9223372036854775808.0)
    WHAT IF THIS IS A DREAM minimum != NO CHANCE
        TALK TO THE HAND minimum
    STAY HERE truncated = int.fromFloat(-2.75)
    WHAT IF THIS IS A DREAM truncated != NO CHANCE
        TALK TO THE HAND truncated
    TALK TO THE HAND 1.000000007450580596923828125 * 0.999999992549419403076171875 - 1.0
ARN
printf 'AFFIRMATIVE\n1\n2\n3 AFFIRMATIVE\n-0\n-inf\nnan\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n-9223372036854775808\n-2\n0\n' >gold
python3 - <<'PY'
with open('input.arn','a') as src, open('gold','a') as gold:
    for x in ['0.'+'0'*323+'5', '1'+'0'*308+'.0','1.00000000000000011102230246251565404236316680908203125','0.7']:
        print('    TALK TO THE HAND', x, file=src)
        print(format(float(x),'.17g'),file=gold)
    print("IT'S SHOWTIME\n    TALK TO THE HAND", '9'*310+'.0',file=open('huge.arn','w'))
PY
"$a" fmt input.arn --stdout >formatted.arn
"$a" fmt formatted.arn --check
"$a" emit-c formatted.arn >program.c
LC_ALL=fr_FR.UTF-8 "$a" emit-c formatted.arn | cmp - program.c
cc -std=c17 -O2 -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all program.c -o program
for locale in C fr_FR.UTF-8; do
    LC_ALL=$locale ./program >out
    cmp gold out
done
if "$a" check huge.arn 2>err; then exit 1; fi
grep -q 'E011:' err
for expr in '1 + 1.0' '2.0 / 2' '1.0 % 1.0' '1.0 < 1' '1 == 1.0' 'float.fromInt(1.0)' 'int.fromFloat(1)' '1.' '.5' '1.5e2'; do
    printf "IT'S SHOWTIME\n    TALK TO THE HAND %s\n" "$expr" >bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    case "$expr" in
        '1.'|'.5'|'1.5e2') grep -q 'E0' err ;;
        *) grep -q 'E010:' err ;;
    esac
done
