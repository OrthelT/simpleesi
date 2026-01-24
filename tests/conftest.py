"""
Pytest configuration and fixtures for SimpleESI tests.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def valid_token() -> dict[str, Any]:
    """Return a valid OAuth token dictionary."""
    return {
        "access_token": "test_access_token",
        "refresh_token": "test_refresh_token",
        "expires_at": time.time() + 3600,  # Valid for 1 hour
        "token_type": "Bearer",
    }


@pytest.fixture
def expired_token() -> dict[str, Any]:
    """Return an expired OAuth token dictionary."""
    return {
        "access_token": "expired_access_token",
        "refresh_token": "test_refresh_token",
        "expires_at": time.time() - 3600,  # Expired 1 hour ago
        "token_type": "Bearer",
    }


@pytest.fixture
def esi_config() -> dict[str, Any]:
    """Return valid SimpleESI configuration."""
    return {
        "client_id": "test_client_id",
        "secret_key": "test_secret_key",
        "callback": "http://localhost:8000/callback",
        "scopes": ["esi-wallet.read_character_wallet.v1"],
    }


@pytest.fixture
def temp_token_file(tmp_path: Path) -> Path:
    """Create a temporary token file path."""
    return tmp_path / "token.json"


@pytest.fixture
def mock_oauth_session():
    """Create a mock OAuth2Session."""
    with patch("simpleesi.client.OAuth2Session") as mock:
        session = MagicMock()
        mock.return_value = session
        yield session


@pytest.fixture
def mock_webbrowser():
    """Mock webbrowser.open to prevent browser opening during tests."""
    with patch("simpleesi.client.webbrowser.open") as mock:
        yield mock


@pytest.fixture
def mock_input():
    """Mock input() for authorization flow."""
    with patch("builtins.input") as mock:
        yield mock


@pytest.fixture(autouse=True)
def allow_insecure_transport():
    """Allow insecure transport for all tests."""
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
    yield
    os.environ.pop("OAUTHLIB_INSECURE_TRANSPORT", None)
