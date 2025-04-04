#!/usr/bin/env python3
"""
Tests for the simpleesi package.
"""

import json
import os
import time
import unittest
from unittest.mock import patch, MagicMock, mock_open

from simpleesi.main import get_token, load_token, save_token, get_authorization_code, get_oauth_session

class TestSimpleESI(unittest.TestCase):
    """Test cases for simpleesi package."""

    def setUp(self):
        """Set up test environment."""
        # Mock environment variables
        self.env_patcher = patch.dict('os.environ', {
            'CLIENT_ID': 'test_client_id',
            'SECRET_KEY': 'test_secret_key',
            'OAUTHLIB_INSECURE_TRANSPORT': '1'
        })
        self.env_patcher.start()
        
        # Mock file operations
        self.token_data = {
            'access_token': 'test_access_token',
            'refresh_token': 'test_refresh_token',
            'expires_at': time.time() + 3600,  # Valid for 1 hour
            'token_type': 'Bearer'
        }
        
    def tearDown(self):
        """Clean up test environment."""
        self.env_patcher.stop()

    @patch('os.path.exists')
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.load')
    def test_load_token_exists(self, mock_json_load, mock_file_open, mock_path_exists):
        """Test loading an existing token."""
        mock_path_exists.return_value = True
        mock_json_load.return_value = self.token_data
        
        token = load_token()
        
        mock_path_exists.assert_called_once_with('token.json')
        mock_file_open.assert_called_once_with('token.json', 'r')
        mock_json_load.assert_called_once()
        self.assertEqual(token, self.token_data)

    @patch('os.path.exists')
    def test_load_token_not_exists(self, mock_path_exists):
        """Test loading a token when file doesn't exist."""
        mock_path_exists.return_value = False
        
        token = load_token()
        
        mock_path_exists.assert_called_once_with('token.json')
        self.assertIsNone(token)

    @patch('builtins.open', new_callable=mock_open)
    @patch('json.dump')
    def test_save_token(self, mock_json_dump, mock_file_open):
        """Test saving a token."""
        save_token(self.token_data)
        
        mock_file_open.assert_called_once_with('token.json', 'w')
        mock_json_dump.assert_called_once_with(self.token_data, mock_file_open())

    @patch('simpleesi.main.get_oauth_session')
    def test_get_oauth_session_with_token(self, mock_get_oauth):
        """Test creating an OAuth session with an existing token."""
        oauth_session = get_oauth_session(token=self.token_data, requested_scope='test_scope')
        
        self.assertIsNotNone(oauth_session)

    @patch('simpleesi.main.get_oauth_session')
    def test_get_oauth_session_without_token(self, mock_get_oauth):
        """Test creating an OAuth session without a token."""
        oauth_session = get_oauth_session(token=None, requested_scope='test_scope')
        
        self.assertIsNotNone(oauth_session)

    @patch('simpleesi.main.get_oauth_session')
    @patch('simpleesi.main.load_token')
    @patch('simpleesi.main.save_token')
    def test_get_token_valid(self, mock_save_token, mock_load_token, mock_get_oauth_session):
        """Test getting a valid token."""
        # Mock loading a valid token
        mock_load_token.return_value = self.token_data
        
        # Mock OAuth session
        mock_oauth = MagicMock()
        mock_oauth.token = self.token_data
        mock_get_oauth_session.return_value = mock_oauth
        
        token = get_token('test_scope')
        
        mock_load_token.assert_called_once()
        mock_get_oauth_session.assert_called_once_with(self.token_data, 'test_scope')
        mock_save_token.assert_not_called()  # Token is valid, no need to save
        self.assertEqual(token, self.token_data)

    @patch('simpleesi.main.get_oauth_session')
    @patch('simpleesi.main.load_token')
    @patch('simpleesi.main.save_token')
    def test_get_token_expired(self, mock_save_token, mock_load_token, mock_get_oauth_session):
        """Test getting an expired token that needs refresh."""
        # Mock loading an expired token
        expired_token = self.token_data.copy()
        expired_token['expires_at'] = time.time() - 3600  # Expired 1 hour ago
        
        mock_load_token.return_value = expired_token
        
        # Mock OAuth session
        mock_oauth = MagicMock()
        mock_oauth.token = expired_token
        mock_oauth.refresh_token.return_value = self.token_data  # Refreshed token
        mock_get_oauth_session.return_value = mock_oauth
        
        token = get_token('test_scope')
        
        mock_load_token.assert_called_once()
        mock_get_oauth_session.assert_called_once_with(expired_token, 'test_scope')
        mock_oauth.refresh_token.assert_called_once()
        mock_save_token.assert_called_once_with(self.token_data)
        self.assertEqual(token, self.token_data)

    @patch('simpleesi.main.get_oauth_session')
    @patch('simpleesi.main.load_token')
    @patch('simpleesi.main.get_authorization_code')
    def test_get_token_no_token(self, mock_get_auth_code, mock_load_token, mock_get_oauth_session):
        """Test getting a token when none exists."""
        # Mock no existing token
        mock_load_token.return_value = None
        
        # Mock authorization code flow
        mock_get_auth_code.return_value = self.token_data
        
        token = get_token('test_scope')
        
        mock_load_token.assert_called_once()
        mock_get_oauth_session.assert_not_called()
        mock_get_auth_code.assert_called_once_with(token=None, requested_scope='test_scope')
        self.assertEqual(token, self.token_data)

    @patch('simpleesi.main.get_oauth_session')
    @patch('webbrowser.open')
    @patch('builtins.input')
    @patch('simpleesi.main.save_token')
    def test_get_authorization_code(self, mock_save_token, mock_input, mock_webbrowser, mock_get_oauth_session):
        """Test the authorization code flow."""
        # Mock OAuth session
        mock_oauth = MagicMock()
        mock_oauth.authorization_url.return_value = ('https://test.url', 'test_state')
        mock_oauth.fetch_token.return_value = self.token_data
        mock_get_oauth_session.return_value = mock_oauth
        
        # Mock user input for redirect URL
        mock_input.return_value = 'http://localhost:8000/callback?code=test_code&state=test_state'
        
        token = get_authorization_code(token=None, requested_scope='test_scope')
        
        mock_get_oauth_session.assert_called_once_with(token=None, requested_scope='test_scope')
        mock_oauth.authorization_url.assert_called_once()
        mock_webbrowser.assert_called_once()
        mock_input.assert_called_once()
        mock_oauth.fetch_token.assert_called_once()
        mock_save_token.assert_called_once_with(self.token_data)
        self.assertEqual(token, self.token_data)

    def test_multiple_scopes(self):
        """Test handling multiple scopes."""
        with patch('simpleesi.main.load_token') as mock_load_token, \
             patch('simpleesi.main.get_authorization_code') as mock_get_auth_code:
            
            # Mock no existing token
            mock_load_token.return_value = None
            
            # Mock authorization code flow
            mock_get_auth_code.return_value = self.token_data
            
            # Test list of scopes
            scopes = ['scope1', 'scope2']
            token = get_token(scopes)
            
            mock_load_token.assert_called_once()
            mock_get_auth_code.assert_called_once_with(token=None, requested_scope=scopes)
            self.assertEqual(token, self.token_data)

if __name__ == '__main__':
    unittest.main()