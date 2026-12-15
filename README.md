# LifeVault

A single-device household planner that combines pantry dates, shopping lists, reminders and meal preferences. All calculations run in the browser.

## Run

From this folder run `python3 -m http.server 8000 --bind 127.0.0.1`. Visit http://127.0.0.1:8000 with a modern browser. Use the same browser, hostname and port to return to saved entries. Run `node test.js` with Node 18+ for the ranking checks.

## Try the sample household

1. Choose **Try sample household** in an empty planner. Lemon rice has both key ingredients available.
2. Switch from Everyone to Sam. Meals with onion can now appear. The shared view combines all listed exclusions.
3. Rate a recipe. Click the same rating again to undo it. Ratings are household-wide.
4. Add a reminder and mark it done. Reminders appear in the open page only. Clear household erases the local record after confirmation.

## Ranking

Eight short ingredient lists form the recipe catalog. Exact ingredient exclusions apply first. Past-date items do not count toward coverage. Each remaining meal receives three times its ingredient coverage, one point for using an item dated today, the mean smoothed ingredient preference, and its own rating from -1 to 1. Each ingredient starts with one positive and one negative prior. A like can therefore influence other meals that share ingredients.

## Boundaries

This is a small preference model with no external AI service. It does not account for quantities, ingredient aliases, hidden ingredients, allergies, medical conditions or individual nutritional needs. Use it for planning only.

Data lives in unencrypted localStorage shared by the same browser origin. Use a dedicated local origin and nicknames. Keep private health information and documents out. There is no account, cloud synchronization or backup. Clearing browser data removes entries.
