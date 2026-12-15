const assert = require('node:assert/strict');
const bestMenu = require('./menu');
const {suggestions} = require('./planner');
const today = '2026-12-15';
const state = {food: [{name: 'rice', date: today}], votes: []};
const options = suggestions(state, [], today);
const plan = bestMenu(options, state.food, today);
assert.equal(plan.evaluated, 56);
assert.equal(plan.meals.length, 3);
assert.deepEqual(plan.useFirst, ['rice']);
assert.equal(new Set(plan.shopping).size, plan.shopping.length);
assert.equal(bestMenu([], [], today), null);
assert.equal(bestMenu(options.slice(0, 1), [], today).meals.length, 1);
assert.throws(() => bestMenu(options, [], today, 4));
const choices = ['tomato', 'peas', 'peas'].map((item, i) =>
  ({name: String(i), items: [item], missing: [item], score: 10 - i}));
assert.deepEqual(bestMenu(choices, [], today, 2).meals, ['1', '2']);
