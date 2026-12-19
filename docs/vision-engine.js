/* Original educational models. All rates are decimals internally. */
(function(root,factory){const api=factory();if(typeof module==='object')module.exports=api;else root.QuantVision=api})(typeof globalThis!=='undefined'?globalThis:this,()=>{
'use strict';
const sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
const sd=a=>{if(a.length<2)throw Error('At least two observations required.');const m=mean(a);return Math.sqrt(sum(a.map(x=>(x-m)**2))/(a.length-1));};
const finite=(...a)=>a.every(Number.isFinite),ensure=(condition,msg)=>{if(!condition)throw Error(msg);};
function factor(rows,weights){
 ensure(rows.length>=2&&rows.length<=2000,'Enter 2–2,000 companies.');
 ensure(weights.length===4&&weights.every(x=>finite(x)&&x>=0)&&sum(weights)>0,'Use nonnegative weights with at least one positive weight.');
 ensure(rows.every(r=>r.name&&r.values.length===4&&r.values.every(Number.isFinite)),'All company metrics must be numeric.');
 ensure(new Set(rows.map(r=>r.name)).size===rows.length,'Use unique company names.');
 const cols=weights.map((_,j)=>rows.map(r=>r.values[j])),m=cols.map(mean),s=cols.map(sd),w=weights.map(x=>x/sum(weights));
 return rows.map(r=>{const z=r.values.map((v,j)=>s[j]===0?0:(v-m[j])/s[j]*(j===3?-1:1));return {...r,z,score:sum(z.map((v,j)=>v*w[j]))};}).sort((a,b)=>b.score-a.score||a.name.localeCompare(b.name));
}
function statements(o){
 const {revenue,cost,operating,net,cfo,capex,assets,liabilities,currentAssets,currentLiabilities,previous}=o;
 ensure(Object.values(o).every(Number.isFinite)&&revenue>0&&previous>0&&assets>0&&liabilities>=0&&cost>=0&&capex>=0&&currentAssets>=0&&currentLiabilities>=0&&currentAssets<=assets&&currentLiabilities<=liabilities,'Use valid positive revenue/assets and consistent liabilities/current balances; costs and capex are positive amounts.');
 const equity=assets-liabilities,gross=revenue-cost,fcf=cfo-capex;
 return{gross,fcf,equity,growth:revenue/previous-1,grossMargin:gross/revenue,operatingMargin:operating/revenue,netMargin:net/revenue,fcfMargin:fcf/revenue,roa:net/assets,roe:equity>0?net/equity:null,debtRatio:liabilities/assets,currentRatio:currentLiabilities>0?currentAssets/currentLiabilities:null,cashConversion:net>0?cfo/net:null};
}
function dcf(o){
 const {fcf,growth,wacc,terminal,years,debt,cash,shares}=o;
 ensure(finite(fcf,growth,wacc,terminal,years,debt,cash,shares)&&fcf>=0&&growth>-1&&terminal>-1&&wacc>terminal&&wacc>0&&Number.isInteger(years)&&years>=1&&years<=20&&debt>=0&&cash>=0&&shares>0,'Use nonnegative FCF/debt/cash, positive shares and WACC greater than terminal growth; horizon 1–20 years.');
 const flows=Array.from({length:years},(_,i)=>{const year=i+1,flow=fcf*(1+growth)**year;return{year,flow,pv:flow/(1+wacc)**year};});
 const pvForecast=sum(flows.map(x=>x.pv)),terminalValue=flows.at(-1).flow*(1+terminal)/(wacc-terminal),pvTerminal=terminalValue/(1+wacc)**years,enterprise=pvForecast+pvTerminal,equity=enterprise-debt+cash;
 ensure(finite(enterprise,equity),'Assumptions exceed numerical range.');
 return{flows,enterprise,equity,perShare:equity/shares,pvForecast,pvTerminal,terminalValue,terminalShare:enterprise>0?pvTerminal/enterprise:0};
}
function bond(o){
 const{face,coupon,yieldRate,years,frequency}=o,n=years*frequency;
 ensure(finite(face,coupon,yieldRate,years,frequency)&&face>0&&coupon>=0&&yieldRate>-frequency&&[1,2,4].includes(frequency)&&Number.isInteger(n)&&n>0&&n<=400,'Use a positive face value, nonnegative coupon, valid yield, and whole payment periods (maximum 400).');
 const y=yieldRate/frequency,rows=Array.from({length:n},(_,i)=>{let t=i+1,flow=face*coupon/frequency+(t===n?face:0);return{year:t/frequency,flow,pv:flow/(1+y)**t,t};});
 const price=sum(rows.map(x=>x.pv)),mac=sum(rows.map(x=>x.year*x.pv))/price,mod=mac/(1+y),convexity=sum(rows.map(x=>x.t*(x.t+1)*x.pv))/(price*frequency**2*(1+y)**2);
 ensure(finite(price,mac,mod,convexity),'Bond assumptions exceed numerical range.');return{price,mac,mod,convexity,dv01:price*mod*.0001,rows};
}
function curve(tenors,rates,parallel,slope){
 ensure(tenors.length===rates.length&&tenors.length>=2&&tenors.every((t,i)=>t>0&&(!i||t>tenors[i-1]))&&rates.every(x=>finite(x)&&x>-1)&&finite(parallel,slope),'Invalid curve assumptions.');
 const shocked=rates.map((r,i)=>r+parallel+slope*(tenors[i]/tenors.at(-1)-tenors[0]/tenors.at(-1)));
 ensure(shocked.every(r=>r>-1),'Shocked spot yields must be above −100%.');
 const forward=(a,b,i,j)=>((1+b)**tenors[j]/(1+a)**tenors[i])**(1/(tenors[j]-tenors[i]))-1;
 const rows=tenors.map((t,i)=>({t,rate:rates[i],shocked:shocked[i],discount:100/(1+rates[i])**t,shockedDiscount:100/(1+shocked[i])**t,forward:i?forward(rates[i-1],rates[i],i-1,i):null}));
 return{rows,shocked,spread:rates.at(-1)-rates[0]};
}
function orderbook({mid,spread,depth,quantity,side,seed,levels=10}){
 ensure(finite(mid,spread,depth,quantity,seed)&&mid>0&&spread>0&&mid>spread*(levels-.5)&&Number.isInteger(depth)&&depth>=1&&Number.isInteger(quantity)&&quantity>=1&&['buy','sell'].includes(side),'Choose a positive price/spread, integral size/depth and a valid side.');
 let x=seed>>>0;const next=()=>{x=(Math.imul(1664525,x)+1013904223)>>>0;return x/4294967296;};
 let bids=[],asks=[];
 for(let i=0;i<levels;i++){bids.push({price:mid-spread*(i+.5),size:Math.max(1,Math.round(depth*(.5+next())*(1+.12*i)))});asks.push({price:mid+spread*(i+.5),size:Math.max(1,Math.round(depth*(.5+next())*(1+.12*i)))});}
 let left=quantity;const fills=[];for(const level of (side==='buy'?asks:bids)){const filled=Math.min(left,level.size);if(filled)fills.push({...level,filled});left-=filled;if(!left)break;}
 const filled=quantity-left,notional=sum(fills.map(r=>r.price*r.filled)),vwap=filled?notional/filled:null,slippage=filled?(side==='buy'?vwap-mid:mid-vwap):null;
 return{bids,asks,fills,filled,left,vwap,notional,slippage,spread};
}
function regression(y,x){
 const mx=mean(x),my=mean(y),den=sum(x.map(v=>(v-mx)**2));ensure(den>1e-14,'Regressor has insufficient variation.');
 const beta=sum(x.map((v,i)=>(v-mx)*(y[i]-my)))/den,alpha=my-beta*mx,res=y.map((v,i)=>v-alpha-beta*x[i]);
 return{beta,alpha,res};
}
function pairs(prices,lookback){
 ensure(Number.isInteger(lookback)&&lookback>=5&&prices.length>lookback&&prices.every(p=>p.length===2&&p.every(x=>finite(x)&&x>0)),'Use two positive price series and at least lookback + 1 observations.');
 const logs=prices.map(r=>r.map(Math.log)),rows=[];
 for(let i=lookback;i<logs.length;i++){const hist=logs.slice(i-lookback,i),{beta,alpha,res}=regression(hist.map(r=>r[0]),hist.map(r=>r[1])),sigma=sd(res),residual=logs[i][0]-alpha-beta*logs[i][1];ensure(sigma>1e-10,'Residual variance too low for a z-score.');rows.push({i,beta,alpha,z:residual/sigma,residual,sigma});}
 return rows;
}
function quantile(a,p){const s=[...a].sort((a,b)=>a-b),i=(s.length-1)*p,j=Math.floor(i);return s[j]+(s[Math.min(j+1,s.length-1)]-s[j])*(i-j);}
function volatility(prices,window,frequency){
 ensure(Number.isInteger(window)&&window>=5&&prices.length>window&&finite(frequency)&&frequency>0&&prices.every(x=>finite(x)&&x>0),'Choose valid positive prices, window of 5+ and sufficient observations.');
 const returns=prices.slice(1).map((p,i)=>p/prices[i]-1),rows=[];let peak=prices[0];
 for(let i=0;i<prices.length;i++){peak=Math.max(peak,prices[i]);if(i>=window){const r=returns.slice(i-window,i);rows.push({i,vol:sd(r)*Math.sqrt(frequency),drawdown:prices[i]/peak-1,mean:mean(r)*frequency});}}
 const tail=returns.slice(-window),q=quantile(tail,.05),bad=tail.filter(x=>x<=q);return{rows,annual:rows.at(-1).vol,var95:-q,es95:-mean(bad),worst:Math.min(...tail),n:tail.length};
}
function stress(weights,shocks,capital){
 ensure(weights.length===shocks.length&&weights.every(x=>finite(x)&&x>=0)&&Math.abs(sum(weights)-1)<1e-8&&shocks.every(x=>finite(x)&&x>=-1)&&finite(capital)&&capital>0,'Weights must be nonnegative and total 100%; shocks at least −100%; positive capital.');
 const contributions=weights.map((w,i)=>w*shocks[i]),change=sum(contributions);return{change,ending:capital*(1+change),pnl:capital*change,contributions};
}
function covariance(prices,frequency){
 ensure(prices.length>=6&&prices[0].length>=2&&prices[0].length<=12&&finite(frequency)&&frequency>0&&prices.every(r=>r.length===prices[0].length&&r.every(x=>finite(x)&&x>0)),'Use aligned positive prices for 2–12 assets and six or more observations.');
 const returns=prices.slice(1).map((r,i)=>r.map((p,j)=>p/prices[i][j]-1)),m=prices[0].map((_,j)=>mean(returns.map(r=>r[j])));
 return m.map((_,i)=>m.map((__,j)=>sum(returns.map(r=>(r[i]-m[i])*(r[j]-m[j])))/(returns.length-1)*frequency));
}
function riskParity(cov){
 const n=cov.length;ensure(n>=2&&n<=12&&cov.every((r,i)=>r.length===n&&r.every(Number.isFinite)&&r[i]>1e-12),'Covariance must have positive asset variances.');
 // Minimize 1/2 x’Cx - sum(log x); coordinate-wise positive solution; normalize afterward.
 const x=cov.map((r,i)=>1/Math.sqrt(r[i]));
 for(let k=0;k<3000;k++){let error=0;for(let i=0;i<n;i++){const a=cov[i][i],b=sum(cov[i].map((v,j)=>j===i?0:v*x[j])),root=Math.sqrt(b*b+4*a),z=b>=0?2/(root+b):(root-b)/(2*a);error=Math.max(error,Math.abs(z-x[i])/Math.max(1,x[i]));x[i]=z;}if(error<1e-10)break;}
 const weights=x.map(v=>v/sum(x)),marginal=cov.map(r=>sum(r.map((v,j)=>v*weights[j]))),variance=sum(weights.map((w,i)=>w*marginal[i]));
 ensure(variance>1e-14,'Portfolio variance too low.');const contribution=weights.map((w,i)=>w*marginal[i]/variance),error=Math.max(...contribution.map(v=>Math.abs(v-1/n)));
 ensure(error<.002,'Equal risk contribution did not converge; choose a more diverse dataset or window.');
 const eq=Array(n).fill(1/n),eqMarg=cov.map(r=>sum(r.map((v,j)=>v*eq[j]))),eqVar=sum(eq.map((w,i)=>w*eqMarg[i]));
 return {weights,contribution,vol:Math.sqrt(variance),equalVol:Math.sqrt(Math.max(0,eqVar)),equalContribution:eq.map((w,i)=>eqVar>0?w*eqMarg[i]/eqVar:null),error};
}
return{mean,sd,factor,statements,dcf,bond,curve,orderbook,regression,pairs,quantile,volatility,stress,covariance,riskParity};
});
