const [op,a,b,count]=process.argv.slice(2);
const name={compare:'semver',parse:'ms',escape:'escape-string-regexp'}[op];
const api=(await import('../build/reference/'+name+'/index.js')).default;
function apply(){
  if(op==='compare')return String(api.compare(a,b));
  return String(api(a));
}
const times=Number(count);
let sum=0;
for(let i=0;i<times;i++)sum+=apply().length;
console.log(sum);
