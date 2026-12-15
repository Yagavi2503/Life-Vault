const assert = require('node:assert/strict');
const parse = require('./activity');
const header = 'date,steps,active_kcal\n';
const row = '2026-01-10,3200,125.4';
assert.equal(parse(header + row)[0].energy, 125.4);
assert.equal(parse('steps,date,active_kcal\n0,2026-02-11,0')[0].steps, 0);
for (const input of [header, row, header + row + '\n' + row, header + '2026-02-30,1,0',
                     header + '2026-01-01,-1,0',header + '2026-01-01,2,']) {
  assert.throws(() => parse(input));
}
