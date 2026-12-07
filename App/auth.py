import os

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError

load_dotenv()

bearer_scheme = HTTPBearer(auto_error=False)


def authentication_is_configured() -> bool:
    secret = os.getenv("AUTH_JWT_SECRET")
    issuer = os.getenv("AUTH_JWT_ISSUER")
    audience = os.getenv("AUTH_JWT_AUDIENCE")
    return bool(
        secret
        and len(secret.encode("utf-8")) >= 32
        and issuer
        and audience
    )


def _decode_credentials(
    credentials: HTTPAuthorizationCredentials | None,
) -> dict[str, object]:
    secret = os.getenv("AUTH_JWT_SECRET")
    issuer = os.getenv("AUTH_JWT_ISSUER")
    audience = os.getenv("AUTH_JWT_AUDIENCE")

    if (
        not secret
        or len(secret.encode("utf-8")) < 32
        or not issuer
        or not audience
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API authentication is not configured.",
        )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=["HS256"],
            issuer=issuer,
            audience=audience,
            options={"require": ["exp", "sub", "iss", "aud"]},
        )
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 128:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return claims


def authenticate_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Validate a customer JWT and return its subject identifier."""
    claims = _decode_credentials(credentials)
    return str(claims["sub"])


def authenticate_reviewer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Require a JWT containing the support_agent role."""
    claims = _decode_credentials(credentials)
    roles = claims.get("roles")
    if not isinstance(roles, list) or "support_agent" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The support_agent role is required.",
        )
    return str(claims["sub"])
