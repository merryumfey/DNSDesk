import os
import socket
from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from dotenv import load_dotenv

from schemas import SignupInput, LoginInput, ChangePasswordInput, RecordCreate, RecordUpdate
from security import (
    hash_password,
    verify_password,
    create_token,
    decode_token,
    encrypt_text,
    decrypt_text,
)

load_dotenv()

app = FastAPI(title="DNSDesk API", version="1.0.0")

SERVER_IP = os.getenv("SERVER_IP", "127.0.0.1")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@dnsdesk.local")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

# Temporary in-memory storage until partner connects PostgreSQL (database.py & models.py)
users_db: dict[str, dict] = {}
records_db: dict[int, dict] = {}
next_record_id = 1


def ok(data=None, status_code: int = 200):
    return JSONResponse(status_code=status_code, content={"success": True, "data": data, "error": None})


def err(message: str, status_code: int = 400):
    return JSONResponse(status_code=status_code, content={"success": False, "data": None, "error": message})


# Convert FastAPI's default 422 validation error into 400 Bad Request (Section 3.1)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return err("Invalid input data", status_code=400)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return err(str(exc.detail), status_code=exc.status_code)


# Dependency: verify JWT cookie on protected routes (401 if missing/expired)
def get_current_user(request: Request) -> dict:
    token = request.cookies.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="Not logged in")
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload


# Dependency: require admin role (403 if regular user)
def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


# --- Diagnostic Routes ---

@app.get("/api/v1/health")
def health():
    db_connected = False
    try:
        import psycopg2
        db_url = os.getenv("DATABASE_URL", "")
        if db_url:
            conn = psycopg2.connect(db_url, connect_timeout=2)
            conn.close()
            db_connected = True
    except Exception:
        db_connected = False

    return ok({
        "hostname": socket.gethostname(),
        "ip": SERVER_IP,
        "database": db_connected,
    })


@app.get("/api/v1/whoami")
def whoami(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    is_local = client_ip in ("127.0.0.1", "::1", SERVER_IP)
    return ok({
        "client_ip": client_ip,
        "server_ip": SERVER_IP,
        "connection": "local" if is_local else "remote",
    })


# --- Auth Routes ---

@app.post("/api/v1/auth/signup")
def signup(body: SignupInput):
    if body.email in users_db:
        return err("Email already registered", status_code=400)
    role = "admin" if body.email.lower() == ADMIN_EMAIL.lower() else "user"
    users_db[body.email] = {
        "email": body.email,
        "hashed_password": hash_password(body.password),
        "role": role,
    }
    return ok({"email": body.email, "role": role}, status_code=201)


@app.post("/api/v1/auth/login")
def login(body: LoginInput):
    user = users_db.get(body.email)
    if not user or not verify_password(body.password, user["hashed_password"]):
        return err("Invalid email or password", status_code=401)

    token = create_token(user["email"], user["role"])
    response = ok({"email": user["email"], "role": user["role"]})
    response.set_cookie(
        key="token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
    )
    return response


@app.post("/api/v1/auth/logout")
def logout():
    response = ok({"message": "Logged out"})
    response.delete_cookie("token")
    return response


@app.post("/api/v1/auth/change-password")
def change_password(body: ChangePasswordInput, user: dict = Depends(get_current_user)):
    db_user = users_db.get(user["sub"])
    if not db_user or not verify_password(body.old_password, db_user["hashed_password"]):
        return err("Current password is incorrect", status_code=400)
    db_user["hashed_password"] = hash_password(body.new_password)
    return ok({"message": "Password updated"})


@app.get("/api/v1/auth/me")
def me(user: dict = Depends(get_current_user)):
    return ok({"email": user["sub"], "role": user["role"]})


# --- Admin Route ---

@app.get("/api/v1/admin/users")
def list_users(admin: dict = Depends(require_admin)):
    all_users = [{"email": u["email"], "role": u["role"]} for u in users_db.values()]
    return ok(all_users)


# --- Protected CRUD Records Routes (Fernet-encrypted phone) ---

@app.get("/api/v1/records")
def get_records(user: dict = Depends(get_current_user)):
    result = [
        {"id": r["id"], "name": r["name"], "phone": decrypt_text(r["encrypted_phone"])}
        for r in records_db.values()
    ]
    return ok(result)


@app.get("/api/v1/records/{record_id}")
def get_record(record_id: int, user: dict = Depends(get_current_user)):
    r = records_db.get(record_id)
    if not r:
        return err("Record not found", status_code=404)
    return ok({"id": r["id"], "name": r["name"], "phone": decrypt_text(r["encrypted_phone"])})


@app.post("/api/v1/records")
def create_record(body: RecordCreate, user: dict = Depends(get_current_user)):
    global next_record_id
    rec = {
        "id": next_record_id,
        "name": body.name,
        "encrypted_phone": encrypt_text(body.phone),
    }
    records_db[next_record_id] = rec
    next_record_id += 1
    return ok({"id": rec["id"], "name": rec["name"], "phone": body.phone}, status_code=201)


@app.patch("/api/v1/records/{record_id}")
def update_record(record_id: int, body: RecordUpdate, user: dict = Depends(get_current_user)):
    r = records_db.get(record_id)
    if not r:
        return err("Record not found", status_code=404)
    if body.name is not None:
        r["name"] = body.name
    if body.phone is not None:
        r["encrypted_phone"] = encrypt_text(body.phone)
    return ok({"id": r["id"], "name": r["name"], "phone": decrypt_text(r["encrypted_phone"])})


@app.delete("/api/v1/records/{record_id}")
def delete_record(record_id: int, user: dict = Depends(get_current_user)):
    if record_id not in records_db:
        return err("Record not found", status_code=404)
    del records_db[record_id]
    return ok({"deleted_id": record_id})