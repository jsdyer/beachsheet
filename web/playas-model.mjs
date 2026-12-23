const formatter = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'America/Montevideo', year: 'numeric', month: 'short', day: 'numeric',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
})

export function local(iso) {
  if (!iso || !Number.isFinite(Date.parse(iso))) return 'unknown'
  return formatter.format(new Date(iso))
}

export function expiryLabel(until, now) {
  if (local(until) === 'unknown') return 'Expiry unavailable'
  return (Date.parse(until) <= now ? 'Expired ' : 'Listed expiry ') + local(until)
}

export function flagLabels(station, now) {
  const safety = {red: 'Red', green: 'Green', yellow: 'Yellow', black: 'Black'}
  return [
    ['Sea flag', safety[station.safety] ?? 'No report', station.safety ? expiryLabel(station.safety_until, now) : 'Conditions unknown'],
    ['Sanitary flag', station.health === true ? 'Warning recorded' :
      station.health === false ? 'No warning recorded' : 'No report', expiryLabel(station.health_until, now)]
  ]
}

// Display labels only. New codes remain separate and immediately selectable.
const names = new Map(Object.entries({
  delcerro: 'del Cerro', delnacional: 'del Nacional', lacolorada: 'La Colorada',
  loscilindros: 'Los Cilindros', delosingleses: 'de los Ingleses',
  pajasblancas: 'Pajas Blancas', lamulata: 'La Mulata', puntaespinillo: 'Punta Espinillo',
  puntayeguas: 'Punta Yeguas', ramirez: 'Ramírez', santacatalina: 'Santa Catalina', malvin: 'Malvín'
}))

export function beaches(data) {
  const westFirst = (a, b) => (a.point?.[0] ?? 0) - (b.point?.[0] ?? 0) ||
      a.name.localeCompare(b.name, 'es')
  const groups = new Map(data.beach_codes.map(id => [id, {
    id, name: names.get(id) ?? id[0].toUpperCase() + id.slice(1), stations: []
  }]))
  const other = {id: '', name: 'Beach unspecified', stations: []}
  for (const s of data.stations) (groups.get(s.beach_id) ?? other).stations.push(s)
  for (const b of groups.values()) {
    b.stations.sort(westFirst)
    b.point = b.stations[0]?.point
  }
  const list = [...groups.values()].sort(westFirst)
  if (other.stations.length) list.push(other)
  return list
}

export function chooseBeach(list, id) {
  return list.find(b => b.id === id) ?? list.find(b => b.id === 'pocitos') ??
      list.find(b => b.stations.length > 1 && b.id) ??
      list.find(b => b.stations.length && b.id) ?? list[0]
}

// Local equirectangular projection. Only supplied points are drawn.
export function plot(list) {
  const points = list.flatMap(b => b.stations).filter(s => s.point)
  if (!points.length) return []
  const x = points.map(b => b.point[0] * Math.cos(35 * Math.PI / 180))
  const y = points.map(b => -b.point[1])
  const width = Math.max(...x) - Math.min(...x)
  const height = Math.max(...y) - Math.min(...y)
  const scale = Math.min(560 / (width || .001), 108 / (height || .001))
  return points.map((b, i) => ({
    id: b.beach_id || '', x: 310 + (x[i] - Math.min(...x) - width / 2) * scale,
    y: 73 + (y[i] - Math.min(...y) - height / 2) * scale
  }))
}
