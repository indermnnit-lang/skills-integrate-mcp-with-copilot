import hashlib
import hmac
import secrets

PASSWORD_HASH_ITERATIONS = 600_000
MIN_PASSWORD_HASH_ITERATIONS = 100_000
MAX_PASSWORD_HASH_ITERATIONS = 2_000_000


def hash_password(password: str) -> dict[str, str | int]:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    return {
        "salt": salt.hex(),
        "password_hash": password_hash.hex(),
        "iterations": PASSWORD_HASH_ITERATIONS,
    }


def verify_password(password: str, record: dict) -> bool:
    salt = bytes.fromhex(record["salt"])
    expected_hash = bytes.fromhex(record["password_hash"])
    iterations = record["iterations"]

    if (
        len(salt) != 16
        or len(expected_hash) != 32
        or type(iterations) is not int
        or not MIN_PASSWORD_HASH_ITERATIONS
        <= iterations
        <= MAX_PASSWORD_HASH_ITERATIONS
    ):
        raise ValueError("Invalid password hash record")

    actual_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_hash, expected_hash)
