# ============================================================================================================================
#                                                        IMPORTS
# ============================================================================================================================

import os                                                               # for environment variables
import socket                                                           # gets your computer's hostname 

# FastAPI creates the web app
# Request represents an incoming HTTP Request
# Depends runs a function before the route handler and passes its result to the route
from fastapi import FastAPI, Request, Depends, HTTPException

# JSONResponse lets you build a custom JSON response with a specific status code
from fastapi.responses import JSONResponse

# RequestValidationError is FastAPI’s default error when input validation fails (we override it to return 400 instead of 422)
from fastapi.exceptions import RequestValidationError

# reads your  .env  file and loads those variables into  os.environ 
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

# ============================================================================================================================
#                                                    SETUP & CONFIGURATION
# ============================================================================================================================

# reads  .env  and makes those variables available via  os.getenv() 
load_dotenv()

# creates the actual web app object
app = FastAPI(title = "DNSDesk API", version = "1.0.0")

# Parameters: first is the lookup key, second is the fallback value
SERVER_IP = os.getenv("SERVER_IP", "127.0.0.1")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@dnsdesk.local")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

# ============================================================================================================================
#                                                   PostgreSQL DATABASE
# ============================================================================================================================

# Temporary in-memory storage until partner connects PostgreSQL (database.py & models.py)
users_db: dict[str, dict] = {}
records_db: dict[int, dict] = {}
next_record_id = 1

# ============================================================================================================================
#                                           HELPERS for consistent JSON format
# ============================================================================================================================

# JSONResponse:
    # status_code, 
    # content = {"success": bool-value, "data": value, "error": value}

# 2xx success responses
def ok(data = None, status_code: int = 200):
    return JSONResponse(status_code = status_code, content = {"success": True, "data": data, "error": None})

# 4xx error responses
def err(message: str, status_code: int = 400):
    return JSONResponse(status_code = status_code, content = {"success": False, "data": None, "error": message})

# ============================================================================================================================
#                                        ------ SYNTAX & EXPLANATION ------
# ============================================================================================================================

"""
ASYNC DEF defines an asynchronous function (can wait for things like network/database calls without blocking everything else)

@ is a "decorator". It “wraps” or “attaches” the function below it to something.
Like how @property changes how the function name behaves by making it act like an attribute instead of a method.

app.method calls the method on the web app, the decorator @ attaches the definition below with this method
app.method is the thing being called, and @ is the syntax that applies it to the function below

@app.method registers it in the object so that whenever a matching request/event happens, FastAPI executes this def.

e.g.

    @app.get("/api/v1/health")
    def health():
        ...

    `app.get` is called once at startup for registeration
    `health()` runs later, triggered by an incoming GET request to `/api/v1/health`

"""

# ============================================================================================================================
#                                                      ERROR HANDLING
# ============================================================================================================================

# FastAPI normally returns 422 for bad input
# The project spec says use 400 
# This handler catches validation errors and converts them to 400
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return err("Invalid input data", status_code = 400)

# exc is short for exception
# request is the incoming request that caused the error
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return err(str(exc.detail), status_code = exc.status_code)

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

# ============================================================================================================================
#                                               DEPENDENCIES for protected routes
# ============================================================================================================================

# Dependency 01: verify JWT cookie on protected routes (401 if missing/expired)
def get_current_user(request: Request) -> dict:

    # get token
    token = request.cookies.get("token")

    # if token is missing
    if not token:
        raise HTTPException(status_code = 401, detail = "Not logged in")

    # get the payload aka user info & exp
    payload = decode_token(token)

    # if expired
    if not payload:
        raise HTTPException(status_code = 401, detail = "Invalid or expired token")

    # return user info
    return payload

# Dependency 02: require admin role (403 if regular user)
def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    return user


# ============================================================================================================================
#                                                     DIAGNOSTIC ROUTES
# ============================================================================================================================

# checking if DB is reachable
@app.get("/api/v1/health")
def health():
    db_connected = False

    try:
        import psycopg2         # lets your code talk to a PostgreSQL database

        # get the db url
        db_url = os.getenv("DATABASE_URL", "")   
        # if db url is found
        if db_url:
            # if not connected withing the timeout, it raises an OperationalError exception
            connection = psycopg2.connect(db_url, connect_timeout = 2)
            connection.close()
            db_connected = True
        
    except Exception:
        db_connected = False

    # this is the data dict
    return ok({
        "hostname": socket.gethostname(),
        "ip": SERVER_IP,
        "database": db_connected,
    })

# whoami
@app.get("/api/v1/whoami")
def whoami(request: Request):
    # get client ip if request.client exists: isn't None
    client_ip = request.client.host if request.client else "unknown"
    # is the client local or remote
    is_local = client_ip in ("127.0.0.1", "::1", SERVER_IP)

    # build the data dict
    return ok({
        "client_ip": client_ip,
        "server_ip": SERVER_IP,
        "connection": "local" if is_local else "remote",
    })


