export function median(values){
  if(!values.length)return null;
  const sorted=[...values].sort((a,b)=>a-b),m=sorted.length/2;
  return (sorted[Math.ceil(m)-1]+sorted[Math.floor(m)])/2;
}
export function summarize(records,season,lag,threshold){
  const rows=[],groups=[[],[],[]];
  let omitted=0,missing=0,unmeasured=0;
  for(const [day,value,n,skip,...mm] of records){
    if(!day.startsWith(season))continue;
    omitted+=skip;
    if(!Number.isFinite(value)){unmeasured++;continue}
    const before=mm.slice(0,lag);
    if(before.length!==lag||!before.every(Number.isFinite)){missing++;continue}
    const sum=+before.reduce((a,b)=>a+b,0).toFixed(2);
    const group=sum===0?0:sum<threshold?1:2;
    rows.push({day,value,n,skip,sum,group});groups[group].push(value);
  }
  return {rows,omitted,missing,unmeasured,bins:groups.map(g=>({count:g.length,value:median(g)}))};
}
