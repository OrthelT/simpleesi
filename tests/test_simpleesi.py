"""
Tests for the SimpleESI class.
"""

import json
import time
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from simpleesi import (
    SimpleESI,
    SimpleESIError,
    ConfigurationError,
    AuthenticationError,
    NetworkError,
    TokenStorageError,
    UserCancelledError,
)


class TestSimpleESIInit:
    """Tests for SimpleESI initialization and configuration validation."""

    def test_init_with_valid_config(self, esi_config: dict[str, Any]) -> None:
        """Test successful initialization with valid configuration."""
        esi = SimpleESI(**esi_config)
        assert esi.callback == esi_config["callback"]
        assert esi.scopes == esi_config["scopes"]

    def test_init_missing_client_id(self, esi_config: dict[str, Any]) -> None:
        """Test that missing client_id raises ConfigurationError."""
        esi_config["client_id"] = ""
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "client_id" in str(exc_info.value).lower()

    def test_init_missing_secret_key(self, esi_config: dict[str, Any]) -> None:
        """Test that missing secret_key raises ConfigurationError."""
        esi_config["secret_key"] = ""
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "secret_key" in str(exc_info.value).lower()

    def test_init_missing_callback(self, esi_config: dict[str, Any]) -> None:
        """Test that missing callback raises ConfigurationError."""
        esi_config["callback"] = ""
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "callback" in str(exc_info.value).lower()

    def test_init_invalid_callback_scheme(self, esi_config: dict[str, Any]) -> None:
        """Test that invalid callback URL scheme raises ConfigurationError."""
        esi_config["callback"] = "ftp://localhost:8000/callback"
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "http" in str(exc_info.value).lower()

    def test_init_callback_missing_scheme(self, esi_config: dict[str, Any]) -> None:
        """Test that callback without scheme raises ConfigurationError."""
        esi_config["callback"] = "localhost:8000/callback"
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "scheme" in str(exc_info.value).lower()

    def test_init_scopes_as_string(self, esi_config: dict[str, Any]) -> None:
        """Test that scopes can be provided as a single string."""
        esi_config["scopes"] = "esi-wallet.read_character_wallet.v1"
        esi = SimpleESI(**esi_config)
        assert esi.scopes == ["esi-wallet.read_character_wallet.v1"]

    def test_init_scopes_as_list(self, esi_config: dict[str, Any]) -> None:
        """Test that scopes can be provided as a list."""
        scopes = ["scope1", "scope2", "scope3"]
        esi_config["scopes"] = scopes
        esi = SimpleESI(**esi_config)
        assert esi.scopes == scopes

    def test_init_invalid_scopes_type(self, esi_config: dict[str, Any]) -> None:
        """Test that invalid scopes type raises ConfigurationError."""
        esi_config["scopes"] = 12345  # type: ignore
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "scopes" in str(exc_info.value).lower()

    def test_init_empty_scopes(self, esi_config: dict[str, Any]) -> None:
        """Test that empty scopes raises ConfigurationError."""
        esi_config["scopes"] = []
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "scopes" in str(exc_info.value).lower()

    def test_init_custom_token_file(
        self, esi_config: dict[str, Any], temp_token_file: Path
    ) -> None:
        """Test that custom token file path is accepted."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)
        assert esi.token_file == temp_token_file

    def test_init_non_localhost_http_rejected(self, esi_config: dict[str, Any]) -> None:
        """Test that non-localhost HTTP callbacks are rejected."""
        esi_config["callback"] = "http://example.com/callback"
        with pytest.raises(ConfigurationError) as exc_info:
            SimpleESI(**esi_config)
        assert "https" in str(exc_info.value).lower()

    def test_init_non_localhost_https_accepted(self, esi_config: dict[str, Any]) -> None:
        """Test that non-localhost HTTPS callbacks are accepted."""
        esi_config["callback"] = "https://example.com/callback"
        esi = SimpleESI(**esi_config)
        assert esi.callback == "https://example.com/callback"


class TestTokenStorage:
    """Tests for token loading and saving."""

    def test_load_token_from_file(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        valid_token: dict[str, Any],
    ) -> None:
        """Test loading token from file."""
        # Write token to file
        temp_token_file.write_text(json.dumps(valid_token))

        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        loaded = esi._load_token()
        assert loaded is not None
        assert loaded["access_token"] == valid_token["access_token"]

    def test_load_token_file_not_exists(
        self, esi_config: dict[str, Any], temp_token_file: Path
    ) -> None:
        """Test loading token when file doesn't exist returns None."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        assert esi._load_token() is None

    def test_load_token_invalid_json(
        self, esi_config: dict[str, Any], temp_token_file: Path
    ) -> None:
        """Test loading token with invalid JSON raises TokenStorageError."""
        temp_token_file.write_text("not valid json {")

        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        with pytest.raises(TokenStorageError):
            esi._load_token()

    def test_save_token(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        valid_token: dict[str, Any],
    ) -> None:
        """Test saving token to file."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        esi._save_token(valid_token)

        assert temp_token_file.exists()
        saved_data = json.loads(temp_token_file.read_text())
        assert saved_data["access_token"] == valid_token["access_token"]


class TestGetToken:
    """Tests for the get_token method."""

    def test_get_token_returns_valid_cached_token(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        valid_token: dict[str, Any],
    ) -> None:
        """Test that valid cached token is returned without refresh."""
        temp_token_file.write_text(json.dumps(valid_token))
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        token = esi.get_token()

        assert token["access_token"] == valid_token["access_token"]

    def test_get_token_refreshes_expired_token(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        expired_token: dict[str, Any],
        valid_token: dict[str, Any],
    ) -> None:
        """Test that expired token is refreshed."""
        temp_token_file.write_text(json.dumps(expired_token))
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        with patch("simpleesi.client.OAuth2Session") as mock_session_class:
            mock_session = MagicMock()
            mock_session.refresh_token.return_value = valid_token
            mock_session_class.return_value = mock_session

            token = esi.get_token()

            mock_session.refresh_token.assert_called_once()
            assert token["access_token"] == valid_token["access_token"]

    def test_get_token_initiates_auth_flow_when_no_token(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        valid_token: dict[str, Any],
        mock_webbrowser: MagicMock,
        mock_input: MagicMock,
    ) -> None:
        """Test that auth flow is initiated when no token exists."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        mock_input.return_value = "http://localhost:8000/callback?code=test_code"

        with patch("simpleesi.client.OAuth2Session") as mock_session_class:
            mock_session = MagicMock()
            mock_session.authorization_url.return_value = ("https://login.url", "state")
            mock_session.fetch_token.return_value = valid_token
            mock_session_class.return_value = mock_session

            token = esi.get_token()

            mock_webbrowser.assert_called_once()
            mock_session.fetch_token.assert_called_once()
            assert token["access_token"] == valid_token["access_token"]


