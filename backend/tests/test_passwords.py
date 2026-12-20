from app.core.security import DUMMY_HASH, hash_password, verify_password


def test_password_roundtrip() -> None:
    hashed = hash_password("correct horse battery")
    assert hashed != "correct horse battery"
    assert verify_password("correct horse battery", hashed)
    assert not verify_password("wrong password", hashed)


def test_dummy_hash_never_matches_and_garbage_hash_is_safe() -> None:
    assert not verify_password("anything", DUMMY_HASH)
    assert not verify_password("anything", "not-a-hash")
