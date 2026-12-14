import {context} from './status.mjs';
import {paired,largestGap} from './compare-model.mjs';
const get=id=>document.getElementById(id);
const make=(tag,text)=>{const node=document.createElement(tag);node.textContent=text;return node;};
const link=(href,text)=>{const a=make('a',text);a.href=href;return a;};
const fmt=v=>v===null?'—':v.toLocaleString('en-CA',{maximumFractionDigits:1});
const dates=d=>new Date(d+'T00:00Z').toLocaleDateString('en-CA',{month:'short',day:'numeric',timeZone:'UTC'});
const key=s=>s.slug.replace(/-water-quality$/,'');
const params=new URLSearchParams(location.search);
const sources={
  metro:{file:'metro-vancouver',name:'Metro Vancouver',unit:'30-day geometric mean · MPN per 100 mL',source:'https://gis.metrovancouver.org/arcgis/rest/services/Historical_Data/FeatureServer/0',
    note:'Each date combines the previous 30 days. Two nearby dates can reuse samples. MPN means most probable number. Check the individual histories for the source series codes.'},
  ottawa:{file:'ottawa',name:'Ottawa',unit:'Sampling-day geometric mean · E. coli per 100 mL',source:'https://www.arcgis.com/home/item.html?id=e5ae84eb794e4dfe85d755013c136b45',
    note:'Ottawa usually combines five samples from the same day. Sampling changed from daily to weekly in 2025, with extra tests on some dates. The reporting scale tops out at 1,000. Match Date and Beach in the multi-year sheet.'}
};
const notices={'Fraser Health':'https://www.fraserhealth.ca/health-topics-a-to-z/recreational-water/beach-conditions',
 'Vancouver Coastal Health':'https://www.vch.ca/en/service/public-beach-water-quality',
 'Ottawa Public Health':'https://www.ottawapublichealth.ca/clinics-education-and-supports/water-quality-and-safety/beach-water-quality/'};
