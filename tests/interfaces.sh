#!/bin/sh
set -eu
a=$PWD/build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
f=$tmp/test.arn
cat > "$f" <<'ARN'
LEARN IT WELL greet(item: Named) string
    TAKE IT BACK item.label()

TRUST ME Named
    LEARN IT WELL label() string

WHAT'S IN THIS User
    text: string

WHAT'S IN THIS Group
    user: User

YOU ARE JOHN CONNOR Named for User
    LEARN IT WELL label() string
        TAKE IT BACK self.text

YOU ARE JOHN CONNOR Named for Group
    LEARN IT WELL label() string
        TAKE IT BACK "{self.user.label()}!"

DO IT LEARN IT WELL makeUser() User
    TALK TO THE HAND 1
    TAKE IT BACK User(text = string.concat("a", "b"))

IT'S SHOWTIME
    TALK TO THE HAND greet(makeUser())
    TALK TO THE HAND greet(Group(user = makeUser()))
    TALK TO THE HAND Named.label(makeUser())
ARN
"$a" fmt "$f"
"$a" fmt "$f" --check
"$a" emit-c "$f" > "$tmp/check.c"
cc -std=c17 -fsanitize=address,undefined -DARNIE_ARC_STATS "$tmp/check.c" -o "$tmp/check"
"$tmp/check" > "$tmp/out" 2>"$tmp/log"
printf '1\nab\n1\nab!\n1\nab\n' | diff - "$tmp/out"
grep 'live=0 live_bytes=0' "$tmp/log"
sed 's/    LEARN IT WELL label/    DO IT LEARN IT WELL label/g' "$f" > "$tmp/bad.arn"
if "$a" check "$tmp/bad.arn" 2>"$tmp/log"; then exit 1; fi
grep -q E018 "$tmp/log"

# Interface copies own the active union member across reassignment.
cat > "$f" <<'ARN'
TRUST ME Named
    LEARN IT WELL label() string

WHAT'S IN THIS User
    text: string

YOU ARE JOHN CONNOR Named for User
    LEARN IT WELL label() string
        TAKE IT BACK self.text

LEARN IT WELL makeUser() Named
    TAKE IT BACK User(text = string.concat("a", "b"))

IT'S SHOWTIME
    LIQUID METAL first: Named = User(text = "initial")
    first = makeUser()
    STAY HERE second = first
    first = User(text = "new")
    TALK TO THE HAND second.label()
    TALK TO THE HAND first.label()
ARN
"$a" emit-c "$f" > "$tmp/owned.c"
cc -std=c17 -fsanitize=address,undefined -DARNIE_ARC_STATS "$tmp/owned.c" -o "$tmp/owned"
"$tmp/owned" > "$tmp/out" 2>"$tmp/log"
printf 'ab\nnew\n' | diff - "$tmp/out"
grep 'live=0 live_bytes=0' "$tmp/log"
for literal in '[second]' '{"a": second}'; do
    cp "$f" "$tmp/bad.arn"
    echo "    STAY HERE _ = $literal" >> "$tmp/bad.arn"
    if "$a" check "$tmp/bad.arn" 2>"$tmp/log"; then exit 1; fi
    grep -q E010 "$tmp/log"
done

cat > "$f" <<'ARN'
TRUST ME Printer
    DO IT LEARN IT WELL show() void
    LEARN IT WELL next() Counter

WHAT'S IN THIS Counter
    count: int

YOU ARE JOHN CONNOR Printer for Counter
    DO IT LEARN IT WELL show() void
        TALK TO THE HAND self.count
        TAKE IT BACK
    LEARN IT WELL next() Counter
        TAKE IT BACK Counter(count = self.count + 1)

DO IT LEARN IT WELL display(p: Printer) void
    p.show()
    TAKE IT BACK

IT'S SHOWTIME
    STAY HERE c = Counter(count = 1)
    Printer.show(c)
    display(c.next().next())
ARN
"$a" run "$f" > "$tmp/out"
printf '1\n3\n' | diff - "$tmp/out"
sed 's/self.count + 1/0/' "$f" > "$tmp/constant.arn"
"$a" run "$tmp/constant.arn" > "$tmp/out"
printf '1\n0\n' | diff - "$tmp/out"

cat > "$f" <<'ARN'
TRUST ME Left
    LEARN IT WELL pick() int

TRUST ME Right
    LEARN IT WELL pick() int

WHAT'S IN THIS Pair
    x: int
    y: int

YOU ARE JOHN CONNOR Left for Pair
    LEARN IT WELL pick() int
        TAKE IT BACK self.x

YOU ARE JOHN CONNOR Right for Pair
    LEARN IT WELL pick() int
        TAKE IT BACK self.y

IT'S SHOWTIME
    STAY HERE pair = Pair(x = 3, y = 4)
    TALK TO THE HAND Left.pick(pair)
    TALK TO THE HAND Right.pick(pair)
ARN
"$a" run "$f" > "$tmp/out"
printf '3\n4\n' | diff - "$tmp/out"
echo '    TALK TO THE HAND pair.pick()' >> "$f"
if "$a" check "$f" 2>"$tmp/log"; then exit 1; fi
grep -q 'ambiguous method' "$tmp/log"
