// These are calendar dates at the beach. Subtract nominal days so DST and the
// viewer's timezone do not move an observation to a different day.
const zones = {
  Halifax: 'America/Halifax',
  Toronto: 'America/Toronto',
  Ottawa: 'America/Toronto',
  'Metro Vancouver': 'America/Vancouver',
};
export function age(day, city, now = new Date()) {
  if (!Object.hasOwn(zones, city) || !/^\d{4}-\d\d-\d\d$/.test(day)
      || !Number.isFinite(Date.parse(day)) || new Date(day).toISOString().slice(0, 10) !== day)
    return 'age unknown';
  const fields = new Intl.DateTimeFormat('en-CA', {
    timeZone: zones[city], year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(now);
  const parts = Object.fromEntries(fields.map(({type,value}) => [type,value]));
  const days = (Date.parse(parts.year+'-'+parts.month+'-'+parts.day) - Date.parse(day)) / 86400000;
  if (days < 0) return 'age unknown';
  return days === 0 ? 'today' : days.toLocaleString('en-CA') + (days === 1 ? ' day ago' : ' days ago');
}

export function context({day, city, label, measure, checked, notices}) {
  const strip = document.createElement('div');
  strip.className = 'sample-context';
  const info = document.createElement('div');
  const date = document.createElement('strong');
  date.textContent = label + ' · ' + day + ' · ' + age(day, city);
  const details = document.createElement('span');
  details.textContent = measure;
  const status = document.createElement('small');
  status.textContent = (checked ? 'Source checked ' + checked.slice(0,10) + ' · ' : '') + 'Current conditions unknown';
  info.append(date, details, status);
  strip.append(info);
  for (const [name, href] of notices) {
    const button = document.createElement('a');
    button.textContent = name + ' notices';
    button.href = href;
    strip.append(button);
  }
  return strip;
}
