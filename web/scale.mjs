import {context} from './status.mjs';
import {displayValue,panels} from './model.mjs';

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

export function chart(target, rows, beach, day, limits, {city, checked, notice}) {
  target.replaceChildren();
  for (const {indicator,units,ref,items,end,above,count} of panels(rows,limits)) {
    const latest = items.map(({row}) => row[0]).sort().at(-1);
    const missing = items.every(({row}) => row[4] === null);
    target.append(context({
      city, day:latest, checked, label:day === 'all' ? 'Newest sample shown' : 'Sample date',
      measure:'Individual station samples' + (missing ? ' · No results recorded' : ''),
      notices:[[city, notice]],
    }));
    const box = el('figure',undefined,'panel');
    box.append(el('p',day === 'all' ? 'Dates shown on this page' : day,'stamp'),
      el('figcaption',beach),el('p',indicator+' · '+units,'unit'));
    if (!ref) {
      box.append(el('p','No matching reference for this indicator and unit. See the original readings below.'));
      target.append(box);
      continue;
    }
    const pct = n => (100*n/end)+'%';
    box.style.setProperty('--line-at',pct(ref));
    box.append(el('p','The vertical mark is Health Canada’s single-sample reference of '+ref+'. Lower counts generally suggest less evidence of fecal contamination.'));
    const axis = el('div',undefined,'axis');
    axis.append(el('span','0'),el('strong',String(ref)),el('span',end.toLocaleString('en-CA')));
    // When a very large value puts the reference near zero, keep the
    // number in the written legend so the two labels never collide.
    if (ref/end < .15) axis.querySelector('strong').hidden = true;
    box.append(axis);
    for (const {row,value,relation} of items) {
      const line = el('div',undefined,'reading');
      const station = el('span',row[1],'station');
      if (day === 'all') station.append(el('small',row[0]));
      const track = el('span',undefined,'track');
      track.setAttribute('aria-hidden','true');
      if (value !== null) {
        const bar = el('span',undefined,value>ref?'bar high':'bar');
        bar.style.width = pct(value);
        track.append(bar);
      } else track.classList.add('unplotted');
      const result = el('span',undefined,'value');
      result.append(el('strong',displayValue(row)),el('small',relation));
      line.append(station,track,result);
      box.append(line);
    }
    const summary = count ? above+' of '+count+' exact reading'+(count===1?'':'s')+' above '+ref+'.'
      : 'No exact readings to compare.';
    box.append(el('p',summary,'verdict'));
    if (items.length > count) box.append(el('p','Striped rows have no exact count to plot. A blank or non-detect does not establish zero.'));
    box.append(el('p','Historical samples only. Check local notices and signs before swimming.','warning'));
    target.append(box);
  }
}

const saved = document.querySelector('[data-saved]');
if (saved) chart(saved,JSON.parse(saved.dataset.saved),saved.dataset.beach,saved.dataset.day,JSON.parse(saved.dataset.limits),saved.dataset);
