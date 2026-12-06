# ============================================================================================================================
#                                                   AUTHENTICATION & SECURITY
# ============================================================================================================================

import os
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from cryptography.fernet import Fernet
from dotenv import load_dotenv


# reads  .env  and makes those variables available via  os.getenv() 
load_dotenv()

# ============================================================================================================================
#                                                 JSON Web Token (JWT)
# ============================================================================================================================

"""
JWT is a digitally signed “ID card” your server gives a user after login, proving who they are on later requests.

A JWT is just a long string with three parts separated by dots: HEADER, PAYLOAD, SIGNATURE
In our implementation, the PAYLOAD will contain:
    sub (subject): the user's email address
    role: user or admin
    exp (expiration time): when the token stops working

The signature is what makes JWTs trustworthy. It's created using header, payload and a secret_key.
Only the server knows this secret_key. 
If someone tries to change the payload (e.g. change role from “user” to “admin”), the signature won't match anymore

JWT signature = HMAC, which is “hash the data, but mix in a secret key only the server knows.”

"""

# JWT_SECRET is the key used to sign JWTs — if it’s missing, it falls back to the second value, which is insecure but only a fallback

JWT_SECRET = os.getenv("JWT_SECRET", "spanishCappuccino")
ALGORITHM = "HS256"

# ============================================================================================================================
#                                                     FERNET
# ============================================================================================================================

"""
Fernet is a tool for encryption, which is different from hashing.
Hashing is one-way. You cannot get the plain-text from the hash code.
Fernet is two-way. You can encrypt something and later decrypt it back to the original.
It is used for data you need to read again later, like a phone number.
"""

# This creates the Fernet cipher object used for encrypting/decrypting the phone field
# if FERNET_KEY is set in .env, it uses that, otherwise it generates a random one at runtime
# NOTE: f the key is generated at runtime, restarting the server produces a new key, and previously 
# encrypted data becomes undecryptable — so  FERNET_KEY  should always be set in  .env  for persistence.

_env_key = os.getenv("FERNET_KEY", "")
try:
    cipher = Fernet(_env_key.encode())
except Exception:
    cipher = Fernet(Fernet.generate_key())

# ============================================================================================================================
#                                                 HASHING: bcrypt & salt
# ============================================================================================================================

"""
------------ BCRYPT ------------
bcrypt is a specific hashing algorithm built for passwords. 
It's slow on purpose — that's a feature, not a bug. 
If someone steals your database and tries to guess passwords by hashing millions of guesses per second, 
bcrypt's slowness makes that much harder.

------------ SALT ------------
A salt is a random string added to the password before hashing.
Why bother? Because two people with the same password would otherwise produce the exact same hash. 
If a hacker sees that 50 users all have the hash `xyz123`, they know all 50 use the same password.
"""

# hashing
def hash_password(plain_password: str) -> str:

    # plain_password.encode("utf-8") converts the text string into bytes
    # bcrypt.gensalt() generates a random salt
    # bcrypt.hashpw(...) combines the password and salt to produce the final hash
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())

    # .decode("utf-8") converts the result back into a text string to store into the db
    return hashed.decode("utf-8")

# verifying
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

# ============================================================================================================================
#                                                       JWT Tokens
# ============================================================================================================================

# creation
def create_token(email: str, role: str = "user") -> str:
    payload = {
        "sub": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes = 30),
    }
    # return cookie string
    return jwt.encode(payload, JWT_SECRET, algorithm = ALGORITHM)

# verifies signature & expiry
def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None

# ============================================================================================================================
#                                               FERNET encryption/decryption
# ============================================================================================================================

# encrypt
def encrypt_text(plain_text: str | None) -> str | None:
    if not plain_text:
        return None
    return cipher.encrypt(plain_text.encode("utf-8")).decode("utf-8")

# decrypt
def decrypt_text(cipher_text: str | None) -> str | None:
    if not cipher_text:
        return None
    return cipher.decrypt(cipher_text.encode("utf-8")).decode("utf-8")