# ============================================================================================================================
#                                                   AUTHENTICATION ROUTES
# ============================================================================================================================

# SIGNUP (400 Bad Request aka Client-side error)
@app.post("/api/v1/auth/signup")
def signup(body: SignupInput):

    # check if the user is already registered
    if body.email in users_db:
        return err("Email already registered", status_code = 400)

    # set role
    role = "admin" if body.email.lower() == ADMIN_EMAIL.lower() else "user"

    # add to the db
    users_db[body.email] = {
        "email": body.email,
        "hashed_password": hash_password(body.password),
        "role": role,
    }

    # return success (201 Created)
    return ok({"email": body.email, "role": role}, status_code = 201)

# LOGIN (401 Unauthorized)
@app.post("/api/v1/auth/login")
def login(body: LoginInput):

    # get user
    user = users_db.get(body.email)

    # if user isn't found or the password doesn't match
    if not user or not verify_password(body.password, user["hashed_password"]):
        return err("Invalid email or password", status_code = 401)

    # create a new token
    token = create_token(user["email"], user["role"])
    # create response data dict (Response class)
    response = ok({"email": user["email"], "role": user["role"]})
    # set_cookie method belongs to the Response object
    response.set_cookie(
        key = "token",
        value = token,
        httponly = True,
        secure = COOKIE_SECURE,
        samesite = "strict",
    )

    return response

# LOGOUT
@app.post("/api/v1/auth/logout")
def logout():
    response = ok({"message": "Logged out"})
    response.delete_cookie("token")
    return response

# CHANGE PASSWORD
# Depends is a FastAPI class (a special tool) that tells FastAPI: “run this function first, and give me its result"
@app.post("/api/v1/auth/change-password")
def change_password(body: ChangePasswordInput, user: dict = Depends(get_current_user)):
    # get user's email address
    db_user = users_db.get(user["sub"])
    # if not found or if the password doesn't match
    if not db_user or not verify_password(body.old_password, db_user["hashed_password"]):
        return err("Current password is incorrect", status_code = 400)
    # update password
    db_user["hashed_password"] = hash_password(body.new_password)
    # return success
    return ok({"message": "Password updated"})

# get my info (without token)
@app.get("/api/v1/auth/me")
def me(user: dict = Depends(get_current_user)):
    return ok({"email": user["sub"], "role": user["role"]})

# ============================================================================================================================
#                                                   ADMIN ROUTES
# ============================================================================================================================

# ALL USERS
@app.get("/api/v1/admin/users")
def list_users(admin: dict = Depends(require_admin)):
    all_users = [{"email": user["email"], "role": user["role"]} for user in users_db.values()]
    return ok(all_users)

# ============================================================================================================================
#                                   PROTECTED CRUD RECORDS ROUTES (Fernet-encrypted phone)
# ============================================================================================================================

# get all user records
@app.get("/api/v1/records")
def get_records(user: dict = Depends(get_current_user)):
    result = [
        {"id": record["id"], "name": record["name"], "phone": decrypt_text(record["encrypted_phone"])}
        for record in records_db.values()
    ]

    return ok(result)

# get a specific user record
@app.get("/api/v1/records/{record_id}")
def get_record(record_id: int, user: dict = Depends(get_current_user)):
    record = records_db.get(record_id)
    if not record:
        return err("Record not found", status_code = 404)
    
    return ok({"id": record["id"], "name": record["name"], "phone": decrypt_text(record["encrypted_phone"])})

# create a record
@app.post("/api/v1/records")
def create_record(body: RecordCreate, user: dict = Depends(get_current_user)):

    global next_record_id           # refers to the global variable declared at the top

    # make it
    record = {
        "id": next_record_id,
        "name": body.name,
        "encrypted_phone": encrypt_text(body.phone),
    }

    # put in db
    records_db[next_record_id] = record

    # update
    next_record_id += 1

    # return
    return ok({"id": record["id"], "name": record["name"], "phone": body.phone}, status_code = 201)

# update a record
@app.patch("/api/v1/records/{record_id}")
def update_record(record_id: int, body: RecordUpdate, user: dict = Depends(get_current_user)):
    # get the record
    record = records_db.get(record_id)

    # if not found
    if not record:
        return err("Record not found", status_code = 404)
    # change name
    if body.name is not None:
        record["name"] = body.name
    # change phone
    if body.phone is not None:
        record["encrypted_phone"] = encrypt_text(body.phone)
    # return
    return ok({"id": record["id"], "name": record["name"], "phone": decrypt_text(record["encrypted_phone"])})

# delete a record
@app.delete("/api/v1/records/{record_id}")
def delete_record(record_id: int, user: dict = Depends(get_current_user)):
    # if the record isn't found
    if record_id not in records_db:
        return err("Record not found", status_code = 404)
    # delete
    del records_db[record_id]
    
    return ok({"deleted_id": record_id})