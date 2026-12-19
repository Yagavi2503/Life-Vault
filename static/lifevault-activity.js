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

// Segment boundaries represent disconnected tracks. Never join them with a straight line.
function workoutSummary(xml) {
  if (/<!DOCTYPE/i.test(xml)) throw Error('Use a plain GPX file without a document type.');
  const doc = new DOMParser().parseFromString(xml, 'application/xml');
  if (doc.documentElement.localName !== 'gpx' || doc.querySelector('parsererror')) {
    throw Error('Choose an uncompressed GPX activity.');
  }
  const rad = degrees => degrees * Math.PI / 180;
  let km = 0, segments = 0, elapsed = 0, timed = true;
  for (const track of doc.getElementsByTagNameNS('*','trkseg')) {
    let previous;
    for (const point of track.getElementsByTagNameNS('*','trkpt')) {
      const value = key => point.getAttribute(key)?.trim() || 'NaN';
      const lat = Number(value('lat')), lon = Number(value('lon'));
      if (!(Math.abs(lat) <= 90 && Math.abs(lon) <= 180)) throw Error('Invalid GPS coordinates.');
      const time = Date.parse(point.getElementsByTagNameNS('*','time')[0]?.textContent || '');
      if (previous) {
        const a = Math.sin(rad(lat-previous.lat)/2)**2 +
          Math.cos(rad(previous.lat))*Math.cos(rad(lat))*Math.sin(rad(lon-previous.lon)/2)**2;
        km += 12742 * Math.asin(Math.sqrt(Math.min(1,a)));
        segments++;
        if (time >= previous.time) elapsed += time - previous.time;
        else timed = false;
      }
      previous = {lat, lon, time};
    }
  }
  if (!segments) throw Error('Choose a GPS workout with at least two track points in a segment.');
  return {km, minutes: timed ? elapsed / 60000 : null};
}
