# LifeVault AI — Household and Wellness Assistant

LifeVault AI combines the original LifeVault meal optimizer and activities with the tested FreshTrack Flask/SQLite household and wellness application. One authenticated dashboard, one shared household pantry, and persistent records. The original LifeVault prototype and Git history are preserved.

## Run now (Mac / Linux, no API credentials needed)

Extract the archive and open the extracted directory in VS Code. In its terminal:

```bash
bash start.sh
```

This creates a Python virtual environment, installs dependencies and launches the server. Open **http://localhost:5000**, create an account and add actual groceries. No sample data are automatically inserted. Use Python 3.12 for the tested dependency environment. If receipt scanning is needed on a Mac, first install Tesseract (`brew install tesseract`); on Ubuntu use `sudo apt-get install tesseract-ocr`. Installation requires internet access. Optional manual start:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

For Windows, activate with `.venv\Scripts\activate` and install Tesseract separately on PATH.

## What works

- **LifeVault meal optimizer**: select one to three dishes from the original eight-recipe catalogue. The exact combinatorial solver prioritizes coverage of distinct ingredients dated today, then minimizes distinct missing items, then maximizes the original coverage/taste score. Household ratings apply ingredient-level preference smoothing. The eight eligible recipes give 56 three-dish combinations. Only active pantry entries count; expired dated entries are excluded, and missing dates require user review. Matching normalizes common plurals but is based on key ingredient names, not quantities or comprehensive nutrition.
- **Today**: suggests a complete listed dish first, prioritizes ingredients dated today, reports missing ingredients and due reminders. Add missing items directly to the existing shopping list, with duplicate suppression.
- **Shared menu planning**: save the ten most recent menu snapshots, add dishes to today's existing meal plan, add the combined list to the existing shopping page, and save shared nicknames and ordinary taste exclusions. These are deliberately separate from encrypted private wellness profiles. Do not enter medical or allergy information into shared taste preferences.
- **External service shortcuts**: copy your menu or shopping list and open Swiggy, Zomato, Zepto, Blinkit, FirstClub, DMart Ready, bigbasket or Instamart for manual search. These are not retailer API integrations, real-time prices, stock checks, or ordering.
- **Activity previews**: original LifeVault GPX and daily steps CSV importer (date,steps,active_kcal) runs only in the browser, shows GPS distance/timing or a seven-day steps summary, and stores no coordinates. For persistent wellness import use the separate private wellness screen.
- **Household to-dos**: date reminders, complete or reopen, delete, and view due reminders on Today. General to-dos are in-app only; optional push worker still covers pantry expiry alerts.

- **Pantry**: create records, search, expiry warnings, mark consumed/discarded, remove.
- **Shopping / plans**: add shopping items, mark done, plan meals, suggestions based on consumed items that are no longer active.
- **Analytics**: expense and category totals, recorded waste cost, budget, prior-30-day spending baseline. This is a historical estimate, not a trained forecast or a savings guarantee.
- **Scan**: take a photo or use a camera preview. Native barcode detection when available, otherwise Capture barcode sends a still image to the local application backend for real ZXing decoding. Product lookup uses Open Food Facts. A product not in the database can be entered manually. OCR extracts candidate food lines and prices; review the item, quantity, price and expiry before saving. OCR tested on clean English receipt images; variable layouts may fail. The app does not certify food freshness.
- **AI**: optional external generative recipe and shopping analytics text, and optional grocery-photo identification. AI receives grocery summary or selected image only after confirmation. Without a key, analytics uses rules and recipes use a built-in catalogue. Medical and wellness data is not sent to this provider; generated grocery content must be reviewed.
- **Household**: single-use invitations, shared pantry, shared shopping and meal entries, shared budget, leave a household. Data created while in a shared household stays with that household. Join does not merge old personal records.
- **Family wellness**: opt-in profiles, daily logs, sleep/tea/weight/activity entries, user-defined schedule, recorded restrictions, approved grocery list, and a private local question assistant with pattern, routine and ingredient-review modes. Wellness rows are private to the account, not shared automatically with household members. Health-related meal checks are conservative recorded-ingredient comparisons, not a medical diet calculator or clearance. Explicitly approved grocery suggestions are user-entered, not inferred from a diagnosis.
- **Fitness**: normalized daily CSV import from fitness exports; unzipped Apple Health XML step-count import for one exact source name (up to 5 MB, at most 366 days); it may overcount overlapping records from the same source and does not implement Apple's deduplication. CSV columns: date and at least one of steps, activity_minutes, sleep. Imports merge by date, preserving other logged fields. Raw files are processed in memory; only imported values are saved. There is no automatic OAuth or native HealthKit/Health Connect connection.
- **Reminders**: in-app expiry notices, optional Web Push notifications and a separate daily dispatch worker. No health details are included in notifications.
- **Installable PWA**: responsive website and manifest; the service worker caches only the static shell, never API data. Offline writes are not supported. Install from a supported mobile browser on HTTPS. Not a native APK.

## Enable optional AI

Set a server-side credential in the terminal before launching:

```bash
export OPENAI_API_KEY="YOUR_OWN_API_KEY"
export OPENAI_MODEL="gpt-4.1-mini"
python app.py
```

The configured model must support the requested text and vision features. AI usage can incur provider charges. Do not put credentials in JavaScript or Git. No AI key is bundled. Provider calls use HTTPS and a timeout; failures show a clear message or rule-based fallback.

## Enable background expiry notifications

For local development set `VAPID_SUBJECT` to your own valid mailto contact in **both** terminals; use the same database and key directory. Start the web app and the separate worker:

