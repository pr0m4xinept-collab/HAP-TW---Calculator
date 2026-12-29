const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict');
const h=fs.readFileSync(process.argv[2]||'out/TW_HAP_Tactical_Suite_A113_RC11.html','utf8');
if(process.argv.includes('--legacy-ok')&&!h.includes('function rc11BuildingModel(')){console.log('Legacy application: RC11 building and map quality tests not applicable.');process.exit(0);}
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

const ev=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'rc11_evidence.json'),'utf8')),db=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'rc11_catalog.json'),'utf8'));
const live=ev.live.filter(x=>x[0]==='OFFICIAL_BUILDINGS').map(x=>x[1]);
const toProfile=v=>({host:v.host,speed:+v.settings.speed,unitSpeed:+v.settings.unit_speed,buildFormula:+v.settings['game/buildtime_formula']});
const hydrate=v=>c.rc10BuildModel(toProfile(v),rows('speed',v.host.startsWith('pt119')?u119:uc1),{rows:Object.entries(v.buildings).map(([key,data])=>({key,data}))},Date.now(),c.baseUnits,c.baseBuildings);
test('all 341 documented levels match static candidate, including complete cumulative population',()=>{
 let n=0;for(const [k,e] of Object.entries(ev.kb))for(const [l,v] of Object.entries(e.rows)){a.deepEqual(j(c.costs(c.baseBuildings.find(b=>b[0]===k),+l)),v.slice(0,3));a.equal(c.pop(c.baseBuildings.find(b=>b[0]===k),+l),v[3]);n++;}a.equal(n,341)
});
test('all 19 documented prerequisite sets match',()=>{
 const keys={'Edifício principal':'main','Quartel':'barracks','Ferreiro':'smith','Mercado':'market','Fazenda':'farm','Armazém':'storage'};
 for(const [k,e] of Object.entries(ev.kb)){const req={};for(const l of e.requirements){const m=l.match(/\* (.*?) Nível: (\d+)/);if(m){a.ok(keys[m[1]],l);req[keys[m[1]]]=+m[2];}}a.deepEqual(j(c.baseBuildings.find(b=>b[0]===k)[9]),req,k);}
});
test('2628 live numeric coefficients reproduce every world-supported level',()=>{
 let n=0;for(const v of live){const model=hydrate(v);a.equal(model.construction.timeConfirmed,true);for(const [k,check] of Object.entries(model.construction.checks)){a.equal(check.match,true,k);for(let l=1;l<=check.levels;l++){a.deepEqual(j(model.construction.table[k][l]),db.table[k][l]);n+=4;}}a.equal(model.construction.anchors,Object.keys(v.buildings).length);}a.equal(n,2628)
});
test('Classic does not plan missing statue, tower or churches while retaining manual catalogue',()=>{const v=live[1],model=hydrate(v);for(const k of ['statue','watchtower','church','church_f']){const b=c.baseBuildings.find(b=>b[0]===k);a.equal(model.limits[k],undefined);a.equal(c.rc10LimitValue(b,model.limits),0);a.equal(c.rc10LimitValue(b,null),b[2]);}a.equal(c.rc10LimitValue(c.baseBuildings.find(b=>b[0]==='snob'),model.limits),3);});
test('official construction time base interpreted once and manual speed consistent',()=>{
 for(const v of live){c.wpActive=toProfile(v);c.rc10WorldSnapshot=hydrate(v);const b=c.baseBuildings.find(b=>b[0]==='main'),base=+v.buildings.main.build_time;
 a.equal(c.btime(b,2,1,c.wpActive.speed,0),Math.round(base*1.2/1.05));a.equal(c.btime(b,2,1,c.wpActive.speed*2,0),Math.round(base*1.2/1.05/2));}
});
test('other world cannot reuse construction cache',()=>{c.wpActive=toProfile(live[0]);c.rc10WorldSnapshot=hydrate(live[1]);a.equal(c.rc11BuildingSnapshot(),null);});
test('novel cost coefficients agree across display and cached planners; limits still constrain',()=>{
 const v=j(live[0]);v.buildings.wood.wood='100';v.buildings.wood.pop='10';c.wpActive=toProfile(v);c.rc10WorldSnapshot=hydrate(v);const b=c.baseBuildings.find(b=>b[0]==='wood');
 a.equal(c.rc10WorldSnapshot.construction.checks.wood.match,false);a.equal(c.costs(b,2)[0],125);a.equal(c.pop(b,2),12);a.equal(c.rc11MBC('wood',2).c[0],125);a.equal(c.rc11MBC('wood',2).p,12);a.equal(c.rc11Row(b,0)[0],0);
 c.wpActive=null;c.rc10WorldSnapshot=null;a.equal(c.costs(b,2)[0],63);a.equal(c.rc11MBC('wood',2).c[0],63);
});
test('all three planning engines consume the same changed world-specific building cost',()=>{
 const v=j(live[1]);v.buildings.snob.wood='16000';c.wpActive=toProfile(v);c.rc10WorldSnapshot=hydrate(v);
 const plan={...p,worldLimits:{...limits,snob:3}};
 for(const calc of [()=>c.gSim(plan),()=>c.mSimBase(plan,cfg),()=>c.pxSim({...plan,parallel:x},cfg)]){const result=calc();a.equal(result.complete,true,result.blocked);const upgrade=result.rows.find(r=>r.k==='snob'&&r.n===2);a.ok(upgrade);a.equal(upgrade.c[0],32000);}
 c.wpActive=null;c.rc10WorldSnapshot=null;
});
test('invalid live coefficients rejected; missing fields remain reference rather than invented official values',()=>{
 const v=j(live[0]);v.buildings.wood.wood_factor='-1';a.throws(()=>hydrate(v));delete v.buildings.wood.wood_factor;const m=hydrate(v);a.equal(m.construction.table.wood,undefined);a.equal(m.construction.checks.wood,undefined);
});

