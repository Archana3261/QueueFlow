
import hashlib
import secrets


def hash_password(password):

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    )

    return salt + ":" + password_hash.hex()


def verify_password(plain_password, stored_password):

    salt, saved_hash = stored_password.split(":")

    new_hash = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    )

    return secrets.compare_digest(
        new_hash.hex(),
        saved_hash
    )
