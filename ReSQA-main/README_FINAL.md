# Group 4 - verified Reviews_Promos revision (28 November 2026)

The final focused scope is 49 browser system cases, 73 pytest model/serializer/component cases (59 Promotions + 14 Reviews), and 64 Postman cases (50 Promotions + 14 Reviews). Native results, not generated expectations, determine the workbook verdicts. Application business code was not repaired to obtain passes.

| Scope | PASS | FAIL | ERROR | Cleanup verified |
|---|---:|---:|---:|---:|
| Reviews_Promos system | 43 | 6 | 0 | 49/49 |
| Promotions + Reviews unit/component | 52 | 21 | 0 | 73/73 |
| Promotions + Reviews API | 44 | 20 | 0 | 64/64 |
| Full five-module unit/component suite | 174 | 54 | 0 | 228/228 |
| Full five-module API suite | 146 | 68 | 0 | 214/214 + suite restore |

The full unit run measures 15 core models.py/serializers.py/views.py files under hotels, rooms, bookings, promotions and reviews. Read `agoda-be/reports/unit/coverage.json` for the current weighted statement coverage. Do not average file percentages or substitute pass rate. Tests using DRF APIClient are component tests rather than pure isolated-function unit tests.

## Local environment

Use Python 3.12, Node.js and Chrome. From `agoda-be`, install the local test profile:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-test.txt
$env:DJANGO_SETTINGS_MODULE = 'agoda_be.local_settings'
python manage.py migrate
python manage.py seed
python manage.py runserver 127.0.0.1:8000 --noreload
```

Use a fresh disposable SQLite fixture for migration/seed; `seed` does not replace an existing populated database. The supplied `media/` files are required by seed. The local settings profile disables AI and uses memory email; Stripe payment is outside scope. No CUDA/transformer download is required for `USE_AI=False`.

In separate terminals:

```powershell
# agoda-fe
npm ci
$env:REACT_APP_BE_URL = 'http://localhost:8000'
$env:PORT = '3000'
npm start
```

```powershell
# agoda-admin
npm ci
$env:VITE_BE_URL = 'http://localhost:8000'
npm run dev -- --host 127.0.0.1 --port 5173
```

Client: http://localhost:3000. Admin: http://localhost:5173; admin room promotions are `/room-promotion` on **5173**, not the client port. Seed demo accounts `customer`, `owner`, `admin` use password `123456`. These are local test accounts.

## Run the native suites

In `agoda-be`:

```powershell
python -m pytest tests/unit
$env:SQA_BROWSER_EXECUTABLE = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
python -m pytest -o addopts= tests/system/test_reviews_promos.py tests/system/test_reviews_promos_ext.py tests/system/test_reviews_promos_boundaries.py --junitxml=reports/system/junit_reviews_promos.xml
```

System data preconditions: seeded target hotel with zero real review rows; base Standard room price 800,000 VND; 10% room campaign; stay 10-12 December 2026. Resolve campaign IDs from the DB rather than assuming URL `/promotions/1` in a different fixture. State-changing tests restore their BEFORE data. For later dates, update the fixed stay fixture deliberately and rerun; these are dated execution records, not permanently valid calendar dates.

In `api-tests`:

```powershell
npm ci
python run_api_tests.py
```

The runner starts its own local DB helper (default port 8765), executes Newman with CLI/JSON/JUnit reporters, restores each case snapshot, verifies all SQLite tables including sequences, and restores the whole suite DB in `finally`. Optional environment variables: `SQA_DB_PATH`, `SQA_API_BASE`, `SQA_HELPER_PORT`, `SQA_NEWMAN_JS`. System configuration uses `SQA_FE_URL`, `SQA_ADMIN_URL`, `SQA_API_URL`, `SQA_DB_PATH` and `SQA_BROWSER_EXECUTABLE`.

Do not run snapshot-based live suites concurrently against the same database, or manually edit that DB while they run. A nonzero pytest/Newman exit caused by the documented failed assertions is expected. It is different from a runner/setup failure. Back up report artefacts before a classroom demo: each new run writes new report files.

## Evidence and expected-result basis

- Unit: `reports/unit/junit.xml`, `execution.log`, `responses.json`, `db_after.json`, `rollback_audit.json`, `coverage.json`, `htmlcov/index.html` under `agoda-be`.
- API: `api-tests/reports/newman.json`, `newman.xml`, `case_results.json`, `suite_rollback.json`. Raw Newman data may include local JWTs and is intentionally not published to GitHub.
- System: `agoda-be/reports/system/results.json`, `junit_reviews_promos.xml`, `execution.log`, screenshots `SYS-RVP-01.png` through `49.png`.
- Workbook Evidence contains 49 freshly captured focused images in the same ID order; unrelated historical evidence is retained. Use `Case_ID_Map` to identify retired/reassigned IDs.

Expected results combine the thesis with explicitly labelled group criteria/interface contracts. In particular, 500 is the **current FE control** limit, not a universal established backend limit. The all-Vietnamese admin-template requirement and ambiguous average-versus-weighted-score equality test were retired. Current SYS-RVP-27 tests the arithmetic average of actual review rows. API review creation returns 200 in this project's successful contract.

Read `Final/4_BusinessRules.md` in the workspace for the rule registry. The revised workbooks are the current test records; the original Word/plan documents and other members' historical results were not comprehensively rewritten after the user's latest scope clarification. Full submission conformity, including separate Selenium WebDriver/JMeter requirements in the Information sheet, is not asserted by this focused verification.

## Reporting and study aid

`reports_builder/revise_final.py` refreshes Excel from native artefacts. It requires a preserved baseline through `SQA_BASELINE_DIR` and an output directory through `SQA_FINAL_DIR`; the default paths refer to this task workspace. Never overwrite the baseline with generated results. LibreOffice was used to calculate formula caches; only cache values were transferred, preserving original image bytes and layout.

The personal Vietnamese study aid is outside the English submission: `Study_Reviews_Promos_20261128/OnTap_Reviews_Promos_VI.html` and `.pdf` in the workspace. The HTML has all 186 focused case cards and exact places where the test-design techniques apply. Read the PDF first, then look up IDs in the HTML.

See `PROMPTS_USED.md` for assistance disclosure and known source limits.
