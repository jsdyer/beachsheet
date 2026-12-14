import {age} from './status.mjs';
const notice=document.querySelector('.sample-context');
const {day,city}=notice.dataset;
function stamp(target, date){
  target.querySelector('strong').textContent='Result date · '+date+' · '+age(date, city);
}
stamp(notice, day);
function reveal(){
  document.querySelector('.row-context')?.remove();
  const row=document.getElementById(location.hash.slice(1));
  const group=row?.closest('details');
  if(!group)return;
  group.open=true;
  // Keep the latest chart's own date intact when a link targets an older table row.
  const tr=document.createElement('tr'), detail=document.createElement('div');
  tr.className='row-context';
  detail.className='sample-context';
  detail.append(...Array.from(notice.children, element=>element.cloneNode(true)));
  stamp(detail, row.id.slice(1));
  if(row.cells[1].textContent==='—')detail.querySelector('span').append(' · No result recorded');
  const cell=tr.insertCell();
  cell.colSpan=2;
  cell.append(detail);
  row.after(tr);
  row.scrollIntoView({block:'center'});
}
reveal();
window.addEventListener('hashchange',reveal);
