import test from 'node:test';
import assert from 'node:assert/strict';
import {paired,largestGap} from '../web/compare-model.mjs';
test('pair the union by exact date, retaining zero and missing results',()=>{
  const rows=paired([['2025-04-01',500],['2026-04-01',0],['2026-04-02',null]],
    [['2026-04-02',80],['2026-04-03',0],['2026-04-01',8]],'2026');
  assert.deepEqual(rows.map(r=>r.values),[[0,8],[null,80],[null,0]]);
  assert.equal(largestGap(rows).day,'2026-04-01');
  assert.equal(largestGap(rows.slice(1)),null);
});
test('compare before rounding and select the latest exact tie',()=>{
  const rows=[{day:'a',values:[2,1]},{day:'b',values:[1,2]},{day:'c',values:[1,1.999]}];
  assert.equal(largestGap(rows).day,'b');
});
