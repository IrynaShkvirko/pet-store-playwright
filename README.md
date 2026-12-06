# pet-store-playwright

API test suite for the public [Swagger Petstore](https://petstore.swagger.io) (`/v2`), written in Python with
[pytest](https://docs.pytest.org) and Playwright's `APIRequestContext` (no browser is used).

- Every successful response is validated against the Petstore OpenAPI (Swagger 2.0) spec via `openapi-core`.
- Each request/response is attached to an [Allure](https://allurereport.org) report.
- Test data is generated with `faker`.
- Everything a test creates (pets, orders, users) is deleted at teardown, whether the test passed or failed.
  `pet.add_new`, `store.place_order` and `user.register` register their own delete with the `cleanup` fixture,
  so tests don't need `try/finally`. A cleanup failure (other than 404 "already gone") shows up as a test error.

## Project layout

```
api/
  client.py          ApiClient: one Playwright request context + pet/store/user controllers
  requests.py        send(): HTTP call, Allure attachments, ApiError on 4xx/5xx, schema validation
  cleanup.py         CleanupRegistry: deletes everything a test created, even if the test fails
  controller/        PetController, StoreController, UserController
  model/pet.py       random_pet() test data builder
config/settings.py   Settings (env vars / .env)
tests/
  conftest.py        fixtures: client (anonymous), admin, user (logged in), cleanup
  test_pets.py  test_store.py  test_user.py  test_requests.py
pytest.ini           testpaths, 60s timeout, --alluredir=allure-results
Dockerfile, docker-compose.yml, .github/workflows/api-tests.yml
```

## Configuration

Settings are read from environment variables or a `.env` file in the repo root (see `.env.example`).
All have defaults pointing at the public Petstore, so `.env` is optional.

| Variable | Default |
|---|---|
| `PETSTORE_URL` | `https://petstore.swagger.io` |
| `PETSTORE_API_PREFIX_PATH` | `/v2` |
| `PETSTORE_SWAGGER_URL` | `https://petstore.swagger.io/v2/swagger.json` |
| `PETSTORE_ADMIN_USERNAME` / `PETSTORE_ADMIN_PASSWORD` | `admin` / `admin` |
| `PETSTORE_USER_USERNAME` / `PETSTORE_USER_PASSWORD` | `user` / `user` |

The logins are used by the `admin` and `user` fixtures (one login per run, or per worker with `-n`), and the
admin login also runs the cleanup. Keep real passwords in `.env` or CI secrets, never in code. The public
Petstore accepts any password and ignores the session token, so there the role fixtures behave like `client`.

Tests send their own random pet and order ids (`random_id()` in `api/model/pet.py`), because the public
server's id counter is stuck and gives every new pet the same id.

## Run locally

Requires Python 3.12+ (`.python-version` pins 3.12.14).

```bash
python3.12 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 pip install -r requirements.txt
```

Optionally copy the env template:

```bash
cp .env.example .env
```

Run the tests:

```bash
pytest
```

Useful variations:

```bash
pytest -n auto
```

runs tests in parallel, one worker per CPU (via [pytest-xdist](https://pytest-xdist.readthedocs.io)); `-n 4` uses
exactly 4 workers. Every test builds its own clients and cleans up its own data, so tests are independent and can
run in any order.

```bash
pytest tests/test_pets.py -v
```

```bash
pytest -k "inventory" -v
```

### Logs

Every HTTP call is logged by the `petstore` logger (method, path, status, time), and cleanup by
`petstore.cleanup`. Passwords and tokens are masked. Logs are captured per test: a failing test prints them under
"Captured log setup / call / teardown", and Allure attaches them to the test.

Watch logs live while tests run (only without `-n`, because parallel workers can't stream them):

```bash
pytest --log-cli-level=INFO
```

Include request and response bodies:

```bash
pytest --log-cli-level=DEBUG
```

Use `--log-level=DEBUG` instead to keep the bodies only in the failure output and in Allure. Log format and
the default level (`INFO`) are set in `pytest.ini`.

### Allure report

Results are written to `allure-results/` on every run. To view them you need the Allure CLI
(e.g. `brew install allure`):

```bash
allure serve allure-results
```

## Linting

[Ruff](https://docs.astral.sh/ruff/) is used for linting and formatting; its settings live in `pyproject.toml`
(`[tool.ruff]`). Install the same version CI uses and run it from the repo root:

```bash
pip install ruff==0.17.6
```

```bash
ruff check .
```

```bash
ruff format --check .
```

To fix what can be fixed automatically and reformat:

```bash
ruff check --fix . && ruff format .
```

## Run in Docker

Build and run with Compose (results are mounted back to `./allure-results`):

```bash
docker compose up --build
```

Or with plain Docker:

```bash
docker build -t pet-store-tests .
```

```bash
docker run --rm -v "$PWD/allure-results:/app/allure-results" pet-store-tests
```

Pass extra pytest args by overriding the command, e.g. `pytest -n auto` to run in parallel:

```bash
docker compose run --rm api-tests pytest tests/test_user.py -v
```

Compose reads the optional `.env` file, so point at another Petstore instance by setting the variables
there, or use `docker run -e PETSTORE_URL=...`.

## Run on CI (GitHub Actions)

The workflow [.github/workflows/api-tests.yml](.github/workflows/api-tests.yml) installs the pinned
`requirements.txt` on Python 3.12 and runs `pytest`. The Allure results of every run, including failed ones,
are saved as the **allure-results** artifact on the run's summary page for 14 days; download and unzip it, then
run `allure serve allure-results`. A separate `lint` job runs `ruff check` and `ruff format --check`; lint problems
appear as inline annotations on the PR's **Files changed** tab. Both jobs run:

- **Automatically on pull requests** (`pull_request`): when a PR is opened, reopened, or new commits are pushed to it.
  The result shows up as the "API tests" check on the PR.
- **Manually** (`workflow_dispatch`): **Actions → API tests → Run workflow**, or:

```bash
gh workflow run api-tests.yml
```

Tests run in parallel on CI (`pytest -n auto`, one worker per runner CPU). For a manual run you can pick the
number of workers in the **workers** field, or from the CLI; `0` runs them serially, which helps when debugging:

```bash
gh workflow run api-tests.yml -f workers=0
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `pip install` hangs or downloads browsers | Set `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1`. The suite only uses the API client; no browsers are needed, so don't run `playwright install`. |
| CI `lint` job fails | Run `ruff check --fix . && ruff format .` locally with ruff 0.17.6 and commit the result. A different ruff version can format differently. |
| Test passes alone but fails with `-n auto` | It depends on state from another test or on order. Make it create its own data. To debug, rerun serially with `-n 0` (or `-p no:xdist`). |
| Need to see what a test sent and received | Rerun it with `pytest path::test_name --log-cli-level=DEBUG -n 0`, or open the test in Allure. |
| `-n`: unrecognized arguments | `pytest-xdist` isn't installed; reinstall with `pip install -r requirements.txt`. |
| `ModuleNotFoundError: api` / `config` | Run `pytest` from the repo root (`pytest.ini` sets `pythonpath = .`), or `pip install -e .`. |
| `requires-python >=3.12` / syntax errors on `str \| None` | Use Python 3.12+. |
| Playwright driver fails in a slim Linux image (`libatomic.so.1` missing) | Install `libatomic1` (the `Dockerfile` already does). |
| `ApiError: [GET] ... => 404` / random 5xx failures | The public Petstore is shared and flaky: data created by one request may not be readable by the next, or other users may delete it. GET requests that get a 500 are already retried up to 5 times (`_GET_ATTEMPTS` in `api/requests.py`); failures after that, and failed writes, are real. Re-run; if it persists, check https://petstore.swagger.io is up. |
| A pet test gets someone else's pet (e.g. `name: doggie`, `status: 'string'`) | Its id collided with another user's pet. Create test data with `random_pet()` / `random_id()` instead of letting the server pick the id. |
| `openapi_core` validation error (e.g. `InvalidData`, missing field) | The live response doesn't match the Swagger spec. Check the Allure step attachments for the actual body and compare with `PETSTORE_SWAGGER_URL`. |
| Test killed with `Timeout >60.0s` | Network slowness. Raise the limit for one run with `pytest --timeout=120`. |
| Spec can't be loaded / connection errors behind a proxy | Set `HTTPS_PROXY`, or check `PETSTORE_SWAGGER_URL` is reachable (`curl -I $PETSTORE_SWAGGER_URL`). |
| Old Allure results mixed with new ones | Delete `allure-results/` before the run, or pass `--clean-alluredir`. |
| Docker: `allure-results` owned by root | Files are written by the container's root user; `sudo chown -R $USER allure-results` or delete them. |
