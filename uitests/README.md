## Playwright UI Tests

This directory contains ScreenX/ELNX UI tests written in Python or Javascript.
JS tests use the official Playwright test runner, while Python uses pytest.
Both kinds are in the same directory, but have different properties:

| Property |  JS Tests  | Python tests |
|----------|------------|--------------|
| Browsers | Webkit+Firefox+Chromium | Only Chromium |
| Retries  | yes        | none |
| Speed  | faster + parallel        | single thread |
| Debugging | Traces available | Good luck |
| Isolation | Shared database | Django-test transactional isolation |

This basically means you should use for Pytest for simple tests doing DB modifications.
And JS tests for complex or read-only test cases.
Make sure to create a new project/notebook/etc in JS tests to simulate isolation.


### Organization

Please place tests to a subdirectory named after the Django app they test (e.g. `tests/core`, `tests/sxnotebook/`).
Python tests must be named `test_*.py`, JS/TS tests `*.spec.ts`.

### Running

Python Playwright tests: `uv --directory uitests run -m pytest` (with your `DJANGO_SETTINGS_MODULE` set).

JS Playwright test involve few more steps to setup the test instance.
The `uitests/run-js.sh` script does the following automatically, just provide the `PGPASSWORD`, `PGHOST`, ... env variables.

* It's easiest to use the ci.settings_local_ci setting. Use `PGPASSWORD`, `PGHOST` and `PGPORT` variables to configure DB connection.
* Initialize the test DB: `DJANGO_SETTINGS_MODULE=ci.settings_local_ci PGPASSWORD={dbpassword} PGHOST=localhost PGPORT=5439 uv run ./manage.py init_test_db --clear`
* Run backend in the background: `DJANGO_SETTINGS_MODULE=ci.settings_local_ci PGPASSWORD={dbpassword} PGHOST=localhost PGPORT=5439 uv run ./manage.py runserver --insecure`
* Run frontend in the background: `cd frontend; npm run serve`
* Run `npm run test` (after `npm install`)

To open traces from failed CI runs, you can use `npx playwright show-trace ~/Downloads/trace.zip`.
