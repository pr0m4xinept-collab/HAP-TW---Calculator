const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict');
const h=fs.readFileSync(process.argv[2]||'out/TW_HAP_Tactical_Suite_A113_RC10.html','utf8');
if(process.argv.includes('--legacy-ok')&&!h.includes('function rc10SyncWorld(')){console.log('Legacy application: RC10 synchronization tests not applicable.');process.exit(0);}
const take=(from,to)=>{let i=h.indexOf(from),j=h.indexOf(to,i);a.ok(i>=0&&j>i,'Missing actual candidate '+from+' / '+to);return h.slice(i,j);};
const nodes=new Map();const $=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',disabled:false,replaceChildren(){}});return nodes.get(id)};
const requests=[],changes=[];let resolve;
const c=vm.createContext({$,console,Date,wpActive:null,wpEffective:null,mRunning:false,wpInvalidate(){changes.push('invalidate')},opInvalidate(){},opUnits(){},all(){changes.push('render')},worldBuildingOff:()=>false,wpFetch(url){return new Promise((ok,no)=>requests.push({url,ok,no}))},rc9OfficialTable(kind,raw){if(raw.kind!==kind)throw Error('wrong fixture');return raw.payload;}});
vm.runInContext(take('const B=[','const ORDER_KEY=')+'const byB=id=>B.find(b=>b[0]===id),byU=id=>U.find(u=>u[0]===id);'+take('const minB=id=>','const num=')+take('let rc10Request=0','function rc10WorldUI('),c);
const p=(host,speed,unitSpeed)=>({host,speed,unitSpeed,archers:0,knight:0,gold:1});
const pt=p('pt119.tribalwars.com.pt',1.5,.6),cl=p('ptc1.tribalwars.com.pt',5,.5);
const fixture=(kind,p,academy)=>({kind,payload:{rows:kind==='units'?Object.entries({spear:18,sword:22,spy:9,light:10,ram:30,snob:35}).map(([key,v])=>({key,data:{speed:String(v/(p.speed*p.unitSpeed))}})):Object.entries({main:30,farm:30,storage:30,wood:30,stone:30,iron:30,snob:academy}).map(([key,v])=>({key,data:{max_level:String(v)}}))}});
const set=(pr)=>{c.wpActive=pr;c.wpEffective={speed:pr.speed,unitSpeed:pr.unitSpeed}};
const respond=(i,p,max)=>{a.match(requests[i].url,/get_unit_info$/);a.match(requests[i+1].url,/get_building_info$/);requests[i].ok(fixture('units',p,max));requests[i+1].ok(fixture('buildings',p,max));};
(async()=>{
 let n=0;const test=(name,f)=>{f();n++;console.log('PASS',name)};
 set(pt);let i=requests.length,q=c.rc10SyncWorld();respond(i,pt,1);a.equal(await q,true);
 test('two official endpoints applied as one snapshot',()=>{a.equal(c.rc10WorldSnapshot.host,pt.host);a.equal(c.rc10Limit('snob'),1);a.equal(changes.filter(x=>x==='invalidate').length,1);a.ok(requests.every(x=>x.url.startsWith('https://'+pt.host+'/interface.php?func=')))});
 const key=c.rc10Revision(),prior=c.rc10WorldSnapshot;i=requests.length;q=c.rc10SyncWorld();requests[i].ok(fixture('units',pt,1));requests[i+1].no(Error('network down'));a.equal(await q,false);
 test('partial failure preserves last complete snapshot and calculations',()=>{a.equal(c.rc10WorldSnapshot,prior);a.equal(c.rc10Revision(),key);a.equal(changes.filter(x=>x==='invalidate').length,1);a.match($('rc10WorldStatus').textContent,/Últimos dados confirmados mantidos/)});
 i=requests.length;q=c.rc10SyncWorld();respond(i,pt,1);a.equal(await q,true);
 test('unchanged refresh does not invalidate current results',()=>{a.equal(c.rc10Revision(),key);a.equal(changes.filter(x=>x==='invalidate').length,1)});
 // Slow response from previous world must not override a newer world.
 i=requests.length;const old=c.rc10SyncWorld();set(cl);const j=requests.length,fresh=c.rc10SyncWorld();respond(j,cl,3);a.equal(await fresh,true);respond(i,pt,1);a.equal(await old,false);
 test('new world wins despite out-of-order network responses',()=>{a.equal(c.rc10WorldSnapshot.host,cl.host);a.equal(c.rc10Limit('snob'),3)});
 // Manual settings can prevent use of older speed interpretation but limit remains world-bound.
 c.wpEffective={speed:6,unitSpeed:.5};test('overrides do not double-scale official rates',()=>a.equal(c.rc10Rate('spear').source,'estimate'));
 c.mRunning=true;i=requests.length;a.equal(await c.rc10SyncWorld(),false);
 test('synchronization does not interrupt an active intelligent simulation',()=>a.equal(requests.length,i));
 c.mRunning=false;const confirmed=c.rc10WorldSnapshot;const oldAll=c.all;c.all=()=>{throw Error('render failure')};i=requests.length;q=c.rc10SyncWorld();respond(i,cl,2);a.equal(await q,false);c.all=oldAll;test('render failure restores last complete model',()=>a.equal(c.rc10WorldSnapshot,confirmed));
 set(pt);test('snapshot belonging to another world is not used',()=>{a.equal(c.rc10Snapshot(),null);a.equal(c.rc10Limit('snob'),1)});
 console.log(n,'RC10 synchronization tests passed (VM mocks; no browser/network)');
})().catch(e=>{console.error(e);process.exit(1)});
