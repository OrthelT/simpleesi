"""
SimpleESI - A beginner-friendly EVE Online ESI OAuth2 client.

This module provides the SimpleESI class, the main interface for authenticating
with EVE Online's SSO and making authenticated API requests.

Example:
    from simpleesi import SimpleESI

    esi = SimpleESI(
        client_id="your_client_id",
        secret_key="your_secret_key",
        callback="http://localhost:8000/callback",
        scopes=["esi-wallet.read_character_wallet.v1"]
    )

    token = esi.get_token()
    response = esi.request("GET", "/characters/{character_id}/wallet/")
"""

import json
import logging
import os
import re
import time
import webbrowser
from pathlib import Path
from typing import Any, Optional, Union
from urllib.parse import urlparse

from requests_oauthlib import OAuth2Session
from oauthlib.oauth2.rfc6749.errors import OAuth2Error
import requests

from .exceptions import (
    AuthenticationError,
    ConfigurationError,
    NetworkError,
    SimpleESIError,
    TokenStorageError,
    UserCancelledError,
)

# Configure logging - users can adjust the level as needed
logger = logging.getLogger("simpleesi")

# EVE Online SSO endpoints
AUTHORIZATION_URL = "https://login.eveonline.com/v2/oauth/authorize"
TOKEN_URL = "https://login.eveonline.com/v2/oauth/token"
REVOKE_URL = "https://login.eveonline.com/v2/oauth/revoke"
ESI_BASE_URL = "https://esi.evetech.net/latest"

# Default token file location
DEFAULT_TOKEN_FILE = "token.json"

# Timeout for HTTP requests (seconds)
REQUEST_TIMEOUT = 30


