pip install multifactor-sdk

# Multifactor for Python

People share their online accounts with your app through Multifactor, and your AI agent uses them in short sessions, without ever seeing a password. This package is the SDK for Python: install it as `multifactor-sdk`, and import it as `multifactor_sdk`.

It supports Python 3.11, 3.12, 3.13, 3.14, and 3.15: every version that Python's makers still support.

## Your key

The SDK reads your app's API key from `MULTIFACTOR_API_KEY`, or takes it as `Multifactor(api_key=...)`. It sends only the key's first half; the second half stays on your server.

## Ask someone to share an account

```python
from multifactor_sdk import Multifactor

multifactor = Multifactor()

# On your server: a portal for one person, and the half your page hands the window.
portal = multifactor.portals.create({"services": ["amazon.com"], "access": "full"})
print(portal["id"], portal["page_half"])
```

## Start a session

```python
from playwright.sync_api import sync_playwright

session = multifactor.sessions.start({"account": "acc_Q3mZ8vT1sB6n"})

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    # Sets the session's cookie and opens its address. Closing the browser ends the session.
    session.attach(page)
    ...
    browser.close()
```

Any other browser tool uses the session's own values: `session.cookie` (set it before the first page load), `session.header` (for a tool that keeps no cookies), or `session.address` and `session.key` (for a tool that can only open an address and type). A session is one visit, by one browser. If someone else opened it first, the SDK ends it and raises `SessionClaimedError` with their IP address and browser. It lasts an hour unless you ask for longer, and 24 hours at most; `session.end()` ends it sooner.

Install Playwright with the SDK: `pip install "multifactor-sdk[playwright]"`.

## Every call

Every call of the API is a method, by resource: `services`, `portals`, `accounts`, `sessions`, `webhook_endpoints`, `webhook_deliveries`, `events`, and `usage`. Answers are dicts, typed in `multifactor_sdk`. Long lists come a page at a time; iterating a list reads them all:

```python
for account in multifactor.accounts.list():
    print(account["id"], account["status"])
```

Every call that makes something carries a retry key; pass `idempotency_key=` to choose it. Every error is a `MultifactorError` with the API's `code`, its sentence, and its `docs_url`.

## Check a webhook

```python
from multifactor_sdk import verify_webhook

event = verify_webhook(request_body, request_headers, "whsec_...")
```

It refuses a delivery whose signature does not match, or that is more than five minutes old.

## More

The docs: https://multifactor.com/docs. The API's address is `https://api.multifactor.com/v1`; set `MULTIFACTOR_API_URL` to call another.

MIT licence.
