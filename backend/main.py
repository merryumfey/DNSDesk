# ============================================================================================================================
#                                                      DNSDesk API 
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

# Optional
from typing import Optional

# user records & DNS records classes
from schemas import (
    SignupInput, LoginInput, ChangePasswordInput,
    UserRecordCreate, UserRecordUpdate,
    DNSRecordCreate, DNSRecordLookup, DNSRecordUpdate, DNSRecordDelete,
)

# security
from security import (
    hash_password,
    verify_password,
    create_token,
    decode_token,
    encrypt_text,
    decrypt_text,
)

# FOR DATABASE INTEGRATION
# select builds database queries in Python
# text wraps a raw SQL string so SQLAlchemy accepts it
from sqlalchemy import select, text
# the type of the object that holds one conversation with the database
from sqlalchemy.orm import Session
# functions
from database import get_db, engine

# gives you  models.User ,  models.DNSRecord  and so on
import models
# error
from sqlalchemy.exc import IntegrityError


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


# ============================================================================================================================
#                                       HELPER to get user email from the database 
# ============================================================================================================================

def get_user_by_email(db: Session, email: str):
    # select(models.User) means “get rows from the  users  table”
    # .where(models.User.email == email)  is the filter, like  WHERE email = '...'  in SQL
    # db.scalar(...) runs the query and returns the first matching `User` object, or `None` if nothing matches
    return db.scalar(select(models.User).where(models.User.email == email))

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
#                                          ------ SYNTAX & EXPLANATION ------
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
def get_current_user(request: Request, db: Session = Depends(get_db)) -> dict:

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

    # get the payload aka user info & exp
    payload = decode_token(token)

    # if expired
    if not payload:
        raise HTTPException(status_code = 401, detail = "Invalid or expired token")

    # make sure this user still exists in the database
    db_user = get_user_by_email(db, payload["sub"])
    if not db_user:
        raise HTTPException(status_code = 401, detail = "User no longer exists")

    # return fresh info from the database, not from the token
    return {"sub": db_user.email, "role": db_user.role, "id": db_user.id}

# Dependency 02: require admin role (403 if regular user)
def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    return user

# ============================================================================================================================
#                                                     DIAGNOSTIC ROUTES
# ============================================================================================================================

# the frontend will use this to tell which records are the logged in user's
@app.get("/api/v1/auth/me")
def me(user: dict = Depends(get_current_user)):
    return ok({"id": user["id"], "email": user["sub"], "role": user["role"]})

# checking if DB is reachable
@app.get("/api/v1/health")
def health():
    db_connected = False

    try:
        # open a connection through the same engine the app uses, run a trivial query, then close it
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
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
def signup(body: SignupInput, db: Session = Depends(get_db)):

    # check if the user is already registered
    if get_user_by_email(db, body.email):
        return err("Email already registered", status_code = 400)

    # set role
    role = "admin" if body.email.lower() == ADMIN_EMAIL.lower() else "user"

    # build a User row (not saved yet)
    new_user = models.User(
        email = body.email,
        hashed_password = hash_password(body.password),
        role = role,
    )

    # stage it, then save it permanently
    db.add(new_user)
    db.commit()

    # return success (201 Created)
    return ok({"email": new_user.email, "role": new_user.role}, status_code = 201)

