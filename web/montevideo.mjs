import {beaches, chooseBeach, flagLabels, local, plot} from './playas-model.mjs'

const byId = id => document.getElementById(id)
const select = byId('beach')
const notice = byId('receipt')
const url = id => '?' + new URLSearchParams({beach: id})

function text(tag, value) {
  const el = document.createElement(tag)
  el.textContent = value
  return el
}

function draw(list, selected, choose) {
  const dots = plot(list)
  const svg = byId('locator')
  svg.closest('figure').hidden = !dots.length
  svg.replaceChildren()
  for (const beach of list) {
    const points = dots.filter(p => p.id === beach.id)
    if (!points.length) continue
    const link = document.createElementNS(svg.namespaceURI, 'a')
    link.setAttribute('href', url(beach.id))
    link.setAttribute('aria-label', beach.name)
    if (beach.id === selected.id) link.setAttribute('aria-current', 'true')
    const title = document.createElementNS(svg.namespaceURI, 'title')
    title.textContent = beach.name
    link.append(title)
    for (const p of points) {
      const mark = document.createElementNS(svg.namespaceURI, 'circle')
      mark.setAttribute('cx', p.x)
      mark.setAttribute('cy', p.y)
      mark.setAttribute('r', p.id === selected.id ? 10 : 5)
      mark.setAttribute('fill', p.id === selected.id ? '#ffb64e' : '#a5e0db')
      link.append(mark)
    }
    link.onclick = event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
      event.preventDefault()
      select.value = beach.id
      choose(0)
      svg.querySelector('[aria-current]').focus({preventScroll: true})
    }
    svg.append(link)
  }
  byId('plot-label').textContent = 'Select a dot · ' + dots.length + ' station locations, north up. ' +
    (dots.some(p => p.id === selected.id) ? selected.name + ' in amber. Nearby points can overlap.' : 'Selection has no mapped stations.')
}

function stationCard(station, showBeach, now) {
  const card = document.createElement('article')
  card.append(text('h3', station.name))
  if (showBeach) card.append(text('p', 'Reported beach · ' + (station.beach || 'Unknown')))
  if (station.address) card.append(text('p', station.address))
  const pair = document.createElement('div')
  for (const [label, value, expiry] of flagLabels(station, now)) {
    const flag = document.createElement('div')
    flag.append(text('small', label), text('strong', value), text('small', expiry))
    pair.append(flag)
  }
  card.append(pair)
  if (station.health && station.cause) {
    const cause = text('span', station.cause)
    cause.lang = 'es'
    const p = text('p', 'Reported reason · ')
    p.append(cause)
    if (station.cause.toLowerCase() === 'lluvias') p.append(' (rain)')
    card.append(p)
  }
  const info = text('small', station.id)
  if (station.point) {
    const [lng, lat] = station.point
    const link = text('a', 'View station on OpenStreetMap ↗')
    link.href = 'https://www.openstreetmap.org/?mlat=' + lat + '&mlon=' + lng + '#map=17/' + lat + '/' + lng
    link.referrerPolicy = 'no-referrer'
    info.append(' · ', link)
  }
  card.append(info)
  return card
}

function show(data, status) {
  if (!data.beach_codes.length || !data.stations.length || data.checked_at !== status.checked_at ||
      data.stations.length !== status.count || data.beach_codes.length !== status.beaches ||
      local(data.checked_at) === 'unknown') throw new Error()
  const list = beaches(data)
  for (const b of list) select.add(new Option(b.name + ' (' + b.stations.length + ')', b.id))
  const requested = new URLSearchParams(location.search).get('beach')
  const start = chooseBeach(list, requested)
  select.value = start.id
  let missing = requested !== null && start.id !== requested

  function render() {
    const now = Date.now()
    const elapsed = now - Date.parse(data.checked_at)
    const warning = !status.ok ? 'Update failed ' + local(status.attempted_at) + '. Showing an earlier snapshot. ' :
      elapsed < 0 || elapsed > 36 * 3600000 ? 'Capture age needs review. ' : ''
    notice.textContent = warning + 'Captured ' + local(data.checked_at) + ' · Montevideo time · ' +
      status.beaches + ' beaches · ' + status.count + ' stations' +
      (missing ? '. Requested beach unavailable. Showing a different beach.' : '')
    notice.classList.toggle('retained', !!warning || missing)
    const selected = list[select.selectedIndex]
    draw(list, selected, change)
    byId('previous').disabled = select.selectedIndex === 0
    byId('next').disabled = select.selectedIndex === list.length - 1
    byId('beach-name').textContent = selected.name
    const undated = selected.stations.some(s => (s.health !== null && !s.health_until) ||
                                             (s.safety && !s.safety_until))
    byId('detail').textContent = undated
      ? 'Some flags lack expiry times. The city’s records cannot tell us whether those flags are still flying.'
      : 'Flags can change between checks. The city’s live map has the latest information.'
    byId('share').href = url(selected.id)
    byId('snapshot').textContent = selected.stations.length
      ? 'Archived flags · ' + local(data.checked_at) + ' · ' + selected.stations.length +
        (selected.stations.length === 1 ? ' station' : ' stations')
      : 'No matching station in this capture. This does not establish whether a lifeguard was present.'
    byId('towers').replaceChildren(...selected.stations.map(s => stationCard(s, !selected.id, now)))
  }

  function change(delta) {
    select.selectedIndex += delta
    missing = false
    history.replaceState(null, '', url(select.value))
    render()
  }
  select.addEventListener('change', () => change(0))
  byId('previous').onclick = () => change(-1)
  byId('next').onclick = () => change(1)
  render()
  byId('coast').hidden = false
  // Keep expiry labels accurate without polling the provider or disrupting focus.
  const update = () => {
    if (!document.hidden && !byId('towers').contains(document.activeElement) &&
        !byId('locator').contains(document.activeElement)) render()
  }
  setInterval(update, 60000)
  document.addEventListener('visibilitychange', update)
}

async function read(file) {
  const response = await fetch(file, {cache: 'no-cache'})
  if (!response.ok) throw new Error()
  return response.json()
}

notice.textContent = 'Opening the municipal snapshot…'
try {
  const status = await read('status.json')
  if (status.checked_at) show(await read('data.json'), status)
  else notice.textContent = 'No verified snapshot available. Check the city’s live map above.'
} catch {
  notice.textContent = 'The snapshot could not be verified. Reload this page or check the city’s live map above.'
}
