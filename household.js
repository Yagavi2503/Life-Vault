'use strict'
const $ = id => document.getElementById(id)

let currentMenu;
function showMenu(options, today) {
  const count = Number($('size').value);
  currentMenu = bestMenu(options, state.food, today, count);
  $('needs').replaceChildren();
  $('basketStatus').textContent = '';
  for (const item of currentMenu?.shopping || []) {
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.checked = true;
    box.value = item;
    const label = document.createElement('label');
    label.append(box, ' ' + item);
    $('needs').append(label);
  }
  $('menu').replaceChildren();
  $('savePlan').disabled = !currentMenu;
  if (!currentMenu) {
    $('menu').textContent = 'No menu fits the current preferences.';
    return;
  }
  const {meals, shopping, useFirst, evaluated} = currentMenu;
  const title = document.createElement('h3');
  title.textContent = meals.join('  ·  ');
  $('menu').append(title);
  for (const text of [
    'Dated today · ' + (useFirst.join(', ') || 'None'),
    'Combined shopping list · ' + (shopping.join(', ') || 'Nothing missing'),
    evaluated + (evaluated === 1 ? ' combination checked' : ' combinations checked') + (meals.length < count ? ' · Limited by eligible recipes' : '')
  ]) {
    const line = document.createElement('p');
    line.textContent = text;
    $('menu').append(line);
  }
}

async function historyAction(action) {
  try {
    const recent = await menuHistory(action, currentMenu);
    $('recent').replaceChildren();
    for (const entry of recent) {
      row('recent', new Date(entry.date).toLocaleDateString() + ' · ' + entry.meals.join(', ') +
        ' · Shopping at save time: ' + (entry.shopping.join(', ') || 'None'), []);
    }
    $('historyStatus').textContent = recent.length + ' of 10 menu slots used on this device';
  } catch {
    $('historyStatus').textContent = 'Menu history unavailable. Changes to saved menus were not confirmed.';
  }
}

