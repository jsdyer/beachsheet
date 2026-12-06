export function paired(left,right,year) {
  const maps=[left,right].map(rows=>new Map(rows.filter(([d])=>d.startsWith(year+'-'))));
  return [...new Set([...maps[0].keys(),...maps[1].keys()])].sort().map(day=>({
    day, values:maps.map(m=>m.get(day)??null)
  }));
}

export function largestGap(rows) {
  let largest=-1,selected=null;
  for(const row of rows){
    const [a,b]=row.values;
    if(a===null||b===null)continue;
    const gap=Math.abs(a-b);
    if(gap>=largest){largest=gap;selected=row;}
  }
  return selected;
}
