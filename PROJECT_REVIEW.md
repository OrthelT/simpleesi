# SimpleESI — Project Review

**Date:** 2026-08-23
**Reviewed at:** commit `f661187` (branch `claude/python-oauth-library-review-1leirc`)
**Stated goal:** *A simple Python library that abstracts away the complications of OAuth authentication for simple local Python projects.*

This is a review only — **no code was changed.** Every finding below was verified by running the code, not inferred by reading it. Evidence is included where the behaviour is non-obvious.

---

## 1. Verdict

The project is in decent shape. The architecture is right, the error-handling philosophy is genuinely novel and good, tests pass (35/35), and `mypy` is clean. The prior `CODE_REVIEW.md` round was implemented faithfully.

But measured against the stated goal — *abstract away the complications of OAuth* — the library currently abstracts away **token storage and refresh**, which is the easy half. It does **not** abstract away the part beginners actually get stuck on:

- the user still has to **manually copy a URL out of their browser and paste it into a terminal** (`client.py:432`);
- when authorization silently half-works (wrong scopes, expired grant), the library **returns a 403 with no explanation** (`client.py:531`);
- when the token file is corrupt, the library **raises instead of recovering** (`client.py:327`).

Those three are the difference between "handles OAuth2" and "makes OAuth2 disappear." I'd prioritise them over everything else in this document.

**Headline numbers**

| Area | State |
|---|---|
| Tests | 35 pass, but `request()`/`get()`/`post()`/`get_character_id()` have **zero coverage** |
| `mypy simpleesi` | Clean |
| `ruff check .` | **3 errors** (unused imports in tests) |
| Packaging | **2 real bugs** (undeclared `requests` dep, version mismatch) |
| Docs | README needs the rewrite you flagged; repo URL is wrong in 4 places |

---

## 2. The two items you flagged

### 2.1 README needs to be rewritten — agreed, and here's the specific diagnosis

The current README isn't *wrong*, it's **mis-shaped**. It reads like generated API reference rather than a document that gets a beginner from zero to a working script. Concretely:

**Problem A — it leads with features, not with the problem.** The first thing a reader sees is a six-bullet feature list ("Type hints", "Built-in help"). A beginner doesn't know yet whether this library solves their problem. The opening should be: *here is the 8-line script that reads your wallet balance.* Everything else is below the fold.

**Problem B — "Getting Help" is placed before "Quick Start."** Sections 3 and 4 of the README teach the reader how to find help before they've been shown what the thing does. That ordering should invert.

**Problem C — the ordering of setup vs. code is backwards.** "Register Your Application" is five numbered steps of clicking around a website, presented before any code. A reader can't tell which of those steps matter. The registration steps should be framed by what each value is *for* (`client_id` → identifies your app; `callback` → must match, see below; scopes → what you're allowed to read).

**Problem D — it teaches the insecure pattern first.** The Quick Start hardcodes `client_id="your_client_id"`, and "Security Best Practices" (use env vars) is nine sections later. Whatever appears in Quick Start is what gets copy-pasted. The `.env` pattern should *be* the Quick Start, and `simpleesi.generate_env_example()` — which already exists and is good — should be step one.

**Problem E — no troubleshooting section.** The single highest-value thing you can put in the README of an OAuth library is a symptom→cause table. Right now that knowledge lives only inside exception `details` strings, which the reader only sees *after* they're already stuck. Candidates, all real: `403 token is not valid for scope` (added a scope without deleting `token.json` — see §3.2), refresh failing after ~30 days, callback mismatch, "I pasted the URL and it said the code expired."

**Problem F — the repo URL is wrong.** `README.md:31`, `:216`, `:258`, `:259` all point at `github.com/simpleesi/simpleesi`. The correct URL is `github.com/OrthelT/simpleesi`. This was fixed in `__init__.py` and `pyproject.toml` during the last review round but the README was missed. `git clone` in the README currently fails.

**Suggested structure**

```
SimpleESI — one sentence on what it does
The 30-second version        (working script, using .env)
Install
Setup                        (register app → what each value is for → generate_env_example)
Common tasks                 (character ID, wallet, multiple scopes, custom token path)
Troubleshooting              (symptom → cause → fix table)   ← the highest-value new section
API reference                (the existing tables — keep them, just move them down)
Security notes
Development / Contributing
```

### 2.2 The port-8000 callback is documented as a requirement, not an example — confirmed

You're right, and it's more pervasive than it looks. `http://localhost:8000/callback` appears **16 times across 7 files**, and in the places that matter most it's phrased imperatively:

