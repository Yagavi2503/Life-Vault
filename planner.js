'use strict'
const recipes = [
  ['Tomato rice','rice tomato onion'],
  ['Spinach dal','lentils spinach onion'],
  ['Vegetable upma','semolina carrot peas'],
  ['Lemon rice','rice lemon'],
  ['Carrot soup','carrot onion ginger'],
  ['Peas pulao','rice peas onion'],
  ['Oat bowl','oats banana milk'],
  ['Chickpea salad','chickpeas cucumber tomato']
].map(([name,items])=>({name,items:items.split(' ')}))

function tokens(value) {
  return value.toLowerCase().split(',').map(x=>x.trim()).filter(Boolean)
}

function suggestions(state, people, today) {
  const avoid = new Set(people.flatMap(person=>tokens(person.avoid)))
  const pantry = new Map(state.food.filter(f=>f.date>=today).sort((a,b)=>b.date.localeCompare(a.date)).map(f=>[f.name,f.date]))
  const votes = new Map(state.votes)
  // Smooth ingredient preferences with one positive and one negative prior.
  function preference(item) {
    const rated = recipes.filter(r=>r.items.includes(item)&&votes.has(r.name))
    return (1 + rated.filter(r=>votes.get(r.name)>0).length)/(2+rated.length)
  }
  return recipes.filter(r=>!r.items.some(i=>avoid.has(i))).map(r=>{
    const missing=r.items.filter(i=>!pantry.has(i))
    const coverage=1-missing.length/r.items.length
    const urgent=r.items.some(i=>pantry.get(i)===today)
    const taste=r.items.reduce((sum,i)=>sum+preference(i),0)/r.items.length
    const score=coverage*3+Number(urgent)+taste+(votes.get(r.name)||0)
    return {...r,missing,urgent,score}
  }).sort((a,b)=>b.score-a.score)
}
if(typeof module!=='undefined') module.exports={suggestions,recipes,tokens}

// Prefer a complete dish, then use ingredients dated today, then minimise purchases.
// Stable ordering preserves the existing taste score when these priorities tie.
function dailyPlan(state, name, today) {
  const people = name ? state.people.filter(p => p.name === name) : state.people
  const options = suggestions(state, people, today)
  const dish = options.sort((a,b) =>
    Number(Boolean(a.missing.length)) - Number(Boolean(b.missing.length)) ||
    Number(b.urgent) - Number(a.urgent) ||
    a.missing.length - b.missing.length
  )[0]
  return {
    dish,
    dated: state.food.filter(f => f.date === today).map(f => f.name),
    past: state.food.filter(f => f.date < today).map(f => f.name),
    due: state.tasks.filter(t => t.date <= today)
  }
}
if(typeof module!=='undefined') module.exports.dailyPlan=dailyPlan