function options(id,items,want) {
  const select=get(id);
  select.replaceChildren(...items.map(([k,v])=>new Option(v,k)));
  if(items.some(([k])=>k===want))select.value=want;
  return select.value;
}
let data,sites,rows,version=0;
function chart(){
  if(!rows?.length)return;
  const width=Math.max(240,get('graph').clientWidth),height=244,left=56,right=14,top=12,bottom=198;
  const svg=(name,attrs)=>{const n=document.createElementNS('http://www.w3.org/2000/svg',name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);return n;};
  const plot=svg('svg',{viewBox:'0 0 '+width+' '+height,'aria-hidden':'true'});
  const add=(name,attrs)=>plot.appendChild(svg(name,attrs));
  const label=(x,y,t,anchor='middle')=>{add('text',{x,y,'text-anchor':anchor,fill:'#234347','font-size':13}).textContent=t;};
  const lo=Date.parse(rows[0].day),hi=Date.parse(rows.at(-1).day);
  const x=d=>left+(hi===lo ? .5 : (Date.parse(d)-lo)/(hi-lo))*(width-left-right);
  const max=Math.max(4,...rows.flatMap(r=>r.values));
  const step=10**Math.max(0,Math.floor(Math.log10(max/4))),cap=4*step*Math.ceil(max/(4*step));
  const y=v=>bottom-v/cap*(bottom-top);
  for(let i=0;i<=4;i++){
    const v=i*cap/4;
    add('line',{x1:left,x2:width-right,y1:y(v),y2:y(v),stroke:'#c9d9d6'});
    label(left-7,y(v)+5,fmt(v),'end');
  }
  const ticks=hi===lo?1:Math.min(rows.length,width<470?3:6);
  for(let i=0;i<ticks;i++){
    const t=ticks===1?lo:lo+i*(hi-lo)/(ticks-1),d=new Date(t).toISOString().slice(0,10);
    label(x(d),225,dates(d),i===ticks-1?'end':'middle');
  }
  add('line',{x1:x(get('day').value),x2:x(get('day').value),y1:top,y2:bottom,stroke:'#314552','stroke-dasharray':'3 3'});
  for(const i of [0,1]){
    const color=i?'#b24a16':'#006666';
    let prev=null;
    for(const row of rows){
      const v=row.values[i];
      if(v===null){
        if(sites[i].rows.some(([day])=>day===row.day))prev=null;
        continue;
      }
      if(prev&&Date.parse(row.day)-Date.parse(prev.day)<=10*86400000)
        add('line',{x1:x(prev.day),x2:x(row.day),y1:y(prev.values[i]),y2:y(v),stroke:color,'stroke-width':2,'stroke-dasharray':i?'6 3':'none'});
      const r=row.day===get('day').value?6:3;
      const mark=i?add('rect',{x:x(row.day)-r,y:y(v)-r,width:r*2,height:r*2,fill:'white',stroke:color,'stroke-width':2}):add('circle',{cx:x(row.day),cy:y(v),r,fill:color});
      mark.appendChild(makeTitle(sites[i].name+' · '+row.day+' · '+fmt(v)));
      prev=row;
    }
  }
  plot.onclick=event=>{
    const point=event.clientX-plot.getBoundingClientRect().left;
    select(rows.reduce((a,b)=>Math.abs(x(a.day)-point)<=Math.abs(x(b.day)-point)?a:b).day);
  };
  get('graph').replaceChildren(plot);
}
function makeTitle(text){
  const n=document.createElementNS('http://www.w3.org/2000/svg','title');n.textContent=text;return n;
}
function select(day){
  get('day').value=day;
  const [a,b]=rows.find(r=>r.day===day).values;
  get('legend').replaceChildren(...sites.map((s,i)=>{
    const target='../'+s.slug+'/'+(s.rows.some(r=>r[0]===day)?'#d'+day:'');
    const panel=make('div',''),name=link(target,(i?'□ ':'● ')+s.name);
    panel.append(name,make('strong',fmt(i?b:a)),make('small',s.city));
    return panel;
  }));
  const region=sources[get('region').value];
  get('comparison-context').replaceChildren(context({
    day, city:region.name, checked:data.checked,
    label:region.file==='metro-vancouver' ? 'Calculated' : 'Sampled',
    measure:region.unit+(a===null||b===null?' · Incomplete pair':''),
    notices:[...new Set(sites.map(s=>s.authority))].map(name=>[name,notices[name]]),
  }));
  get('difference').textContent=day+' · '+(a===null||b===null?'A paired result is unavailable on this date.':a===b?'The two means matched.':sites[a>b?0:1].name+' was higher by '+fmt(Math.abs(a-b))+' per 100 mL.');
  const query=new URLSearchParams({region:get('region').value,a:key(sites[0]),b:key(sites[1]),year:get('year').value,date:day});
  get('share').href='?'+query+'#means';
  history.replaceState(null,'','?'+query+location.hash);
  chart();
}
function season(want){
  const region=sources[get('region').value],year=get('year').value;
  rows=paired(sites[0].rows,sites[1].rows,year);
  const latest=rows.filter(r=>r.values.every(v=>v!==null)).at(-1)??rows.at(-1);
  const day=options('day',rows.map(r=>[r.day,r.day]),rows.some(r=>r.day===want)?want:latest.day);
  const peak=largestGap(rows);
  get('gap').disabled=!peak;
  get('gap').onclick=()=>select(peak.day);
  get('heading').textContent=region.name+' · E. coli in '+year;

  get('method').textContent=region.note+' Lines stop at missing reports and gaps over ten days.';
  const refs=[link(region.source,'Original data')];
  for(const name of new Set(sites.map(s=>s.authority)))refs.push(' · ',link(notices[name],name+' notices'));
  get('checked').replaceChildren('Checked '+data.checked.slice(0,10)+' · ',...refs);
  const table=get('values');table.replaceChildren();
  const head=table.createTHead().insertRow();
  for(const label of ['Date',...sites.map(s=>s.name)])head.append(make('th',label));
  const body=table.createTBody();
  for(const r of rows.slice().reverse()){
    const tr=body.insertRow(),btn=make('button',r.day);btn.onclick=()=>{select(r.day);get('day').focus();};tr.insertCell().append(btn);
    r.values.forEach((v,i)=>tr.insertCell().append(v===null?'—':link('../'+sites[i].slug+'/#d'+r.day,fmt(v))));
  }
  select(day);
}
function choose(a,b,year,day){
  const choices=data.sites.map(s=>[key(s),s.city+' · '+s.name]);
  a=options('a',choices,a);
  b=options('b',choices.filter(([k])=>k!==a),b);
  sites=[a,b].map(k=>data.sites.find(s=>key(s)===k));
  const years=[...new Set(sites.flatMap(s=>s.rows.map(([d])=>d.slice(0,4))))].sort().reverse();
  options('year',years.map(y=>[y,y]),year);
  season(day);
}
async function load(p={}){
  const token=++version,region=get('region').value;
  get('means').hidden=true;
  get('loading').hidden=false;get('loading').textContent='Loading the comparison…';
  try {
    const response=await fetch('../../data/'+sources[region].file+'.json');
    if(!response.ok)throw Error();
    const next=await response.json();
    if(token!==version)return;
    data=next;get('means').hidden=false;
    const defaults=region==='metro'?['white-rock-beach-east','white-rock-beach-west']:['ottawa-petrie-east-bay','ottawa-petrie-river'];
    choose(p.a||defaults[0],p.b||(p.a?undefined:defaults[1]),p.year,p.date);
    get('loading').hidden=true;
    if(location.hash==='#means')get('means').scrollIntoView();
  } catch {
    if(token!==version)return;
    get('means').hidden=true;
    get('loading').textContent='The comparison could not load. Reload or open the individual histories below.';
  }
}
if(Object.hasOwn(sources,params.get('region')))get('region').value=params.get('region');
get('region').onchange=()=>load();
for(const id of ['a','b'])get(id).onchange=()=>choose(get('a').value,get('b').value,get('year').value);
get('year').onchange=()=>season();
get('day').onchange=()=>select(get('day').value);
new ResizeObserver(chart).observe(get('graph'));
load(Object.fromEntries(params));
