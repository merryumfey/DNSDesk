# ============================================================================================================================
#                                                    DATABASE SETUP
# ============================================================================================================================

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# reads  .env  and makes those variables available via  os.getenv() 
load_dotenv()

# getting the db url 
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set in .env")

# The engine is SQLAlchemy's connection manager for your database. 
# It doesn't open a connection immediately. 
# It keeps a small pool of connections and reuses them, since opening a new connection for every request is slow. 
# `pool_pre_ping = True` tests a pooled connection before using it, so a connection that PostgreSQL closed (after a restart, say) 
# is replaced and not handed to your route as a broken one.

# the connection to PostgreSQL
engine = create_engine(DATABASE_URL, pool_pre_ping = True)

# A session is how you talk to the database in SQLAlchemy: you add objects, query them and commit.  
# `sessionmaker` creates a factory, so each request can get its own fresh session by calling `SessionLocal()`. 
# The two flags are settings:
# - `autocommit = False` means nothing is saved until you call `db.commit()`
# - `autoflush = False` means SQLAlchemy won’t send pending changes to the database behind your back before each query

# a factory that makes sessions (one session = one conversation with the DB)
SessionLocal = sessionmaker(bind = engine, autoflush = False, autocommit = False)

# the parent class for your table definitions
# every table class in models.py will inherit from this
class Base(DeclarativeBase):
    pass

# FastAPI dependency: gives a route a session, then closes it
def get_db():
    db = SessionLocal()
    try:
        yield db            # yield hands the session to the route
    finally:
        db.close()