| Location | Current text | Problem |
|---|---|---|
| `README.md:72` | "Set the callback URL to `http://localhost:8000/callback`" | Reads as required |
| `help.py:30` | "Set callback URL to http://localhost:8000/callback" | Reads as required |
| `__init__.py:28` | "Set the callback URL to http://localhost:8000/callback (for development)" | Reads as required |
| `examples/simple_example.py:7` | "Set the callback URL to http://localhost:8000/callback" | Reads as required |
| `exceptions.py:101` | "For local development, use: http://localhost:8000/callback" | Reads as required |
| `exceptions.py:121` | "For local development: http://localhost:8000/callback is **recommended**" | Correct framing already |

Only `exceptions.py:121` gets the framing right. The others tell the reader to use a specific port.

The rule that actually matters — and which is currently stated only once, in passing, at `client.py:98` ("must match your EVE application") — is:

> **The callback URL is arbitrary. Any `http://localhost:<port>/<path>` works. What matters is that the string you pass to `SimpleESI(callback=...)` is byte-for-byte identical to the one registered in your EVE application.**

That should be stated once, prominently, in the setup section, and the literal port-8000 URL should be demoted to *"e.g. `http://localhost:8000/callback` — any port and path works"* everywhere else.

**Two related things worth adding while you're in there:**

1. **A mismatch is the single most common beginner failure**, and right now it surfaces as an opaque SSO error page in the browser — the library never sees it and can't help. `ConfigurationError.invalid_callback_url` should say explicitly that a *trailing slash difference* or *`127.0.0.1` vs `localhost`* counts as a mismatch, because EVE compares the strings literally.

2. **If you implement the local callback server (§3.1), the port stops being arbitrary in one specific way**: the library will need to actually bind it. That's fine and normal, but it means the docs will need to say "pick a port nothing else on your machine is using" — and the library should raise a clear error on `EADDRINUSE` rather than a raw `OSError`.

---

## 3. Findings beyond what you flagged

Ordered by how much they cost the target user (a beginner writing a local script).

### 3.1 HIGH — Manual copy-paste of the redirect URL is the core unsolved problem

**Where:** `client.py:398-465` (`_authorize`)

The flow prints instructions, opens a browser, and then blocks on `input("Paste the redirect URL here: ")`. The user must switch to the browser, select the full address bar contents of a page that failed to load (`ERR_CONNECTION_REFUSED` — nothing is listening on port 8000), copy it, and paste it back.

This is the complication the library set out to abstract away, and it's still fully exposed. It's also fragile: the authorization code is short-lived, and the exception text at `exceptions.py:161` already warns users to "complete it quickly" — which is a workaround for a problem the library could simply not have.

**Fix:** run a one-shot `http.server` on the callback host/port, capture the `code` and `state` from the request, serve a "You can close this tab" page, and shut down. This is ~40 lines and removes the single largest source of friction. Keep the paste flow as an automatic fallback for headless environments (SSH, WSL without browser integration, containers) — that fallback is genuinely needed, it just shouldn't be the default path.

This is the change I'd make first. It is the difference between the library meeting its stated goal and not.

### 3.2 HIGH — Adding a scope silently reuses the old token, then 403s forever

**Where:** `client.py:270-325` (`get_token`)

`get_token()` checks only `expires_at`. It never compares the scopes in the cached token against `self._scopes`. So the moment a user adds a scope to their code, they get a cached token that lacks it, and every request 403s until they figure out on their own to delete `token.json`.

**Verified:**

```
requested scopes: ['esi-wallet.read_character_wallet.v1', 'esi-assets.read_character_assets.v1']
token scopes:     ['esi-wallet.read_character_wallet.v1']   ← stale token reused, no re-auth
```

This is close to a guaranteed encounter — "add a scope" is the second thing anyone does with an ESI library — and the failure mode gives the user nothing to work with.

**Fix:** in `get_token()`, if `set(self._scopes) - set(token.get("scope", []))` is non-empty, discard the cached token and re-authorize. Log at INFO why. This is maybe six lines and eliminates an entire class of support question.

### 3.3 HIGH — 4xx responses are returned silently

**Where:** `client.py:531`

Only `status_code >= 500` is turned into an exception. A `401` (token rejected), `403` (missing scope), `404`, or `420` (error-rate-limited) is handed back to the caller as an ordinary `Response`.

**Verified:** a mocked 403 returns `Response(status_code=403)` with no exception, no log line, no warning.

