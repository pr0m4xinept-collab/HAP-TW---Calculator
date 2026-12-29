const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict');
const h=fs.readFileSync(process.argv[2]||'out/TW_HAP_Tactical_Suite_A113_RC10.html','utf8');
if(process.argv.includes('--legacy-ok')&&!h.includes('function rc10BuildModel(')){console.log('Legacy application: RC10 world model tests not applicable.');process.exit(0);}
const take=(from,to)=>{let i=h.indexOf(from),j=h.indexOf(to,i);a.ok(i>=0&&j>i,'Missing actual candidate '+from+' / '+to);return h.slice(i,j);};
const script=[
 take('const B=[','const ORDER_KEY='),
 take('const REC=','const $='),
 'const R=Math.round,sum=a=>a.reduce((s,n)=>s+n,0),byB=id=>B.find(b=>b[0]===id),byU=id=>U.find(u=>u[0]===id);var wpActive=null,wpEffective=null;function worldBuildingOff(k){return false;}',
 take('const minB=id=>','const num='),
 take('const POINTS=','const amount='),
 take('const GMINES=','function gTargets('),
 take('function releaseExcess(','function gRun('),
 take('const MP=','let mCarry='),
 take('const PX_KEYS=','// Do not change the original engine unless the player opts in.').replace(/function pxRead\(\)[\s\S]*?(?=function pxProblem\()/,''),
 take('function travelSeconds(','function travelRead('),
 take('function vlLevels(','function vlFields('),
 'globalThis.baseUnits=U;globalThis.baseBuildings=B;globalThis.mk=DEFAULT_BO;globalThis.tableMax=maxB;globalThis.mbc=MBC;'
].join('\n');
const c=vm.createContext({});vm.runInContext(script,c);
const j=x=>JSON.parse(JSON.stringify(x));
const p119={host:'pt119.tribalwars.com.pt',speed:1.5,unitSpeed:.6,archers:0,knight:3,gold:1},classic={host:'ptc1.tribalwars.com.pt',speed:5,unitSpeed:.5,archers:0,knight:0,gold:0};
// Raw speed and Academy values from official XML audit (GitHub job 162671546654, 29 Dec 2026).
const u119={spear:'20',sword:'24.444444444444',axe:'20',spy:'10',light:'11.111111111111',heavy:'12.222222222222',ram:'33.333333333333',catapult:'33.333333333333',knight:'11.111111111111',snob:'38.888888888889'};
const uc1={spear:'7.2',sword:'8.8',axe:'7.2',spy:'3.6',light:'4',heavy:'4.4',ram:'12',catapult:'12',snob:'14'};
const core={main:'30',barracks:'25',stable:'20',garage:'15',smith:'20',place:'1',market:'25',wood:'30',stone:'30',iron:'30',farm:'30',storage:'30',hide:'10',wall:'20'};
const rows=(k,x)=>({rows:Object.entries(x).map(([key,v])=>({key,data:{[k]:v}}))});
const model=(p,u,b)=>c.rc10BuildModel(p,rows('speed',u),rows('max_level',b),1000,c.baseUnits,c.baseBuildings);
const pt=model(p119,u119,{...core,snob:'1',watchtower:'20',statue:'1'}),cl=model(classic,uc1,{...core,snob:'3'});
let n=0;function test(name,f){f();n++;console.log('PASS',name);}
test('PT119 profile and Classic profile verified independently',()=>{a.equal(pt.speedConfirmed,true);a.equal(cl.speedConfirmed,true);a.equal(pt.limits.snob,1);a.equal(cl.limits.snob,3);a.equal(pt.host,p119.host);a.equal(cl.host,classic.host)});
const academy=c.baseBuildings.find(b=>b[0]==='snob');
test('catalog retains levels 2 and 3, world limit does not discard them',()=>{a.equal(c.tableMax(academy),3);a.equal(c.mbc.snob.length,4);a.equal(c.rc10LimitValue(academy,pt.limits),1);a.equal(c.rc10LimitValue(academy,cl.limits),3);a.equal(c.rc10LimitValue(academy,null),1)});
test('official greater than supported catalog is capped, never fabricated',()=>a.equal(c.rc10LimitValue(academy,{snob:5}),3));
test('disabled building overrides positive official maximum',()=>a.equal(c.rc10LimitValue(academy,{snob:3},true),0));
test('missing official building fields do not fabricate raw data',()=>a.equal(cl.limits.watchtower,undefined));
test('incomplete core building snapshot is rejected',()=>a.throws(()=>model(classic,uc1,{main:'30',snob:'3'})));
test('invalid decimal, negative and zero required max are rejected',()=>{for(const bad of ['1.5','-1','0',''])a.throws(()=>model(classic,uc1,{...core,main:bad,snob:'3'}))});
test('unknown unit excluded and invalid known speed rejected',()=>{a.throws(()=>model(classic,{...uc1,spear:'0'},{...core,snob:'3'}));a.equal(model(classic,{...uc1,madeup:'1'},{...core,snob:'3'}).speeds.madeup,undefined)});
test('speed interpretation requires independent agreeing anchors',()=>{const bad=model(p119,{spear:'1',sword:'2',ram:'3'},{...core,snob:'1'});a.equal(bad.speedConfirmed,false);a.equal(c.rc10EffectiveRate(bad,p119,'spear',18,1.5,.6).source,'estimate')});
test('PT119 raw 20 minutes per field is not divided twice',()=>{a.equal(c.rc10EffectiveRate(pt,p119,'spear',18,1.5,.6).minutes,20);a.equal(c.rc10EffectiveRate(pt,p119,'spear',18,1.5,.6).source,'official')});
test('Classic raw 7.2 minutes per field without double scaling',()=>a.equal(c.rc10EffectiveRate(cl,classic,'spear',18,5,.5).minutes,7.2));
test('manual override stays authoritative with clearly estimated source',()=>a.equal(c.rc10EffectiveRate(pt,p119,'spear',18,2,.6).source,'estimate'));
test('cross-world data cannot supply a march',()=>a.equal(c.rc10EffectiveRate(pt,classic,'spear',18,5,.5).source,'estimate'));
test('manual profile cannot use unassociated official source',()=>a.equal(c.rc10EffectiveRate(null,null,'spear',18,1,1).source,'estimate'));
test('official speed is per field; bonus applied only once',()=>{c.wpActive=p119;c.wpEffective={speed:1.5,unitSpeed:.6};c.rc10WorldSnapshot=pt;a.equal(c.rc10TravelSeconds([0,0],[3,4],'spear',1.5,.6),6000);a.equal(c.rc10TravelSeconds([0,0],[3,4],'spear',1.5,.6,25),4800);a.equal(c.rc10TravelSeconds([0,0],[3,4],'spear',2,.6,25),c.travelSeconds([0,0],[3,4],18,2,.6,25));});
const levels=Object.fromEntries(c.mk.map(k=>[k,0]));Object.assign(levels,{main:20,smith:20,market:10,wood:20,stone:20,iron:20,farm:30,storage:30,snob:1});
const limits=Object.fromEntries(c.baseBuildings.map(b=>[b[0],b[2]])),p={initial:levels,target:{...levels,snob:2},stock:[350000,350000,350000],extra:[0,0,0],existing:0,reserve:.25,reserveMode:'goal',limit:0,bonus:0,buildBonus:0,productionBonus:0,speed:5,goal:'custom',min:0,jobs:[],worldLimits:{...limits,snob:1}};
const cfg={mines:[20,20,20],hq:20,policy:0,early:8,seed:1,noise:0,preventive:false};
test('saved village accepts Academy 3 independent of current world, rejects unsupported 4',()=>{a.equal(c.vlLevels({...levels,snob:3}).snob,3);a.throws(()=>c.vlLevels({...levels,snob:4}));a.equal(c.vlLevels(levels).snob,1)});
const x={qty:Object.fromEntries(c.baseUnits.filter(u=>['spear','sword','axe','spy','light','ram','catapult','archer','marcher','heavy'].includes(u[0])).map(u=>[u[0],0])),research:true,scShare:0,farmShare:0,scRate:0,farmRate:0};
test('level 2 retained but province with max 1 blocks growth',()=>{const r=c.gSim(p);a.equal(r.complete,false);a.match(r.blocked,/limites/);a.equal(r.rows.length,0);a.equal(p.target.snob,2)});
test('classic allows actual economic plan to build Academy 2',()=>{const r=c.gSim({...p,worldLimits:{...limits,snob:3}});a.equal(r.complete,true,r.blocked);a.equal(r.l.snob,2);a.ok(r.rows.some(r=>r.k==='snob'&&r.n===2))});
test('intelligent model blocks over-limit Academy without spending',()=>{const r=c.mSimBase(p,cfg);a.equal(r.complete,false);a.match(r.blocked,/limites/);a.equal(r.rows.length,0)});
test('intelligent model works with Academy 2 in Classic',()=>{const r=c.mSimBase({...p,worldLimits:{...limits,snob:3}},cfg);a.equal(r.complete,true,r.blocked);a.equal(r.l.snob,2)});
test('parallel recruitment model blocks invalid world level',()=>{const r=c.pxSim({...p,parallel:x},cfg);a.equal(r.complete,false);a.match(r.blocked,/limites/);a.equal(r.rows.length,0)});
test('parallel model builds Academy 2 for supported world',()=>{const r=c.pxSim({...p,parallel:x,worldLimits:{...limits,snob:3}},cfg);a.equal(r.complete,true,r.blocked);a.equal(r.l.snob,2)});
test('alternative economic floor cannot overrun mine limit',()=>{const r=c.gSim({...p,target:levels,worldLimits:{...limits,wood:20}},25);a.equal(r.complete,false);a.match(r.blocked,/limites/)});
test('candidate generator honors known maxima',()=>{const v=c.mCandidates({...p,target:levels,worldLimits:{...limits,wood:20,stone:21,iron:22,main:20}},25);a.equal(v.length,25);a.ok(v.every(v=>v.mines[0]<=20&&v.mines[1]<=21&&v.mines[2]<=22&&v.hq<=20))});
test('level 3 has supported finite costs and population',()=>{a.ok(c.mbc.snob[3].c.every(Number.isFinite));a.ok(Number.isFinite(c.mbc.snob[3].p));});
console.log(n,'RC10 world model and calculator tests passed');
