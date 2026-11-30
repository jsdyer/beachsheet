import {dayFor, matchRows, displayValue} from './model.mjs';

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
  get('summary').textContent = n ? `${n.toLocaleString()} sample record${n === 1 ? '' : 's'} · ${missing} without a result · showing ${offset+1}–${offset+visible.length}` : 'No sample at this station on the selected date. Choose another date or all stations.';
  get('prev').hidden = offset < size;
  get('next').hidden = offset + size >= n;
  const qs = new URLSearchParams({beach:get('beach').value,year:get('year').value,date:day});
  if (station !== all) qs.set('station',station);
  get('permalink').href = '?' + qs.toString();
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
  for (const id of ['city','beach','year']) get(id).addEventListener('change', () => load(id));
  for (const id of ['date','station']) get(id).addEventListener('change', () => {offset = 0; render();});
  get('prev').addEventListener('click', () => {offset -= size; render();});
  get('next').addEventListener('click', () => {offset += size; render();});
} catch {
  get('summary').textContent += ' The interactive archive could not load. The saved beach histories are available below.';
}
