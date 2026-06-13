# Expense Tracker API — Intern Screening

A small Django REST Framework backend for tracking personal spending
(categories, expenses, date filtering, and a per-category summary).

## Your Task (read this first)

You will work with this codebase in four stages:

1. **Fix 5 bugs.** The code contains **5 intentional bugs**. Find and fix them
   all. Every hint you need is in the codebase or in this file.
2. **Add Authentication (required).** Scope expenses and categories to the
   logged-in user and protect the endpoints.
3. **Build 2 integration features (required):**
   [Currency conversion](#feature-1--currency-conversion) and
   [Budget threshold bot alerts](#feature-2--budget-threshold-bot-alerts).
   Both are specified in detail below, with example requests/responses — these
   are the hard part.
4. **Add 2 optional features** of your choice ([list below](#optional-pick-any-2)).

Config placeholders for stage 3 are already in `.env.example` — copy them into
your `.env`.

Full rules, branch naming, and submission details are in
[requirements](#full-requirements) at the bottom. Read that **before** writing
code — workflow is graded.

## What you've been given

| File / Dir                 | What it is                                              |
|----------------------------|---------------------------------------------------------|
| `expenses/`                | The app: `models.py`, `serializers.py`, `views.py`, `urls.py`, `tests.py` |
| `config/`                  | Django project settings and root URL config             |
| `postman_collection.json`  | **Ready-to-import Postman collection — every endpoint.** Use it to test and hunt bugs. |
| `.env.example`             | Template for your `.env`                                 |
| `pyproject.toml`           | Dependencies (managed by `uv`)                          |
| `manage.py`                | Django entry point                                      |

## Setup (3 commands)

Uses [uv](https://docs.astral.sh/uv/). Prefix every `manage.py` call with `uv run`.

```bash
uv sync                                  # create .venv + install deps
cp .env.example .env                     # then fill in SECRET_KEY
uv run python manage.py migrate          # set up the SQLite DB
uv run python manage.py runserver        # start at http://127.0.0.1:8000/
```

## Test the endpoints

1. Import `postman_collection.json` into Postman.
2. The `base_url` variable is preset to `http://127.0.0.1:8000`.
3. Run each request against your local server. **This is your main bug-hunting
   tool** — compare actual responses against the expected behavior below.

### Endpoints

| Method | Endpoint                 | Description                                                        |
|--------|--------------------------|-------------------------------------------------------------------|
| GET    | `/api/categories/`       | List all categories                                               |
| POST   | `/api/categories/`       | Create a category                                                 |
| GET    | `/api/expenses/`         | List expenses (filter with `?start_date=` & `?end_date=`, inclusive) |
| POST   | `/api/expenses/`         | Create an expense                                                 |
| GET    | `/api/expenses/{id}/`    | Retrieve one expense                                              |
| PUT    | `/api/expenses/{id}/`    | Update an expense                                                 |
| DELETE | `/api/expenses/{id}/`    | Delete an expense                                                 |
| GET    | `/api/expenses/summary/` | Total spent per category                                          |

## Tech stack

Python 3 · Django 5 · Django REST Framework · SQLite · python-dotenv

---

## Full Requirements

### Git workflow (graded)

- Create a new repo under **your** GitHub account.
- Default branch **must be named `trunk`** (not `main`/`master`).
- One branch + one PR per item:
  - Bug fixes → `fix/<bug-name>`
  - Features → `feature/<feature-name>`
- **Never commit fixes or features directly to `trunk`.** Merge via PR.
- Do **not** squash. Keep a clean, atomic, readable history. Push regularly.
- Each commit message must say **what** changed and **why**. Example:

  ```text
  fix(expenses): prevent negative expense amounts
  fix(api): correct serializer field mapping
  ```

### Required features

**Authentication** — expenses and categories owned by and scoped to the
authenticated user; endpoints protected (token/session auth + login).

Plus the two integration features below.

#### Feature 1 — Currency conversion

Let expenses be recorded in different currencies and reported in one base
currency, using a third-party exchange-rate API.

- Add a `currency` field to expenses (ISO code, e.g. `EUR`); `amount` stays in
  that currency.
- Reporting endpoints (e.g. `summary`) convert each amount to `BASE_CURRENCY`
  (see `.env.example`) using rates from an exchange-rate API.
- Free providers needing no key: `exchangerate.host`, `open.er-api.com`.

Example (illustrative — refine the exact shape as you see fit):

```jsonc
// POST /api/expenses/
{
  "title": "Hotel in Paris",
  "amount": "120.00",
  "currency": "EUR",
  "category": 1,
  "date": "2026-06-09"
}

// 201 Created
{
  "id": 7,
  "title": "Hotel in Paris",
  "amount": "120.00",
  "currency": "EUR",
  "category": 1,
  "date": "2026-06-09"
}
```

```jsonc
// GET /api/expenses/summary/   (BASE_CURRENCY = USD)
{
  "base_currency": "USD",
  "categories": [
    {
      "category": "Travel",
      "total": "129.60",        // 120.00 EUR converted at 1.08
      "rate": "1.08",
      "as_of": "2026-06-10"
    }
  ]
}
```

#### Feature 2 — Budget threshold bot alerts

Send a chat-bot alert when a category's spending crosses a configured limit.

- Add a per-category monthly budget limit.
- When a created/updated expense pushes that category's month-to-date total over
  its limit, send an alert via a bot (Telegram recommended — free token from
  `@BotFather`; Discord/Slack also fine). Credentials come from `.env`
  (`BOT_TOKEN`, `BOT_CHAT_ID`).

Example (illustrative — refine the exact shape as you see fit):

```jsonc
// Set a monthly limit on a category
// POST /api/categories/   (or PATCH an existing one)
{
  "name": "Dining",
  "monthly_limit": "200.00"
}
```

```jsonc
// POST /api/expenses/  — this expense pushes Dining's month total to 215.00,
// over its 200.00 limit, so an alert fires once.
{
  "title": "Dinner out",
  "amount": "45.00",
  "category": 3,
  "date": "2026-06-09"
}

// 201 Created — API responds normally; the alert is sent off the request path.
{
  "id": 12,
  "title": "Dinner out",
  "amount": "45.00",
  "category": 3,
  "date": "2026-06-09"
}
```

```text
Bot message delivered to BOT_CHAT_ID:

⚠️ Budget alert: "Dining" is over its monthly limit.
Spent 215.00 / 200.00 USD for June 2026.
```

Include **screenshots of the delivered bot alert** (the message in your
Telegram/Discord/Slack chat) in your README as proof it works.

#### Optional (pick any 2)

Recurring expenses · CSV export · Analytics dashboard · Expense
search/filtering · Monthly spending summaries · Favorite categories.

Each feature must be fully functional, follow existing API conventions, and
include validation. You may also improve the Django Admin.

### API documentation

- Update `postman_collection.json` with any new endpoints.
- Responses must carry enough data for a frontend to render views without extra
  follow-up requests.

### README write-up

In your README, add two sections:

- `## My Features` — for each feature (auth, currency conversion, bot alerts,
  and your optional one): overview, design decisions, API changes, example
  request/response, assumptions, known limits. For bot alerts, include
  **screenshots of the delivered alert**.
- `## Bugs Found and Fixed` — for each bug: description, root cause, fix, and
  commit hash.

### Submission

Submit: GitHub repo URL · updated Postman collection · updated README
(including bot-alert screenshots).

### Evaluation criteria

Commit quality · bug-fix correctness (no regressions) · feature design ·
Postman completeness · code readability · REST conventions (status codes,
response shape).

---

## My Features

All endpoints require authentication (token or session) except registration and
login. Send the token as `Authorization: Token <key>`.

### Authentication

**Overview.** Users register and log in to receive an auth token. Every category
and expense is owned by and scoped to the authenticated user; all data endpoints
are protected.

**Design decisions.**
- DRF **Token authentication** (stateless, ideal for API clients) plus
  **Session authentication** so the browsable API still works.
- Global `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` — deny-by-default, so a
  missing decorator can't accidentally expose data; public endpoints opt out with
  `AllowAny`.
- Ownership enforced at the **queryset** level (`.filter(owner=request.user)`).
  Accessing another user's object returns **404** (we don't reveal that the id
  exists).
- Category names are unique **per user** (composite `UniqueConstraint(owner, name)`)
  instead of globally, so two users can both have a "Food" category.

**API changes.**
| Method | Endpoint | Body |
|--------|----------|------|
| POST | `/api/auth/register/` | `{username, email?, password}` → `{token, user}` |
| POST | `/api/auth/login/` | `{username, password}` → `{token, user_id, username}` |

```jsonc
// POST /api/auth/register/
{ "username": "alice", "email": "alice@example.com", "password": "Sup3rSecret!" }

// 201 Created
{ "token": "9c1f…", "user": { "id": 1, "username": "alice", "email": "alice@example.com" } }
```

**Assumptions / known limits.** Passwords are validated by Django's validators and
hashed via `create_user`. Tokens don't expire (could add expiring tokens/JWT and a
logout endpoint).

### Currency conversion

**Overview.** Expenses can be recorded in any ISO-4217 currency; the summary
endpoint reports each category's total in `BASE_CURRENCY` using live rates.

**Design decisions.**
- New `Expense.currency` field (3-letter ISO, default `USD`); `amount` stays in
  that currency.
- A small service (`expenses/services/currency.py`) fetches `1 base → X foreign`
  rates and caches them **in-process for 1 hour**, so the summary endpoint makes at
  most one upstream call regardless of how many expenses/currencies it covers.
- Default provider is the **keyless `open.er-api.com`**; the client also supports
  `?base=`-style providers (e.g. `exchangerate.host`) via `EXCHANGE_RATE_API_KEY`.
- All money uses `Decimal` (never floats), rounded half-up to 2 dp.
- Graceful degradation: if rates are unavailable the endpoint still responds with
  `rates_available: false` and raw amounts instead of erroring.

**API changes.** `currency` accepted on create/update; `GET /api/expenses/summary/`
returns converted totals with a per-currency breakdown.

```jsonc
// POST /api/expenses/
{ "title": "Hotel in Paris", "amount": "120.00", "currency": "EUR", "category": 1, "date": "2026-06-09" }
```
```jsonc
// GET /api/expenses/summary/   (BASE_CURRENCY = USD)
{
  "base_currency": "USD",
  "as_of": "2026-06-13",
  "rates_available": true,
  "categories": [
    {
      "category": "Travel",
      "total": "129.60",
      "rate": "1.0800",
      "breakdown": [
        { "currency": "EUR", "original_total": "120.00", "converted_total": "129.60", "rate": "1.0800" }
      ]
    }
  ]
}
```

**Assumptions / known limits.** Rates are cached up to 1h (acceptable for
reporting). The in-process cache isn't shared across worker processes — a shared
cache (Redis) would fix that in production.

### Budget threshold bot alerts

**Overview.** Each category can have a monthly limit. When a created/updated
expense pushes the category's month-to-date total over that limit, a Telegram alert
is sent — **off the request path**.

**Design decisions.**
- New `Category.monthly_limit` (in `BASE_CURRENCY`; null = no alerting).
- The check runs on a **daemon thread** so the API responds immediately (the alert
  never blocks or breaks the request).
- **Crossing detection** so we alert exactly once: fire only when
  `total_before <= limit < total_after`, where `total_after` is the month-to-date
  total (converted to base currency) including the new expense.
- Delivery via the Telegram Bot API; `BOT_TOKEN` / `BOT_CHAT_ID` come from `.env`.

**API changes.** `monthly_limit` accepted on category create/update; alert fires as
a side effect of expense create/update (response is unchanged).

```jsonc
// POST /api/categories/
{ "name": "Dining", "monthly_limit": "200.00" }
```
```text
Bot message delivered to BOT_CHAT_ID:

⚠️ Budget alert: "Dining" is over its monthly limit.
Spent 215.00 / 200.00 USD for June 2026.
```

**Proof of delivery (screenshot).**

![Telegram budget alert — Groceries over monthly limit](docs/budget-alert.png)

**Assumptions / known limits.** Month boundary uses the expense's `date`. A daemon
thread has no retry/durability — production would use Celery/RQ with a broker.

### Optional feature 1 — Expense search & filtering

**Overview.** The expense list endpoint accepts optional query params that combine
with AND for flexible searching.

**Design decisions.** Filtering logic lives in one helper (`_filtered_expenses`)
reused by both list and CSV export, so behaviour stays identical. Invalid input
returns **400** with a field-specific message.

**API changes.** `GET /api/expenses/` now accepts:

| Param | Meaning |
|-------|---------|
| `search` | case-insensitive match on `title` or `notes` |
| `category` | category id (integer) |
| `currency` | ISO currency code |
| `min_amount`, `max_amount` | numeric amount bounds |
| `start_date`, `end_date` | inclusive date range (YYYY-MM-DD) |
| `ordering` | one of `date,-date,amount,-amount,title,-title` (default `-date`) |

```text
GET /api/expenses/?search=lunch&category=1&min_amount=10&max_amount=100&ordering=-amount
```

**Assumptions / known limits.** `search` uses `icontains` (fine for SQLite/dev;
full-text search would scale better). Bad numbers/ids/ordering → 400.

### Optional feature 2 — CSV export

**Overview.** Download the user's expenses as a CSV file, honouring the same
filters as the list endpoint.

**Design decisions.** Returns a streamed `text/csv` `HttpResponse` with a
`Content-Disposition: attachment` header. Cells are sanitised against spreadsheet
**formula injection** (values starting with `= + - @` are prefixed with `'`).

**API changes.** New `GET /api/expenses/export/` (accepts all the search/filter
params above).

```text
GET /api/expenses/export/?category=1
-> 200 OK, text/csv

id,title,amount,currency,category,date,notes
3,Lunch,45.00,EUR,Food,2026-06-10,team lunch
1,Coffee beans,12.50,USD,Food,2026-06-01,arabica
```

**Assumptions / known limits.** Exports all matching rows in one response (no
pagination); for very large datasets a streaming/background export would be better.

---

## Bugs Found and Fixed

> Commit hashes are filled in after each fix is committed on its own
> `fix/<bug-name>` branch (the repo default branch is `trunk`). Replace the
> `<commit>` placeholders with the real short hashes before submitting.

### Bug 1 — Wrong serializer field name
- **Description.** Every expense request failed with a server error.
- **Root cause.** `ExpenseSerializer.Meta.fields` listed `"catgory"` (typo); DRF
  could not map it to the model field, raising at runtime.
- **Fix.** Renamed to `"category"` in `expenses/serializers.py`.
- **Commit.** `fix/serializer-field-typo` — `<commit>`

### Bug 2 — Typo'd variable on expense create
- **Description.** `POST /api/expenses/` raised `NameError`.
- **Root cause.** The success response referenced `serialzer.data` (misspelled).
- **Fix.** `serialzer` → `serializer` in `expenses/views.py`.
- **Commit.** `fix/expense-create-nameerror` — `<commit>`

### Bug 3 — Missing `Sum` import in summary
- **Description.** `GET /api/expenses/summary/` returned 500.
- **Root cause.** `Sum` was used in `.annotate()` but never imported.
- **Fix.** Added `from django.db.models import Sum` (the summary was later
  reworked for currency conversion, which keeps aggregation explicit).
- **Commit.** `fix/summary-missing-import` — `<commit>`

### Bug 4 — `start_date` filter not inclusive
- **Description.** Filtering by `start_date` excluded expenses on that exact day,
  contradicting the documented inclusive behaviour.
- **Root cause.** Used `date__gt` instead of `date__gte`.
- **Fix.** Changed to `date__gte` in `expenses/views.py`.
- **Commit.** `fix/start-date-inclusive` — `<commit>`

### Bug 5 — Summary route shadowed by detail route
- **Description.** `/api/expenses/summary/` hit the expense-detail view and failed.
- **Root cause.** `expenses/<pk>/` was declared **before** `expenses/summary/`, so
  Django matched `summary` as `pk="summary"`. URLConf resolves top-to-bottom and
  returns the first match.
- **Fix.** Moved `summary/` above the detail route and tightened the detail
  pattern to `<int:pk>` in `expenses/urls.py`.
- **Commit.** `fix/summary-url-order` — `<commit>`
