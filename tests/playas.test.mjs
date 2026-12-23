import test from 'node:test'
import assert from 'node:assert/strict'
import {beaches, chooseBeach, flagLabels, local, plot} from '../web/playas-model.mjs'

test('a rain warning without expiry conveys no information about present conditions', () => {
  const now = Date.parse('2026-12-23T18:00:00Z')
  const blank = {health: true, safety: null, cause: 'Lluvias'}
  assert.deepEqual(flagLabels(blank, now), [
    ['Sea flag', 'No report', 'Conditions unknown'],
    ['Sanitary flag', 'Warning recorded', 'Expiry unavailable']
  ])
  const pair = flagLabels({...blank, safety: 'green', safety_until: '2026-12-23T18:00:00Z',
    health_until: '2026-12-23T21:00:00Z'}, now)
  assert.equal(pair[0][1], 'Green')
  assert.match(pair[0][2], /^Expired .*15:00/)
  assert.match(pair[1][2], /^Listed expiry .*18:00/)
  assert.equal(local('invalid'), 'unknown')
})

test('source codes control grouping, even for new or unmapped stations', () => {
  const data = {
    beach_codes: ['pocitos', 'nuevo', 'malvin'],
    stations: [
      {name: 'East', beach_id: 'pocitos', point: [-56.14, -34.91]},
      {name: 'West', beach_id: 'pocitos', point: [-56.15, -34.91]},
      {name: 'New', beach_id: 'nuevo', point: [-56.3, -34.91]},
      {name: 'Unmapped', beach_id: 'malvin', point: null},
      {name: 'Unnamed', beach_id: null, point: null}
    ]
  }
  const list = beaches(data)
  assert.deepEqual(list.map(b => b.name), ['Nuevo', 'Pocitos', 'Malvín', 'Beach unspecified'])
  assert.equal(chooseBeach(list, 'unknown').name, 'Pocitos')
  assert.equal(chooseBeach(list, 'nuevo').stations[0].name, 'New')
  assert.equal(chooseBeach(list, 'pocitos').stations[0].name, 'West')
  assert.equal(chooseBeach(list, '').stations[0].name, 'Unnamed')
  const dots = plot(list)
  assert.equal(dots.length, 3)
  assert.ok(dots.every(p => p.y === 73 && p.x > 0 && p.x < 620))
  assert.ok(dots[0].x < dots[1].x && dots[1].x < dots[2].x)
})
