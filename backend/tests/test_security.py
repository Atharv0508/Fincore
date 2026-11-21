from app.core.security import decrypt_secret, encrypt_secret


def test_encrypt_roundtrip() -> None:
    token = encrypt_secret("super-secret")
    assert token != "super-secret"
    assert decrypt_secret(token) == "super-secret"