```bash
source .venv/bin/activate
export VAPID_SUBJECT="mailto:you@example.com"
python worker.py
```

In LifeVault > Reminders choose Enable notifications. The browser must support Web Push, grant permission and use a secure context (HTTPS or localhost). The worker checks every 10 minutes and sends at most one successful reminder per subscription per server calendar day if an active item is expiring within three days or has passed its recorded date. Push services are allowlisted and redirects are disabled. Use Disable notifications to unsubscribe. Live push delivery is not verified; provider/browser/network variations can affect delivery. Ensure only one worker runs.

## Docker deployment

```bash
cp .env.example .env
docker compose up --build
```

Open http://localhost:5000. The compose file starts Gunicorn and the expiry worker with a shared persistent database/key volume. Edit .env to enable external integrations. Use `docker compose down` to stop; **do not remove the named volume** unless you intend to delete the data. Docker images were not built in the evaluation environment; Gunicorn was tested independently.

For a public deployment, use a vetted HTTPS reverse proxy and set COOKIE_SECURE=1. Set TRUST_PROXY=1 only behind a trusted proxy that overwrites forwarded headers and blocks direct access. Store SECRET_KEY, WELLNESS_KEY (a Fernet key), and VAPID_PRIVATE_KEY securely and consistently across web and worker; choose a separate restricted KEY_DIR or a secrets manager. Back up and restore the database and matching keys together. Use a private single-instance deployment initially. SQLite and per-process rate limiting are not intended for a horizontally scaled deployment.

## Privacy and safety

- Passwords are hashed; write endpoints require a custom same-origin request verification header; origin checks, HttpOnly/SameSite cookies, basic throttling and row ownership checks are implemented.
- Wellness profile and log **payloads** are encrypted with Fernet authenticated encryption at rest. Dates, account IDs and other household metadata are not encrypted by this layer. Local keys are created with restricted permissions; placing keys beside the database does not protect against a compromise of the entire host. Set independent secret storage and encrypted disks/backups before real sensitive data. Keep keys safe: losing the key makes existing wellness data unreadable.
- Legacy plaintext wellness payloads migrate on startup. Earlier DB copies, backups, filesystem snapshots or journal remnants may still contain plaintext. Prefer a fresh database for the first real deployment, or have migration and data retention reviewed.
- Health profiles require explicit consent and can be deleted with their daily logs. Do not record someone else's health information without consent. Medical conditions and restrictions are stored as user-entered information; app makes no diagnoses, prescribed medical diets, individualized fasting advice, medication changes or nutrient clearance. Consult the person's qualified clinician for clinical dietary decisions.
- The implementation is a tested local/small-pilot project, not an audited health application. Public production needs a security and privacy review, account recovery/verification, retention/export policies, operational monitoring, backups and real-device/provider testing.

## Testing

```bash
pip install -r requirements-dev.txt
python -m unittest -v test_app test_wellness
node --check static/app.js
node --check static/sw.js
python -m playwright install chromium
# Start app in another terminal with a disposable database:
DATABASE=/tmp/freshtrack-test.db python app.py
# Then:
python test_browser.py
```

Set CHROMIUM_PATH to a locally installed Chromium executable instead of downloading the Playwright browser if desired. Test fixture OCR requires the DejaVu Sans font at the common Linux font path; use CI on other OSes or point the test at a local equivalent. The browser test creates a throwaway account, so never run it on a real household database. GitHub Actions workflows are included for Linux API and browser tests and for the original LifeVault Node tests. Run `node test.js && node menu.test.js && node activity.test.js` for those. See TEST_RESULTS.md for what was actually checked.

## Migration from earlier versions

The authenticated Flask app is now the recommended way to run LifeVault. The original static prototype remains at the repository root; serve it separately with `python3 -m http.server 8000 --bind 127.0.0.1` if you need its browser-only localStorage/IndexedDB records. Original files and history are preserved, but past browser-only data are not silently migrated into accounts. Re-enter only the entries you want stored in the new application. Existing FreshTrack SQLite records remain compatible when you use the same database and encryption keys; do not copy real data or keys into Git.

## Files

- menu_engine.py / menu_api.py: LifeVault optimizer port, shared taste profiles, votes, history and transactional shopping/meal actions.
- static/lifevault.js / static/lifevault-activity.js: integrated menu, Today, tasks, store shortcuts and private local fitness preview.
- Root index.html, planner.js, menu.js and other original JS files: preserved legacy browser-only prototype with its Node test suite.
- README-lifevault-legacy.md: historical guide for original prototype.

- app.py: authentication, APIs, SQLite schema, household, pantry, planning and product lookup.
- intelligence.py: rule analytics, forecasts, optional text AI, OCR parser.
- scanners.py: safe image decoding, barcode image decoder and optional vision.
- wellness.py / wellness_api.py: local wellness engine, encrypted records, daily logs, access checks.
- fitness.py: normalized CSV and Apple XML import.
- security.py: persistent key management.
- notifications.py / worker.py: Web Push registration and daily expiry dispatch.
- static/: HTML, JavaScript, CSS, PWA service worker and icons.
- tests and .github/workflows/tests.yml: automation.
- Dockerfile / compose.yaml: deployment configuration.

## Integration references

- Web Push browser API: https://developer.mozilla.org/en-US/docs/Web/API/PushManager/subscribe
- Open Food Facts: https://world.openfoodfacts.org/
- OpenAI API: https://platform.openai.com/docs/
- Tesseract: https://github.com/tesseract-ocr/tesseract
