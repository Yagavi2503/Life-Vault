const assert=require('node:assert/strict')
const {suggestions}=require('./planner')
const today='2026-12-15'
const state={food:[{name:'rice',date:today},{name:'lemon',date:'2026-12-14'}],votes:[]}
const list=()=>suggestions(state,[],today)
const rice=list().find(r=>r.name==='Lemon rice')
assert.deepEqual(rice.missing,['lemon'])
assert(rice.urgent)
assert(!suggestions(state,[{avoid:' Rice, milk'}],today).some(r=>r.items.includes('rice')||r.items.includes('milk')))
state.votes=[['Lemon rice',1]]
assert(list().find(r=>r.name==='Lemon rice').score>rice.score)
assert.equal(list()[0].name,'Lemon rice')
