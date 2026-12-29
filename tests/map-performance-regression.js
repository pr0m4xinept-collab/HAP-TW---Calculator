const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict'),{performance}=require('node:perf_hooks');
const input=fs.readFileSync(process.argv[2]||'mapper_rc8.js','utf8'), marker='const mapperSource=';
const legacy=process.argv.includes('--legacy-ok')&&/<title>[^<]*V2\.00-A\.(\d+)[^<]*<\/title>/i.exec(input)?.[1]<113;
if(legacy){console.log('Legacy application: RC8 map tests reserved for candidate.');process.exit(0);}
const m=input.includes(marker)?JSON.parse(input.slice(input.indexOf(marker)+marker.length,input.indexOf(marker)+marker.length+(() => {const t=input.slice(input.indexOf(marker)+marker.length);let i=1;for(;i<t.length;i++){if(t[i]==='\\')i++;else if(t[i]==='"')return i+1;}throw Error('Mapper string not closed');})())):input;

const names=['rc8NearestIndex','rc8SelectionMatches','rc8SearchRows','rc8VillagePage','a111References','growth'];
const make=(tag,text='')=>({tag,textContent:String(text),items:[],append(...v){this.items.push(...v)},replaceChildren(...v){this.items=v}});
const msg=make('p'),rows=make('div'),selection=new Map([[1,{id:1,x:10,y:20}],[2,{id:2,x:99,y:99}]]);
const tribes=[{id:10,tag:'Own',rank:1,points:1000},{id:20,tag:'Other',rank:2,points:2000},{id:30,tag:'Ally',rank:3,points:3000}];
const vs=[{id:1,x:10,y:20,player:100,ally:10,points:100,name:'A'},{id:2,x:11,y:21,player:200,ally:20,points:200,name:'B'},{id:3,x:14,y:24,player:300,ally:30,points:300,name:'C'}],data={villages:vs,villagesById:new Map(vs.map(v=>[v.id,v])),groups:new Map(tribes.map(t=>[t.id,vs.filter(v=>v.ally===t.id)]))};
const HOUR=3600000, now=Date.now(),watch={tribes:{10:{samples:[[now-24*HOUR,100,100,1,1,1],[now,150,150,2,1,1]]},20:{samples:[[now-24*HOUR,100,100,1,1,2],[now,125,125,1,1,2]]}}};
const c=vm.createContext({a79Selected:selection,data,a111Scope:{value:'villages'},a111Mode:{value:'world'},a111Radius:{value:'30'},a111Rows:rows,a111Msg:msg,a26Tribe:()=>10,a26Primary:{player:100},origin:{x:10,y:20},watch,HOUR,sorted:()=>tribes,a93Group:id=>id===10||id===30?'ally':'other',fmt:String,make,renderStats(){},a82SetDrawer(){}});
vm.runInContext(names.map(n=>m.match(new RegExp('function '+n+'\\([^\\n]+'))[0]).join('\n')+'\n'+m.slice(m.indexOf('function a111Render(){'),m.indexOf('a111Refresh.onclick=')),c);
let n=0;function test(label,fn){fn();n++;console.log('PASS',label)}
const near=(rs,x,y)=>{let d=Infinity;for(const p of rs){const dx=x-p.x,dy=y-p.y;d=Math.min(d,dx*dx+dy*dy);if(!d)break;}return d};
let seed=123456;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%1000}
test('empty index returns infinity',()=>a.equal(c.rc8NearestIndex([])(3,9),Infinity));
test('small index exact',()=>a.equal(c.rc8NearestIndex([{x:1,y:2},{x:4,y:5}])(3,3),5));
test('duplicate coordinates and zero distance',()=>a.equal(c.rc8NearestIndex(Array(100).fill({x:7,y:8}))(7,8),0));
test('collinear and tied exact',()=>{let p=Array.from({length:100},(_,i)=>({x:i*3,y:7}));let t=c.rc8NearestIndex(p);for(let i=0;i<100;i++)a.equal(t(i,i),near(p,i,i))});
test('random 10000 queries exact versus brute force',()=>{const p=Array.from({length:500},()=>({x:rnd(),y:rnd()})),t=c.rc8NearestIndex(p);for(let i=0;i<10000;i++){let x=rnd(),y=rnd();a.equal(t(x,y),near(p,x,y))}});
test('index does not mutate input',()=>{let p=Array.from({length:50},()=>({x:rnd(),y:rnd()})),before=JSON.stringify(p);c.rc8NearestIndex(p);a.equal(JSON.stringify(p),before)});
test('stale selection never highlights another coordinate',()=>{a.equal(c.rc8SelectionMatches(vs[0]),true);a.equal(c.rc8SelectionMatches(vs[1]),false);a.equal(c.rc8SelectionMatches(vs[2]),false);a.equal(selection.size,2)});
test('selected scope matches valid village only, no mutation',()=>{const x=c.rc8VillagePage(vs,'selected',0,50,c.rc8SelectionMatches,new Set(),100);a.equal(x.count,1);a.equal(x.items[0].id,1);a.equal(selection.size,2)});
test('pagination all rows and last partial page',()=>{const x=c.rc8VillagePage(vs,'all',2,2,c.rc8SelectionMatches,new Set(),100);a.equal(x.count,3);a.equal(x.items[0].id,3)});
test('tribe, player, barbarian filters',()=>{const p=(s)=>c.rc8VillagePage([...vs,{id:4,player:0,ally:-1}],s,0,50,c.rc8SelectionMatches,new Set([20]),100).items.map(v=>v.id).join(',');a.equal(p('tribes'),'2');a.equal(p('own'),'1');a.equal(p('barb'),'4')});
test('query cache invalidates when publication object changes',()=>{let calls=0,cache={},f=v=>{calls++;return[v.name]};a.equal(c.rc8SearchRows(data,'a',f,cache).length,1);a.equal(calls,3);c.rc8SearchRows(data,'a',f,cache);a.equal(calls,3);const updated={villages:[{id:1,name:'Renamed'},{id:2,name:'A'}]};a.equal(c.rc8SearchRows(updated,'a',f,cache).length,2);a.equal(calls,5)});
test('world ranking renders without undefined variable, no selection changes',()=>{c.a111Mode.value='world';c.a111Render();a.equal(rows.items.length,4);a.equal(rows.items[0].items[0].textContent,'1. Own');a.equal(selection.size,2)});
for(const mode of ['regional','near','risk','growth','expansion'])test('ranking '+mode+' renders excluding allies and own',()=>{c.a111Mode.value=mode;c.a111Render();a.equal(rows.items[0].items[0].textContent,'1. Other');a.equal(selection.size,2)});
test('selection reference uses matching data only',()=>a.equal(c.a111References().length,1));
test('snapshot redraw preserves exact village identity; no automatic selection write',()=>{
 let picked=[],refresh=0,rank=0,writes=0,detail={textContent:''};
 const prior={id:1,x:10,y:20},newV={...prior,points:20};
 const c2=vm.createContext({hover:prior,data:{villagesById:new Map()},rc4List:{open:true},a111Panel:{open:true},rc8SearchCache:{},rc8RefreshingPicker:false,console,selectVillage:v=>picked.push(v),a79PickerRefresh:()=>{refresh++;if(!c2.rc8RefreshingPicker)writes++},a111Render:()=>rank++,$:()=>detail});
 vm.runInContext("let setData=function(v){data={villagesById:new Map([[v.id,v]])};hover=null;return 'ok'};"+m.match(/const rc8SetData=setData;setData=function[^\n]+/)[0],c2);
 a.equal(vm.runInContext('setData('+JSON.stringify(newV)+')',c2),'ok');a.equal(picked[0].points,20);a.equal(writes,0);a.equal(refresh,1);a.equal(rank,1);
 c2.hover=prior;vm.runInContext('setData({id:1,x:11,y:20})',c2);a.equal(picked.length,1);a.match(detail.textContent,/já não corresponde/);a.equal(writes,0);a.equal(refresh,2);
});
const refs=Array.from({length:5000},()=>({x:rnd(),y:rnd()})),queries=Array.from({length:65508},()=>({x:rnd(),y:rnd()}));
let t=performance.now(),index=c.rc8NearestIndex(refs);const construct=performance.now()-t;
t=performance.now();let sum=0;for(const q of queries)sum+=index(q.x,q.y);const indexed=performance.now()-t;
t=performance.now();let baseline=0;for(const q of queries)baseline+=near(refs,q.x,q.y);const brute=performance.now()-t;a.equal(sum,baseline);
console.log(JSON.stringify({fixture:'synthetic, not live Tribal Wars',queries:queries.length,refs:refs.length,constructMs:Math.round(construct),indexedQueryMs:Math.round(indexed),bruteMs:Math.round(brute),speedup:(brute/(construct+indexed)).toFixed(2),checksum:sum}));n++;
console.log(n,'map performance and functional tests passed');
