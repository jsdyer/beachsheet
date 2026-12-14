import test from 'node:test';
import assert from 'node:assert/strict';
import {age} from '../web/status.mjs';

test('age follows the local calendar even when the visitor is elsewhere',()=>{
  const instant=new Date('2026-12-14T05:30:00Z');
  assert.equal(age('2026-12-13','Metro Vancouver',instant),'today');
  assert.equal(age('2026-12-13','Toronto',instant),'1 day ago');
  assert.equal(age('2026-12-11','Halifax',instant),'3 days ago');
  assert.equal(age('2026-03-07','Ottawa',new Date('2026-03-09T04:15:00Z')),'2 days ago');
});
test('never imply freshness for missing, invalid or future evidence',()=>{
  const now=new Date('2026-12-14T10:00:00Z');
  for(const date of ['', '2026-02-30','2026-12-15',null])assert.equal(age(date,'Toronto',now),'age unknown');
  assert.equal(age('2026-12-14','Unmapped',now),'age unknown');
});
