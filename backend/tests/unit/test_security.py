from datetime import timedelta

import jwt
import pytest

from app.config import settings
from app.core.errors import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    password_policy_violations,
    verify_password,
)
import uuid


def test_password_hash_verifies_and_is_salted() -> None:
    first, second = hash_password("Correct-Horse-9"), hash_password("Correct-Horse-9")
    assert first != second
    assert first.startswith("$2")
    assert verify_password("Correct-Horse-9", first)
    assert not verify_password("correct-horse-9", first)


def test_password_hash_is_never_plaintext() -> None:
    assert "Correct-Horse-9" not in hash_password("Correct-Horse-9")


def test_passwords_longer_than_72_bytes_are_fully_significant() -> None:
    base = "A1!" + "x" * 80
    hashed = hash_password(base)
    assert verify_password(base, hashed)
    assert not verify_password(base[:-1] + "y", hashed)


def test_verify_rejects_malformed_hash() -> None:
    assert verify_password("anything", "not-a-hash") is False


@pytest.mark.parametrize(
    "password,ok",
    [("short1A!", False), ("alllowercaseletters", False), ("Mixed-Case-and-1-digit", True), ("LongEnoughButOnlyLetters", False)],
)
def test_password_policy(password: str, ok: bool) -> None:
    assert (password_policy_violations(password) == []) is ok


def test_access_token_round_trip() -> None:
    user_id, tenant_id = uuid.uuid4(), uuid.uuid4()
    token, expires_in = create_access_token(user_id, tenant_id)
    claims = decode_access_token(token)
    assert claims["sub"] == str(user_id) and claims["tid"] == str(tenant_id)
    assert claims["type"] == "access" and expires_in == settings.access_token_expire_minutes * 60


def test_expired_token_is_rejected() -> None:
    token, _ = create_access_token(uuid.uuid4(), uuid.uuid4(), expires_in=timedelta(seconds=-5))
    with pytest.raises(UnauthorizedError, match="expired"):
        decode_access_token(token)


def test_tampered_token_is_rejected() -> None:
    token, _ = create_access_token(uuid.uuid4(), uuid.uuid4())
    with pytest.raises(UnauthorizedError):
        decode_access_token(token[:-3] + ("abc" if not token.endswith("abc") else "xyz"))


def test_token_signed_with_another_key_is_rejected() -> None:
    forged = jwt.encode({"sub": "x", "tid": "y", "iss": settings.jwt_issuer, "iat": 1, "exp": 4102444800, "type": "access"}, "other-key-other-key-other-key-0000", algorithm="HS256")
    with pytest.raises(UnauthorizedError):
        decode_access_token(forged)


def test_unsigned_token_is_rejected() -> None:
    forged = jwt.encode({"sub": "x", "tid": "y", "iss": settings.jwt_issuer, "iat": 1, "exp": 4102444800, "type": "access"}, "", algorithm="none")
    with pytest.raises(UnauthorizedError):
        decode_access_token(forged)


def test_wrong_token_type_is_rejected() -> None:
    claims = {"sub": "x", "tid": "y", "iss": settings.jwt_issuer, "iat": 1, "exp": 4102444800, "type": "refresh"}
    with pytest.raises(UnauthorizedError, match="type"):
        decode_access_token(jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm))


def test_refresh_tokens_are_random_and_stored_hashed() -> None:
    raw1, hash1 = generate_refresh_token()
    raw2, _ = generate_refresh_token()
    assert raw1 != raw2 and len(raw1) >= 64
    assert hash1 == hash_refresh_token(raw1) and hash1 != raw1 and len(hash1) == 64
