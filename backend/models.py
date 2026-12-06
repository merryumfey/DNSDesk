# ============================================================================================================================
#                                                    DATABASE TABLES
# ============================================================================================================================

# Python’s date-and-time type, used to describe the `created_at` column
from datetime import datetime

# Optional
from typing import Optional

# SQLAlchemy’s column types and helpers
from sqlalchemy import String, Text, DateTime, ForeignKey, UniqueConstraint, CheckConstraint, func

# modern SQLAlchemy 2.0 way to declare columns
from sqlalchemy.orm import Mapped, mapped_column

# the base model for tables
from database import Base

# ============================================================================================================================
#                                                        USERS
# ============================================================================================================================

class User(Base):

    # actual PostgreSQL table name
    __tablename__ = "users"

    # columns
    id: Mapped[int] = mapped_column(primary_key = True)
    email: Mapped[str] = mapped_column(String(255), unique = True, index = True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default = "user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default = func.now())

# ============================================================================================================================
#                                                        USER_RECORDS
# ============================================================================================================================

class UserRecord(Base):

    # actual PostgreSQL table name
    __tablename__ = "user_records"

    # columns
    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(String(100))
    encrypted_phone: Mapped[str] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete = "CASCADE"), index = True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default = func.now())


# ============================================================================================================================
#                                                        DNS_RECORDS
# ============================================================================================================================

class DNSRecord(Base):

    # actual PostgreSQL table name
    __tablename__ = "dns_records"

    # columns
    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(String(253), index = True)
    type: Mapped[str] = mapped_column(String(10))
    value: Mapped[str] = mapped_column(String(255), index = True)
    ttl: Mapped[int] = mapped_column(default = 3600)
    priority: Mapped[Optional[int]] = mapped_column(default = None)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete = "CASCADE"), index = True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default = func.now())

    # constraints
    __table_args__ = (
        # refuse two rows with the same name, type and value together
        UniqueConstraint("name", "type", "value", name = "uq_dns_name_type_value"),
        # makes the database reject any type that isn’t one of your four
        CheckConstraint("type IN ('A', 'AAAA', 'CNAME', 'MX')", name = "ck_dns_type"),
    )

# ============================================================================================================================
#                                                        DNS_RECORDS
# ============================================================================================================================

