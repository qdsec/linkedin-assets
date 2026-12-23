import fs from 'fs'; import {feature} from 'topojson-client'; import {geoMercator,geoPath} from 'd3-geo'; import {chromium} from 'playwright';
const w=JSON.parse(fs.readFileSync('node_modules/world-atlas/countries-50m.json')); const f=feature(w,w.objects.countries).features;
const meta={}; const jobs=[];
function mk(name,W,H,proj,k){ const p=proj; const g=geoPath(p);
 const land=f.filter(x=>x.properties.name!=='Ecuador').map(x=>g(x)).filter(Boolean).join(' '); const ec=g(f.find(x=>x.properties.name==='Ecuador'));
 const sh=`<filter id='sh' x='-5%' y='-5%' width='110%' height='110%'><feDropShadow dx='0' dy='${9*k}' stdDeviation='${8*k}' flood-color='#062833' flood-opacity='.5'/></filter>`;
 const o=`<rect width='${W}' height='${H}' fill='#0E5C73'/>`+[[230,'#136F88'],[150,'#1A869E'],[76,'#2AA0B4']].map(([s,c])=>`<path d='${land} ${ec}' fill='${c}' stroke='${c}' stroke-width='${s*k}' stroke-linejoin='round'/>`).join('');
 const l=`<path d='${land}' fill='#F2E6CC' stroke='#D9C7A0' stroke-width='${3*k}' filter='url(#sh)'/><path d='${ec}' fill='#FFD60A' stroke='#17223B' stroke-width='${5*k}' filter='url(#sh)'/>`;
 for(const [n,b] of [['ocean',o],['land',l]]) jobs.push([`../nino/${name}_${n}.png`,W,H,`<svg xmlns='http://www.w3.org/2000/svg' width='${W}' height='${H}'><defs>${sh}</defs>${b}</svg>`]);
 const P=(a,b)=>p([a,b]); meta[name]={W,H,manabi:P(-80.45,-1.05),eq:P(-160,0)[1],asia:P(135,0),lon:Object.fromEntries([100,120,135,150,165,180,-165,-150,-135,-120,-105,-90,-80].map(x=>[x,P(x,0)[0]])),aus:P(134,-24),indo:P(114,-1),quito:P(-78.5,-0.2),gye:P(-79.9,-2.2)}; }
mk('pac',1450,2500,geoMercator().rotate([160,0]).scale(395).translate([725,1250]).clipExtent([[-200,-200],[1650,2700]]),.42);
mk('ecu',1620,2880,geoMercator().center([-84.5,-1.5]).scale(4300).translate([810,1440]).clipExtent([[-400,-400],[2020,3280]]),1.3);
fs.writeFileSync('../nino/meta.json',JSON.stringify(meta));
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome'});
for(const [path,W,H,s] of jobs){const p=await b.newPage({viewport:{width:W,height:H}}); await p.setContent(`<body style='margin:0;background:transparent'>${s}</body>`); await p.screenshot({path,omitBackground:true}); await p.close();}
await b.close();
