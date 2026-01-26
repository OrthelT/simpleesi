#!/usr/bin/env python3
"""
Simple example demonstrating how to use SimpleESI.

Before running this example:
1. Register an application at https://developers.eveonline.com/applications
2. Set the callback URL to http://localhost:8000/callback
3. Copy .env.example to .env and fill in your credentials

SECURITY NOTE: Never commit your actual credentials to version control!
Use a .env file (which should be in .gitignore) for local development.
"""

import os

from dotenv import load_dotenv

from simpleesi import SimpleESI, SimpleESIError

# Load environment variables from .env file
load_dotenv()


def main():
    # Load credentials from .env file
    # Copy .env.example to .env and fill in your credentials:
    #   EVE_CLIENT_ID=your_client_id
    #   EVE_SECRET_KEY=your_secret_key
    #
    # NOTE: While SimpleESI accepts credentials directly as arguments,
    # we strongly recommend using environment variables instead.
    # Hardcoded credentials can easily be committed to version control
    # by accident, exposing your application secrets.
    client_id = os.environ.get("EVE_CLIENT_ID")
    secret_key = os.environ.get("EVE_SECRET_KEY")

    if not client_id or not secret_key:
        print("Please set EVE_CLIENT_ID and EVE_SECRET_KEY in your .env file")
        print()
        print("Quick setup:")
        print("  1. Copy .env.example to .env")
        print("  2. Edit .env with your credentials from developers.eveonline.com")
        return

    try:
        # Create the SimpleESI client
        esi = SimpleESI(
            client_id=client_id,
            secret_key=secret_key,
            callback="http://localhost:8000/callback",
            scopes=["esi-wallet.read_character_wallet.v1"],
        )

        # Get an OAuth token
        # This will open your browser for authorization on first run
        print("Getting token...")
        token = esi.get_token()

        print("\nToken obtained successfully!")
        print(f"Access token: {token['access_token'][:50]}...")
        print(f"Token type: {token['token_type']}")
        print(f"Expires at: {token['expires_at']}")

        # Get character ID from token
        char_id = esi.get_character_id()
        if char_id:
            print(f"Character ID: {char_id}")

            # Make an authenticated API request
            print("\nFetching wallet balance...")
            response = esi.get(f"/characters/{char_id}/wallet/")

            if response.status_code == 200:
                balance = response.json()
                print(f"Wallet balance: {balance:,.2f} ISK")
            else:
                print(f"API request failed: {response.status_code}")
                print(response.text)

    except SimpleESIError as e:
        # All SimpleESI errors have helpful messages
        print(f"\nError: {e}")
        print("\nIf you need help, copy the prompt above to an LLM!")


if __name__ == "__main__":
    main()
