'use strict';

// One daily summary per date. Strict numeric fields avoid silent unit conversions.
function parseActivity(csv) {
  const lines = csv.trim().split(/\r?\n/);
  const headers = lines.shift().toLowerCase().split(',').map(field => field.trim());
  const required = ['date', 'steps', 'active_kcal'];
  if (headers.length !== 3 || required.some(field => !headers.includes(field))) {
    throw Error('Use these three columns: date,steps,active_kcal');
  }
  if (!lines.length || lines.length > 366) throw Error('Choose 1 to 366 daily summaries.');
  const seen = new Set();
  return lines.map((line, index) => {
    const values = line.split(',').map(item => item.trim());
    const [date, steps, energy] = required.map(key => values[headers.indexOf(key)]);
    const stamp = Date.parse(date + 'T00:00:00Z');
    if (values.length !== 3 || !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
        !Number.isFinite(stamp) || new Date(stamp).toISOString().slice(0,10) !== date ||
        seen.has(date) || !/^\d+$/.test(steps) || !Number.isSafeInteger(Number(steps)) ||
        !/^\d+(\.\d+)?$/.test(energy) || !Number.isFinite(Number(energy))) {
      throw Error('Check row ' + (index + 2) + ' for duplicates, invalid dates or missing numbers.');
    }
    seen.add(date);
    return {date, steps: Number(steps), energy: Number(energy)};
  }).sort((a,b) => b.date.localeCompare(a.date));
}

if (typeof module !== 'undefined') module.exports = parseActivity;
