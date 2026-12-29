const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict');
const h=fs.readFileSync(process.argv[2]||'out/TW_HAP_Tactical_Suite_A113_RC9.html','utf8');
if(process.argv.includes('--legacy-ok')&&!h.includes('function rc9Precision(')){console.log('Legacy application: RC9 operations tests not applicable.');process.exit(0);}
const take=(from,to)=>{let i=h.indexOf(from),j=h.indexOf(to,i);a.ok(i>=0&&j>i,'Missing actual candidate function '+from);return h.slice(i,j);};
const c=vm.createContext({});vm.runInContext(take('function travelDate(', 'function travelRead(')+take('function opParseDate(', 'function opStamp(')+take('function opSchedule(', 'function opCalculate(')+take('function rc9Precision(', 'function rc9ClockUI(')+take('function rc4Windows(', '(function(){\nconst box=document.createElement'),c);
const w=(...v)=>JSON.parse(JSON.stringify(c.rc4Windows(...v))),b=(...v)=>JSON.parse(JSON.stringify(c.rc4Backtime(...v))),s=(v)=>c.opSchedule({mode:'snipe',first:10000,second:12000,travel:1000,margin:100,...v});let n=0;function test(name,f){f();n++;console.log('PASS',name);}
test('date time axis across midnight, comma and leap day',()=>{a.equal(c.rc9ClockDate('29/02/2028','23:59:59,999')+1,c.rc9ClockDate('2028-03-01','00:00:00'));a.equal(c.rc9ClockDate('29/02/2027','12:00:00'),null);a.equal(c.rc9ClockDate('2028-01-01','24:00:00'),null)});
test('precision varies with actual displayed decimal places',()=>{a.deepEqual(['14:00:00','14:00:00.1','14:00:00.12','14:00:00.123'].map(c.rc9Precision),[1000,100,10,0])});
const host='pt119.tribalwars.com.pt',clock=c.rc9ClockSample(host,100000,1000,2000,'game');
test('estimated clock upper increases monotonically',()=>{let b=c.rc9ClockBounds(clock,2001,host);a.equal(b.estimate,101001);a.equal(b.upper,103003);a.equal(b.error,2002)});
test('clock expires and isolated by world',()=>{a.equal(c.rc9ClockBounds(clock,121001,host),null);a.equal(c.rc9ClockBounds(clock,999,host),null);a.equal(c.rc9ClockBounds(clock,2000,'ptc1.tribalwars.com.pt'),null);a.throws(()=>c.rc9ClockSample(host,100000,1000,0,'game'))});
test('single snipe valid midpoint',()=>a.equal(s({}).rows[0].send,10000));
test('single snipe rejects arrival margin touching attack',()=>a.throws(()=>s({margin:1000})));
test('single snipe rejects near-past send',()=>a.throws(()=>s({now:9900})));
test('single snipe explicit target outside window rejected',()=>a.throws(()=>s({target:12000})));
test('single snipe absent now is allowed but UI warns',()=>a.equal(s({now:null}).rows.length,1));
test('sort and deduplicate arrivals',()=>a.equal(w([3000,1000,2000,2000],100,100,null,null).length,2));
test('strict window boundaries',()=>a.deepEqual(w([1000,2000],100,100,null,null)[0],{before:1000,after:2000,send:1400,range:[1001,1799]}));
test('tight gap rejected',()=>a.equal(w([1000,1200],100,100,null,null)[0].send,null));
test('near future with margin rejected',()=>a.equal(w([1000,2000],100,100,1699,null)[0].send,null));
test('current time widens earliest viable send',()=>a.deepEqual(w([1000,2000],100,100,1600,null)[0].range,[1701,1799]));
test('blackout splits range and preserves uncertainty margin',()=>a.deepEqual(w([1000,3000],100,100,null,[1500,1700])[0].range,[1801,2799]));
test('blackout covers all',()=>a.equal(w([1000,2000],100,100,null,[0,10000])[0].send,null));
test('invalid input rejected',()=>{a.throws(()=>w([1000,2000],0,100,null,null));a.throws(()=>w([1000,2000],100,100,NaN,null));a.throws(()=>w([1000,2000],100,100,null,[2000,1000]));});
test('backtime arithmetic',()=>a.deepEqual(b(5000,1000,200,100,null,null),{arrival:5200,send:4200,late:false,blocked:false}));
test('backtime margin and blackout combined',()=>{let x=b(5000,1000,200,100,4100,[4300,4400]);a.equal(x.late,true);a.equal(x.blocked,true)});
test('backtime unsafe delay rejected',()=>a.throws(()=>b(5000,1000,100,100,null,null)));
console.log(n,'RC9 operation and clock tests passed');
