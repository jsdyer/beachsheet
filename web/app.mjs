import {chart} from './scale.mjs';
import {dayFor, matchRows, displayValue, seasonPeak} from './model.mjs';

const get = id => document.getElementById(id);
const all = 'all';
const size = 40;
const fallback = 'toronto-marie-curtis-park-east-beach';
let index, rows = [], offset = 0, version = 0;

async function json(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error('Source snapshot unavailable');
  return response.json();
}

function options(id, entries, preferred) {
  const select = get(id);
  select.replaceChildren(...entries.map(([key, name]) => new Option(name, key)));
  if (entries.some(([key]) => key === preferred)) select.value = preferred;
  return select.value;
}

function distinct(col) {
  return [...new Set(rows.map(row => row[col]))].sort();
}

function render() {
  const day = get('date').value, station = get('station').value;
  const result = matchRows(rows, day, station);
  const visible = result.slice(offset, offset + size);
  const key = get('beach').value;
  const limits = JSON.parse(get('scale').dataset.limits);
  const city = index.beaches[key].city;
  chart(get('scale'),visible,index.beaches[key].name,day,limits, {
    city, checked:index.checked_at, notice:index.cities[city].advisory,
  });
  const selected = matchRows(rows,all,station);
  const days = [...new Set(selected.map(r=>r[0]))];
  const i = days.indexOf(day);
  for (const [id,next] of [['earlier',days[i+1]],['later',days[i-1]]]) {
    get(id).disabled = i === -1 || !next;
    get(id).onclick = () => selectDay(next);
  }
  const peak = seasonPeak(selected,limits);
  get('peak').hidden = !peak;
  if (peak) {
    get('peak').textContent = 'Highest exact '+peak.row[2]+' this season · '+peak.value.toLocaleString('en-CA');
    get('peak').onclick = () => selectDay(peak.row[0]);
  }
  get('guide').textContent = cityNote(index.beaches[key].city);
  const tbody = get('samples');
  tbody.replaceChildren(...visible.map(row => {
    const tr = document.createElement('tr');
    for (const cell of [row[0], row[1], row[2], displayValue(row), row[3]]) {
      const td = document.createElement('td');
      td.textContent = cell;
      tr.append(td);
    }
    return tr;
  }));
  const n = result.length;
  const missing = result.filter(r => r[4] === null).length;
  const absent = missing ? ` · ${missing} without a result` : '';
  const example = key === fallback && !get('station-options').open && !location.search;
  get('summary').textContent = n
    ? `${example ? 'Example · ' : ''}${city} · showing ${offset+1}–${offset+visible.length} of ${n.toLocaleString()}${absent}`
    : 'No sample at this station on the selected date. Choose another date or all stations.';
  get('prev').hidden = offset < size;
  get('next').hidden = offset + size >= n;
  const qs = new URLSearchParams({beach:get('beach').value,year:get('year').value,date:day});
  if (station !== all) qs.set('station',station);
  get('permalink').href = '?' + qs.toString() + '#scale';
  get('browse').hidden = get('interpret').hidden = false;
  get('station-source').href = index.cities[index.beaches[key].city].source;
  get('current').href = index.cities[index.beaches[key].city].advisory;
  get('current').textContent = index.beaches[key].city+' notices';
}

function cityNote(city) {
  return city === 'Halifax' ? 'Halifax adopted the updated guidance in 2024. It also checks a five-sample geometric mean. Earlier years use the same scale here for context.'
    : 'The national reference gives context for each station. Toronto Public Health considers the beach as a whole and may use different criteria.';
}

function selectDay(day) {
  get('date').value = day;
  offset = 0;
  render();
}

async function load(from, preset = {}) {
  const token = ++version;
  const city = get('city').value;
  if (from === 'city') {
    const beaches = Object.entries(index.beaches).filter(([, b]) => b.city === city);
    const preferred = preset.beach ?? (city === 'Halifax' ? 'halifax-chocolate-lake-beach' : fallback);
    options('beach', beaches.map(([key,b]) => [key,b.name]), preferred);
  }
  const key = get('beach').value;
  const beach = index.beaches[key];
  if (from !== 'year') options('year', beach.years.map(y => [y,y]), preset.year ?? beach.last_reported?.slice(0,4));
  const year = get('year').value;
  get('place').textContent = beach.name;
  get('summary').textContent = 'Loading samples…';
  get('scale').replaceChildren();
  get('browse').hidden = get('interpret').hidden = true;
  get('samples').replaceChildren();
  get('date').disabled = get('station').disabled = true;
  get('permalink').hidden = get('prev').hidden = get('next').hidden = true;
  try {
    const season = await json('data/' + encodeURIComponent(key) + '/' + encodeURIComponent(year) + '.json');
    if (token !== version) return;
    rows = season;
    const date = dayFor(rows, preset.date);
    options('date', [[all,'All dates'],...distinct(0).reverse().map(d => [d,d])], date);
    options('station', [[all,'All stations'],...distinct(1).map(s => [s,s])], preset.station);
    get('date').disabled = get('station').disabled = get('permalink').hidden = false;
    offset = 0;
    render();
  } catch {
    if (token === version) get('summary').textContent = 'This season could not be loaded. Select another season or reload to retry.';
  }
}

try {
  index = await json('data/index.json');
  const preset = Object.fromEntries(new URLSearchParams(location.search));
  const beach = Object.hasOwn(index.beaches, preset.beach) ? preset.beach : fallback;
  options('city', Object.keys(index.cities).map(c => [c,c]), index.beaches[beach].city);
  await load('city',{...preset,beach});
  if (preset.beach || preset.year || preset.date || preset.station || location.hash === '#stations') {
    get('station-options').open = true;
  }
  if (location.hash === '#scale') get('scale').scrollIntoView();
  for (const id of ['city','beach','year']) get(id).addEventListener('change', () => load(id));
  for (const id of ['date','station']) get(id).addEventListener('change', () => {offset = 0; render();});
  get('prev').addEventListener('click', () => {offset -= size; render();});
  get('next').addEventListener('click', () => {offset += size; render();});
} catch {
  get('summary').textContent += ' The interactive archive could not load. The saved beach histories are available below.';
}
