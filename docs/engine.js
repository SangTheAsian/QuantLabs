/* Deterministic educational finance calculations; no broker connection. */
(function(root,factory){const api=factory();if(typeof module==='object')module.exports=api;else root.QuantEngine=api})(typeof globalThis!=='undefined'?globalThis:this,()=>{
"use strict";
const sums=a=>a.reduce((x,y)=>x+y,0), avg=a=>sums(a)/a.length;
const fee=.001;
function parseCSV(text){
 const lines=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/).filter(x=>x.trim());
 const split=s=>s.match(/("(?:[^"]|"")*"|[^,]*)(,|$)/g).filter((x,i,a)=>x!==''||i<a.length-1).map(x=>x.replace(/,$/,'').trim().replace(/^"|"$/g,'').replace(/""/g,'"'));
 if(lines.length<3)throw Error("Include a header and at least two complete price rows.");
 const header=split(lines[0]),symbols=header.slice(1).map(x=>x.toUpperCase());
 if(!/^date$/i.test(header[0])||symbols.length<2||symbols.length>12||new Set(symbols).size!==symbols.length||symbols.some(x=>!(/^[A-Z0-9._-]{1,18}$/).test(x)))throw Error("Use Date followed by 2–12 unique ticker columns.");
 let rows=lines.slice(1).map((line,i)=>{const a=split(line),d=a[0],date=/^\d{4}-\d{2}$/.test(d)?d+'-01':d;
 if(a.length!==header.length||!/^\d{4}-\d{2}-\d{2}$/.test(date)||!Number.isFinite(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date)throw Error('Invalid date or column count on row '+(i+2));
 const p=a.slice(1).map(x=>Number(x));if(p.some(x=>!Number.isFinite(x)||x<=0))throw Error('Missing/nonpositive price on row '+(i+2));return{date,prices:p};}).sort((a,b)=>a.date.localeCompare(b.date));
 if(rows.length>20000||new Set(rows.map(r=>r.date)).size!==rows.length)throw Error("Use up to 20,000 rows and unique dates.");
 return{symbols,rows,monthly:lines.slice(1).every(x=>/^"?\d{4}-\d{2}(?:,|")/.test(x))};
}
function newReplay(data,start,cash){if(!Number.isInteger(start)||start<0||start>=data.rows.length-1||!Number.isFinite(cash)||cash<=0)throw Error('Invalid starting point or cash');return{start,i:start,initial:cash,cash,units:data.symbols.map(()=>0),trades:[],history:[{i:start,value:cash}]};}
function value(data,r){return r.cash+sums(r.units.map((q,j)=>q*data.rows[r.i].prices[j]));}
function trade(data,r,j,side,amount){if(!Number.isInteger(j)||j<0||j>=r.units.length||!['buy','sell'].includes(side)||!Number.isFinite(amount)||amount<=0)throw Error('Enter a positive trade amount.');
 const p=data.rows[r.i].prices[j],q=amount/p,charge=amount*fee;
 if(side==='buy'&&amount+charge>r.cash+1e-7)throw Error('Not enough cash including 0.1% fee.');
 if(side==='sell'&&q>r.units[j]+1e-10)throw Error('Not enough units to sell.');
 r.cash+=side==='buy'?-amount-charge:amount-charge;r.units[j]+=side==='buy'?q:-q;r.units[j]=Math.max(0,r.units[j]);r.trades.push({date:data.rows[r.i].date,asset:data.symbols[j],side,amount,price:p,fee:charge});r.history[r.history.length-1].value=value(data,r);return r;}
function advance(data,r,n=1){if(!Number.isInteger(n)||n<1)throw Error('Invalid step');while(n--&&r.i<data.rows.length-1){r.i++;r.history.push({i:r.i,value:value(data,r)});}return r;}
function returns(data,from,to,indices){const out=[];for(let i=from+1;i<=to;i++)out.push(indices.map(j=>data.rows[i].prices[j]/data.rows[i-1].prices[j]-1));return out;}
function stats(rets,frequency){const n=rets.length,m=rets[0]?.length;if(n<2||!m)throw Error('Not enough observations');const means=Array.from({length:m},(_,j)=>avg(rets.map(r=>r[j]))*frequency);const raw=means.map(v=>v/frequency);const cov=raw.map((v,j)=>raw.map((w,k)=>sums(rets.map(r=>(r[j]-v)*(r[k]-w)))/(n-1)*frequency));return{means,cov,frequency,n};}
function metrics(weights,s,rf=0){const ret=sums(weights.map((w,j)=>w*s.means[j]));const variance=sums(weights.map((w,j)=>w*sums(weights.map((v,k)=>v*s.cov[j][k]))));const vol=Math.sqrt(Math.max(0,variance));return{ret,vol,sharpe:vol>1e-12?(ret-rf)/vol:null,weights:[...weights]};}
function optimize(s,rf=0,count=3500){const m=s.means.length,points=[],equal=metrics(Array(m).fill(1/m),s,rf);let seed=918273;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed+1)/4294967297;};
 const add=w=>points.push(metrics(w,s,rf));add(equal.weights);for(let i=0;i<m;i++)add(Array.from({length:m},(_,j)=>i===j?1:0));
 if(m===2){for(let i=0;i<=1000;i++)add([i/1000,1-i/1000]);}
 else for(let i=0;i<count;i++){const w=Array.from({length:m},()=>-Math.log(rand()));const total=sums(w);add(w.map(x=>x/total));}
 const min=points.reduce((a,b)=>b.vol<a.vol?b:a);const valid=points.filter(p=>p.sharpe!==null),max=valid.length?valid.reduce((a,b)=>b.sharpe>a.sharpe?b:a):equal;
 return{points,equal,min,max};}
function correlation(s){return s.cov.map((row,i)=>row.map((v,j)=>{const den=Math.sqrt(s.cov[i][i]*s.cov[j][j]);return den>0?v/den:null;}));}
return{parseCSV,newReplay,trade,advance,value,returns,stats,metrics,optimize,correlation,fee};
});
