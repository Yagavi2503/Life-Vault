'use strict';
const choices = [
  ['cook','Meal planner','Out of dinner ideas?', 'Get up to three dishes and one shopping list.'],
  ['shelf','Pantry','What needs using today?', 'Check dates before buying more groceries.'],
  ['family','Household','Cooking for different tastes?', 'Save ingredients each person prefers to skip.'],
  ['order','Order ideas','Too tired to cook?', 'Take a dish idea from your menu to Swiggy.'],
  ['movement','Activity','Walked more this week?', 'Compare daily steps from a tracker export.'],
  ['list','Reminders','Keep forgetting the milk?', 'Put a date on your next grocery run.']
];

for (const [id, name, question, purpose] of choices) {
  const link = document.createElement('a');
  link.href = '#' + id;
  link.innerHTML = `<small>${name} ↗</small><h2>${question}</h2><span>${purpose}</span>`;
  $('choices').append(link);
}

function view() {
  const key = location.hash.slice(1);
  const choice = choices.find(([id]) => id === key);
  $('welcome').hidden = Boolean(choice);
  $('back').hidden = !choice;
  for (const section of document.querySelectorAll('[data-view]')) section.hidden = section.dataset.view !== key;
  document.title = 'LifeVault · ' + (choice?.[1] || 'Home');
  if (key === 'order') {
    $('orderIdeas').replaceChildren();
    $('copied').textContent = '';
    if (!currentMenu) $('orderIdeas').textContent = 'No dishes match the selected preferences.';
    for (const name of currentMenu?.meals || []) {
      row('orderIdeas', name, [['Copy dish', async () => {
        try {
          await navigator.clipboard.writeText(name);
          $('copied').textContent = name + ' copied.';
        } catch {
          $('copied').textContent = 'Select and copy this name manually: ' + name;
        }
      }]]);
    }
  }
  window.scrollTo(0,0);
}

let importId = 0;
function clearMovement() {
  importId++;
  $('activityFile').value = '';
  $('activityInfo').textContent = '';
  $('days').replaceChildren();
}
$('clearActivity').onclick = clearMovement;
$('reset').addEventListener('click', () => {
  if (Object.values(state).every(items => !items.length)) clearMovement();
});
$('activityFile').onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  const id = ++importId;
  $('days').replaceChildren();
  try {
    if (file.size > 65536) throw Error('Use a daily summary smaller than 64 KiB.');
    const samples = parseActivity(await file.text());
    if (id !== importId) return;
    const end = Date.parse(samples[0].date);
    const week = samples.filter(s => end - Date.parse(s.date) < 7 * 86400000);
    const avg = Math.round(week.reduce((sum, d) => sum + d.steps, 0) / week.length);
    $('activityInfo').textContent = 'Week ending ' + samples[0].date + ' · ' + week.length +
      ' of 7 days recorded · ' + avg.toLocaleString() + ' steps per recorded day';
    const max = Math.max(1, ...week.map(d => d.steps));
    for (const d of week) {
      const bar = document.createElement('progress');
      bar.max = max;
      bar.value = d.steps;
      bar.setAttribute('aria-label', 'Steps on ' + d.date);
      row('days', d.date + ' · ' + d.steps.toLocaleString() + ' steps · ' + d.energy + ' active kcal', []);
      $('days').append(bar);
    }
  } catch (error) {
    if (id === importId) $('activityInfo').textContent = error.message;
  }
};
window.addEventListener('hashchange', view);
view();
