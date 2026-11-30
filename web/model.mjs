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