class SimpleESI:
    """
    A beginner-friendly client for EVE Online ESI OAuth2 authentication.

    Handles OAuth2 authorization, token storage/refresh, and authenticated API requests.

    Example:
        >>> esi = SimpleESI(
        ...     client_id="abc123",
        ...     secret_key="secret",
        ...     callback="http://localhost:8000/callback",
        ...     scopes="esi-wallet.read_character_wallet.v1"
        ... )
        >>> token = esi.get_token()
        >>> response = esi.get(f"/characters/{esi.get_character_id()}/wallet/")

    Security Note:
        Never hardcode credentials in source code. Use environment variables.

    For help: Run ``python -m simpleesi`` or ``simpleesi.print_example()``
    """

    def __init__(
        self,
        client_id: str,
        secret_key: str,
        callback: str,
        scopes: Union[str, list[str]],
        token_file: Union[str, Path] = DEFAULT_TOKEN_FILE,
    ):
        """
        Initialize a SimpleESI client.

        Args:
            client_id: Your EVE application's client ID from
                https://developers.eveonline.com/applications
            secret_key: Your EVE application's secret key.
            callback: The OAuth callback URL (must match your EVE application).
                For local development: http://localhost:8000/callback
            scopes: ESI scope(s) as a string or list of strings.
                Find and edit scopes at: https://developers.eveonline.com/applications
            token_file: Path to store the OAuth token. Defaults to "token.json".

        Raises:
            ConfigurationError: If required parameters are missing or invalid.
        """
        # Validate and store configuration
        self._client_id = self._validate_client_id(client_id)
        self._secret_key = self._validate_secret_key(secret_key)
        self._callback = self._validate_callback(callback)
        self._scopes = self._validate_scopes(scopes)
        self._token_file = Path(token_file)

        # Configure transport security based on callback URL
        self._configure_transport_security()

        logger.debug(
            f"SimpleESI initialized with client_id={self._client_id[:8]}..., "
            f"callback={self._callback}, scopes={self._scopes}"
        )

    def _validate_client_id(self, client_id: Any) -> str:
        """Validate the client_id parameter."""
        if not client_id:
            raise ConfigurationError.missing_client_id()
        if not isinstance(client_id, str):
            raise ConfigurationError(
                message=f"client_id must be a string, got {type(client_id).__name__}",
                llm_prompt=(
                    "I'm using SimpleESI and got an error that client_id must be a string. "
                    "What format should the EVE Online client_id be in?"
                )
            )
        stripped = client_id.strip()
        if not stripped:
            raise ConfigurationError.missing_client_id()
        return stripped

    def _validate_secret_key(self, secret_key: Any) -> str:
        """Validate the secret_key parameter."""
        if not secret_key:
            raise ConfigurationError.missing_secret_key()
        if not isinstance(secret_key, str):
            raise ConfigurationError(
                message=f"secret_key must be a string, got {type(secret_key).__name__}",
                llm_prompt=(
                    "I'm using SimpleESI and got an error that secret_key must be a string. "
                    "What format should the EVE Online secret_key be in?"
                )
            )
        stripped = secret_key.strip()
        if not stripped:
            raise ConfigurationError.missing_secret_key()
        return stripped

    def _validate_callback(self, callback: Any) -> str:
        """Validate the callback URL parameter."""
        if not callback:
            raise ConfigurationError.missing_callback()
        if not isinstance(callback, str):
            raise ConfigurationError.invalid_callback_url(
                str(callback), "callback must be a string"
            )

        callback = callback.strip()

        # Parse and validate URL structure
        try:
            parsed = urlparse(callback)
        except Exception as e:
            raise ConfigurationError.invalid_callback_url(callback, str(e))

        if not parsed.scheme:
            raise ConfigurationError.invalid_callback_url(
                callback, "Missing URL scheme (http:// or https://)"
            )

        if parsed.scheme not in ("http", "https"):
            raise ConfigurationError.invalid_callback_url(
                callback, f"URL scheme must be http or https, got {parsed.scheme}"
            )

        if not parsed.netloc:
            raise ConfigurationError.invalid_callback_url(
                callback, "Missing host in URL"
            )

        return callback

    def _validate_scopes(self, scopes: Any) -> list[str]:
        """Validate and normalize the scopes parameter."""
        if scopes is None:
            raise ConfigurationError.invalid_scopes(scopes)

        # Convert string to list
        if isinstance(scopes, str):
            scopes = [s.strip() for s in scopes.split() if s.strip()]
            if not scopes:
                raise ConfigurationError.invalid_scopes("")

        if not isinstance(scopes, list):
            raise ConfigurationError.invalid_scopes(scopes)

        # Validate each scope
        validated_scopes = []
        for scope in scopes:
            if not isinstance(scope, str):
                raise ConfigurationError.invalid_scopes(scopes)
            scope = scope.strip()
            if scope:
                validated_scopes.append(scope)

        if not validated_scopes:
            raise ConfigurationError.invalid_scopes(scopes)

        return validated_scopes

    def _configure_transport_security(self) -> None:
        """
        Configure OAuth transport security based on the callback URL.

        For localhost callbacks, we allow insecure transport (HTTP) since
        setting up HTTPS for local development adds significant complexity.
        For non-localhost URLs, HTTPS is required.

        Warning:
            For localhost callbacks, this method sets the environment variable
            ``OAUTHLIB_INSECURE_TRANSPORT=1`` globally, which affects ALL OAuth
            sessions in the process. This is intentional to simplify development,
            but you should **never use localhost callbacks in production**.

            For production deployments, always use HTTPS callback URLs.

        Security note:
            This is a reasonable trade-off for development simplicity.
            The OAuth flow uses the authorization code grant, and the code
            is only valid for a short time. For localhost, the risk of
            interception is minimal since traffic doesn't leave the machine.
        """
        parsed = urlparse(self._callback)
        host = parsed.hostname or ""

        # Check if this is a localhost URL
        is_localhost = host in ("localhost", "127.0.0.1", "::1") or host.startswith("127.")

        if is_localhost:
            # Allow HTTP for localhost development
            os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
            logger.debug("Allowing insecure transport for localhost callback")
        else:
            # Require HTTPS for non-localhost
            if parsed.scheme != "https":
                raise ConfigurationError(
                    message="Non-localhost callback URLs must use HTTPS",
                    details=(
                        f"Your callback URL ({self._callback}) is not localhost "
                        "and does not use HTTPS.\n\n"
                        "For security, non-localhost callbacks must use HTTPS.\n"
                        "Either:\n"
                        "1. Use a localhost callback for development\n"
                        "2. Set up HTTPS for your callback server"
                    ),
                    llm_prompt=(
                        "I'm using SimpleESI with a non-localhost callback URL that "
                        "doesn't use HTTPS. How do I set up HTTPS for my OAuth callback?"
                    )
                )
            # Ensure insecure transport is disabled
            os.environ.pop("OAUTHLIB_INSECURE_TRANSPORT", None)

    def get_token(self) -> dict:
        """
        Get a valid OAuth token, refreshing or re-authorizing as needed.

        This is the main method you'll use to get an access token. It handles:
        1. Loading an existing token from storage
        2. Refreshing the token if it's expired
        3. Initiating a new authorization flow if no valid token exists

        Returns:
            A dictionary containing the OAuth token with keys:
            - access_token: The token to use for API requests
            - refresh_token: Token used to get a new access_token when it expires
            - expires_at: Unix timestamp when the access_token expires
            - token_type: Usually "Bearer"

        Raises:
            AuthenticationError: If authentication fails.
            NetworkError: If there's a network connectivity issue.
            TokenStorageError: If there's a problem reading/writing the token file.
            UserCancelledError: If the user cancels the authorization process.

        Example:
            >>> esi = SimpleESI(client_id="...", secret_key="...", callback="...", scopes=["..."])
            >>> token = esi.get_token()
            >>> print(f"Token expires at: {token['expires_at']}")
        """
        logger.info(f"Getting token for scopes: {self._scopes}")

        # Try to load existing token
        token = self._load_token()

        if token:
            # Check if token is expired
            expires_at = token.get("expires_at", 0)
            if expires_at > time.time():
                logger.info("Using existing valid token")
                return token

            # Token is expired, try to refresh
            logger.info("Token expired, attempting refresh...")
            try:
                token = self._refresh_token(token)
                self._save_token(token)
                logger.info("Token refreshed successfully")
                return token
            except AuthenticationError:
                # Refresh failed, need to re-authorize
                logger.warning("Token refresh failed, initiating new authorization")
                pass

        # No valid token, need to authorize
        logger.info("No valid token found, initiating authorization flow")
        token = self._authorize()
        self._save_token(token)
        return token

    def _load_token(self) -> Optional[dict]:
        """Load the OAuth token from storage."""
        if not self._token_file.exists():
            logger.debug(f"Token file {self._token_file} does not exist")
            return None

        try:
            with open(self._token_file, "r") as f:
                token = json.load(f)
                logger.debug("Token loaded from file")
                return token
        except FileNotFoundError:
            # Handle race condition: file was deleted between exists() check and open()
            logger.debug(f"Token file {self._token_file} was deleted before reading")
            return None
        except json.JSONDecodeError as e:
            raise TokenStorageError.parse_failed(str(self._token_file), str(e))
        except PermissionError as e:
            raise TokenStorageError.read_failed(str(self._token_file), str(e))
        except OSError as e:
            raise TokenStorageError.read_failed(str(self._token_file), str(e))

    def _save_token(self, token: dict) -> None:
        """
        Save the OAuth token to storage.

        Security Note:
            By default, token.json is saved with standard file permissions to support
            automated workflows (e.g., cron jobs running under different users).
            Tokens should only be saved to secure environments.

            If you're on a shared computer and want restrictive permissions, add this
            after creating your SimpleESI instance::

                import os
                import stat
                # After esi.get_token() saves the file:
                try:
                    os.chmod(esi.token_file, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
                except OSError:
                    pass  # May fail on some filesystems (e.g., Windows, network drives)
        """
        try:
            with open(self._token_file, "w") as f:
                json.dump(token, f, indent=2)
                logger.debug(f"Token saved to {self._token_file}")
        except PermissionError as e:
            raise TokenStorageError.write_failed(str(self._token_file), str(e))
        except OSError as e:
            raise TokenStorageError.write_failed(str(self._token_file), str(e))

    def _refresh_token(self, token: dict) -> dict:
        """Refresh an expired OAuth token."""
        try:
            oauth = OAuth2Session(self._client_id, token=token)
            new_token = oauth.refresh_token(
                TOKEN_URL,
                client_id=self._client_id,
                client_secret=self._secret_key,
                timeout=REQUEST_TIMEOUT,
            )
            return new_token
        except OAuth2Error as e:
            raise AuthenticationError.token_refresh_failed(str(e), str(self._token_file))
        except requests.exceptions.ConnectionError as e:
            raise NetworkError.connection_failed(TOKEN_URL, str(e))
        except requests.exceptions.Timeout:
            raise NetworkError.timeout("token refresh")
        except requests.exceptions.RequestException as e:
            raise NetworkError.connection_failed(TOKEN_URL, str(e))

    def _authorize(self) -> dict:
        """
        Initiate the OAuth authorization flow.

        Opens the user's browser to the EVE Online login page,
        then waits for them to paste the redirect URL.
        """
        oauth = OAuth2Session(
            self._client_id,
            redirect_uri=self._callback,
            scope=self._scopes,
        )

        # Generate authorization URL
        authorization_url, state = oauth.authorization_url(AUTHORIZATION_URL)

        # Instructions for the user
        print("\n" + "=" * 60)
        print("EVE ONLINE AUTHORIZATION REQUIRED")
        print("=" * 60)
        print("\nYour browser will open to the EVE Online login page.")
        print("Please log in and authorize the application.")
        print(f"\nScopes requested: {', '.join(self._scopes)}")
        print("\nAfter authorizing, you'll be redirected to a URL.")
        print("Copy the ENTIRE URL from your browser's address bar")
        print("and paste it below.")
        print("=" * 60 + "\n")

        # Open browser
        logger.debug(f"Opening browser to: {authorization_url}")
        webbrowser.open(authorization_url)

        # Get the redirect URL from user
        try:
            redirect_url = input("Paste the redirect URL here: ").strip()
        except (KeyboardInterrupt, EOFError):
            raise UserCancelledError()

        if not redirect_url:
            raise UserCancelledError()

        # Check for error in redirect URL
        if "error=" in redirect_url:
            # Parse error from URL
            error_match = re.search(r"error=([^&]+)", redirect_url)
            desc_match = re.search(r"error_description=([^&]+)", redirect_url)
            error = error_match.group(1) if error_match else "unknown"
            description = desc_match.group(1).replace("+", " ") if desc_match else None
            raise AuthenticationError.authorization_failed(error, description)

        # Exchange code for token
        try:
            token = oauth.fetch_token(
                TOKEN_URL,
                authorization_response=redirect_url,
                client_secret=self._secret_key,
                timeout=REQUEST_TIMEOUT,
            )
            logger.info("Authorization successful")
            return token
        except OAuth2Error as e:
            raise AuthenticationError.authorization_failed(e.error, e.description)
        except requests.exceptions.ConnectionError as e:
            raise NetworkError.connection_failed(TOKEN_URL, str(e))
        except requests.exceptions.Timeout:
            raise NetworkError.timeout("token exchange")
        except requests.exceptions.RequestException as e:
            raise NetworkError.connection_failed(TOKEN_URL, str(e))

    def request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> requests.Response:
        """
        Make an authenticated request to the ESI API.

        This method automatically handles token refresh if the token has expired.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE).
            endpoint: ESI API endpoint path, e.g., "/characters/{character_id}/wallet/".
                Can include path parameters that will be substituted.
            **kwargs: Additional arguments passed to requests:
                - params: Query parameters
                - json: JSON body data
                - headers: Additional headers
                - timeout: Request timeout (default: 30 seconds)

        Returns:
            The requests.Response object from the API call.

        Raises:
            AuthenticationError: If authentication fails.
            NetworkError: If there's a network connectivity issue.

        Example:
            >>> esi = SimpleESI(...)
            >>> token = esi.get_token()
            >>> # Get character wallet balance
            >>> response = esi.request("GET", "/characters/12345/wallet/")
            >>> print(response.json())
        """
        # Ensure we have a valid token
        token = self.get_token()

        # Build full URL
        if endpoint.startswith("http"):
            url = endpoint
        else:
            url = ESI_BASE_URL + endpoint

        # Set default timeout if not provided
        if "timeout" not in kwargs:
            kwargs["timeout"] = REQUEST_TIMEOUT

        # Create authenticated session
        oauth = OAuth2Session(
            self._client_id,
            token=token,
            auto_refresh_url=TOKEN_URL,
            auto_refresh_kwargs={
                "client_id": self._client_id,
                "client_secret": self._secret_key,
            },
            token_updater=self._save_token,
        )

        try:
            response = oauth.request(method, url, **kwargs)

            # Check for server errors
            if response.status_code >= 500:
                raise NetworkError.server_error(response.status_code, response.text)

            return response

        except OAuth2Error as e:
            raise AuthenticationError.authorization_failed(e.error, e.description)
        except requests.exceptions.ConnectionError as e:
            raise NetworkError.connection_failed(url, str(e))
        except requests.exceptions.Timeout:
            raise NetworkError.timeout(f"{method} {endpoint}")
        except requests.exceptions.RequestException as e:
            raise NetworkError.connection_failed(url, str(e))

    def get(self, endpoint: str, **kwargs: Any) -> requests.Response:
        """
        Make an authenticated GET request to the ESI API.

        Convenience method equivalent to request("GET", endpoint, **kwargs).

        Args:
            endpoint: ESI API endpoint path.
            **kwargs: Additional request arguments.

        Returns:
            The requests.Response object.

        Example:
            >>> response = esi.get("/characters/12345/wallet/")
            >>> balance = response.json()
        """
        return self.request("GET", endpoint, **kwargs)

    def post(self, endpoint: str, **kwargs: Any) -> requests.Response:
        """
        Make an authenticated POST request to the ESI API.

        Convenience method equivalent to request("POST", endpoint, **kwargs).

        Args:
            endpoint: ESI API endpoint path.
            **kwargs: Additional request arguments.

        Returns:
            The requests.Response object.

        Example:
            >>> response = esi.post("/characters/12345/mail/", json=mail_data)
        """
        return self.request("POST", endpoint, **kwargs)

    def delete_token(self) -> bool:
        """
        Delete the stored OAuth token.

        Use this when you want to force re-authorization on the next get_token() call,
        or when the user logs out.

        Returns:
            True if a token was deleted, False otherwise.

        Note:
            Returns False in two cases:
            - No token file existed
            - Token file exists but deletion failed (e.g., permission error)

            Check the logs at DEBUG level for details on deletion failures.

        Example:
            >>> esi.delete_token()
            >>> # Next get_token() will require browser authorization
            >>> token = esi.get_token()
        """
        if self._token_file.exists():
            try:
                self._token_file.unlink()
                logger.info(f"Token file {self._token_file} deleted")
                return True
            except OSError as e:
                logger.warning(f"Failed to delete token file: {e}")
                return False
        return False

    def is_token_valid(self) -> bool:
        """
        Check if a valid (non-expired) token exists.

        This does NOT make any network requests - it only checks the stored token.

        Returns:
            True if a valid token exists, False otherwise.

        Example:
            >>> if not esi.is_token_valid():
            ...     print("You need to log in")
            ...     token = esi.get_token()
        """
        try:
            token = self._load_token()
            if token is None:
                return False
            expires_at = token.get("expires_at", 0)
            return expires_at > time.time()
        except SimpleESIError:
            return False

    def get_character_id(self) -> Optional[int]:
        """
        Get the character ID from the current token.

        The character ID is embedded in the JWT access token. This method
        decodes the token to extract it without making any API calls.

        Returns:
            The character ID as an integer, or None if no valid token exists.

        Example:
            >>> token = esi.get_token()
            >>> char_id = esi.get_character_id()
            >>> print(f"Logged in as character {char_id}")
        """
        token = self._load_token()
        if not token:
            return None

        access_token = token.get("access_token", "")
        if not access_token:
            return None

        try:
            # JWT has three parts separated by dots
            parts = access_token.split(".")
            if len(parts) != 3:
                return None

            # Decode the payload (second part)
            import base64

            # Add padding if needed
            payload = parts[1]
            padding = 4 - len(payload) % 4
            if padding != 4:
                payload += "=" * padding

            decoded = base64.urlsafe_b64decode(payload)
            data = json.loads(decoded)

            # Character ID is in the 'sub' field as "CHARACTER:EVE:<id>"
            sub = data.get("sub", "")
            if sub.startswith("CHARACTER:EVE:"):
                return int(sub.split(":")[-1])

            return None
        except Exception as e:
            logger.debug("Failed to extract character ID from token: %s", e, exc_info=True)
            return None

    @property
    def scopes(self) -> list[str]:
        """The ESI scopes configured for this client."""
        return self._scopes.copy()

    @property
    def callback(self) -> str:
        """The callback URL configured for this client."""
        return self._callback

    @property
    def token_file(self) -> Path:
        """The path to the token storage file."""
        return self._token_file

    def __repr__(self) -> str:
        return (
            f"SimpleESI(client_id='{self._client_id[:8]}...', "
            f"callback='{self._callback}', "
            f"scopes={self._scopes})"
        )
