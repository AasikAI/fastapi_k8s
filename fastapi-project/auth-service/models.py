from pydantic import BaseModel
from typing import Optional


class UserRegister(BaseModel):
    username: str
    email: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class PasswordChange(BaseModel):
    email: str
    old_password: str
    new_password: str


class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[str] = None
