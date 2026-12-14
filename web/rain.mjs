import {context} from './status.mjs';
import {summarize} from './rain-model.mjs';
const $=id=>document.getElementById(id);
const node=(tag,text='')=>{const el=document.createElement(tag);el.textContent=text;return el};
const link=(name,url)=>{const el=node('a',name);el.href=url;return el};
const num=n=>n.toLocaleString('en-CA',{maximumFractionDigits:2});
const params=new URLSearchParams(location.search);
const filters=['beach','marker','season','lag','amount'];
let archive,index,redraw;
function set(key,choices,value){
  const select=$(key);
  select.replaceChildren(...choices.map(([id,label])=>new Option(label,id)));
  if(choices.some(([id])=>id===value))select.value=value;
}
function loadBeach(marker,season){
  const data=archive.beaches[$('beach').value];
  set('marker',Object.keys(data.series).map(k=>[k,k]),marker);
  const years=[...new Set(data.series[$('marker').value].map(r=>r[0].slice(0,4)))].reverse();
  set('season',[['','All years'],...years.map(y=>[y,y])],season);
}
function chart(rows,beach,info){
  const canvas=document.createElement('canvas');
  $('dots').replaceChildren(canvas);
  const slider=$('selected');
  slider.max=rows.length-1;slider.value=rows.length-1;
  const coords=[];
  const max=Math.max(...rows.map(r=>r.sum),1);
  const power=Math.max(1,Math.ceil(Math.log10(1+Math.max(...rows.map(r=>r.value)))));
  const ctx=canvas.getContext('2d');
  function draw(){
    const w=canvas.clientWidth;
    canvas.width=2*w;canvas.height=520;ctx.scale(2,2);
    ctx.font='12px sans-serif';ctx.fillStyle='#224b52';ctx.strokeStyle='#d6e7e5';
    const y=v=>212-180*Math.log10(v+1)/power;
    const x=v=>51+(w-74)*v/max;
    ctx.fillText('CFU/100 mL',3,16);
    for(let j=0;j<=power;j++){
      const v=j?10**j:0;
      ctx.fillText(num(v),1,y(v)+4);
      ctx.beginPath();ctx.moveTo(50,y(v));ctx.lineTo(w-10,y(v));ctx.stroke();
    }
    ctx.textAlign='center';
    for(let j=0;j<=4;j++)ctx.fillText(num(max*j/4),x(max*j/4),231);
    ctx.fillText('Precipitation (mm)',w/2,254);
    for (const [i,r] of rows.entries()){
      const a=x(r.sum),b=y(r.value);
      coords[i]=[a,b];ctx.beginPath();ctx.arc(a,b,3,0,Math.PI*2);
      ctx.fillStyle=['#006666a0','#667b82a0','#b64c25bb'][r.group];ctx.fill();
    }
    const pos=coords[+slider.value];ctx.strokeStyle='#142837';ctx.lineWidth=2;
    ctx.beginPath();ctx.arc(...pos,6,0,Math.PI*2);ctx.stroke();
  }
  const sample=r=>link(r.day,'../?'+new URLSearchParams({beach,year:r.day.slice(0,4),date:r.day})+'#stations');
  function update(){
    const r=rows[+slider.value];
    $('point-context').replaceChildren(context({...info, day:r.day, label:'Selected sample'}));
    const text=num(r.sum)+' mm before sampling · Median '+num(r.value)+' CFU/100 mL · '+r.n+' numeric samples · '+r.skip+' omitted';
    $('probe').replaceChildren(sample(r),' · ',text);
    slider.setAttribute('aria-valuetext',r.day+' '+text);
    draw();
  }
  canvas.onclick=e=>{
    const distance=([x,y])=>(x-e.offsetX)**2+(y-e.offsetY)**2;
    slider.value=coords.reduce((best,pt,i)=>distance(pt)<distance(coords[best])?i:best,0);update();
  };
  slider.oninput=update;
  for(const [id,k] of [['peak-day','value'],['rainy','sum']]){
    $(id).onclick=()=>{slider.value=rows.reduce((best,r,i)=>r[k]>rows[best][k]?i:best,0);update()};
  }
  $('pairs').replaceChildren();
  const fill=()=>{
    if($('pairs').childElementCount)return;
    for(const row of [...rows].reverse()){
      const tr=$('pairs').insertRow();
      tr.insertCell().append(sample(row));
      for(const n of [row.sum,row.value,row.n,row.skip])tr.insertCell().textContent=num(n);
    }
  };
  const details=$('pairs').closest('details');
  details.ontoggle=()=>{if(details.open)fill()};
  if(details.open)fill();
  $('csv').onclick=()=>{
    const csv=['beach,indicator,day,prior_days,precipitation_mm,median_cfu_per_100ml,numeric_samples,omitted_samples',
     ...rows.map(r=>[beach,$('marker').value,r.day,$('lag').value,r.sum,r.value,r.n,r.skip].join(','))].join('\n');
    const a=link('',URL.createObjectURL(new Blob([csv],{type:'text/csv'})));a.download=beach+'-precipitation.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500);
  };
  redraw=draw;update();
}
function render(){
  const [beach,marker,season,lag,amount]=filters.map(k=>$(k).value);
  $('out').hidden=true;redraw=null;$('missing').textContent='';
  if(!$('amount').checkValidity()||!amount){$('rain-status').textContent='Choose a wet threshold of 0.1 to 1,000 mm.';return}
  history.replaceState(null,'','?'+new URLSearchParams({beach,marker,season,lag,amount}));
  const {city,name,series}=archive.beaches[beach],station=archive.stations[city];
  const {rows,omitted,missing,unmeasured,bins}=summarize(series[marker],season,+lag,+amount);
  const s=index.cities[city];
  $('notices').href=s.advisory;
  $('source').replaceChildren(link(s.dataset,s.source),' · ',link(s.publisher+' licence',s.license),
    ' · Checked '+archive.samplesChecked+'. Weather from ',link(station.name,station.url),' ('+station.id+'), retrieved '+archive.retrieved+'.');
  $('missing').textContent=num(omitted)+' non-numeric samples excluded. '+num(unmeasured)+' days without a numeric result. '+num(missing)+' other days lacked complete precipitation data.';
  $('rain-status').textContent=rows.length?num(rows.length)+' matched days · '+rows[0].day+' to '+rows.at(-1).day+' · '+station.name+' weather station':'No matched days. Try another beach or season.';
  if(!rows.length)return;
  $('out').hidden=false;
  $('question').textContent=name+' · '+marker;
  const [dry,,wet]=bins;
  const d=wet.value-dry.value;
  $('answer').textContent=wet.count&&dry.count?
    (d===0?'Wet and dry groups had the same median.':'After at least '+amount+' mm, the median was '+num(Math.abs(d))+' CFU/100 mL '+(d>0?'higher':'lower')+' than after dry weather.')+
    (Math.min(dry.count,wet.count)<5?' A group has fewer than five sampling days. Interpret cautiously.':''):
    'This selection needs more dry or wet days for a comparison. Try a different threshold.';
  $('bins').replaceChildren();
  const max=Math.max(1,...bins.map(b=>b.value));
  bins.forEach((bin,i)=>{
    const row=node('div');row.className='rain-bar';
    const bar=node('i'),track=node('div');track.append(bar);
    bar.style.width=(100*bin.value/max)+'%';
    row.append(node('span',['Dry · 0 mm','>0 to <'+amount+' mm','≥'+amount+' mm'][i]+' · '+num(bin.count)+' days'),track,node('strong',bin.count?num(bin.value):'—'));
    $('bins').append(row);
  });
  const info={
    city, checked:archive.samplesChecked, notices:[[city,s.advisory]],
    measure:'Daily median · Rain over '+lag+' preceding '+(lag==='1'?'day':'days'),
  };
  $('group-context').replaceChildren(context({
    ...info, day:rows.at(-1).day, label:'Newest matched sample',
    measure:info.measure.replace('Daily median','Median of daily medians'),
  }));
  chart(rows,beach,info);
}
try{
  [archive,index]=await Promise.all(['rain','index'].map(async name=>(await fetch('../data/'+name+'.json')).json()));
  set('beach',Object.entries(archive.beaches).map(([id,b])=>[id,b.city+' · '+b.name]),params.get('beach')||'toronto-sunnyside-beach');
  loadBeach(params.get('marker'),params.get('season'));
  if(['1','2','3'].includes(params.get('lag')))$('lag').value=params.get('lag');
  if(+params.get('amount')>0)$('amount').value=params.get('amount');
  for(const key of filters)$(key).onchange=()=>{
    if(key==='beach'||key==='marker')loadBeach($('marker').value,$('season').value);
    render();
  };
  window.addEventListener('resize',()=>redraw?.());render();
}catch(e){$('rain-status').textContent='The saved comparison could not load. Open All collections to see the original samples.'}
