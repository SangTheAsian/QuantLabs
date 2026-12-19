/* QuantLabs educational model library. No external services or execution. */
(function(root,factory){const api=factory();if(typeof module==='object')module.exports=api;else root.QuantResearch=api})(typeof globalThis!=='undefined'?globalThis:this,()=>{
"use strict";
const sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
const sd=a=>{if(a.length<2)return 0;const m=mean(a);return Math.sqrt(sum(a.map(x=>(x-m)**2))/(a.length-1));};
const pdf=x=>Math.exp(-x*x/2)/Math.sqrt(2*Math.PI);
function cdf(x){if(x===0)return .5;const a=Math.abs(x),t=1/(1+.2316419*a),n=1-pdf(a)*t*(.319381530+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));return x>=0?n:1-n;}
function option(o){
 const{S,K,T,r,q,sigma,type}=o;
 if(![S,K,T,r,q,sigma].every(Number.isFinite)||S<=0||K<=0||T<=0||sigma<=0||!['call','put'].includes(type))throw Error('Enter positive spot, strike, time and volatility; use finite rates.');
 const d1=(Math.log(S/K)+(r-q+sigma*sigma/2)*T)/(sigma*Math.sqrt(T)),d2=d1-sigma*Math.sqrt(T),A=S*Math.exp(-q*T),B=K*Math.exp(-r*T),call=type==='call';
 const price=call?A*cdf(d1)-B*cdf(d2):B*cdf(-d2)-A*cdf(-d1),delta=Math.exp(-q*T)*(call?cdf(d1):cdf(d1)-1),gamma=Math.exp(-q*T)*pdf(d1)/(S*sigma*Math.sqrt(T)),vega=A*pdf(d1)*Math.sqrt(T)/100,decay=-A*pdf(d1)*sigma/(2*Math.sqrt(T)),
 theta=(call?decay-r*B*cdf(d2)+q*A*cdf(d1):decay+r*B*cdf(-d2)-q*A*cdf(-d1))/365,rho=(call?B*T*cdf(d2):-B*T*cdf(-d2))/100;
 if(![price,delta,gamma,vega,theta,rho].every(Number.isFinite))throw Error('Inputs are outside the numerical model range.');
 return{price:Math.max(0,price),delta,gamma,vega,theta,rho,d1,d2};
}
function iv(o,premium){if(!Number.isFinite(premium)||premium<=0)throw Error('Enter a positive observed premium.');const A=o.S*Math.exp(-o.q*o.T),B=o.K*Math.exp(-o.r*o.T),lo=o.type==='call'?Math.max(0,A-B):Math.max(0,B-A),hi=o.type==='call'?A:B;if(premium<=lo||premium>=hi)throw Error('Premium must fall strictly within European no-arbitrage bounds.');let a=.000001,b=5;if(option({...o,sigma:a}).price>premium||option({...o,sigma:b}).price<premium)throw Error('Implied volatility is outside the supported 0–500% interval.');for(let i=0;i<65;i++){const m=(a+b)/2;if(option({...o,sigma:m}).price<premium)a=m;else b=m;}return(a+b)/2;}
const intrinsic=(type,S,K)=>type==='call'?Math.max(S-K,0):Math.max(K-S,0);
function legsFor(strategy,o,upper){const leg=(type,K,qty)=>({type,K,qty,premium:option({...o,type,K}).price});if(strategy==='call')return[leg('call',o.K,1)];if(strategy==='put')return[leg('put',o.K,1)];if(strategy==='straddle')return[leg('call',o.K,1),leg('put',o.K,1)];if(strategy==='spread'){if(!Number.isFinite(upper)||upper<=o.K)throw Error('Upper strike must exceed the lower strike.');return[leg('call',o.K,1),leg('call',upper,-1)];}throw Error('Unknown position.');}
function payoff(legs,S){return sum(legs.map(l=>l.qty*(intrinsic(l.type,S,l.K)-l.premium)));}
function metrics(equity,frequency){const rets=equity.slice(1).map((v,i)=>v/equity[i]-1),n=rets.length;if(!n)throw Error('At least one return required.');const CAGR=(equity.at(-1)/equity[0])**(frequency/n)-1,vol=sd(rets)*Math.sqrt(frequency),sharpe=vol>1e-12?mean(rets)*frequency/vol:null;let max=equity[0],dd=0;for(const v of equity){max=Math.max(max,v);dd=Math.max(dd,1-v/max);}return{return:equity.at(-1)/equity[0]-1,CAGR,vol,sharpe,dd};}
function target(rows,i,ids,strategy,look){const n=ids.length,out=Array(n).fill(0);if(strategy==='equal')return out.map(()=>1/n);if(strategy==='hold'){out[0]=1;return out;}
 if(i-look<0)throw Error('Insufficient pre-start history for this signal.');
 if(strategy==='trend'){const id=ids[0],trail=rows.slice(i-look+1,i+1).map(r=>r.prices[id]);if(rows[i].prices[id]>mean(trail))out[0]=1;return out;}
 if(strategy==='rotation'){const perf=ids.map(id=>rows[i].prices[id]/rows[i-look].prices[id]-1);const best=perf.indexOf(Math.max(...perf));if(perf[best]>0)out[best]=1;return out;}throw Error('Unknown strategy.');}
function backtest(data,{start,end,ids,strategy,look,frequency,fee,initial=100000}){
 const rows=data.rows;if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end>=rows.length||start>=end||!Number.isInteger(look)||look<2||!Number.isFinite(fee)||fee<0||fee>.05||![12,52,252,4].includes(frequency)||!Number.isFinite(initial)||initial<=0||!Array.isArray(ids)||ids.length<1||new Set(ids).size!==ids.length||ids.some(j=>!Number.isInteger(j)||j<0||j>=data.symbols.length))throw Error('Invalid backtest settings.');
 if(['trend','rotation'].includes(strategy)&&start<look)throw Error('Start later to give the signal sufficient pre-start history.');if(!['trend','rotation','hold','equal'].includes(strategy))throw Error('Unknown strategy.');
 let cash=initial,hold=ids.map(()=>0),benchmark=initial,fees=0,exposure=0,rebalances=0,records=[],equity=[initial],bench=[initial],dates=[rows[start].date];
 for(let i=start;i<end;i++){const pre=cash+sum(hold),w=target(rows,i,ids,strategy,look),rebalance=strategy!=='hold'||i===start;let turn=0,cost=0;
 if(rebalance){const current=hold.map(x=>x/pre);turn=sum(w.map((x,j)=>Math.abs(x-current[j])));cost=pre*fee*turn;fees+=cost;const post=pre-cost;hold=w.map(x=>x*post);cash=post-sum(hold);if(turn>1e-10)rebalances++;}
 exposure+=sum(hold)/(cash+sum(hold));
 hold=hold.map((x,j)=>x*rows[i+1].prices[ids[j]]/rows[i].prices[ids[j]]);const val=cash+sum(hold);
 benchmark*=rows[i+1].prices[ids[0]]/rows[i].prices[ids[0]];equity.push(val);bench.push(benchmark);dates.push(rows[i+1].date);records.push({signal:rows[i].date,realized:rows[i+1].date,weights:hold.map((x,j)=>w[j]),turnover:turn,fee:cost,value:val,benchmark});
 }
 return{dates,equity,bench,records,fees,exposure:exposure/(end-start),rebalances,strategy:metrics(equity,frequency),benchmark:metrics(bench,frequency)};
}
function random(seed){let state=seed>>>0;return()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return(state+0.5)/4294967296;};}
function quantile(sorted,p){if(!sorted.length)throw Error('Empty distribution');const i=(sorted.length-1)*p,a=Math.floor(i),b=Math.min(sorted.length-1,a+1);return sorted[a]+(i-a)*(sorted[b]-sorted[a]);}
function simulate({initial,monthly,months,paths,seed,mode,mu=0,sigma=0,historical=[],block=1}){
 if(![initial,monthly,mu,sigma].every(Number.isFinite)||initial<=0||monthly<0||!Number.isInteger(months)||months<1||months>120||!Number.isInteger(paths)||paths<100||paths>10000||!Number.isInteger(seed)||seed<0||seed>4294967295||!['gbm','bootstrap'].includes(mode)||sigma<0||sigma>2||mu<-.95||mu>2)throw Error('Invalid risk simulation settings.');
 if(mode==='bootstrap'&&(!Number.isInteger(block)||block<1||block>12||historical.length<Math.max(12,block)||historical.some(x=>!Number.isFinite(x)||x<=-1)))throw Error('Bootstrap requires at least 12 valid returns and a permitted block length.');
 const rng=random(seed),normal=()=>Math.sqrt(-2*Math.log(rng()))*Math.cos(2*Math.PI*rng()),dist=Array.from({length:months+1},()=>new Float64Array(paths)),final=new Float64Array(paths);
 dist[0].fill(initial);for(let p=0;p<paths;p++){let v=initial,idx=0,left=0;for(let t=1;t<=months;t++){let growth;if(mode==='gbm')growth=Math.exp((mu-sigma*sigma/2)/12+sigma*normal()/Math.sqrt(12));else{if(left===0){idx=Math.floor(rng()*(historical.length-block+1));left=block;}growth=1+historical[idx++];left--;}v=v*growth+monthly;if(!Number.isFinite(v))throw Error('Simulation exceeds the numerical range.');dist[t][p]=v;}final[p]=v;}
 const fan=dist.map((row,i)=>{row.sort();return{month:i,p05:quantile(row,.05),p25:quantile(row,.25),p50:quantile(row,.5),p75:quantile(row,.75),p95:quantile(row,.95)};}),sorted=final.sort(),contributed=initial+monthly*months,cut=Math.max(1,Math.ceil(paths*.05)),tail=Array.from(sorted.slice(0,cut)),p05=quantile(sorted,.05),p50=quantile(sorted,.5),p95=quantile(sorted,.95);
 return{fan,terminal:Array.from(sorted),contributed,p05,p50,p95,probLoss:Array.from(sorted).filter(v=>v<contributed).length/paths,var95:contributed-p05,es95:contributed-mean(tail)};
}
return{pdf,cdf,option,iv,intrinsic,legsFor,payoff,metrics,target,backtest,random,quantile,simulate};
});
