import os
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "change-me")
ALGORITHM = "HS256"

_env_key = os.getenv("FERNET_KEY", "")
try:
    cipher = Fernet(_env_key.encode())
except Exception:
    cipher = Fernet(Fernet.generate_key())


def hash_password(plain_password: str) -> str:
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_token(email: str, role: str = "user") -> str:
    payload = {
        "sub": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None


def encrypt_text(plain_text: str | None) -> str | None:
    if not plain_text:
        return None
    return cipher.encrypt(plain_text.encode("utf-8")).decode("utf-8")


def decrypt_text(cipher_text: str | None) -> str | None:
    if not cipher_text:
        return None
    return cipher.decrypt(cipher_text.encode("utf-8")).decode("utf-8")