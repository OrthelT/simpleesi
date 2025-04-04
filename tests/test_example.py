#!/usr/bin/env python3
"""
Tests for the simpleesi example.
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# Add the parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class TestSimpleESIExample(unittest.TestCase):
    """Test cases for simpleesi example."""

    @patch('simpleesi.get_token')
    def test_simple_example(self, mock_get_token):
        """Test that the simple example works."""
        # Mock the get_token function
        mock_token = {
            'access_token': 'test_access_token',
            'refresh_token': 'test_refresh_token',
            'expires_at': 1712290000,
            'token_type': 'Bearer'
        }
        mock_get_token.return_value = mock_token
        
        # Import the example script
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'examples')))
        
        # Execute the example in a controlled environment
        local_vars = {}
        with patch('builtins.print') as mock_print:
            exec(open(os.path.join(os.path.dirname(__file__), '..', 'examples', 'simple_example.py')).read(), locals(), local_vars)
            
            # Check that get_token was called with the correct scope
            mock_get_token.assert_called_once_with('esi-wallet.read_character_wallet.v1')
            
            # Check that the token was printed correctly
            mock_print.assert_any_call("Access token:", "test_access_token")
            mock_print.assert_any_call("Token type:", "Bearer")
            mock_print.assert_any_call("Refresh token:", "test_refresh_token")
            mock_print.assert_any_call("Expires at:", 1712290000)

if __name__ == '__main__':
    unittest.main()