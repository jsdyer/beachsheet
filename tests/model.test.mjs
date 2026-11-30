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
