"""
SimpleESI - A beginner-friendly EVE Online ESI OAuth2 client.

SimpleESI makes it easy to authenticate with EVE Online's ESI API and make
authenticated requests. It handles all the OAuth2 complexity for you.

Quick Start:
    >>> from simpleesi import SimpleESI
    >>>
    >>> # Initialize with your EVE application credentials
    >>> esi = SimpleESI(
    ...     client_id="your_client_id",
    ...     secret_key="your_secret_key",
    ...     callback="http://localhost:8000/callback",
    ...     scopes=["esi-wallet.read_character_wallet.v1"]
    ... )
    >>>
    >>> # Get an OAuth token (opens browser for authorization if needed)
    >>> token = esi.get_token()
    >>>
    >>> # Make authenticated API requests
    >>> response = esi.get("/characters/12345/wallet/")
    >>> print(response.json())

Getting Your Credentials:
    1. Go to https://developers.eveonline.com/applications
    2. Create a new application
    3. Set the callback URL to http://localhost:8000/callback (for development)
    4. Select the scopes your application needs
    5. Copy the client_id and secret_key

For more information, see:
    - GitHub: https://github.com/OrthelT/simpleesi
    - EVE Developers: https://developers.eveonline.com

For more help:
    Quick start guide from the command line::

        python -m simpleesi

    To view and use bundled examples::

        import simpleesi
        simpleesi.list_examples()    # See available examples
        simpleesi.print_example()    # Print example code to console

    For detailed API documentation::

        from simpleesi import SimpleESI
        help(SimpleESI)
"""

__version__ = "0.1.0"

from importlib.resources import files as _files

from .client import SimpleESI
from .exceptions import (
    SimpleESIError,
    ConfigurationError,
    AuthenticationError,
    NetworkError,
    TokenStorageError,
    UserCancelledError,
)


def list_examples() -> list[str]:
    """
    List available example files.

    Returns:
        List of example filenames.

    Example:
        >>> import simpleesi
        >>> simpleesi.list_examples()
        ['simple_example.py']
    """
    examples_dir = _files("simpleesi.examples")
    return [
        f.name for f in examples_dir.iterdir()
        if f.name.endswith(".py") and f.name != "__init__.py"
    ]


def get_example(name: str = "simple_example.py") -> str:
    """
    Get the contents of an example file.

    Args:
        name: Example filename. Defaults to "simple_example.py".

    Returns:
        The example source code as a string.

    Example:
        >>> import simpleesi
        >>> code = simpleesi.get_example()
        >>> print(code)
    """
    return _files("simpleesi.examples").joinpath(name).read_text()


def print_example(name: str = "simple_example.py") -> None:
    """
    Print an example to the console.

    Args:
        name: Example filename. Defaults to "simple_example.py".

    Example:
        >>> import simpleesi
        >>> simpleesi.print_example()
    """
    print(get_example(name))


def generate_env_example(path: str = ".env.example") -> str:
    """
    Generate a sample .env.example file in your project.

    This creates a template file with the required environment variables
    for SimpleESI. Copy it to .env and fill in your actual credentials.

    Args:
        path: Where to create the file. Defaults to ".env.example" in the
            current directory.

    Returns:
        The path where the file was created.

    Example:
        >>> import simpleesi
        >>> simpleesi.generate_env_example()
        '.env.example'
        >>> # Then copy to .env and edit with your credentials:
        >>> # cp .env.example .env

    Manual alternative:
        If you prefer, simply create a .env file in your project root with::

            EVE_CLIENT_ID=your_client_id_here
            EVE_SECRET_KEY=your_secret_key_here

        Get your credentials from https://developers.eveonline.com/applications
    """
    content = """\
# SimpleESI Environment Variables
# Copy this file to .env and fill in your credentials.
# Get your credentials from https://developers.eveonline.com/applications
#
# SECURITY WARNING: Never commit your .env file to version control!
# Add .env to your .gitignore file.

EVE_CLIENT_ID=your_client_id_here
EVE_SECRET_KEY=your_secret_key_here
"""
    from pathlib import Path

    Path(path).write_text(content)
    print(f"Created {path}")
    print("Copy it to .env and fill in your credentials from developers.eveonline.com")
    return path


__all__ = [
    "SimpleESI",
    "SimpleESIError",
    "ConfigurationError",
    "AuthenticationError",
    "NetworkError",
    "TokenStorageError",
    "UserCancelledError",
    "list_examples",
    "get_example",
    "print_example",
    "generate_env_example",
]
