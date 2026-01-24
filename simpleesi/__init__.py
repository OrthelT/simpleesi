"""
SimpleESI - A beginner-friendly EVE Online ESI OAuth2 client.

SimpleESI makes it easy to authenticate with EVE Online's ESI API and make
authenticated requests. It handles all the OAuth2 complexity for you.

Quick Start:
    >>> from simpleesi import SimpleESI
    >>>
    >>> # Initialize with your EVE application credentials
    >>> esi = SimpleESI(
    ...     client_id="your_client_id",
    ...     secret_key="your_secret_key",
    ...     callback="http://localhost:8000/callback",
    ...     scopes=["esi-wallet.read_character_wallet.v1"]
    ... )
    >>>
    >>> # Get an OAuth token (opens browser for authorization if needed)
    >>> token = esi.get_token()
    >>>
    >>> # Make authenticated API requests
    >>> response = esi.get("/characters/12345/wallet/")
    >>> print(response.json())

Getting Your Credentials:
    1. Go to https://developers.eveonline.com/applications
    2. Create a new application
    3. Set the callback URL to http://localhost:8000/callback (for development)
    4. Select the scopes your application needs
    5. Copy the client_id and secret_key

For more information, see:
    - GitHub: https://github.com/simpleesi/simpleesi
    - EVE Developers: https://developers.eveonline.com
"""

__version__ = "0.1.0"

from .client import SimpleESI
from .exceptions import (
    SimpleESIError,
    ConfigurationError,
    AuthenticationError,
    NetworkError,
    TokenStorageError,
    UserCancelledError,
)

__all__ = [
    "SimpleESI",
    "SimpleESIError",
    "ConfigurationError",
    "AuthenticationError",
    "NetworkError",
    "TokenStorageError",
    "UserCancelledError",
]
