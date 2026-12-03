from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class SignupInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class ChangePasswordInput(BaseModel):
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6)


class RecordCreate(BaseModel):
    name: str = Field(min_length=1)
    phone: str = Field(min_length=1)


class RecordUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None