For a library whose entire selling point is beginner-friendly errors, this is the wrong default: the most instructive failures are exactly the ones that pass through unannotated. The example in `simple_example.py:78-82` even demonstrates the workaround — the user checking `status_code` manually.

**Fix:** raise `AuthenticationError` on 401/403 with scope-specific guidance (403 from ESI almost always means "your token lacks this scope" — point at §3.2 and the applications page). Consider a `raise_for_status: bool = True` constructor flag so advanced users can opt out. 404 is arguably legitimate to pass through; 401/403/420 are not.

### 3.4 HIGH — No `User-Agent` header

**Where:** `client.py:467-545` (`request`)

**Verified:** the outgoing call is `('GET', 'https://esi.evetech.net/latest/characters/1/wallet/', timeout=30)` — no headers at all.

CCP asks that every ESI client send a `User-Agent` identifying the source of the request and contact information, so they can reach you rather than block you. A library that makes it *impossible* to comply without manually threading `headers=` through every call is setting its users up badly, and every SimpleESI user is currently anonymous and indistinguishable from every other.

**Fix:** add a `user_agent: str | None = None` constructor parameter, default it to `simpleesi/{__version__} (+https://github.com/OrthelT/simpleesi)`, and merge it into every request's headers. Document it as *"strongly recommended: put your own contact info here."* Cheap, and it's the kind of thing that's very hard to retrofit once people have shipped scripts.

### 3.5 MEDIUM — `requests` is imported but not declared as a dependency

**Where:** `client.py:33` imports `requests`; `pyproject.toml:28-31` declares only `requests-oauthlib` and `python-dotenv`.

It works today purely because `requests-oauthlib` pulls `requests` in transitively. That's an implicit contract that can break on any upstream change, and it's a genuine packaging bug. Add `requests>=2.25.0` explicitly.

**Related:** `python-dotenv` is declared as a **runtime** dependency but is used only in `examples/simple_example.py` — the library itself never imports it. Every user installs it whether or not they use `.env`. It belongs in an optional extra (`[project.optional-dependencies] examples = ["python-dotenv>=1.0.0"]`) or in the dev group.

### 3.6 MEDIUM — Version number is defined twice, and disagrees

`pyproject.toml:7` says `0.0.1`. `simpleesi/__init__.py:53` says `__version__ = "0.1.0"`.

`pip install simpleesi` will report a different version than `simpleesi.__version__`. Fix by making one authoritative — either `version = {attr = "simpleesi.__version__"}` in the build config, or have `__init__.py` read `importlib.metadata.version("simpleesi")`. This also matters for §3.4, where the version goes into the User-Agent string.

### 3.7 MEDIUM — Constructing a second client breaks the first

**Where:** `client.py:217-268` (`_configure_transport_security`)

The global `OAUTHLIB_INSECURE_TRANSPORT` env var is documented and accepted (per your comment in the last round) — that's a reasonable trade-off, and the docstring warning is appropriately loud. But the **`os.environ.pop()` on the non-localhost branch** (`client.py:268`) is a separate issue that wasn't considered: it doesn't just decline to set the flag, it *actively clears* it, breaking any localhost client already constructed in the same process.

**Verified:**

```
after localhost client:  1
after https client:      None    ← the localhost client is now broken
```

Order-dependent action at a distance. Nothing in the docs suggests constructing two clients is unsafe, and doing so (one local, one deployed; or two characters) is a natural thing to try.

**Fix:** don't `pop()`. The non-localhost branch should validate HTTPS and otherwise leave the environment alone. If you want the flag scoped properly, set it around the OAuth call in a `try/finally` rather than in the constructor.

### 3.8 MEDIUM — A corrupt token file is a dead end

**Where:** `client.py:327-347` (`_load_token`), called from `get_token()` at `:302`

**Verified:** a truncated `token.json` makes `get_token()` raise `TokenStorageError` — every time, forever, until the user manually deletes the file.

The error message does say "Delete the token file and re-authorize" (`exceptions.py:284`), which is good. But the library knows the file is unusable and knows exactly how to recover — it should just do it. A partially-written token is a real scenario (Ctrl-C during `_save_token`, disk full, two processes racing).

**Fix:** in `get_token()`, catch `TokenStorageError` from the *parse* path specifically, log a warning, and fall through to re-authorization. Keep raising on permission/IO errors, where the user genuinely has to intervene.

**Related — `_save_token` is not atomic** (`client.py:349-377`): it opens the real path in `"w"` mode, which truncates before writing. An interrupt between truncate and write leaves a zero-byte or half-written file. Write to a sibling temp file and `os.replace()` — atomic on both POSIX and Windows, and it makes the corruption case above nearly impossible rather than merely recoverable.

