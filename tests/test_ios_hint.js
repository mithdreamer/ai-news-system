const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const js = fs.readFileSync("docs/assets/js/news.js", "utf8");
const start = js.indexOf("  // iPhone/iPad:");
const end = js.indexOf("  // Readable source comparisons", start);
assert(start > 0 && end > start);
const script = js.slice(start,end);
function boot({ios=true, standalone=false, dismissed=false, seen=false}={}) {
  let clock=0, id=0;
  const timers=new Map(), events=new Map();
  const el=()=>({hidden:true,open:true,events:new Map(),addEventListener(n,f){this.events.set(n,f)},setAttribute(){},focus(){document.activeElement=this},click(){this.events.get("click")?.()},contains(e){return e===close},querySelector(q){return q===".ios-hint-copy"?{}:q===".ios-hint-close"?close:summary},closest(){return menu}});
  const hint=el(), close=el(), menu=el(), summary=el(), open=el();
  const document={hidden:false,activeElement:null,querySelector(q){return q==="#ios-install-hint"?hint:open}};
  const window={scrollY:0,navigator:{standalone},matchMedia:()=>({matches:standalone}),addEventListener(n,f){events.set(n,f)}};
  const stored=new Map(dismissed?[["iosHintDismissed","1"]]:[]), session=new Map(seen?[["iosHintSeen","1"]]:[]);
  const storage=m=>({getItem:k=>m.get(k),setItem:(k,v)=>m.set(k,v)});
  const context={document,window,navigator:{userAgent:ios?"iPhone":"Android",platform:"",maxTouchPoints:0},localStorage:storage(stored),sessionStorage:storage(session),setTimeout(f,t){timers.set(++id,{f,at:clock+t});return id},clearTimeout(i){timers.delete(i)}};
  vm.runInNewContext(script,context);
  const advance=ms=>{const limit=clock+ms;while(true){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>limit)break;clock=next[1].at;timers.delete(next[0]);next[1].f()}clock=limit};
  return {hint,close,open,summary,document,window,events,advance,stored,session};
}
let b=boot();assert(b.hint.hidden);b.advance(1799);assert(b.hint.hidden);b.advance(1);assert(!b.hint.hidden);assert.equal(b.session.get("iosHintSeen"),"1");b.advance(4999);assert(!b.hint.hidden);b.advance(1);assert(b.hint.hidden);
b=boot();b.events.get("pointerdown")();b.advance(10000);assert(b.hint.hidden);
b=boot();b.advance(1800);b.window.scrollY=60;b.events.get("scroll")();assert(b.hint.hidden);
b=boot();b.open.click();assert(!b.hint.hidden);assert.equal(b.document.activeElement,b.close);b.advance(10000);assert(!b.hint.hidden);b.close.click();assert(b.hint.hidden);assert.equal(b.stored.get("iosHintDismissed"),"1");assert.equal(b.document.activeElement,b.summary);
b=boot({dismissed:true});b.advance(10000);assert(b.hint.hidden);b.open.click();assert(!b.hint.hidden);
for(const options of [{seen:true},{ios:false},{standalone:true}]){b=boot(options);b.advance(10000);assert(b.hint.hidden)}
b=boot();b.advance(1800);b.close.focus();b.hint.events.get("focusin")();b.advance(10000);assert(!b.hint.hidden);
console.log("7 install hint lifecycle scenario groups passed");
