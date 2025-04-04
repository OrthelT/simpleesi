#!/usr/bin/env python3
"""
Integration tests for simpleesi package.
These tests mock the EVE Online SSO server responses.
"""

import json
import os
import time
import unittest
from unittest.mock import patch, MagicMock

import responses
from requests_oauthlib import OAuth2Session

from simpleesi.main import get_token, TOKEN_URL, AUTHORIZATION_URL

class TestSimpleESIIntegration(unittest.TestCase):
    """Integration test cases for simpleesi package."""

    def setUp(self):
        """Set up test environment."""
        # Mock environment variables
        self.env_patcher = patch.dict('os.environ', {
            'CLIENT_ID': 'test_client_id',
            'SECRET_KEY': 'test_secret_key',
            'OAUTHLIB_INSECURE_TRANSPORT': '1'
        })
        self.env_patcher.start()
        
        # Create test token data
        self.token_data = {
            'access_token': 'test_access_token',
            'refresh_token': 'test_refresh_token',
            'expires_at': time.time() + 3600,  # Valid for 1 hour
            'token_type': 'Bearer',
            'expires_in': 3600
        }
        
        # Create a patch for token file
        self.token_file_patcher = patch('os.path.exists')
        self.mock_path_exists = self.token_file_patcher.start()
        self.mock_path_exists.return_value = False  # No token file by default
        
        # Create a patch for open file
        self.open_patcher = patch('builtins.open', unittest.mock.mock_open())
        self.mock_open = self.open_patcher.start()
        
        # Create a patch for json load
        self.json_load_patcher = patch('json.load')
        self.mock_json_load = self.json_load_patcher.start()
        
        # Create a patch for json dump
        self.json_dump_patcher = patch('json.dump')
        self.mock_json_dump = self.json_dump_patcher.start()
        
        # Create a patch for authorization input
        self.input_patcher = patch('builtins.input')
        self.mock_input = self.input_patcher.start()
        # Will return a URL with matching state from the authorization request
        self.mock_input.side_effect = lambda prompt: f'http://localhost:8000/callback?code=test_code&state={responses.calls[-1].request.url.split("state=")[1]}'
        
        # Create a patch for webbrowser
        self.webbrowser_patcher = patch('webbrowser.open')
        self.mock_webbrowser = self.webbrowser_patcher.start()
        
    def tearDown(self):
        """Clean up test environment."""
        self.env_patcher.stop()
        self.token_file_patcher.stop()
        self.open_patcher.stop()
        self.json_load_patcher.stop()
        self.json_dump_patcher.stop()
        self.input_patcher.stop()
        self.webbrowser_patcher.stop()

    @responses.activate
    def test_token_refresh_integration(self):
        """Test token refresh with mocked EVE SSO responses."""
        # Mock token file exists with expired token
        self.mock_path_exists.return_value = True
        
        expired_token = self.token_data.copy()
        expired_token['expires_at'] = time.time() - 3600  # Expired 1 hour ago
        self.mock_json_load.return_value = expired_token
        
        # Mock token refresh response
        responses.add(
            responses.POST,
            TOKEN_URL,
            json={
                'access_token': 'new_access_token',
                'refresh_token': 'new_refresh_token',
                'expires_in': 3600,
                'token_type': 'Bearer'
            },
            status=200
        )
        
        # Call get_token
        token = get_token('test_scope')
        
        # Check that the token was refreshed
        self.assertIsNotNone(token)
        self.assertEqual(token['access_token'], 'new_access_token')
        self.assertEqual(token['refresh_token'], 'new_refresh_token')
        
        # Check that the token was saved
        self.mock_json_dump.assert_called_once()

    @responses.activate
    def test_new_token_acquisition_integration(self):
        """Test new token acquisition with mocked EVE SSO responses."""
        # Mock token file doesn't exist
        self.mock_path_exists.return_value = False
        
        # Reset input side_effect for this test
        self.mock_input.side_effect = None
        self.mock_input.return_value = 'http://localhost:8000/callback?code=test_code&state=test_state'
        
        # Mock authorization URL call - ensures a request is in responses.calls
        responses.add(
            responses.GET,
            AUTHORIZATION_URL,
            status=200
        )
        
        # Mock token acquisition response
        responses.add(
            responses.POST,
            TOKEN_URL,
            json={
                'access_token': 'new_access_token',
                'refresh_token': 'new_refresh_token',
                'expires_in': 3600,
                'token_type': 'Bearer'
            },
            status=200
        )
        
        with patch('simpleesi.main.OAuth2Session.authorization_url') as mock_auth_url:
            mock_auth_url.return_value = ('https://test.url', 'test_state')
            
            # Call get_token
            token = get_token('test_scope')
            
            # Check that a new token was acquired
            self.assertIsNotNone(token)
            self.assertEqual(token['access_token'], 'new_access_token')
            self.assertEqual(token['refresh_token'], 'new_refresh_token')
            
            # Check that the token was saved
            self.mock_json_dump.assert_called_once()

if __name__ == '__main__':
    unittest.main()