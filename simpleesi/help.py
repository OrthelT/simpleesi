"""Print usage instructions when run as: python -m simpleesi.help"""


def main():
    print("""
SimpleESI - EVE Online ESI OAuth2 Client

Quick Start:

    from simpleesi import SimpleESI

    esi = SimpleESI(
        client_id="your_client_id",
        secret_key="your_secret_key",
        callback="http://localhost:8000/callback",
        scopes=["esi-wallet.read_character_wallet.v1"]
    )

    # Get OAuth token (opens browser for authorization if needed)
    token = esi.get_token()

    # Make authenticated API requests
    char_id = esi.get_character_id()
    response = esi.get(f"/characters/{char_id}/wallet/")
    print(response.json())

Setup:

    1. Register your app at https://developers.eveonline.com/applications
    2. Set callback URL to http://localhost:8000/callback
    3. Select the ESI scopes your application needs
       Find and edit available scopes at: https://developers.eveonline.com/applications
    4. Copy your Client ID and Secret Key
    5. Use environment variables (recommended):
       export EVE_CLIENT_ID="your_client_id"
       export EVE_SECRET_KEY="your_secret_key"

Available Methods:

    esi.get_token()        - Get valid OAuth token (refreshes automatically)
    esi.get(endpoint)      - GET request to ESI API
    esi.post(endpoint)     - POST request to ESI API
    esi.request(method, endpoint)  - Generic request
    esi.get_character_id() - Extract character ID from token
    esi.is_token_valid()   - Check if token exists and is not expired
    esi.delete_token()     - Delete stored token

Examples:

    import simpleesi
    simpleesi.list_examples()         # See available examples
    simpleesi.print_example()         # Print example code to console
    simpleesi.generate_env_example()  # Create .env.example template

For detailed API docs:

    from simpleesi import SimpleESI
    help(SimpleESI)
""")


if __name__ == "__main__":
    main()
