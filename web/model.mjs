export function dayFor(rows, requested) {
  const dates = [...new Set(rows.map(row => row[0]))].sort().reverse();
  if (requested === 'all' || dates.includes(requested)) return requested;
  return [...rows].reverse().find(row => row[4] !== null)?.[0] ?? dates[0] ?? 'all';
}

export function matchRows(rows, day, station) {
  return rows.filter(row => (day === 'all' || row[0] === day)
    && (station === 'all' || row[1] === station))
    .sort((a, b) => b[0].localeCompare(a[0]) || a[1].localeCompare(b[1]));
}

export function displayValue(row) {
  if (row[4] === null) return 'No result recorded';
  if (row[4] === 'ND' && row[5] !== null) return `ND (limit ${row[5]})`;
  return row[4];
}

// Only compare like-for-like station measurements. A bound, ND or missing
// reading stays in the display without becoming an exact value.
export function reading(row, limits) {
  const ref = row[3] === 'CFU/100 mL' && Object.hasOwn(limits,row[2]) ? limits[row[2]] : null;
  const raw = String(row[4] ?? '').trim();
  const n = /^\d+(?:\.\d+)?$/.test(raw) ? Number(raw) : null;
  const value = Number.isFinite(n) && ref ? n : null;
  const relation = value !== null ? (value > ref ? 'Above' : value === ref ? 'At' : 'Below')
    : row[4] === null ? 'Missing' : raw === 'ND' ? 'Non-detect'
    : /^[<>]/.test(raw) ? 'Bound' : 'Uncompared';
  return {row,ref,value,relation};
}

export function panels(rows, limits) {
  const groups = new Map();
  for (const row of rows) {
    const key = JSON.stringify(row.slice(2,4));
    if (!groups.has(key)) groups.set(key,[]);
    groups.get(key).push(reading(row,limits));
  }
  return Array.from(groups.values(), items => {
    const {ref,row} = items[0];
    const exact = items.filter(r=>r.value !== null);
    const max = Math.max(ref * 1.2, ...exact.map(r=>r.value));
    const step = 10 ** Math.max(0,Math.floor(Math.log10(max || 1)));
    const end = Math.ceil(max / step) * step;
    return {indicator:row[2], units:row[3], ref, items, end,
      above:exact.filter(r=>r.value > ref).length, count:exact.length};
  });
}

export function seasonPeak(rows,limits) {
  const exact = rows.map(r=>reading(r,limits)).filter(r=>r.value !== null);
  if (new Set(exact.map(r=>r.row[2])).size !== 1) return null;
  return exact.reduce((a,b)=>a.value > b.value ? a : b);
}
