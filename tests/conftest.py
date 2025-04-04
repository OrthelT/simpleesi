#!/usr/bin/env python3

"""
Configuration for pytest.
"""

import os
import sys
from unittest.mock import patch

import pytest

# Add the parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

@pytest.fixture(autouse=True)
def mock_env_vars():
    """Mock environment variables for all tests."""
    with patch.dict('os.environ', {
        'CLIENT_ID': 'test_client_id',
        'SECRET_KEY': 'test_secret_key',
        'OAUTHLIB_INSECURE_TRANSPORT': '1'
    }):
        yield

@pytest.fixture(autouse=True)
def mock_token_file(monkeypatch):
    """Mock token file operations to avoid writing to disk during tests."""
    # Use an in-memory token file
    token_data = {}
    
    def mock_open(*args, **kwargs):
        import io
        return io.StringIO(str(token_data))
    
    def mock_exists(*args, **kwargs):
        return False
    
    def mock_json_dump(data, fp):
        nonlocal token_data
        token_data = data
    
    def mock_json_load(fp):
        return token_data
    
    monkeypatch.setattr('builtins.open', mock_open)
    monkeypatch.setattr('os.path.exists', mock_exists)
    monkeypatch.setattr('json.dump', mock_json_dump)
    monkeypatch.setattr('json.load', mock_json_load)
    
    yield token_data