### 3.9 MEDIUM — Token expiry has no clock-skew margin

**Where:** `client.py:305` and `client.py:633` — both `expires_at > time.time()`

A token expiring 200 ms from now is treated as valid, handed to the caller, and rejected by ESI. `request()` does have `auto_refresh_url` as a safety net, but `get_token()` and `is_token_valid()` are public API and will hand out doomed tokens.

**Fix:** a 60-second leeway constant — `expires_at > time.time() + TOKEN_EXPIRY_LEEWAY`. One line, removes a whole category of intermittent failure.

### 3.10 MEDIUM — Test coverage has a hole exactly where the network is

35 tests, all passing, and they cover configuration validation and token storage well. But **not one test exercises `request()`, `get()`, `post()`, or `get_character_id()`** — i.e. everything that touches ESI. `NetworkError` is only tested by constructing the exception directly, never by triggering it.

Notably, `responses` is declared as a dev dependency (`pyproject.toml:41`) and **never imported anywhere**. The tool for closing this gap is already installed.

Suggested additions: `request()` builds the right URL; the 5xx path raises; the 4xx path behaves as decided in §3.3; `get_character_id()` decodes a real JWT payload shape (including the base64 padding branch at `client.py:660-663`, which is currently unexercised); refresh-failure→re-authorize fallback (`client.py:317-321`).

### 3.11 LOW — `ruff check .` fails

Three unused imports: `json` and `sys` in `tests/conftest.py:5,7`, `time` in `tests/test_simpleesi.py:6`. `ruff check --fix .` resolves all three.

There is also **no `[tool.ruff]` section** in `pyproject.toml`, so ruff runs on defaults (E/F only) — no import sorting, no pyupgrade, no line-length enforcement. Worth configuring deliberately, and worth wiring into CI: there's currently no `.github/workflows/`, so nothing enforces that tests, ruff, or mypy pass on a push.

### 3.12 LOW — Error descriptions from EVE are shown percent-encoded

**Where:** `client.py:443` — `desc_match.group(1).replace("+", " ")`

This handles `+` but not `%XX`, so the user sees mangled text.

**Verified:**

```
shown to user: The requested scope is invalid%2C unknown%2C or malformed
should be:     The requested scope is invalid, unknown, or malformed
```

**Fix:** `urllib.parse.unquote_plus()`, which handles both. Related, at `client.py:440`: `if "error=" in redirect_url` is a substring test that would false-positive on any URL containing e.g. `&my_error=`. Parse the query string properly with `urlparse`/`parse_qs` instead — you're already importing `urlparse`.

### 3.13 LOW — `ESI_BASE_URL` uses `/latest`, which is now the legacy addressing scheme

**Where:** `client.py:51` — `https://esi.evetech.net/latest`

CCP has moved ESI off path-embedded versions to an `X-Compatibility-Date` header (ISO `YYYY-MM-DD`), with a `compatibility_date` query parameter as the fallback for clients that can't set headers. Versioned routes including `/latest` still work and will "for the foreseeable future" — so **this is not urgent and nothing is broken today.** But **new routes will only support compatibility dates**, so any endpoint added from here on will be unreachable through `/latest`.

Worth planning: make the base URL and compatibility date constructor parameters, defaulting to the unversioned base plus a pinned `X-Compatibility-Date`. Pinning a date is also strictly better for the target user than `/latest`, which silently changes behaviour underneath them.

I'd verify the current recommendation against CCP's docs directly before acting — `developers.eveonline.com` was blocked from this environment, so §3.13 and §3.4 rest on CCP's blog/docs as surfaced through search rather than a direct read.

### 3.14 LOW — Assorted smaller items

