import {test} from 'node:test';
import assert from 'node:assert/strict';
import {summarize} from '../web/rain-model.mjs';
test('Each day counts equally, missing precipitation is never dry',()=>{
  const rows=[['2025-06-01',0,2,1,0,0,null],['2025-06-02',18,6,0,0,0,1],
    ['2025-06-03',200,1,0,1.1,3.9,0],['2025-06-04',null,0,5,1,1,1]];
  const a=summarize(rows,'2025',2,5);
  assert.equal(a.bins[0].value,9);assert.equal(a.bins[2].value,200);
  assert.equal(a.omitted,6);assert.equal(a.unmeasured,1);
  const b=summarize(rows,'',3,5);assert.equal(b.missing,1);assert.equal(b.bins[0].value,null);
  assert.equal(summarize(rows,'2024',1,1).rows.length,0);
});
