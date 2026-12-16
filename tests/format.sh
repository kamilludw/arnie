#!/bin/sh
set -eu
a=./build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
file="$tmp/odd name.arn"
cat > "$file" <<'ARN'

# keep  spacing
LEARN   IT WELL add (n :int,m:int )int
  TAKE IT BACK n+m
IT'S SHOWTIME
  STAY HERE foo=add ( -2, 3)
  WHAT IF THIS IS A DREAM !(foo!=1)&&AFFIRMATIVE
    TALK TO THE HAND foo#hi
  I GUESS NOT
    TALK TO THE HAND - -3
  TALK TO THE HAND "  #  hi \"!  "


ARN
cat > "$tmp/want" <<'ARN'
# keep  spacing
LEARN IT WELL add(n: int, m: int) int
    TAKE IT BACK n + m

IT'S SHOWTIME
    STAY HERE foo = add(-2, 3)
    WHAT IF THIS IS A DREAM !(foo != 1) && AFFIRMATIVE
        TALK TO THE HAND foo  #hi
    I GUESS NOT
        TALK TO THE HAND - -3
    TALK TO THE HAND "  #  hi \"!  "
ARN
cp "$file" "$tmp/original"
if "$a" fmt --check "$file" 2>"$tmp/err"; then exit 1; fi
grep -q 'needs formatting' "$tmp/err"
"$a" fmt "$file" --stdout > "$tmp/out"
diff -u "$tmp/want" "$tmp/out"
cmp "$file" "$tmp/original"
"$a" fmt "$file"
"$a" fmt "$file" --check
"$a" fmt "$file"
cmp "$file" "$tmp/want"
"$a" run "$file" > "$tmp/result"
grep -q '^1$' "$tmp/result"
printf "IT'S SHOWTIME\r\n    TALK TO THE HAND 1" > "$file"
"$a" fmt "$file"
printf "IT'S SHOWTIME\n    TALK TO THE HAND 1\n" | cmp - "$file"
for bad in 'TALK TO THE HAND "oops' 'TALK TO THE HAND missing' 'GO ON'; do
    printf "IT'S SHOWTIME\n  %s\n" "$bad" > "$file"
    cp "$file" "$tmp/before"
    if "$a" fmt "$file" 2>"$tmp/err"; then exit 1; fi
    cmp "$file" "$tmp/before"
done
for example in examples/*.arn; do "$a" fmt --check "$example"; done
echo 'Formatter checks passed'
