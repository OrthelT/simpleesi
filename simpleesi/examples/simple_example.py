#!/usr/bin/env python3
"""
Simple example demonstrating how to use SimpleESI.

Before running this example:
1. Register an application at https://developers.eveonline.com/applications
2. Set the callback URL to http://localhost:8000/callback
3. Create a .env file in YOUR PROJECT ROOT (not in the simpleesi package).
   You can either:
   - Run: python -c "import simpleesi; simpleesi.generate_env_example()"
   - Or manually create a .env file with:
       EVE_CLIENT_ID=your_client_id_here
       EVE_SECRET_KEY=your_secret_key_here

SECURITY NOTE: Never commit your actual credentials to version control!
Use a .env file (which should be in .gitignore) for local development.
Never hardcode credentials directly in your source code - they can easily
be committed to version control by accident.
"""

import os

from dotenv import load_dotenv

from simpleesi import SimpleESI, SimpleESIError

# Load environment variables from .env file
load_dotenv()


def main():
    # Load credentials from .env file in your project root.
    # Create a .env file with:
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
        print("  Option 1: Run this command to generate a template:")
        print('    python -c "import simpleesi; simpleesi.generate_env_example()"')
        print("    Then copy .env.example to .env and fill in your credentials.")
        print()
        print("  Option 2: Create a .env file manually with:")
        print("    EVE_CLIENT_ID=your_client_id_here")
        print("    EVE_SECRET_KEY=your_secret_key_here")
        print()
        print("  Get your credentials from https://developers.eveonline.com/applications")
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
