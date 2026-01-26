"""
Custom exceptions for SimpleESI with beginner-friendly error messages.

Each exception includes:
- A clear description of what went wrong
- Possible causes
- Steps to fix the issue
- An LLM prompt the user can copy to get additional help
"""

from typing import Optional


class SimpleESIError(Exception):
    """
    Base exception for all SimpleESI errors.

    All SimpleESI exceptions inherit from this class, making it easy to catch
    any library-specific error with a single except clause.

    Attributes:
        message: Human-readable error description.
        llm_prompt: A prompt users can give to an LLM for additional help.
        details: Optional additional context about the error.
    """

    def __init__(
        self,
        message: str,
        llm_prompt: Optional[str] = None,
        details: Optional[str] = None
    ):
        self.message = message
        self.details = details
        self.llm_prompt = llm_prompt or self._default_llm_prompt()
        super().__init__(self._format_message())

    def _default_llm_prompt(self) -> str:
        return (
            f"I'm using the SimpleESI Python library for EVE Online ESI OAuth2 "
            f"and encountered this error: {self.message}"
        )

    def _format_message(self) -> str:
        parts = [self.message]
        if self.details:
            parts.append(f"\nDetails: {self.details}")
        parts.append(f"\n\nNeed help? Copy this prompt to an LLM:\n{self.llm_prompt}")
        return "\n".join(parts)


class ConfigurationError(SimpleESIError):
    """
    Raised when SimpleESI is configured incorrectly.

    This typically happens when:
    - Required parameters (client_id, secret_key, callback) are missing
    - Parameter values are invalid or malformed
    - The callback URL format is incorrect
    """

    @classmethod
    def missing_client_id(cls) -> "ConfigurationError":
        return cls(
            message="Missing client_id parameter.",
            details=(
                "The client_id is required to identify your application to EVE Online's SSO.\n"
                "You can get a client_id by registering your application at:\n"
                "https://developers.eveonline.com/applications"
            ),
            llm_prompt=(
                "I'm using SimpleESI for EVE Online and got 'Missing client_id' error. "
                "How do I register an application at developers.eveonline.com and get "
                "a client_id? Please give me step-by-step instructions."
            )
        )

    @classmethod
    def missing_secret_key(cls) -> "ConfigurationError":
        return cls(
            message="Missing secret_key parameter.",
            details=(
                "The secret_key is required to authenticate your application.\n"
                "You can find your secret_key in your application settings at:\n"
                "https://developers.eveonline.com/applications\n\n"
                "IMPORTANT: Never share your secret_key or commit it to version control."
            ),
            llm_prompt=(
                "I'm using SimpleESI for EVE Online and got 'Missing secret_key' error. "
                "Where do I find my application's secret key on the EVE developers portal? "
                "Also, how should I securely store it in my Python project?"
            )
        )

    @classmethod
    def missing_callback(cls) -> "ConfigurationError":
        return cls(
            message="Missing callback parameter.",
            details=(
                "The callback URL is where EVE Online redirects after authentication.\n"
                "For local development, use: http://localhost:8000/callback\n"
                "This URL must exactly match the callback URL registered in your application at:\n"
                "https://developers.eveonline.com/applications"
            ),
            llm_prompt=(
                "I'm using SimpleESI for EVE Online and got 'Missing callback' error. "
                "What callback URL should I use for local development, and how do I "
                "configure it in my EVE Online developer application?"
            )
        )

    @classmethod
    def invalid_callback_url(cls, url: str, reason: str) -> "ConfigurationError":
        return cls(
            message=f"Invalid callback URL: {url}",
            details=(
                f"Reason: {reason}\n\n"
                "The callback URL must:\n"
                "- Be a valid URL starting with http:// or https://\n"
                "- Match exactly what's registered in your EVE application\n"
                "- For local development: http://localhost:8000/callback is recommended"
            ),
            llm_prompt=(
                f"I'm using SimpleESI and got an invalid callback URL error for '{url}'. "
                f"The reason was: {reason}. How do I fix this? What's a valid callback URL format?"
            )
        )

    @classmethod
    def invalid_scopes(cls, scopes: object) -> "ConfigurationError":
        # Truncate repr if too long
        scopes_repr = repr(scopes)
        if len(scopes_repr) > 100:
            scopes_repr = scopes_repr[:100] + "..."
        return cls(
            message=f"Invalid scopes format: {type(scopes).__name__} (value: {scopes_repr})",
            details=(
                "Scopes must be provided as either:\n"
                "- A single string: 'esi-wallet.read_character_wallet.v1'\n"
                "- A list of strings: ['esi-wallet.read_character_wallet.v1', 'esi-location.read_location.v1']\n\n"
                "Find and edit available scopes for your application at:\n"
                "https://developers.eveonline.com/applications"
            ),
            llm_prompt=(
                "I'm using SimpleESI and got 'Invalid scopes format' error. "
                "How do I properly specify ESI scopes? Can you show me examples of "
                "common scopes and how to format them as a list?"
            )
        )


