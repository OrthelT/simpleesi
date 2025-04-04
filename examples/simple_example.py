#!/usr/bin/env python3
"""
Simple example of how to use simpleesi to get an OAuth2 token for EVE Online ESI.
"""

from simpleesi import get_token

# Get a token for a specific scope
token = get_token('esi-wallet.read_character_wallet.v1')

# Print the token
print("Access token:", token['access_token'])
print("Token type:", token['token_type'])
print("Refresh token:", token['refresh_token'])
print("Expires at:", token['expires_at'])