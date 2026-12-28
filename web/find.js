// Match only the local directory. Follow a published link, never a typed URL.
(() => {
  const byId = id => document.getElementById(id);
  const form = byId('find');
  const field = byId('beach-search');
  const box = byId('beach-matches');
  const more = byId('beach-more');
  const status = byId('beach-total');
  const normalize = value => value.normalize('NFD').replace(/\p{M}/gu, '')
    .toLowerCase().replace(/['’]/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const places = Array.from(box.querySelectorAll('li'), li => ({
    li, link:li.querySelector('a'),
    name:normalize(li.querySelector('strong').textContent + ' ' + li.querySelector('span').textContent)
  }));
  function update(submit = false, showAll = false) {
    const text = normalize(field.value);
    const words = text.split(' ');
    box.hidden = !submit && !showAll && !field.value.trim();
    if (box.hidden) return;
    const matches = !text && field.value.trim() ? []
      : places.filter(place => words.every(word => place.name.includes(word)));
    const limit = showAll ? matches.length : 5;
    const visible = new Set(matches.slice(0,limit));
    for (const place of places) place.li.hidden = !visible.has(place);
    status.textContent = matches.length
      ? matches.length + (matches.length === 1 ? ' match' : ' matches') + ' · latest archived results'
      : 'No matches. Try a shorter name, Toronto, Halifax, Ottawa or Metro Vancouver.';
    more.hidden = matches.length <= limit;
    if (showAll) matches[5]?.link.focus();
    else if (submit && matches.length === 1) matches[0].link.click();
    else if (submit && matches.length) matches[0].link.focus();
    else if (submit) field.focus();
  }
  form.addEventListener('submit', event => {
    event.preventDefault();
    update(true);
  });
  more.addEventListener('click', () => update(false,true));
  field.addEventListener('input', () => update());
  form.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !box.hidden) {
      event.preventDefault();
      field.value = '';
      update();
      field.focus();
    } else if (event.key === 'ArrowDown' && event.target === field && !box.hidden) {
      event.preventDefault();
      box.querySelector('li:not([hidden]) a')?.focus();
    }
  });
  form.hidden = false;
  update();
  window.addEventListener('pageshow', () => update());
})();