const mapStart=h.indexOf('const mapperSource=')+'const mapperSource='.length;let mapEnd=mapStart+1;while(h[mapEnd]!=='"'){if(h[mapEnd]==='\\')mapEnd++;mapEnd++;if(mapEnd>=h.length)throw Error('Missing map source end');}const mapSource=JSON.parse(h.slice(mapStart,mapEnd+1)),line=n=>mapSource.match(new RegExp('function '+n+'\\([^\\n]+'))[0];
const mc=vm.createContext({});vm.runInContext(line('rc11MapQuality')+'\n'+mapSource.slice(mapSource.indexOf('const filterFields='),mapSource.indexOf('function parseExtra(')).replace(/const filterDefaults/, 'globalThis.filterDefaults'),mc);
test('map distinguishes unknown owner, unknown tribe, independent player and barbarian',()=>{
 const vs=[{player:0,ally:-1},{player:1,ally:0},{player:2,ally:-2},{player:3,ally:-2},{player:4,ally:7}];
 const ps=[{id:1,ally:0},{id:3,ally:99},{id:4,ally:7}],d={villages:vs,players:ps,pm:new Map(ps.map(p=>[p.id,p])),tm:new Map([[7,{}]]),groups:new Map([[-2,vs.slice(2,4)]])};
 a.deepEqual(j(mc.rc11MapQuality(d)),{missingOwners:1,missingTribes:1,unknownVillages:2});
 for(const [kind,want] of [['tribe',[4]],['none',[1]],['unknown',[2,3]]]){const f={...mc.filterDefaults(),enabled:true,membership:kind};a.equal(mc.validFilters(f),true);a.deepEqual(vs.filter(v=>mc.filterVillage(v,f,{player:d.pm.get(v.player),tribe:d.tm.get(v.ally)})).map(v=>v.player),want);}
});
console.log(n,'combined RC10/RC11 checks passed');
