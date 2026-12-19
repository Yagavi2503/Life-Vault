/* Integrated LifeVault optimizer and activity screens. Uses FreshTrack's authenticated pantry APIs. */
let menuSize=3,menuPerson=0,menuState=null,menuSequence=0;
pages.push('Activity');
const baseLifeRender=render;
render=function(){
  baseLifeRender();
  if(page==='Overview')renderToday();
  if(page==='Meal planner')renderMenuPage();
  if(page==='Shopping'||page==='Smart shopping')renderStores();
  if(page==='Reminders')renderTasks();
  if(page==='Activity')renderActivity();
};
function newCard(id,html,prepend=false){
  let card=document.createElement('section');card.className='card';card.id=id;card.innerHTML=html;
  if(prepend)$('content').prepend(card);else $('content').append(card);return card;
}
function menuPath(){return 'menus?size='+menuSize+'&person='+menuPerson}
function providerLinks(service){
  let choices=service==='food'?[
    ['Swiggy','https://www.swiggy.com/'],['Zomato','https://www.zomato.com/']
  ]:service==='fitness'?[
    ['Strava','https://www.strava.com/athlete/training'],['Garmin Connect','https://connect.garmin.com/modern/activities']
  ]:[['Zepto','https://www.zepto.com/'],['Blinkit','https://blinkit.com/'],['FirstClub','https://www.firstclub.co.in/'],['DMart Ready','https://www.dmart.in/'],['bigbasket','https://www.bigbasket.com/'],['Swiggy Instamart','https://www.swiggy.com/instamart']];
  return '<div class="provider-links">'+choices.map(([n,u])=>`<a href="${u}" target="_blank" rel="noopener noreferrer">${n} ↗</a>`).join('')+'</div>';
}
async function copyText(text,out){try{await navigator.clipboard.writeText(text);out.textContent='Copied: '+text}catch{out.textContent='Select and copy: '+text}}
async function renderToday(){
  let card=newCard('lifeToday','<h2>Today in your kitchen</h2><p class="muted">Finding a dish from your pantry…</p>');
  try{
    let r=await api('menus?size=1');if(!card.isConnected)return;
    let dish=r.today;
    card.innerHTML=`<h2>Today in your kitchen</h2><h3>${esc(dish?.name||'No matching dish')}</h3><p>${dish?(dish.missing.length?'Missing key ingredients: '+esc(dish.missing.join(', ')):'All listed key ingredients are in your pantry.'):'Review your household taste preferences.'}</p><p class="muted">${r.due.length} household reminder(s) due · ${r.dated.length} ingredient(s) dated today. Verify ingredients, quantities, dates and individual suitability.</p><div class="actions"><button id="todayPlan">Plan meals</button>${dish?.missing.length?'<button id="todayShop" class="secondary">Add missing ingredients to shopping</button>':''}<button id="todayReminders" class="secondary">View reminders</button></div><p id="todayStatus" role="status"></p>`;
    $('todayPlan').onclick=()=>navigate('Meal planner');$('todayReminders').onclick=()=>navigate('Reminders');
    if($('todayShop'))$('todayShop').onclick=async()=>{try{await api('menus','POST',{action:'today_shopping',person:0,size:1});data=await api('entries');if($('todayStatus'))$('todayStatus').textContent='Missing ingredients added to shopping (duplicates skipped).'}catch(e){if($('todayStatus'))$('todayStatus').textContent=e.message}};
  }catch(e){if(card.isConnected)card.textContent=e.message}
}
function renderMenuPage(){
  let card=newCard('lifeMenu','<h2>Smart menu planner</h2><p>Choose up to three dishes with a shared list of missing ingredients, using what is already in your pantry.</p><p class="muted">The eight-recipe catalogue lists key ingredients only. It is not a full recipe, medical or allergy clearance. Check ingredients, preparation, quantity and individual restrictions.</p><div class="grid"><label>Dishes<select id="menuSize"><option value="1">1 dish</option><option value="2">2 dishes</option><option value="3">3 dishes</option></select></label><label>Cooking for<select id="menuPerson"><option value="0">Everyone</option></select></label></div><div id="menuOutput"></div><p id="menuStatus" role="status"></p>',true);
  $('menuSize').value=menuSize;$('menuSize').onchange=e=>{menuSize=Number(e.target.value);refreshMenu()};
  $('menuPerson').onchange=e=>{menuPerson=Number(e.target.value);refreshMenu()};
  refreshMenu();
  newCard('menuStores','<h2>Order or shop</h2><p class="muted">Copy a dish or grocery list and search manually. No prices, stock, checkout, or account linking is provided.</p>'+providerLinks('food')+providerLinks('grocery'));
}
async function refreshMenu(){
  let id=++menuSequence,el=$('menuOutput');if(!el)return;el.textContent='Calculating…';
  try{let r=await api(menuPath());if(!el.isConnected||id!==menuSequence)return;drawMenu(r)}
  catch(e){if(el.isConnected&&id===menuSequence){if(menuPerson&&e.status===400){menuPerson=0;refreshMenu()}else el.textContent=e.message}}
}
async function menuAction(action,extra={}){
  const output=$('menuOutput'),status=$('menuStatus');if(!output||!status)return;
  try{
    let r=await api('menus','POST',{action,person:menuPerson,size:menuSize,...extra});
    if(action==='remove_person')menuPerson=0;
    if(['shopping','plan'].includes(action))data=await api('entries');
    if(!output.isConnected)return;
    drawMenu(r);
    status.textContent=action==='shopping'?'Combined missing items added to shopping. Duplicates skipped.':action==='plan'?'Dishes added to today’s meal plan.':action==='save'?'Saved to recent menus.':action==='clear_history'?'Saved menus cleared.':'Updated.';
    if(action==='plan'){
      // Refresh existing saved meal cards rather than making the user leave/reopen.
      const list=$('savedMealEntries');
      if(list)list.innerHTML=data.filter(x=>x.kind==='meal').map(item).join('')||'<p>No recorded meals.</p>';
    }
  }catch(e){if(status.isConnected)status.textContent=e.message}
}
function drawMenu(r){
  menuState=r;
  let output=$('menuOutput');if(!output)return;
  let select=$('menuPerson');
  select.replaceChildren(new Option('Everyone','0'),...r.people.map(p=>new Option(p.nickname,p.id)));
  select.value=String(menuPerson);
  let m=r.menu;
  output.innerHTML=`
    ${m?`<div class="hero menu-hero"><span class="tag">${m.evaluated} combinations checked</span><h2>${esc(m.meals.join(' · '))}</h2><div class="grid"><div><strong>Ingredients dated today</strong><p>${esc(m.useFirst.join(', ')||'None')}</p></div><div><strong>Combined shopping list</strong><p>${esc(m.shopping.join(', ')||'Nothing listed is missing')}</p></div></div><div class="actions"><button id="saveMenu">Save menu</button><button id="planMenu">Add to today's plan</button><button id="shopMenu">Add missing groceries</button><button class="secondary" id="copyMenu">Copy list</button><button class="secondary" id="copyDishes">Copy dishes</button></div></div>`:'<p>No dishes match the current listed taste preferences.</p>'}
    <details open><summary>Recipe ratings and ingredients</summary><div class="grid">${r.options.map((o,i)=>`<article class="profile"><h3>${esc(o.name)}</h3><p>${esc(o.items.join(', '))}</p><p class="muted">${o.urgent?'Uses item dated today · ':''}${o.missing.length?'Missing: '+esc(o.missing.join(', ')):'Listed ingredients in stock'}</p><div class="actions"><button data-rating="${i}:1" class="${o.vote===1?'':'secondary'}">${o.vote===1?'Liked ✓':'Like'}</button><button data-rating="${i}:-1" class="${o.vote===-1?'':'secondary'}">${o.vote===-1?'Less often ✓':'Less often'}</button></div></article>`).join('')||'<p>No eligible recipes.</p>'}</div></details>
    <details><summary>Household taste preferences</summary><p class="muted">Only nicknames and ordinary dislikes. Shared with this household; do not enter health or allergy information here. Use private Family wellness profiles for recorded medical restrictions.</p><form id="tasteForm"><label>Nickname<input name="nickname" required maxlength="80"></label><label>Ingredients to skip (comma-separated)<input name="avoid" maxlength="400" placeholder="e.g. onion, milk"></label><button>Add taste profile</button></form><div>${r.people.map(p=>`<div class="wellrow"><strong>${esc(p.nickname)}</strong><span>Skips ${esc(p.avoid||'nothing listed')}</span><button class="secondary" data-person="${p.id}">Remove</button></div>`).join('')||'<p>No taste profiles yet.</p>'}</div></details>
    <details><summary>Recent saved menus (${r.history.length}/10)</summary>${r.history.map(h=>`<div class="wellrow"><strong>${esc(h.meals.join(' · '))}</strong><p>Saved ${esc(h.saved.slice(0,10))} · Missing at save time: ${esc(h.shopping.join(', ')||'None')}</p></div>`).join('')||'<p>No saved menus yet.</p>'}<button class="secondary" id="clearMenus">Clear history</button></details>`;
  if(m){
    $('saveMenu').onclick=()=>menuAction('save');
    $('planMenu').onclick=()=>menuAction('plan');
    $('shopMenu').disabled=!m.shopping.length;$('shopMenu').onclick=()=>menuAction('shopping');
    $('copyMenu').onclick=()=>copyText(m.shopping.join(', ')||'No missing ingredients',$('menuStatus'));
    $('copyDishes').onclick=()=>copyText(m.meals.join(', '),$('menuStatus'));
  }
  output.querySelectorAll('[data-rating]').forEach(b=>b.onclick=()=>{let [i,v]=b.dataset.rating.split(':').map(Number);menuAction('vote',{name:r.options[i].name,vote:v})});
  output.querySelectorAll('[data-person]').forEach(b=>b.onclick=()=>menuAction('remove_person',{person:Number(b.dataset.person)}));
  $('tasteForm').onsubmit=e=>{e.preventDefault();menuAction('person',Object.fromEntries(new FormData(e.target)))};
  $('clearMenus').onclick=()=>{if(confirm('Delete this household’s saved menu history?'))menuAction('clear_history')};
}
function renderStores(){
  let active=data.filter(x=>x.kind==='shopping'&&x.status==='active');
  let card=newCard('lifeStores','<h2>Grocery shopping options</h2><p>Copy your current shopping list, then open a service to search and confirm stock and prices yourself.</p>'+providerLinks('grocery')+'<button id="copyShopping" class="secondary">Copy shopping list</button><p id="shoppingCopyStatus" role="status"></p>');
  $('copyShopping').onclick=()=>copyText([...new Set(active.map(x=>x.name))].join(', ')||'No open shopping items',$('shoppingCopyStatus'));
}
function renderTasks(){
  let task=data.filter(x=>x.kind==='reminder').sort((a,b)=>a.day.localeCompare(b.day));
  let card=newCard('lifeTasks',`<h2>Household to-dos</h2><form id="taskForm"><label>Reminder<input name="name" maxlength="200" required placeholder="Check rice stock"></label><label>Due date<input name="day" type="date" required value="${localDate()}"></label><button>Add reminder</button></form><div>${task.map(x=>`<div class="wellrow"><strong>${esc(x.name)}</strong><span>${esc(x.day)} · ${x.status==='done'?'Done':x.day<localDate()?'Overdue':'Open'}</span><button onclick="change(${x.id},'${x.status==='done'?'active':'done'}')">${x.status==='done'?'Reopen':'Done'}</button><button class="secondary" onclick="change(${x.id},'delete')">Remove</button></div>`).join('')||'<p>No reminders yet.</p>'}</div><p id="taskStatus"></p>`,true);
  $('taskForm').onsubmit=async e=>{e.preventDefault();try{await api('entries','POST',{...Object.fromEntries(new FormData(e.target)),kind:'reminder'});await load()}catch(e){if($('taskStatus'))$('taskStatus').textContent=e.message}};
}
function renderActivity(){
  $('content').innerHTML='<section class="hero"><h2>Activity and movement</h2><p>Review an exported fitness summary or a GPS workout locally.</p></section><section class="card"><h2>File preview</h2><p>Choose a daily summary CSV (date,steps,active_kcal; up to 64 KiB) or an uncompressed GPX file (up to 8 MiB). GPS coordinates are not uploaded or saved. The preview is cleared on navigation or reload.</p><input id="activityFile" type="file" accept=".csv,.gpx"><button id="clearActivity" class="secondary">Clear preview</button><p id="activityInfo" role="status"></p><div id="activityDays"></div></section><section class="card"><h2>Fitness services</h2><p>Export an activity from your tracker, then import the file. No live account connection.</p>'+providerLinks('fitness')+'<button id="wellFitness">Open private wellness logs and imports</button></section>';
  let gen=0;
  $('wellFitness').onclick=()=>navigate('Family wellness');
  $('clearActivity').onclick=()=>{gen++;$('activityFile').value='';$('activityInfo').textContent='';$('activityDays').replaceChildren()};
  $('activityFile').onchange=async e=>{
    let file=e.target.files[0],n=++gen,out=$('activityInfo'),days=$('activityDays');if(!file)return;
    days.replaceChildren();out.textContent='Reading file…';
    try{
      if(/\.gpx$/i.test(file.name)){
        if(file.size>8*1024*1024)throw Error('Choose a GPX file up to 8 MiB.');
        let r=workoutSummary(await file.text());if(n!==gen||!out.isConnected)return;
        out.textContent='GPS distance · '+r.km.toFixed(2)+' km · '+(r.minutes===null?'Timing unavailable':r.minutes.toFixed(1)+' min elapsed within segments');return;
      }
      if(file.size>65536)throw Error('Choose a daily CSV under 64 KiB.');
      let samples=parseActivity(await file.text());if(n!==gen||!out.isConnected)return;
      let end=Date.parse(samples[0].date),week=samples.filter(s=>end-Date.parse(s.date)<7*86400000);
      let avg=Math.round(week.reduce((sum,d)=>sum+d.steps,0)/week.length),max=Math.max(1,...week.map(d=>d.steps));
      out.textContent='Week ending '+samples[0].date+' · '+week.length+' of 7 days recorded · '+avg.toLocaleString()+' steps per recorded day';
      for(let d of week){let line=document.createElement('p'),bar=document.createElement('progress');line.textContent=d.date+' · '+d.steps.toLocaleString()+' steps';bar.value=d.steps;bar.max=max;bar.setAttribute('aria-label','Steps on '+d.date);days.append(line,bar)}
    }catch(err){if(n===gen&&out.isConnected)out.textContent=err.message}
  };
}
