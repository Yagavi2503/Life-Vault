'use strict';

// Keep a bounded, opt-in list of menus. Household names and tasks stay out.
async function menuHistory(action, menu) {
  const db = await new Promise((resolve, reject) => {
    const request = indexedDB.open('lifevault-menus', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('plans');
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('plans', action === 'read' ? 'readonly' : 'readwrite');
      const store = tx.objectStore('plans');
      const request = store.get('recent');
      let recent;
      request.onsuccess = () => {
        recent = request.result || [];
        if (action === 'clear') recent = [];
        if (action === 'save') {
          const {meals, shopping, useFirst} = menu;
          recent = [{meals, shopping, useFirst, date: new Date().toISOString()}, ...recent].slice(0, 10);
        }
        if (action !== 'read') store.put(recent, 'recent');
      };
      tx.oncomplete = () => resolve(recent);
      tx.onabort = () => reject(tx.error);
    });
  } finally {
    db.close();
  }
}
