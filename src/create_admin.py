"""Create or update a teacher account for the activities application."""

import argparse
import getpass
import hashlib
import json
import os
import secrets
from pathlib import Path

ADMIN_USERS_FILE = Path(__file__).parent / "admin_users.json"
ADMIN_PASSWORD_ITERATIONS = 600_000


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username", help="Teacher username (cannot contain spaces or colons)")
    username = parser.parse_args().username.strip()
    if not username or ":" in username or any(character.isspace() for character in username):
        parser.error("username cannot be empty or contain spaces or colons")

    password = getpass.getpass("Password (at least 12 characters): ")
    if len(password) < 12:
        parser.error("password must be at least 12 characters")
    if password != getpass.getpass("Confirm password: "):
        parser.error("passwords do not match")

    users: list[dict[str, str]] = []
    if ADMIN_USERS_FILE.exists():
        config = json.loads(ADMIN_USERS_FILE.read_text(encoding="utf-8"))
        if not isinstance(config, dict) or not isinstance(config.get("users"), list):
            parser.error("administrator account configuration is invalid")
        users = config["users"]
        if any(
            not isinstance(user, dict) or not isinstance(user.get("username"), str)
            for user in users
        ):
            parser.error("administrator account configuration is invalid")

    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ADMIN_PASSWORD_ITERATIONS,
    )
    account = {
        "username": username,
        "salt": salt.hex(),
        "password_hash": password_hash.hex(),
    }
    users = [user for user in users if user.get("username") != username]
    users.append(account)

    if ADMIN_USERS_FILE.exists():
        os.chmod(ADMIN_USERS_FILE, 0o600)
    descriptor = os.open(
        ADMIN_USERS_FILE,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600,
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as config_file:
        json.dump({"users": users}, config_file, indent=2)
        config_file.write("\n")

    print(f"Administrator account {username!r} is ready.")


if __name__ == "__main__":
    main()
