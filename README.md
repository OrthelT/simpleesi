# SimpleESI

A beginner-friendly EVE Online ESI OAuth2 client for Python. This library handles all the OAuth2 complexity so you can focus on building your EVE Online application.

## Features

- **Simple API**: Just create a client and call `get_token()`
- **Automatic token management**: Handles token storage, refresh, and expiration
- **Helpful error messages**: Clear explanations with LLM-friendly prompts for troubleshooting
- **Secure by default**: HTTPS required for non-localhost callbacks
- **Type hints**: Full type annotations for IDE support
- **Built-in help**: Examples and documentation included in the package

## Installation

### Using UV (recommended)

```bash
uv add simpleesi
```

### Using pip

```bash
pip install simpleesi
```

### From source

```bash
git clone https://github.com/simpleesi/simpleesi.git
cd simpleesi
uv sync  # or: pip install -e .
```

## Getting Help

SimpleESI includes built-in help and examples. No need to search online!

### Command Line

```bash
# Show quick start guide and available methods
python -m simpleesi
```

### In Python

```python
import simpleesi

# List available examples
simpleesi.list_examples()        # ['simple_example.py']

# Print example code to console
simpleesi.print_example()

# Get example as string (useful for saving to a file)
code = simpleesi.get_example()

# View detailed API documentation
from simpleesi import SimpleESI
help(SimpleESI)
```

## Quick Start

### 1. Register Your Application

1. Go to [EVE Developers Portal](https://developers.eveonline.com/applications)
2. Create a new application
3. Set the callback URL to `http://localhost:8000/callback`
4. Select the scopes your application needs
5. Copy your **Client ID** and **Secret Key**

### 2. Use SimpleESI

```python
from simpleesi import SimpleESI

# Create a client with your credentials
esi = SimpleESI(
    client_id="your_client_id",
    secret_key="your_secret_key",
    callback="http://localhost:8000/callback",
    scopes=["esi-wallet.read_character_wallet.v1"]
)

# Get an OAuth token (opens browser for authorization if needed)
token = esi.get_token()

# Make authenticated API requests
response = esi.get("/characters/12345/wallet/")
print(response.json())
```

### 3. Multiple Scopes

```python
esi = SimpleESI(
    client_id="your_client_id",
    secret_key="your_secret_key",
    callback="http://localhost:8000/callback",
    scopes=[
        "esi-wallet.read_character_wallet.v1",
        "esi-assets.read_character_assets.v1",
        "esi-location.read_location.v1"
    ]
)
```

## Security Best Practices

**Never hardcode your credentials!** Use environment variables:

```python
import os
from simpleesi import SimpleESI

esi = SimpleESI(
    client_id=os.environ["EVE_CLIENT_ID"],
    secret_key=os.environ["EVE_SECRET_KEY"],
    callback="http://localhost:8000/callback",
    scopes=["esi-wallet.read_character_wallet.v1"]
)
```

Add to your `.gitignore`:
```
token.json
.env
```

## API Reference

### SimpleESI Class

```python
SimpleESI(
    client_id: str,      # Your EVE application client ID
    secret_key: str,     # Your EVE application secret key
    callback: str,       # OAuth callback URL
    scopes: str | list,  # Required ESI scopes
    token_file: str = "token.json"  # Where to store the token
)
```

### Methods

| Method | Description |
|--------|-------------|
| `get_token()` | Get a valid OAuth token, refreshing or authorizing as needed |
| `request(method, endpoint, **kwargs)` | Make an authenticated API request |
| `get(endpoint, **kwargs)` | Convenience method for GET requests |
| `post(endpoint, **kwargs)` | Convenience method for POST requests |
| `is_token_valid()` | Check if a valid (non-expired) token exists |
| `delete_token()` | Delete the stored token |
| `get_character_id()` | Extract character ID from the token |

### Properties

| Property | Description |
|----------|-------------|
| `scopes` | List of configured ESI scopes |
| `callback` | The callback URL |
| `token_file` | Path to token storage file |

## Error Handling

SimpleESI provides clear, actionable error messages:

```python
from simpleesi import SimpleESI, ConfigurationError, AuthenticationError

try:
    esi = SimpleESI(
        client_id="",  # Missing!
        secret_key="your_secret",
        callback="http://localhost:8000/callback",
        scopes=["esi-wallet.read_character_wallet.v1"]
    )
except ConfigurationError as e:
    print(e)
    # Output includes:
    # - What went wrong
    # - How to fix it
    # - A prompt you can copy to an LLM for help
```

### Exception Types

| Exception | When It's Raised |
|-----------|-----------------|
| `ConfigurationError` | Invalid or missing configuration |
| `AuthenticationError` | OAuth authentication failures |
| `NetworkError` | Network connectivity issues |
| `TokenStorageError` | Problems reading/writing token file |
| `UserCancelledError` | User cancelled authorization |

All exceptions include:
- Clear error message
- Detailed explanation
- LLM prompt for getting help

## How It Works

1. **First run**: Opens your browser to EVE Online login, you authorize the app, paste the redirect URL
2. **Subsequent runs**: Loads the stored token, refreshes if expired
3. **Token storage**: Saved to `token.json` (customizable)

## Development

### Setup

```bash
git clone https://github.com/simpleesi/simpleesi.git
cd simpleesi
uv sync
```

### Run Tests

```bash
uv run pytest
```

### Run Linter

```bash
uv run ruff check .
uv run ruff format .
```

### Type Checking

```bash
uv run mypy simpleesi
```

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

MIT License - see [LICENSE.txt](LICENSE.txt) for details.

## Links

- [EVE Developers Portal](https://developers.eveonline.com)
- [ESI Documentation](https://esi.evetech.net/ui/)
- [GitHub Repository](https://github.com/simpleesi/simpleesi)
- [Issue Tracker](https://github.com/simpleesi/simpleesi/issues)