const key='lifevault-v1'
const empty=()=>({people:[],food:[],votes:[],tasks:[]})
const day=()=>{const d=new Date();return new Date(d-d.getTimezoneOffset()*60000).toISOString().slice(0,10)}
let state=empty(), storage=true
try {state=JSON.parse(localStorage.getItem(key))||empty()}catch{storage=false}
function save(){
  try{localStorage.setItem(key,JSON.stringify(state))}catch{storage=false}
  render()
}
function row(parent,text,buttons){
  const line=document.createElement('div')
  line.className='row'
  const label=document.createElement('div')
  label.textContent=text
  line.append(label)
  for(const [title,handler] of buttons){
    const button=document.createElement('button')
    button.textContent=title
    button.onclick=handler
    button.style.marginRight='6px'
    line.append(button)
  }
  $(parent).append(line)
}
function remove(group,item){
  state[group]=state[group].filter(x=>x!==item)
  save()
}
function render(){
  const today=day(), selected=$('who').value
  for(const id of ['members','pantry','tasks','meals','who'])$(id).replaceChildren()
  $('who').add(new Option('Everyone',''))
  for(const member of state.people){
    $('who').add(new Option(member.name,member.name))
    row('members',member.name+' · skips '+(member.avoid||'nothing listed'),[['Remove',()=>remove('people',member)]])
  }
  $('who').value=state.people.some(m=>m.name===selected)?selected:''
  const people=state.people.filter(m=>!$('who').value||m.name===$('who').value)
  for(const f of state.food.sort((a,b)=>a.date.localeCompare(b.date))){
    row('pantry',f.name+' · '+f.date+(f.date<today?' · past date':f.date===today?' · today':''),[['Remove',()=>remove('food',f)]])
  }
  for(const t of state.tasks.sort((a,b)=>a.date.localeCompare(b.date))){
    row('tasks',t.title+' · '+t.date+(t.date<today?' · overdue':''),[['Done',()=>remove('tasks',t)]])
  }
  const list=suggestions(state,people,today)
  showMenu(list, today)
  renderDay(today)
  if(!list.length)$('meals').textContent='No matching recipes.'
  for(const r of list){
    const votes=new Map(state.votes)
    function vote(v){
      if(votes.get(r.name)===v)votes.delete(r.name)
      else votes.set(r.name,v)
      state.votes=[...votes]
      save()
    }
    const label=r.name+' · '+r.items.join(', ')+(r.urgent?' · uses an item dated today':'')
    row('meals',label+' · '+(r.missing.length?'Shopping list: '+r.missing.join(', '):'Key ingredients in stock'),
      [[votes.get(r.name)===1?'Liked ✓':'Like',()=>vote(1)],[votes.get(r.name)===-1?'Skipped ✓':'Less often',()=>vote(-1)]])
  }
  const dated = state.food.filter(item => item.date === today).length;
  const due = state.tasks.filter(task => task.date <= today).length;
  const warning = storage ? '' : 'Storage unavailable · changes may be lost · ';
  $('status').textContent = warning + dated + (dated === 1 ? ' item' : ' items') +
    ' dated today · ' + due + (due === 1 ? ' reminder due' : ' reminders due');
}
function renderDay(today) {
  const audience = $('audience')
  audience.replaceChildren(...Array.from($('who').options, option => option.cloneNode(true)))
  audience.value = $('who').value
  const {dish, dated, past, due} = dailyPlan(state, audience.value, today)
  $('todayDate').textContent = new Date(today + 'T12:00:00').toLocaleDateString(undefined,
    {weekday:'long', day:'numeric', month:'long'})
  $('brief').textContent = state.food.length ? (dish?.name || 'Review preferences') + ' · ' + due.length + ' due'
    : 'Start with what’s in your kitchen'
  $('dish').textContent = dish?.name || 'No matching dish'
  $('reason').textContent = dish ? (dish.urgent ? 'Uses an item dated today. ' : '') +
    (dish.missing.length ? 'Missing from your pantry · ' + dish.missing.join(', ') :
    'All listed ingredients are in stock · ' + dish.items.join(', ')) :
    'Check the ingredient preferences for the selected people.'
  $('dated').textContent = dated.length ? 'Dated today · ' + dated.join(', ') : 'No items dated today.'
  $('past').textContent = past.length ? 'Past date · ' + past.join(', ') + '. These entries are excluded from meals.' :
    (state.food.length ? 'No past dates.' : 'Add ingredients to get a closer match.')
  const buy = $('rememberBuy')
  buy.hidden = !dish?.missing.length
  const title = 'Buy ' + (dish?.missing.join(', ') || '')
  buy.disabled = due.some(t => t.title === title)
  buy.textContent = buy.disabled ? 'Already on your list' : 'Remind me to shop today'
  buy.onclick = () => {
    state.tasks.push({date:day(), title})
    save()
  }
  $('dueNow').textContent = due.length ? '' : 'You’re all caught up.'
  for (const t of due) row('dueNow', t.title + (t.date < today ? ' · overdue since ' + t.date : ' · today'),
    [['Done', () => remove('tasks',t)]])
}
$('audience').onchange = () => {
  $('who').value = $('audience').value
  render()
}
$('size').onchange = $('who').onchange = render;
$('savePlan').onclick = () => historyAction('save');
$('forget').onclick = () => {
  if (confirm('Delete all saved menus on this device?')) historyAction('clear');
};
historyAction('read');
$('person').onsubmit=e=>{
  e.preventDefault()
  const name=$('nickname').value.trim()
  if(!name||state.people.some(p=>p.name.toLowerCase()===name.toLowerCase()))return alert('Enter a unique nickname')
  state.people.push({name,avoid:$('avoid').value.trim()})
  e.target.reset()
  save()
}
$('stock').onsubmit=e=>{
  e.preventDefault()
  const name=$('ingredient').value.trim().toLowerCase()
  if(!name)return
  state.food.push({name,date:$('expiry').value})
  $('ingredient').value=''
  save()
}
$('todo').onsubmit=e=>{
  e.preventDefault()
  if(!$('task').value.trim())return
  state.tasks.push({title:$('task').value.trim(),date:$('due').value})
  $('task').value=''
  save()
}
$('demo').onclick=()=>{
  if(Object.values(state).some(x=>x.length))return alert('Clear the household before loading sample data.')
  state.people=[{name:'Asha',avoid:'onion'},{name:'Sam',avoid:'milk'}]
  state.food=['rice','lemon'].map(name=>({name,date:day()}))
  state.tasks=[{title:'Check pantry dates',date:day()}]
  save()
}
$('reset').onclick=()=>{if(confirm('Delete all members, pantry items, ratings, saved menus and reminders?')){$('extra').value='';state=empty();save();historyAction('clear')}}
$('names').textContent=[...new Set(recipes.flatMap(r=>r.items))].sort().join(', ')
$('expiry').value=$('due').value=day()
render()
let renderedDay = day();
setInterval(() => {
  if (renderedDay !== day()) {
    renderedDay = day();
    render();
  }
}, 60000);