class TestAuthorizationFlow:
    """Tests for the authorization flow."""

    def test_authorize_opens_browser(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        valid_token: dict[str, Any],
        mock_webbrowser: MagicMock,
        mock_input: MagicMock,
    ) -> None:
        """Test that authorization opens the browser."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        mock_input.return_value = "http://localhost:8000/callback?code=test"

        with patch("simpleesi.client.OAuth2Session") as mock_session_class:
            mock_session = MagicMock()
            mock_session.authorization_url.return_value = ("https://login.url", "state")
            mock_session.fetch_token.return_value = valid_token
            mock_session_class.return_value = mock_session

            esi._authorize()

            mock_webbrowser.assert_called_once()

    def test_authorize_user_cancelled(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        mock_webbrowser: MagicMock,
        mock_input: MagicMock,
    ) -> None:
        """Test that empty input raises UserCancelledError."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        mock_input.return_value = ""

        with patch("simpleesi.client.OAuth2Session") as mock_session_class:
            mock_session = MagicMock()
            mock_session.authorization_url.return_value = ("https://login.url", "state")
            mock_session_class.return_value = mock_session

            with pytest.raises(UserCancelledError):
                esi._authorize()

    def test_authorize_keyboard_interrupt(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        mock_webbrowser: MagicMock,
        mock_input: MagicMock,
    ) -> None:
        """Test that KeyboardInterrupt raises UserCancelledError."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        mock_input.side_effect = KeyboardInterrupt()

        with patch("simpleesi.client.OAuth2Session") as mock_session_class:
            mock_session = MagicMock()
            mock_session.authorization_url.return_value = ("https://login.url", "state")
            mock_session_class.return_value = mock_session

            with pytest.raises(UserCancelledError):
                esi._authorize()

    def test_authorize_error_in_redirect_url(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        mock_webbrowser: MagicMock,
        mock_input: MagicMock,
    ) -> None:
        """Test that error in redirect URL raises AuthenticationError."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        mock_input.return_value = (
            "http://localhost:8000/callback?error=access_denied"
            "&error_description=User+denied+access"
        )

        with patch("simpleesi.client.OAuth2Session") as mock_session_class:
            mock_session = MagicMock()
            mock_session.authorization_url.return_value = ("https://login.url", "state")
            mock_session_class.return_value = mock_session

            with pytest.raises(AuthenticationError) as exc_info:
                esi._authorize()

            assert "access_denied" in str(exc_info.value)


