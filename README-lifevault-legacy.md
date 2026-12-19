# LifeVault

**Plan three meals around one shopping list.** LifeVault compares combinations of recipes, filters household preferences and highlights pantry items dated today. The planner works locally with eight illustrative recipes.

## Start with today’s question

| Question | Choose | Example |
|---|---|---|
| What can I make without another shop? | Meal planner | Compare three dishes and share one list of missing ingredients. |
| What needs using today? | Pantry | Enter rice and lemon with today’s date, then check the menu. |
| Who dislikes onion? | Household | Save a nickname and an exact ingredient preference. |
| Too tired to cook? | Order ideas | Copy a dish and open Swiggy or Zomato to search manually. No account connection or automatic order. |
| How much did I walk this week? | Activity | Import [example.csv](example.csv) to see the seven-day view. |
| What do I need to remember? | Reminders | Put a date on a pantry check. |

### Activity import

**Shopping.** Open Pantry after choosing a menu. Untick anything already in the cupboard, add extras and copy the combined list. Choose Zepto, Blinkit, firstclub, DMart Ready, bigbasket or Swiggy Instamart. These shortcuts open separate websites. Search and confirm stock, delivery and price yourself. Changing household inputs can refresh the checklist.

**GPS workouts.** Open an activity in Strava or Garmin Connect, export GPX and select that file in Activity (8 MiB maximum). LifeVault sums great-circle distances between consecutive points within each track segment. Segment time includes stops. Missing or reversed timestamps suppress duration. GPS drift can affect distance. No coordinates are saved by LifeVault. Re-import after each workout.

**Daily steps.** Use a daily summary CSV with columns `date,steps,active_kcal`. Convert other formats first. Use YYYY-MM-DD dates, nonnegative whole steps and nonnegative decimal energy values. The importer accepts one row per date, up to 366 rows and 64 KiB. The chart covers the seven days ending on the latest date. Missing days do not count as zero. Bars are relative to the largest recorded day.

This is a local file import, with no tracker account connection. Activity remains in page memory until cleared or reloaded. Calorie estimates do not influence menu scores. Each provider opens independently and receives no household data from the app.

## Try the planner

From this directory run `python3 -m http.server 8000 --bind 127.0.0.1` and open http://127.0.0.1:8000 in a modern browser. Use the same host and port to return to your saved data.

1. Open Meal planner in an empty household and choose three meals. Eight eligible recipes produce **56 distinct menus**.
2. Return Home, choose **Try sample household** and open Meal planner again. The shared view excludes onion and milk. Choose Sam alone to see how the options change.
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

Use Node 18+ to run `node test.js` , `node menu.test.js` and `node activity.test.js`. These check exclusions, pantry dates, preference updates, combination counts, list deduplication and empty menus. [CI workflow](.github/workflows/menu.yml)

## A daily plan for one person or everyone

Open **Today** and select a household member or Everyone. The choice carries over to Meals. Try adding rice and lemon in Pantry with today’s date. If preferences allow both, Lemon rice is a complete option. Past-date entries are excluded. The planner checks ingredient names only, so confirm quantities and suitability before cooking.

Today favours a dish with all listed ingredients, then one using an item dated today, then fewer missing items. The existing preference score breaks ties. If ingredients are missing, add them as one in-app shopping reminder. An identical open reminder due today or earlier blocks duplicates. Mark it done after shopping and update Pantry separately. Reminders are local to this browser and do not send push notifications.
