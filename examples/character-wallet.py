import os
import requests
from simpleesi import get_token
from dotenv import load_dotenv

load_dotenv()

character_id = os.getenv("character_id")


def get_character_wallet_balance(character_id: int, access_token: str) -> float:
    """
    Get the wallet balance of a character.

    ESI endpoint returns a JSON number (the balance), not an object like {"balance": ...}.
    """
    url = f"https://esi.evetech.net/characters/{character_id}/wallet/"
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {access_token}",
    }

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return float(response.json())


if __name__ == "__main__":
    # Get a token for a specific scope
    token = get_token("esi-wallet.read_character_wallet.v1")
    access_token = token["access_token"]

    print(get_character_wallet_balance(character_id, access_token))
