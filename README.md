# SimpleESI

A simple EVE Online ESI OAuth2 client for Python. This library makes it easy to authenticate with the EVE Online ESI API using OAuth2.

## Features

- Simple OAuth2 authentication flow for EVE Online ESI
- Automatic token refreshing
- Token storage and retrieval
- Support for multiple scopes

## Installation

Install from PyPI:

```bash
pip install simpleesi
```

Or install from source:

```bash
git clone https://github.com/simpleesi/simpleesi.git
cd simpleesi
pip install -e .
```

## Usage

### Basic Usage

```python
from simpleesi import get_token

# Get a token for a specific scope
token = get_token('esi-wallet.read_character_wallet.v1')

# Get a token for multiple scopes
token = get_token([
    'esi-wallet.read_character_wallet.v1',
    'esi-assets.read_character_assets.v1'
])

# Use the token
access_token = token['access_token']
```

### Environment Configuration

Create a `.env` file in your project root with your EVE Online ESI credentials:

```
CLIENT_ID=your_client_id_here
SECRET_KEY=your_secret_key_here
```

You can obtain these credentials by registering an application at the [EVE Developers Portal](https://developers.eveonline.com/).

### Example

See the examples directory for a complete example:

```python
#!/usr/bin/env python3
from simpleesi import get_token

# Get a token
token = get_token('esi-wallet.read_character_wallet.v1')

# Print the token details
print("Access token:", token['access_token'])
print("Token type:", token['token_type'])
print("Refresh token:", token['refresh_token'])
print("Expires at:", token['expires_at'])
```

## How It Works

1. The first time you call `get_token()`, it will:
   - Open a browser to the EVE Online login page
   - Ask you to authorize the requested scopes
   - Redirect you to a callback URL
   - Ask you to paste the redirect URL in the console
   - Store the token in a file called `token.json`

2. On subsequent calls to `get_token()`, it will:
   - Load the token from `token.json`
   - Check if the token is expired
   - Refresh the token if necessary
   - Return the token

## License

This project is licensed under the MIT License - see the LICENSE.txt file for details.