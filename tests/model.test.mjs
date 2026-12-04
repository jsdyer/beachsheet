import test from 'node:test';
import assert from 'node:assert/strict';
import {dayFor,matchRows,displayValue} from '../web/model.mjs';
const rows=[['2024-06-01','A','E. coli','CFU/100 mL','0',1],['2024-06-01','B','E. coli','CFU/100 mL','ND',2],['2024-06-02','B','E. coli','CFU/100 mL',null,1]];
test('prefer reported date and allow explicit blank day or full season',()=>{
  assert.equal(dayFor(rows),'2024-06-01'); assert.equal(dayFor(rows,'2024-06-02'),'2024-06-02'); assert.equal(dayFor(rows,'all'),'all');
});
test('preserve non-detect, zero, comparator and missing',()=>{
  assert.deepEqual(rows.map(displayValue),['0','ND (limit 2)','No result recorded']); assert.equal(displayValue([...rows[0].slice(0,4),'>500',1]),'>500');
});
test('preserve duplicate samples, filter both controls',()=>{
  assert.equal(matchRows([...rows,rows[0]],'2024-06-01','A').length,2); assert.equal(matchRows(rows,'all','B')[0][0],'2024-06-02');
});

import {reading,panels,seasonPeak} from '../web/model.mjs';
const limits={'E. coli':235,Enterococci:70};
const sample=(value,indicator='E. coli',unit='CFU/100 mL')=>['2024-07-25','A',indicator,unit,value,2];
test('compare only exact matching values and keep the threshold inclusive',()=>{
  const values=['0','42','54','235','236',null,'ND','>500','<2'];
  const [p]=panels(values.map(v=>sample(v)),limits);
  assert.equal(p.count,5);
  assert.equal(p.above,1);
  assert.deepEqual(p.items.map(r=>r.relation),['Below','Below','Below','At','Above','Missing','Non-detect','Bound','Bound']);
  assert.equal(reading(sample('54','E. coli','MPN/100 mL'),limits).value,null);
  assert.equal(reading(sample('54','Unknown'),limits).ref,null);
  assert.equal(reading(sample('12x'),limits).value,null);
});
test('separate organisms, compute a numeric peak and accept a new configured indicator',()=>{
  const mixed=[sample('80'),sample('80','Enterococci')];
  assert.deepEqual(panels(mixed,limits).map(p=>p.above),[0,1]);
  assert.equal(seasonPeak(mixed,limits),null);
  assert.equal(seasonPeak([sample('80'),sample('100'),sample('>500')],limits).value,100);
  assert.equal(seasonPeak([sample(null)],limits),null);
  assert.equal(reading(sample('85','Example'),{Example:84}).relation,'Above');
});
