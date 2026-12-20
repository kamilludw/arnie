#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL LINK(NAME: string, ID: int) string?
    TAKE IT BACK string.html("<a title='%s' href='/find?q=%s'>%s %d</a>", [NAME, NAME, NAME], [ID])

IT'S SHOWTIME
    STAY HERE PAGE = LINK("<&>'\" /é", -42)
    WHAT IF THIS IS A DREAM PAGE != NO CHANCE
        TALK TO THE HAND PAGE
    TALK TO THE HAND string.html("%s", [], []) == NO CHANCE
    TALK TO THE HAND string.html("%d", [], []) == NO CHANCE
    TALK TO THE HAND string.html("", ["unused"], []) == NO CHANCE
    TALK TO THE HAND string.html("<script>%s</script>", ["bad"], []) == NO CHANCE
    TALK TO THE HAND string.html("<a href='%s'>x</a>", ["javascript:x"], []) == NO CHANCE
    TALK TO THE HAND string.html("<a onclick='%s'>x</a>", ["bad"], []) == NO CHANCE
    TALK TO THE HAND string.html("%raw", ["<p>"], []) == NO CHANCE
    TALK TO THE HAND string.html("", [], []) != NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:2:25: E004: expected a built-in call' err; then
        echo 'RED: string.html rejected before escaping text, title and query'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
cc -std=c17 main.c -o main || exit 2
./main >actual || exit 2
cat >expected <<'OUT' || exit 2
<a title='&lt;&amp;&gt;&#39;&quot; /é' href='/find?q=%3C%26%3E%27%22%20%2F%C3%A9'>&lt;&amp;&gt;'" /é -42</a>
AFFIRMATIVE
AFFIRMATIVE
AFFIRMATIVE
AFFIRMATIVE
AFFIRMATIVE
AFFIRMATIVE
AFFIRMATIVE
AFFIRMATIVE
OUT
diff -u expected actual || exit 2