class AuthenticationError(SimpleESIError):
    """
    Raised when authentication with EVE Online SSO fails.

    This can happen during:
    - Initial authorization (getting the first token)
    - Token refresh
    - API requests with an invalid token
    """

    @classmethod
    def authorization_failed(cls, error: str, error_description: Optional[str] = None) -> "AuthenticationError":
        desc = f": {error_description}" if error_description else ""
        return cls(
            message=f"Authorization failed: {error}{desc}",
            details=(
                "This usually means:\n"
                "- The user denied the authorization request\n"
                "- The authorization code expired (they're only valid for a few seconds)\n"
                "- Your client_id or callback URL doesn't match your EVE application settings\n\n"
                "Try the authorization process again and complete it quickly."
            ),
            llm_prompt=(
                f"I'm using SimpleESI and authorization failed with error '{error}'{desc}. "
                "What are the common causes of EVE Online SSO authorization failures "
                "and how do I troubleshoot them?"
            )
        )

    @classmethod
    def token_refresh_failed(cls, error: str, token_file: str = "token.json") -> "AuthenticationError":
        return cls(
            message=f"Failed to refresh token: {error}",
            details=(
                "Token refresh can fail if:\n"
                "- The refresh token has expired (they last ~30 days)\n"
                "- The user revoked your application's access\n"
                "- Your client_id or secret_key changed\n\n"
                f"Solution: Delete your token file at '{token_file}' (or in the current\n"
                "working directory if you used the default) and re-authorize."
            ),
            llm_prompt=(
                f"I'm using SimpleESI and token refresh failed with: {error}. "
                "How do I handle token refresh failures in EVE Online ESI? "
                "Should I re-authorize or is there another fix?"
            )
        )

    @classmethod
    def invalid_token(cls) -> "AuthenticationError":
        return cls(
            message="The stored token is invalid or corrupted.",
            details=(
                "The token.json file exists but contains invalid data.\n\n"
                "Solution: Delete the token.json file and re-authorize.\n"
                "This will prompt you to log in to EVE Online again."
            ),
            llm_prompt=(
                "I'm using SimpleESI and got 'invalid or corrupted token' error. "
                "How do I properly reset my token storage and re-authorize?"
            )
        )


class NetworkError(SimpleESIError):
    """
    Raised when network communication with EVE Online fails.

    This includes connection timeouts, DNS failures, and server errors.
    """

    @classmethod
    def connection_failed(cls, url: str, error: str) -> "NetworkError":
        return cls(
            message=f"Failed to connect to {url}",
            details=(
                f"Error: {error}\n\n"
                "This could be caused by:\n"
                "- No internet connection\n"
                "- EVE Online servers are down (check https://status.eveonline.com)\n"
                "- Firewall blocking the connection\n"
                "- DNS resolution issues"
            ),
            llm_prompt=(
                f"I'm using SimpleESI and got a network error connecting to {url}: {error}. "
                "How do I diagnose and fix network connectivity issues with EVE Online ESI?"
            )
        )

    @classmethod
    def timeout(cls, operation: str) -> "NetworkError":
        return cls(
            message=f"Request timed out during {operation}",
            details=(
                "The request took too long to complete.\n\n"
                "This could mean:\n"
                "- EVE Online servers are slow or experiencing issues\n"
                "- Your internet connection is unstable\n"
                "- Try again in a few moments"
            ),
            llm_prompt=(
                f"I'm using SimpleESI and got a timeout during {operation}. "
                "What's the recommended timeout handling strategy for EVE ESI requests?"
            )
        )

    @classmethod
    def server_error(cls, status_code: int, response_text: str) -> "NetworkError":
        return cls(
            message=f"EVE Online server returned error {status_code}",
            details=(
                f"Response: {response_text[:500]}\n\n"
                "Server errors (5xx) are usually temporary.\n"
                "Wait a moment and try again. If the problem persists,\n"
                "check https://status.eveonline.com for service status."
            ),
            llm_prompt=(
                f"I'm using SimpleESI and EVE Online returned HTTP {status_code}. "
                "Is this a temporary issue or do I need to change something in my code?"
            )
        )


class TokenStorageError(SimpleESIError):
    """
    Raised when reading or writing token storage fails.

    This includes file permission issues, disk space problems, and JSON parsing errors.
    """

    @classmethod
    def read_failed(cls, path: str, error: str) -> "TokenStorageError":
        return cls(
            message=f"Failed to read token from {path}",
            details=(
                f"Error: {error}\n\n"
                "Possible causes:\n"
                "- File permissions don't allow reading\n"
                "- File is locked by another process\n"
                "- File path doesn't exist\n\n"
                "Try deleting the token file and re-authorizing."
            ),
            llm_prompt=(
                f"I'm using SimpleESI and can't read the token file at {path}: {error}. "
                "How do I fix file permission issues or reset my token storage?"
            )
        )

    @classmethod
    def write_failed(cls, path: str, error: str) -> "TokenStorageError":
        return cls(
            message=f"Failed to save token to {path}",
            details=(
                f"Error: {error}\n\n"
                "Possible causes:\n"
                "- No write permission to the directory\n"
                "- Disk is full\n"
                "- Path contains invalid characters"
            ),
            llm_prompt=(
                f"I'm using SimpleESI and can't save the token to {path}: {error}. "
                "How do I fix file write permission issues in Python?"
            )
        )

    @classmethod
    def parse_failed(cls, path: str, error: str) -> "TokenStorageError":
        return cls(
            message=f"Failed to parse token file {path}",
            details=(
                f"JSON parsing error: {error}\n\n"
                "The token file exists but contains invalid JSON.\n"
                "Solution: Delete the token file and re-authorize."
            ),
            llm_prompt=(
                f"I'm using SimpleESI and the token file has invalid JSON: {error}. "
                "Should I just delete the token.json file and start over?"
            )
        )


class UserCancelledError(SimpleESIError):
    """
    Raised when the user cancels the authorization process.

    This is not an error per se, but indicates the user chose not to complete
    authorization. The application should handle this gracefully.
    """

    def __init__(self):
        super().__init__(
            message="Authorization was cancelled by the user.",
            details=(
                "The user did not complete the EVE Online login process.\n"
                "This is normal if the user closed the browser or clicked 'Deny'."
            ),
            llm_prompt=(
                "I'm using SimpleESI and the user cancelled authorization. "
                "How should I handle this in my application? Should I retry or show a message?"
            )
        )
