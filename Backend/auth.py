from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt

# passlib 1.7.4 (last release, unmaintained) is incompatible with bcrypt>=4.1:
# 1. It probes bcrypt.__about__.__version__ to detect the backend, an attribute
#    bcrypt>=4.1 removed.
# 2. On first use it runs an internal self-test (detect_wrap_bug) against a
#    255-byte synthetic secret to check for a legacy bcrypt wraparound bug.
#    Older bcrypt truncated silently; bcrypt>=4.1 raises ValueError instead,
#    which crashes the self-test itself (independent of any real password).
# Both are shimmed here before passlib loads its bcrypt handler. This does not
# change real hashing behavior — application code already truncates passwords
# to 72 bytes before calling passlib (see get_password_hash/verify_password).
import bcrypt as _bcrypt
if not hasattr(_bcrypt, "__about__"):
    _bcrypt.__about__ = type("_bcrypt_about", (), {"__version__": _bcrypt.__version__})
_bcrypt_orig_hashpw = _bcrypt.hashpw
_bcrypt.hashpw = lambda password, salt: _bcrypt_orig_hashpw(password[:72], salt)

from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import schemas, database
import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY must be set (see Backend/.env.example). "
        "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(32))\""
    )
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        # Truncate to same length as when hashing
        truncated_password = plain_password[:72]
        return pwd_context.verify(truncated_password, hashed_password)
    except Exception as e:
        print(f"Password verification error: {e}")
        return False

def get_password_hash(password: str) -> str:
    # Bcrypt has a 72-byte limit. Truncate password to 72 characters
    # to be safe (most characters are 1 byte in UTF-8)
    truncated_password = password[:72]
    return pwd_context.hash(truncated_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = schemas.TokenData(email=email)
    except JWTError:
        raise credentials_exception
        
    user = await database.user_collection.find_one({"email": token_data.email})
    if user is None:
        raise credentials_exception
        
    return schemas.User(**user)
