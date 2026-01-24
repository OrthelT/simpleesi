#!/usr/bin/env python3
"""
Simple example demonstrating how to use SimpleESI.

Before running this example:
1. Register an application at https://developers.eveonline.com/applications
2. Set the callback URL to http://localhost:8000/callback
3. Replace the placeholder values below with your actual credentials

SECURITY NOTE: Never commit your actual credentials to version control!
Use environment variables in production.
"""

import os

from simpleesi import SimpleESI, SimpleESIError


def main():
    # Option 1: Direct credentials (for quick testing only!)
    # esi = SimpleESI(
    #     client_id="your_client_id_here",
    #     secret_key="your_secret_key_here",
    #     callback="http://localhost:8000/callback",
    #     scopes=["esi-wallet.read_character_wallet.v1"]
    # )

    # Option 2: Using environment variables (recommended!)
    # Set these in your shell:
    #   export EVE_CLIENT_ID="your_client_id"
    #   export EVE_SECRET_KEY="your_secret_key"
    client_id = os.environ.get("EVE_CLIENT_ID")
    secret_key = os.environ.get("EVE_SECRET_KEY")

    if not client_id or not secret_key:
        print("Please set EVE_CLIENT_ID and EVE_SECRET_KEY environment variables")
        print()
        print("Example:")
        print('  export EVE_CLIENT_ID="your_client_id"')
        print('  export EVE_SECRET_KEY="your_secret_key"')
        print()
        print("Or edit this file to use Option 1 with your credentials.")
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