# LOGIN (401 Unauthorized)
@app.post("/api/v1/auth/login")
def login(body: LoginInput, db: Session = Depends(get_db)):

    # get user from the database
    user = get_user_by_email(db, body.email)

    # if user isn't found or the password doesn't match
    if not user or not verify_password(body.password, user.hashed_password):
        return err("Invalid email or password", status_code = 401)

    # create a new token
    token = create_token(user.email, user.role)
    # create response data dict (Response class)
    response = ok({"email": user.email, "role": user.role})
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
def change_password(body: ChangePasswordInput, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):

    # find the logged-in user in the database (the token's "sub" is the email)
    db_user = get_user_by_email(db, user["sub"])

    # if not found or if the password doesn't match
    if not db_user or not verify_password(body.old_password, db_user.hashed_password):
        return err("Current password is incorrect", status_code = 400)

    # update password
    db_user.hashed_password = hash_password(body.new_password)
    db.commit()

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
def list_users(admin: dict = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.scalars(select(models.User).order_by(models.User.id)).all()
    all_users = [{"id": user.id, "email": user.email, "role": user.role} for user in users]
    return ok(all_users)

# DELETE A USER (admin only), together with everything they own
@app.delete("/api/v1/admin/users/{user_id}")
def delete_user(user_id: int, admin: dict = Depends(require_admin), db: Session = Depends(get_db)):

    # find the user
    target = db.get(models.User, user_id)
    if not target:
        return err("User not found", status_code = 404)

    # an admin can't delete their own account (they would lock themselves out)
    if target.id == admin["id"]:
        return err("You cannot delete your own account", status_code = 400)

    # a user's records point at them, so the records must be deleted first
    for record in db.scalars(select(models.UserRecord).where(models.UserRecord.owner_id == target.id)).all():
        db.delete(record)
    for record in db.scalars(select(models.DNSRecord).where(models.DNSRecord.owner_id == target.id)).all():
        db.delete(record)

    db.delete(target)
    db.commit()

    return ok({"deleted_id": user_id})

# ============================================================================================================================
#                                   PROTECTED CRUD RECORDS ROUTES (Fernet-encrypted phone)
# ============================================================================================================================

# get all user records
@app.get("/api/v1/records")
def get_user_records(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(models.UserRecord).order_by(models.UserRecord.id)

    # normal users only see their own records, an admin sees everyone's
    if user["role"] != "admin":
        query = query.where(models.UserRecord.owner_id == user["id"])

    records = db.scalars(query).all()

    result = [
        {"id": record.id, "name": record.name, "phone": decrypt_text(record.encrypted_phone), "owner_id": record.owner_id}
        for record in records
    ]

    return ok(result)

# get a specific user record
@app.get("/api/v1/records/{record_id}")
def get_user_record(record_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.get(models.UserRecord, record_id)
    if not record:
        return err("Record not found", status_code = 404)

    # only the owner or an admin
    if user["role"] != "admin" and record.owner_id != user["id"]:
        return err("You can only view your own data", status_code = 403)

    return ok({"id": record.id, "name": record.name, "phone": decrypt_text(record.encrypted_phone)})

# create a record
@app.post("/api/v1/records")
def create_user_record(body: UserRecordCreate, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):

    # build a row; the phone is encrypted before it reaches the database
    record = models.UserRecord(
        name = body.name,
        encrypted_phone = encrypt_text(body.phone),
        owner_id = user["id"],
    )

    # stage it, then save it permanently
    db.add(record)
    db.commit()

    # return the plain phone the user sent, never the encrypted one
    return ok({"id": record.id, "name": record.name, "phone": body.phone}, status_code = 201)

# update a record
@app.patch("/api/v1/records/{record_id}")
def update_user_record(record_id: int, body: UserRecordUpdate, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # get the record
    record = db.get(models.UserRecord, record_id)

    # if not found
    if not record:
        return err("Record not found", status_code = 404)

    # only the owner or an admin
    if user["role"] != "admin" and record.owner_id != user["id"]:
        return err("You can only modify your own records", status_code = 403)

    # change name
    if body.name is not None:
        record.name = body.name
    # change phone
    if body.phone is not None:
        record.encrypted_phone = encrypt_text(body.phone)

    db.commit()

    # return
    return ok({"id": record.id, "name": record.name, "phone": decrypt_text(record.encrypted_phone)})

# delete a record
@app.delete("/api/v1/records/{record_id}")
def delete_user_record(record_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # get record
    record = db.get(models.UserRecord, record_id)

    # if the record isn't found
    if not record:
        return err("Record not found", status_code = 404)

    # only the owner or an admin
    if user["role"] != "admin" and record.owner_id != user["id"]:
        return err("You can only delete your own data", status_code = 403)

    db.delete(record)
    db.commit()

    return ok({"deleted_id": record_id})

# ============================================================================================================================
#                                                       DNS HELPERS
# ============================================================================================================================

# the owner or an admin may change a record
def can_modify(user: dict, record: models.DNSRecord) -> bool:
    return user.get("role") == "admin" or record.owner_id == user["id"]

# a name can't have a CNAME and other records at the same time, and exact duplicates are not allowed
def dns_conflict(db: Session, name: str, rtype: str, value: str, ignore_id: Optional[int] = None):

    # start with: all records that have this name
    query = select(models.DNSRecord).where(models.DNSRecord.name == name)

    # when editing a record, leave that record out of the comparison
    if ignore_id is not None:
        query = query.where(models.DNSRecord.id != ignore_id)

    # compare the new record against each existing one
    for rec in db.scalars(query).all():
        # if type and value match, record already exists
        if rec.type == rtype and rec.value == value:
            return "This exact record already exists"
        # a CNAME can't share a name with anything else
        if rtype == "CNAME" or rec.type == "CNAME":
            return "A CNAME cannot share a name with other records"

    # no conflict
    return None

# turn a DNSRecord row into a plain dictionary that can be sent as JSON
def dns_to_dict(record: models.DNSRecord) -> dict:
    return {
        "id": record.id,
        "name": record.name,
        "type": record.type,
        "value": record.value,
        "ttl": record.ttl,
        "priority": record.priority,
        "owner_id": record.owner_id,
    }

# ============================================================================================================================
#                                                       DNS RECORDS
# ============================================================================================================================

# INPUT: create a record
@app.post("/api/v1/dns/records")
def create_dns_record(body: DNSRecordCreate, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):

    # check duplicates / CNAME clash
    conflict = dns_conflict(db, body.name, body.type, body.value)
    if conflict:
        return err(conflict, status_code = 400)

    # build the row (model_dump() gives name, type, value, ttl, priority)
    record = models.DNSRecord(**body.model_dump(), owner_id = user["id"])

    try:
        db.add(record)
        db.commit()
    except IntegrityError:
        # two identical requests arrived at once; the database's unique rule stopped the second
        db.rollback()
        return err("This exact record already exists", status_code = 400)

    return ok(dns_to_dict(record), status_code = 201)

# list all DNS records (everyone can see them, each row says who owns it)
@app.get("/api/v1/dns/records")
def list_dns_records(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    records = db.scalars(select(models.DNSRecord).order_by(models.DNSRecord.id)).all()

    # id -> email lookup, so each row can show its owner's email
    emails = {u.id: u.email for u in db.scalars(select(models.User)).all()}

    result = []
    for record in records:
        row = dns_to_dict(record)
        row["owner_email"] = emails.get(record.owner_id)
        result.append(row)

    return ok(result)

# list only MY DNS records (the ones I am allowed to change)
@app.get("/api/v1/dns/records/mine")
def list_my_dns_records(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    records = db.scalars(
        select(models.DNSRecord)
        .where(models.DNSRecord.owner_id == user["id"])
        .order_by(models.DNSRecord.id)
    ).all()
    return ok([dns_to_dict(record) for record in records])

# get one DNS record by id
@app.get("/api/v1/dns/records/{record_id}")
def get_dns_record(record_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.get(models.DNSRecord, record_id)
    if not record:
        return err("DNS record not found", status_code = 404)

    return ok(dns_to_dict(record))

# LOOKUP: forward, typed, reverse
# ?name=example.com            -> forward
# ?name=example.com&type=MX    -> typed
# ?ip=93.184.216.34            -> reverse
@app.get("/api/v1/dns/resolve")
def resolve_dns(query: DNSRecordLookup = Depends(), user: dict = Depends(get_current_user), db: Session = Depends(get_db)):

    stmt = select(models.DNSRecord)

    if query.kind == "reverse":
        # which names point at this IP (only A / AAAA hold IPs)
        stmt = stmt.where(models.DNSRecord.type.in_(["A", "AAAA"]), models.DNSRecord.value == query.ip)

    elif query.kind == "typed":
        stmt = stmt.where(models.DNSRecord.name == query.name, models.DNSRecord.type == query.type)

    else:
        # forward: name -> IP
        stmt = stmt.where(models.DNSRecord.name == query.name, models.DNSRecord.type.in_(["A", "AAAA"]))

    matches = db.scalars(stmt.order_by(models.DNSRecord.id)).all()

    if not matches:
        return err("No matching DNS records", status_code = 404)

    return ok({"kind": query.kind, "answers": [dns_to_dict(record) for record in matches]})

# MODIFICATION: change some fields of one record
@app.patch("/api/v1/dns/records/{record_id}")
def update_dns_record(record_id: int, body: DNSRecordUpdate, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):

    # get the record
    current = db.get(models.DNSRecord, record_id)

    if not current:
        return err("DNS record not found", status_code = 404)

    # only the owner or an admin
    if not can_modify(user, current):
        return err("You can only modify your own records", status_code = 403)

    changes = body.model_dump(exclude_unset = True)

    # start from the record's current values, then apply only the fields the user changed
    merged = {
        "name": current.name,
        "type": current.type,
        "value": current.value,
        "ttl": current.ttl,
        "priority": current.priority,
    }
    merged.update(changes)

    # if it stops being MX, its old priority must go
    if merged["type"] != "MX" and "priority" not in changes:
        merged["priority"] = None

    # run every DNS rule again on the merged result
    try:
        updated = DNSRecordCreate(**merged)
    except ValueError:
        return err("Invalid DNS record", status_code = 400)

    # check duplicates / CNAME clash (ignoring itself)
    conflict = dns_conflict(db, updated.name, updated.type, updated.value, ignore_id = record_id)
    if conflict:
        return err(conflict, status_code = 400)

    # save: copy each validated field onto the row
    for field, value in updated.model_dump().items():
        setattr(current, field, value)

    try:
        db.commit()
    except IntegrityError:
        # the database's unique rule caught a duplicate that slipped through
        db.rollback()
        return err("This exact record already exists", status_code = 400)

    return ok(dns_to_dict(current))

# DELETION: remove one record
@app.delete("/api/v1/dns/records/{record_id}")
def delete_dns_record(record_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):

    try:
        target = DNSRecordDelete(id = record_id)
    except ValueError:
        return err("Invalid record id", status_code = 400)

    # look the record up by its id
    record = db.get(models.DNSRecord, target.id)
    if not record:
        return err("DNS record not found", status_code = 404)

    # only the owner or an admin
    if not can_modify(user, record):
        return err("You can only delete your own records", status_code = 403)

    db.delete(record)
    db.commit()

    return ok({"deleted_id": target.id})

