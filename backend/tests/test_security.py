from security import hash_password, verify_password


def test_password_hashing():
    # Hash an example password.
    password = "Testing123!"
    hashed = hash_password(password)

    # The stored value must differ from the original password.
    assert hashed != password

    # The correct password should match its hash.
    assert verify_password(password, hashed) is True

    # A different password should fail verification.
    assert verify_password("WrongPassword!", hashed) is False


def test_hashes_use_unique_salts():
    # Hashing the same password twice should produce different hashes.
    first_hash = hash_password("Testing123!")
    second_hash = hash_password("Testing123!")

    assert first_hash != second_hash

    # Both hashes should still verify the original password.
    assert verify_password("Testing123!", first_hash) is True
    assert verify_password("Testing123!", second_hash) is True