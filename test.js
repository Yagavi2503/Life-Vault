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

const {dailyPlan}=require('./planner')
const home={people:[{name:'A',avoid:'rice'},{name:'B',avoid:'onion'}],
  food:[...state.food,{name:'lemon',date:today}],votes:[],
  tasks:[{title:'Late',date:'2026-12-14'},{title:'Now',date:today},{title:'Later',date:'2026-12-16'}]}
const plan=dailyPlan(home,'B',today)
assert.equal(plan.dish.name,'Lemon rice')
assert.deepEqual(plan.dish.missing,[])
assert.deepEqual(plan.past,['lemon'])
assert.deepEqual(plan.due.map(t=>t.title),['Late','Now'])
assert(!dailyPlan(home,'',today).dish.items.includes('rice'))
assert(!dailyPlan(home,'',today).dish.items.includes('onion'))
assert.equal(dailyPlan({...home,people:[{avoid:'rice,lentils,semolina,carrot,oats,chickpeas'}]},'',today).dish,undefined)
