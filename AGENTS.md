# AGENTS.md

This file provides guidance to Claude Code, ChatGPT, Gemini and other LLM assistants when working with code in this repository.

## Project Overview

SimpleESI is a beginner-friendly EVE Online ESI OAuth2 client library for Python. It handles the complete OAuth2 flow for EVE Online's ESI API including browser-based authorization, token storage/refresh, and authenticated API requests.

## Development Commands

```bash
# Install dependencies
uv sync

# Run tests
uv run pytest

# Run single test file or specific test
uv run pytest tests/test_simpleesi.py
uv run pytest tests/test_simpleesi.py::TestSimpleESIInit::test_init_with_valid_config

# Lint and format
uv run ruff check .
uv run ruff format .

# Type checking
uv run mypy simpleesi
```

## Architecture

The library has a minimal structure:

- `simpleesi/client.py` - Contains the `SimpleESI` class which is the main public API. Handles OAuth2 flow using `requests_oauthlib`, token storage to JSON file, automatic token refresh, and authenticated ESI requests.

- `simpleesi/exceptions.py` - Custom exception hierarchy. All exceptions inherit from `SimpleESIError` and include an `llm_prompt` attribute designed for users to copy to an LLM for troubleshooting help.

- `simpleesi/help.py` - Built-in help module. Run `python -m simpleesi` to show quick start guide.

- `simpleesi/examples/` - Bundled example code accessible via `simpleesi.print_example()`.

### OAuth2 Flow

1. `get_token()` - Main entry point. Checks for cached token, refreshes if expired, or initiates browser-based authorization
2. `_authorize()` - Opens browser to EVE SSO, user pastes redirect URL containing auth code
3. Token stored as JSON in configurable file (default: `token.json`)

### Key Constants (in client.py)

- `AUTHORIZATION_URL`, `TOKEN_URL`, `REVOKE_URL` - EVE Online SSO endpoints
- `ESI_BASE_URL` - ESI API base URL (`https://esi.evetech.net/latest`)

### Security Notes

- Localhost callbacks allow HTTP (sets `OAUTHLIB_INSECURE_TRANSPORT=1`)
- Non-localhost callbacks require HTTPS
- JWT access tokens are decoded to extract character ID without API calls

## Testing

Tests use pytest with fixtures defined in `tests/conftest.py`. Key fixtures:
- `esi_config` - Valid configuration dict
- `valid_token` / `expired_token` - Token fixtures
- `mock_webbrowser` / `mock_input` - Prevent browser opening and stdin prompts
