import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {performance} from 'node:perf_hooks';
import os from 'node:os';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
const jobs = [
  ['parse','1.5 hours','', '5400000'],
  ['compare','1.4.0-rc.11','1.4.0-rc.2','1'],
  ['satisfies','1.4.0','>=1.0.0 <2.0.0','true'],
  ['escape','total (USD) + tax?','', 'total \\(USD\\) \\+ tax\\?']
];
const results=[];
for(const [op,a,b,answer] of jobs){
  assert.equal(execFileSync("../build/demo",[op,a,b],{encoding:"utf8"}),answer+"\n");
  for(const repetitions of [1,100000,1000000]){
    const samples={arnie:[],node:[]};
    for(let i=0;i<10;i++){
      for(const engine of (i%2?['node','arnie']:['arnie','node'])){
        const args=[op,a,b,String(repetitions)];
        const start=performance.now();
        const out=engine==='node'
          ?execFileSync(process.execPath,['reference.mjs',...args])
          :execFileSync('../build/demo',args);
        const ms=performance.now()-start;
        assert.equal(out.toString(),String(answer.length*repetitions)+'\n');
        if(i)samples[engine].push(ms);
      }
    }
    results.push({op,a,b,answer,repetitions,samples});
  }
}
const get=(bin,...args)=>execFileSync(bin,args,{encoding:'utf8'}).trim();
console.log(JSON.stringify({cpu:os.cpus()[0].model,arch:os.arch(),system:get('sw_vers','-productVersion'),
  node:process.version,cc:get('cc','--version').split('\n')[0],
  source:get('git','rev-parse','HEAD'),compiler:createHash('sha256').update(readFileSync('../build/arnie')).digest('hex'),results},null,2));