| Item | Where | Note |
|---|---|---|
| `generate_env_example()` overwrites without asking | `__init__.py:145-160` | `Path(path).write_text()` clobbers an existing `.env.example` silently. Check existence, or take `overwrite: bool = False`. |
| Placeholder author email | `pyproject.toml:9` | `maintainer@example.com` will ship to PyPI as-is. |
| Deprecated license format | `pyproject.toml:14` | `license = {text = "MIT"}` — modern form is `license = "MIT"` (SPDX). |
| `help.py` docstring names the wrong command | `help.py:1` | Says `python -m simpleesi.help`; the real entry point is `python -m simpleesi`. |
| `get_character_id()` reads the file, not the live token | `client.py:637-681` | Returns `None` if called before `get_token()` has ever run, even with a token in hand. Minor, but surprising. Also worth a docstring note that the JWT signature is **not** verified — fine for reading `sub`, not fine as an auth check. |
| Every request re-reads the token file | `client.py:494` | `request()` → `get_token()` → `_load_token()` hits disk per call, and builds a fresh `OAuth2Session` each time (no connection pooling). Irrelevant for a local script; would matter in a loop over thousands of items. |
| No ESI error-limit awareness | `client.py:467-545` | ESI allows ~100 errors per 60s window; exceeding it 420s **all** endpoints for the rest of the window. The `X-Esi-Error-Limit-Remain` / `-Reset` headers are ignored. Logging a warning when remaining drops low would be a nice touch for a beginner library. |

---

## 4. What's working well

Worth saying explicitly, because these are the parts I'd protect during any refactor:

- **The `llm_prompt` on every exception is genuinely good design.** I haven't seen it elsewhere, it fits the target audience exactly, and the prompts are well-written — specific enough to produce a useful answer rather than generic ("How do I register an application at developers.eveonline.com and get a client_id? Please give me step-by-step instructions"). This is the project's most distinctive idea.
- **CSRF `state` is correctly validated.** I checked the `requests_oauthlib` internals rather than assuming: `authorization_url()` stores the generated state on the session, and `fetch_token(authorization_response=...)` passes it to `parse_request_uri_response()`, which raises on mismatch. This is easy to get wrong and it's right here.
- **Exception construction via classmethods** (`ConfigurationError.missing_client_id()`) keeps the long help text out of the call sites while making each error type discoverable. Good pattern.
- **Validation is thorough and fails early** — every constructor argument is checked, with type errors distinguished from missing-value errors.
- **`py.typed` is shipped and `mypy` is clean**, with the untyped-dependency overrides handled explicitly and a comment explaining why `warn_return_any` is off. That comment is the right call — it stops a future reader from "fixing" it.
- **The last review round was implemented properly.** All 15 items are addressed, and the ones you pushed back on (file permissions, the insecure-transport env var, JWT caching) were handled the way you asked, with the reasoning documented in the docstrings rather than silently dropped.

---

## 5. Suggested order of work

**First — make the goal true.** These are the ones that separate "handles OAuth2" from "abstracts it away."
1. Local callback server, paste flow as fallback (§3.1)
2. Scope-drift detection (§3.2)
3. Raise on 401/403 with scope-aware guidance (§3.3)
4. `User-Agent` header (§3.4)

**Second — documentation, i.e. the two items you flagged.**
5. README rewrite along the structure in §2.1, including the troubleshooting table and the corrected repo URL
6. Reframe the callback URL as an example everywhere, state the matching rule once and prominently (§2.2)

**Third — correctness and packaging.**
7. Declare `requests`; move `python-dotenv` to an extra (§3.5)
8. Single source of truth for the version (§3.6)
9. Stop `pop()`-ing the env var (§3.7)
10. Self-heal on corrupt token; atomic writes (§3.8)
11. Expiry leeway (§3.9)

**Fourth — hygiene.**
12. Tests for `request()`/`get_character_id()` using the already-installed `responses` (§3.10)
13. `ruff --fix`, add `[tool.ruff]`, add a CI workflow (§3.11)
14. `unquote_plus` and proper query parsing (§3.12)
15. Plan the compatibility-date migration (§3.13)

Items 1–4 are the ones that change what the library *is*. Everything below that is worth doing, but none of it is what's standing between the project and its stated goal.

---

## 6. Sources

Consulted for the ESI platform claims in §3.4 and §3.13. Note that `developers.eveonline.com` was blocked by this environment's network egress proxy, so these were read via search result summaries rather than fetched directly — worth confirming against the live docs before acting on §3.13.

- [Best Practices for ESI — EVE Developer Documentation](https://developers.eveonline.com/docs/services/esi/best-practices/)
- [ESI Endpoint Versioning: Important Info and Best Practices](https://developers.eveonline.com/blog/esi-endpoint-versioning-important-info-and-best-practices)
- [Changing versions: /v42/ was getting out of hand](https://developers.eveonline.com/blog/changing-versions-v42-was-getting-out-of-hand)
- [ESI Error Rate Limiting Goes Live On Monday](https://developers.eveonline.com/blog/esi-error-rate-limiting-goes-live-on-monday)
- [ESI Quick Reference For New Developers](https://developers.eveonline.com/blog/esi-quick-reference-for-new-developers)