class TestIsTokenValid:
    """Tests for the is_token_valid method."""

    def test_is_token_valid_returns_true_for_valid_token(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        valid_token: dict[str, Any],
    ) -> None:
        """Test that is_token_valid returns True for valid token."""
        temp_token_file.write_text(json.dumps(valid_token))
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        assert esi.is_token_valid() is True

    def test_is_token_valid_returns_false_for_expired_token(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        expired_token: dict[str, Any],
    ) -> None:
        """Test that is_token_valid returns False for expired token."""
        temp_token_file.write_text(json.dumps(expired_token))
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        assert esi.is_token_valid() is False

    def test_is_token_valid_returns_false_when_no_token(
        self, esi_config: dict[str, Any], temp_token_file: Path
    ) -> None:
        """Test that is_token_valid returns False when no token exists."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        assert esi.is_token_valid() is False


class TestDeleteToken:
    """Tests for the delete_token method."""

    def test_delete_token_removes_file(
        self,
        esi_config: dict[str, Any],
        temp_token_file: Path,
        valid_token: dict[str, Any],
    ) -> None:
        """Test that delete_token removes the token file."""
        temp_token_file.write_text(json.dumps(valid_token))
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        result = esi.delete_token()

        assert result is True
        assert not temp_token_file.exists()

    def test_delete_token_returns_false_when_no_file(
        self, esi_config: dict[str, Any], temp_token_file: Path
    ) -> None:
        """Test that delete_token returns False when no file exists."""
        esi_config["token_file"] = temp_token_file
        esi = SimpleESI(**esi_config)

        result = esi.delete_token()

        assert result is False


class TestExceptionMessages:
    """Tests for exception messages and LLM prompts."""

    def test_configuration_error_has_llm_prompt(self) -> None:
        """Test that ConfigurationError includes an LLM prompt."""
        error = ConfigurationError.missing_client_id()
        assert "llm" in str(error).lower() or "prompt" in str(error).lower()

    def test_authentication_error_has_details(self) -> None:
        """Test that AuthenticationError includes helpful details."""
        error = AuthenticationError.authorization_failed("access_denied", "User denied")
        assert "User denied" in str(error)

    def test_network_error_includes_url(self) -> None:
        """Test that NetworkError includes the URL that failed."""
        error = NetworkError.connection_failed("https://example.com", "Connection refused")
        assert "example.com" in str(error)

    def test_all_errors_inherit_from_base(self) -> None:
        """Test that all custom errors inherit from SimpleESIError."""
        errors = [
            ConfigurationError.missing_client_id(),
            AuthenticationError.invalid_token(),
            NetworkError.timeout("test"),
            TokenStorageError.read_failed("/path", "error"),
            UserCancelledError(),
        ]

        for error in errors:
            assert isinstance(error, SimpleESIError)


class TestProperties:
    """Tests for SimpleESI properties."""

    def test_scopes_property_returns_copy(self, esi_config: dict[str, Any]) -> None:
        """Test that scopes property returns a copy, not the original."""
        esi = SimpleESI(**esi_config)
        scopes = esi.scopes
        scopes.append("new_scope")

        assert "new_scope" not in esi.scopes

    def test_repr(self, esi_config: dict[str, Any]) -> None:
        """Test the string representation of SimpleESI."""
        esi = SimpleESI(**esi_config)
        repr_str = repr(esi)

        assert "SimpleESI" in repr_str
        assert esi_config["callback"] in repr_str
