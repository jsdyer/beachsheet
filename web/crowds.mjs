const $ = id => document.getElementById('crowds-' + id)
const node = (tag, text, css) => {
  const el = document.createElement(tag)
  if (text != null) el.textContent = text
  if (css) el.className = css
  return el
}
const params = new URLSearchParams(location.search)
function link(state) {
  const url = new URL(location.href)
  url.search = new URLSearchParams(state)
  url.hash = 'crowds'
  $('link').href = url.href
}

const fmt = n => n.toLocaleString('en-CA')
const ranking = (rows,y) => rows.filter(r=>r.year===y).sort((a,b)=>b.count-a.count || a.beach.localeCompare(b.beach))
const rank = (sorted,r) => 1 + sorted.filter(x=>x.count>r.count).length

function plot(container,items,describe,selected,pick) {
  const peak = Math.max(1,...items.map(r=>r.count||0))
  container.replaceChildren(...items.map(r=>{
    const btn=node('button'), bar=node('i')
    btn.append(node('span',describe(r)),node('b',r.count==null?'—':fmt(r.count)),bar)
    bar.style.width = ((r.count||0)/peak*100)+'%'
    btn.setAttribute('aria-pressed',String(selected(r)))
    btn.onclick=()=>{
      pick(r)
      container.querySelector('[aria-pressed=true]')?.focus({preventScroll:true})
    }
    return btn
  }))
  const active=container.querySelector('[aria-pressed=true]')
  if (active) {
    const offset=active.getBoundingClientRect().top-container.getBoundingClientRect().top
    if (offset<0 || offset+active.offsetHeight>container.clientHeight)
      container.scrollTop += offset-container.clientHeight/2
  }
}

function start({rows,defaults}) {
  const years=[...new Set(rows.map(r=>r.year))].sort((a,b)=>a-b)
  const beaches=[...new Set(rows.map(r=>r.beach))].sort()
  $('pick').replaceChildren(...beaches.map(b=>new Option(b,b)))
  $('year').replaceChildren(...years.slice().reverse().map(y=>new Option(y,y)))
  if (beaches.includes(defaults.beach)) $('pick').value=defaults.beach
  if (beaches.includes(params.get('shore'))) $('pick').value=params.get('shore')
  if (years.includes(+params.get('summer'))) $('year').value=params.get('summer')
  $('time').max=years.length-1
  function render(revealed=false,guess=null) {
    const y=+$('year').value, beach=$('pick').value
    const sorted=ranking(rows,y)
    const current=sorted.find(r=>r.beach===beach)
    const standing=current ? rank(sorted,current) : null
    $('rank').replaceChildren(...sorted.map((_,i)=>new Option('#'+(i+1),i+1)))
    $('rank').disabled=!current
    if (guess) $('rank').value=guess
    $('reveal').textContent=current?'Reveal the standings':'See reported beaches'
    $('show').hidden=!revealed
    $('record').textContent=''
    link({shore:beach,summer:y,...(revealed?{standings:1}:{})})
    const missing=beach+' has no published count in '+y+'.'
    if (!revealed) {
      $('answer').textContent=current?'Make your pick from '+sorted.length+' beaches in '+y+'.':missing
      return
    }
    const result=guess && current ? (guess===standing?'Right on! ':'Your pick was #'+guess+'. ') : ''
    $('answer').textContent=current?result+beach+' ranked #'+standing+' of '+sorted.length+
      ' in '+y+' with a count of '+fmt(current.count)+'.':missing
    $('time').value=years.indexOf(y)
    $('time').setAttribute('aria-valuetext',String(y))
    $('prev').disabled=y===years[0]
    $('next').disabled=y===years.at(-1)
    $('season').textContent=y
    $('boardtitle').textContent=y+' · All reported beaches'
    $('historytitle').textContent=beach+' · All summers'
    const history=years.slice().reverse().map(year=>rows.find(r=>r.beach===beach&&r.year===year) || {year})
    plot($('board'),sorted,r=>'#'+rank(sorted,r)+' '+r.beach,r=>r.beach===beach,r=>{
      $('pick').value=r.beach
      render(true)
    })
    plot($('history'),history,r=>r.year+(r.count==null?' · No count':' · #'+rank(ranking(rows,r.year),r)),
      r=>r.year===y,r=>selectYear(r.year))
    $('record').textContent=(current?'Row '+current.row+' · '+beach+' · '+y+' · '+fmt(current.count)+'. ':'')+
      'Leader · '+sorted[0].beach+' · '+fmt(sorted[0].count)+' (row '+sorted[0].row+').'
  }
  function selectYear(year) {
    $('year').value=year
    render(true)
  }
  $('pick').onchange=$('year').onchange=()=>render()
  $('rank').onchange=()=>{
    $('show').hidden=true
    $('answer').textContent='Ready to check your pick?'
    $('record').textContent=''
    link({shore:$('pick').value,summer:$('year').value})
  }
  $('reveal').onclick=()=>render(true,+$('rank').value)
  $('time').oninput=()=>selectYear(years[+$('time').value])
  $('prev').onclick=()=>selectYear(years[+$('time').value-1])
  $('next').onclick=()=>selectYear(years[+$('time').value+1])
  render(params.get('standings')==='1')
}

fetch(new URL('./crowds-2026-12-24.json', import.meta.url))
  .then(response => {
    if (!response.ok) throw Error('Could not load capture')
    return response.json()
  })
  .then(start)
  .catch(() => {
    $('error').hidden = false
    $('error').textContent = 'This capture could not load. Try reloading or open the publisher’s source below.'
  })
