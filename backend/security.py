from pwdlib import PasswordHash


# Configure Argon2 for password hashing and verification.
password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    # Generate a salted password hash.
    # The library creates the random salt automatically.
    return password_hasher.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    # Check whether the submitted password matches the stored hash.
    # We verify the password rather than trying to decrypt the hash.
    return password_hasher.verify(password, stored_hash)