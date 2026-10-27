"""
Security utilities for SRO App V2
"""

import secrets
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status
from uuid import UUID

from ..config.settings import settings
from ..schemas.user import TokenData


# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    # Truncate password to 72 characters to avoid bcrypt limitation
    if len(password) > 72:
        password = password[:72]
    
    # Use bcrypt directly to avoid passlib issues
    import bcrypt
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    # Truncate password to 72 characters to avoid bcrypt limitation
    if len(plain_password) > 72:
        plain_password = plain_password[:72]
    
    # Use bcrypt directly for verification
    import bcrypt
    try:
        password_bytes = plain_password.encode('utf-8')
        hash_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hash_bytes)
    except Exception:
        # Fallback to passlib if bcrypt fails (e.g., hash format mismatch)
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except ValueError:
            # Invalid hash format — do NOT fall back to SHA-256
            return False


def get_password_hash(password: str) -> str:
    """Generate password hash (alias of hash_password — raw bcrypt).

    NOTE: previously used passlib's CryptContext, which breaks with bcrypt>=4.1
    (passlib 1.7.4 reads the removed bcrypt.__about__ attribute and raises
    "_stub_requires_backend" on hash()). hash_password already uses bcrypt
    directly; keep this alias consistent so both entry points behave the same.
    """
    return hash_password(password)


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create JWT access token.

    Phase 2.5: includes `iat` (issued at) so the backend can enforce absolute
    session timeout independently from the token's `exp`.
    """

    to_encode = data.copy()

    issued_at = datetime.utcnow()
    if expires_delta:
        expire = issued_at + expires_delta
    else:
        expire = issued_at + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    to_encode.update({"exp": expire, "iat": issued_at})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )

    return encoded_jwt


def create_refresh_token(
    user_id: UUID,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create JWT refresh token"""
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=7)  # 7 days for refresh token
    
    to_encode = {
        "sub": str(user_id),
        "type": "refresh",
        "exp": expire
    }
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    return encoded_jwt


def verify_token(token: str) -> TokenData:
    """Verify JWT token and extract user data"""
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(
            token, 
            settings.secret_key, 
            algorithms=[settings.algorithm]
        )
        
        user_id: str = payload.get("sub")
        username: str = payload.get("username")
        is_superuser: bool = payload.get("is_superuser", False)
        
        if user_id is None:
            raise credentials_exception
            
        token_data = TokenData(
            user_id=UUID(user_id) if user_id else None,
            username=username,
            is_superuser=is_superuser
        )
        
        return token_data
        
    except JWTError:
        raise credentials_exception
    except ValueError:
        raise credentials_exception


def verify_refresh_token(token: str) -> Optional[UUID]:
    """Verify refresh token and return user ID"""
    
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        user_id: str = payload.get("sub")
        token_type: str = payload.get("type")
        
        if user_id is None or token_type != "refresh":
            return None
            
        return UUID(user_id)
        
    except JWTError:
        return None
    except ValueError:
        return None


def authenticate_user(
    username_or_email: str, 
    password: str,
    user_model
) -> Optional[object]:
    """Authenticate user with username/email and password"""
    
    # Find user by username or email
    user = user_model.query.filter(
        (user_model.username == username_or_email) |
        (user_model.email == username_or_email)
    ).first()
    
    if not user:
        return None
    
    if not verify_password(password, user.password_hash):
        return None
    
    if not user.is_active:
        return None
    
    return user


def create_user_tokens(user_id: UUID, username: str, is_superuser: bool = False) -> dict:
    """Create access and refresh tokens for a user"""
    
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    refresh_token_expires = timedelta(days=7)
    
    access_token = create_access_token(
        data={
            "sub": str(user_id),
            "username": username,
            "is_superuser": is_superuser
        },
        expires_delta=access_token_expires
    )
    
    refresh_token = create_refresh_token(
        user_id=user_id,
        expires_delta=refresh_token_expires
    )
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": int(access_token_expires.total_seconds())
    }


def check_password_strength(password: str) -> dict:
    """Check password strength and return feedback"""
    
    feedback = []
    score = 0
    
    # Length check
    if len(password) >= 8:
        score += 1
    else:
        feedback.append("Password must be at least 8 characters long")
    
    # Uppercase check
    if any(c.isupper() for c in password):
        score += 1
    else:
        feedback.append("Password must contain at least one uppercase letter")
    
    # Lowercase check
    if any(c.islower() for c in password):
        score += 1
    else:
        feedback.append("Password must contain at least one lowercase letter")
    
    # Digit check
    if any(c.isdigit() for c in password):
        score += 1
    else:
        feedback.append("Password must contain at least one digit")
    
    # Special character check
    if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        score += 1
    else:
        feedback.append("Password should contain at least one special character")
    
    strength_levels = {
        0: "Very Weak",
        1: "Weak",
        2: "Fair",
        3: "Good",
        4: "Strong",
        5: "Very Strong"
    }
    
    return {
        "score": score,
        "max_score": 5,
        "strength": strength_levels.get(score, "Very Weak"),
        "feedback": feedback,
        "is_valid": score >= 3
    }


# ── Email Verification & Password Reset Tokens ────────────────────────────────

def generate_email_verification_token() -> str:
    """Generate a single-use token for email verification."""
    return secrets.token_urlsafe(32)


def generate_password_reset_token() -> str:
    """Generate a single-use token for password reset."""
    return secrets.token_urlsafe(32)


def generate_temp_password(length: int = 12) -> str:
    """Generate a temporary password satisfying the platform's strength rules.

    Used when a super admin provisions an account (e.g. a school admin) — the
    raw value is returned to the caller ONCE and never stored or logged; the
    recipient must change it after first login.
    """
    import string
    alphabet = string.ascii_letters + string.digits
    while True:
        pw = "".join(secrets.choice(alphabet) for _ in range(length))
        if (
            any(c.isupper() for c in pw)
            and any(c.islower() for c in pw)
            and any(c.isdigit() for c in pw)
        ):
            return pw


def is_token_expired(sent_at: Optional[datetime], expiry_hours: int = 24) -> bool:
    """Check if a token has expired.

    Args:
        sent_at: When the token was sent (UTC).
        expiry_hours: Token validity period in hours. Default 24h.

    Returns:
        True if token is expired or sent_at is None.
    """
    if sent_at is None:
        return True
    expiry = sent_at + timedelta(hours=expiry_hours)
    return datetime.utcnow() > expiry
