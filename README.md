# LifeVault

**Plan three meals around one shopping list.** LifeVault compares combinations of recipes, filters household preferences and highlights pantry items dated today. The planner works locally with eight illustrative recipes.

## Try the planner

From this directory run `python3 -m http.server 8000 --bind 127.0.0.1` and open http://127.0.0.1:8000 in a modern browser. Use the same host and port to return to your saved data.

1. In an empty household, choose three meals. Eight eligible recipes produce **56 distinct menus**.
2. Load **Try sample household**. The shared view excludes onion and milk. Choose Sam alone to see how the options change.
3. Add a pantry ingredient with today's date. Compare the dated items and combined shopping list before and after the change.
4. Save a menu. Open Recent menus to compare snapshots. The shopping list reflects the pantry when saved.
5. Add a reminder and mark it done. Reminders appear in the page only.

## How selection works

First, filter out recipes matching listed exclusions. Matching uses exact, comma-separated ingredient names in lowercase. Past-date entries do not count toward coverage. The optimizer examines all combinations of the requested size, capped at three meals and the available recipe count.

| Priority | Objective |
|---|---|
| 1 | Cover the greatest number of distinct ingredients dated today |
| 2 | Minimize distinct missing ingredients across the entire menu |
| 3 | Prefer the largest sum of individual recipe scores |

Each recipe scores three times its ingredient coverage, one point for having an item dated today, mean ingredient preference and a household vote from −1 to 1. Each ingredient starts with one positive and one negative prior. Rating a recipe affects other recipes sharing ingredients. Clicking the same vote again removes it.

The search is exact for this catalog. Its cost grows with the number of combinations. For example, two recipes sharing one missing ingredient can beat two individually higher-scoring recipes requiring separate purchases.

## Data and limits

Household nicknames, choices, pantry entries and tasks stay in localStorage. Menu history uses a separate IndexedDB transaction and retains the ten most recent explicit saves. Snapshots contain recipe names, shopping items, dated ingredients and save time. They omit household names and tasks. Clear household requests removal from both stores. Check the history status if browser storage is unavailable.

No sign-in, cloud backup, encrypted vault or remote model is provided. Use nicknames and ordinary preferences. Avoid storing sensitive information. The catalog lists key ingredients only, with no quantities, portions or substitutions. This planner cannot verify allergens, medical restrictions, nutritional requirements or food safety.

## Tests

Use Node 18+ to run `node test.js` and `node menu.test.js`. These check exclusions, pantry dates, preference updates, combination counts, list deduplication and empty menus. [CI workflow](.github/workflows/menu.yml)
