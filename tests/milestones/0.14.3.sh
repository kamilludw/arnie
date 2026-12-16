#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
mkdir lib || exit 2
cat > main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES lib

IT'S SHOWTIME
    TALK TO THE HAND lib.answer(42)
ARN
cat > lib/api.arn <<'ARN' || exit 2
## Missing input.
TURN IT ON WHAT THE HELL ARE YOU Trouble
    Missing

DO IT LEARN IT WELL old(n: int) (int, Trouble?)
    TALK TO THE HAND n
    TAKE IT BACK n, NO CHANCE

## Return the argument.
TURN IT ON LEARN IT WELL answer(n: int) int
    TAKE IT BACK n
ARN
"$a" check main.arn || exit 2
"$a" context main.arn >out 2>err
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' err; then
    echo 'RED: context rejected a checked project instead of listing lib.answer'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s err ] || exit 2
python3 - "$a" <<'PY' || exit 2
import json, pathlib, subprocess, sys
def run(cmd, *args):
    p = subprocess.run([sys.argv[1],cmd,'main.arn',*args], capture_output=True, check=True)
    assert not p.stderr
    return p.stdout

raw = pathlib.Path('out').read_bytes()
assert raw == run('context') == run('context','--bytes',str(len(raw)))
trouble = dict(module='lib',kind='enum',name='Trouble',public=True,variants=[dict(name='Missing',payload=[])])
answer = dict(module='lib',kind='function',name='answer',public=True,effect=False,
              params=[dict(name='n',type='int')],results=['int'],error=None)
old = dict(answer,name='old',public=False,effect=True,results=['int','lib.Trouble?'],error='lib.Trouble')
assert json.loads(raw) == dict(version=1,symbols=[trouble,old,answer],truncated=False)
assert json.loads(run('describe')) == dict(version=1,symbols=[trouble,answer],truncated=False)
assert json.loads(run('context','--name','answer','--module','lib'))['symbols'] == [answer]
for args in (['--name','ans'],['--module','li']):
    assert json.loads(run('context',*args))['symbols'] == []
for n in (64,len(raw)-1):
    limited = run('context','--bytes',str(n))
    assert len(limited) <= n
    assert json.loads(limited) == dict(version=1,symbols=[] if n==64 else [trouble,old],truncated=True)
for n in ('63','-1','1a','9'*100):
    p = subprocess.run([sys.argv[1],'describe','main.arn','--bytes',n],capture_output=True)
    assert p.returncode == 2 and not p.stdout
src = pathlib.Path('lib/api.arn')
run('build','--cache','cache')
src.write_text(src.read_text().replace('old(', 'new('))
run('build','--cache','cache')
assert json.loads(run('context'))['symbols'] == [trouble,dict(old,name='new'),answer]
src.write_text(src.read_text().replace('TAKE IT BACK n,','TAKE IT BACK NEGATIVE,'))
p = subprocess.run([sys.argv[1],'context','main.arn','--name','answer'],capture_output=True)
assert p.returncode == 1 and not p.stdout and p.stderr
PY
