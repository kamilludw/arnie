import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import ms from '../build/reference/ms/index.js';
import semver from '../build/reference/semver/index.js';
import escape from '../build/reference/escape-string-regexp/index.js';
const run=(...args)=>execFileSync(process.env.ARNIE_DEMO || '../build/demo',args.map(String),{encoding:'utf8'}).replace(/\n$/,'');
let count=0;
function check(expected,...args){
  assert.equal(run(...args),String(expected ?? 'invalid'),JSON.stringify(args));
  count++;
}
for(const unit of ['','ms','msec','msecs','millisecond','milliseconds','s','sec','secs','second','seconds','m','min','mins','minute','minutes','h','hr','hrs','hour','hours','d','day','days','w','week','weeks','y','yr','yrs','year','years']){
  for(const n of ['0','1','-2','1.5','-.25','123']){
    const value=n+' '+unit.toUpperCase();
    check(ms(value),'parse',value);
  }
}
for(const v of ['1h','2 days','2.','--5m','abc',' 2d','2h ','3m4s','1.2.3','y','1.','1e3','?','1'.repeat(101)])check(ms(v),'parse',v);
for(const n of [0,1,999,1000,1499,1500,-1500,-1499,60000,90000,3600000,86400000,999999999,-999999999])
  for(const long of [true,false])check(ms(n,{long}),long?'long':'short',n);
const ordered=['1.0.0-alpha','1.0.0-alpha.1','1.0.0-alpha.beta','1.0.0-beta','1.0.0-beta.2','1.0.0-beta.11','1.0.0-rc.1','1.0.0','1.0.0+build.23','1.0.1','1.9.0','1.10.0','2.0.0','10.0.0'];
for(const a of ordered)for(const b of ordered)check(semver.compare(a,b),'compare',a,b);
for(const v of [...ordered,'v1.2.3','0.0.0','1.2.3-0','1.2.3-a-1+build.0','1.2.3-01','1.2.3+001','1.2','1..0','01.1.0','1.2.3-','1.2.3+','1.2.3-a..b','1.2.3+_','2.0.0+foo+bar','1.0.0-β','','9007199254740992.0.0','1.2.3-'+'x'.repeat(251)])check(semver.valid(v),'valid',v);
for(const s of ['','café 東京 🦋','a\nb\tc','foo/bar','[a-z]+$','\\x2d','foo - bar','-','\\ ^ $ * + ? . ( ) | { } [ ]',...Array.from({length:127},(_,i)=>String.fromCharCode(i+1))])check(escape(s),'escape',s);
for(const v of ['  1.2.3 ','\t1.0.0-rc.1\n','  v2.0.0+data','  ',' v'])check(semver.valid(v),'valid',v);
let seed=123456;
function pick(n){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed%n}
for(let i=0;i<100;i++){
  const v=()=>[pick(100),pick(100),pick(100)].join('.')+['-a.3','-beta','+canary',''][pick(4)];
  const a=v(), b=v(), n=pick(1000000000)-500000000;
  check(semver.compare(a,b),'compare',a,b);
  const bad=a.slice(0,pick(a.length))+'#'+b;
  check(semver.valid(bad),'valid',bad);
  check(ms(n,{long:true}),'long',n);
  const t=String(n)+'ms';
  check(ms(t),'parse',t);
  const input=Array.from({length:pick(40)},()=>String.fromCharCode(32+pick(95))).join('');
  check(escape(input),'escape',input);
}
const versions=[...ordered,'0.0.1','0.0.2','0.1.2','0.1.3','0.2.0','1.2.0','1.2.3','1.2.4','1.3.0','1.2.3-beta.1','2.1.0'];
const ranges=['*','^1.0.0','^0.1.2','^0.0.1','~1.2.0','1.0.0','>1.0.0','<=1.0.0','>=1.0.0 <2.0.0','<1.2.3 || >=2.0.0','>=1.0.0-beta.2 <1.0.0','~1.2.3-beta.1','1.x','1.2.*','1.2.3 - 2.0.0'];
for(const v of versions)for(const range of ranges)check(semver.satisfies(v,range),'satisfies',v,range);
import {readFileSync} from 'node:fs';
for(const [op,a,b] of JSON.parse(readFileSync(new URL('./upstream.json',import.meta.url)))){
  if(op==='compare')check(semver.compare(a,b),op,a,b);
  else check(ms(a,{long:op==='long'}),op,a);
}
console.log(count,'reference comparisons passed');
