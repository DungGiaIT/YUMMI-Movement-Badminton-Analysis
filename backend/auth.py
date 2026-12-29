import hashlib
import os
import secrets
import time
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from backend.db import Account, Login, Ownership, Preference, Session, Video

routes = APIRouter(prefix="/auth")
hasher = PasswordHasher()
COOKIE = "badminton_session"
TTL = 7 * 86400


class Credentials(BaseModel):
    name: str | None = Field(default=None, max_length=60)
    email: str = Field(max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=256)


class Profile(BaseModel):
    hand: str | None = Field(default=None, pattern="^(left|right|unset)$")
    name: str = Field(min_length=1, max_length=60, pattern=r"\S")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def user(request: Request):
    with Session() as db:
        s = db.get(Login, digest(request.cookies.get(COOKIE, "")))
        if not s or s.expires < time.time():
            raise HTTPException(401, "Login required")
        return s.account_id


current_user = Depends(user)


def owned(video_id: UUID, account=current_user):
    with Session() as db:
        row = db.scalar(
            select(Video)
            .join(Ownership)
            .where(Video.id == str(video_id), Ownership.account_id == account)
        )
        if not row:
            raise HTTPException(404, "Video unavailable")
        return row


owned_video = Depends(owned)


def public(account, db):
    preferences = db.get(Preference, account.id)
    return {
        "name": account.name,
        "email": account.email,
        "hand": preferences.hand if preferences else "unset",
    }


def sign_in(db, account, response):
    token = secrets.token_urlsafe(32)
    db.execute(delete(Login).where(Login.expires < time.time()))
    db.add(
        Login(account_id=account.id, digest=digest(token), expires=time.time() + TTL)
    )
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="strict",
        secure=os.getenv("COOKIE_SECURE") == "1",
        max_age=TTL,
    )
    return public(account, db)


@routes.post("/register", status_code=201)
def register(data: Credentials, response: Response):
    email = data.email.lower()
    account = Account(
        id=str(uuid4()),
        name=(data.name or "").strip() or email.split("@")[0][:60],
        email=email,
        password_hash=hasher.hash(data.password),
    )
    try:
        with Session.begin() as db:
            db.add(account)
            db.flush()
            return sign_in(db, account, response)
    except IntegrityError as exc:
        raise HTTPException(409, "Account unavailable") from exc


@routes.post("/login")
def login(data: Credentials, response: Response):
    with Session.begin() as db:
        account = db.scalar(select(Account).where(Account.email == data.email.lower()))
        try:
            if account and hasher.verify(account.password_hash, data.password):
                return sign_in(db, account, response)
        except VerifyMismatchError:
            pass
        raise HTTPException(401, "Invalid credentials")


@routes.post("/logout")
def logout(request: Request, response: Response):
    with Session.begin() as db:
        db.execute(
            delete(Login).where(Login.digest == digest(request.cookies.get(COOKIE, "")))
        )
    response.delete_cookie(COOKIE)
    return {"ok": True}


@routes.get("/me")
def me(account=current_user):
    with Session() as db:
        return public(db.get(Account, account), db)


@routes.post("/profile")
def profile(data: Profile, account=current_user):
    with Session.begin() as db:
        row = db.get(Account, account)
        row.name = data.name.strip()
        if data.hand is not None:
            db.merge(Preference(account_id=account, hand=data.hand))
            db.flush()
        return public(row, db)
