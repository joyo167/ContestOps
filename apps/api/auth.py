import hashlib
import secrets
from datetime import datetime

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from .store import Record, Store, check

router = APIRouter(prefix="/api/ops")
ORIGINS = ["http://127.0.0.1:5173", "http://127.0.0.1:5174"]
HASHER = PasswordHasher()
DUMMY = HASHER.hash(secrets.token_urlsafe())
TTL = 8 * 3600


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class Access(BaseModel):
    contest: str
    title: str
    authority: str
    problems: list[str]


class Identity(BaseModel):
    login: str
    csrf: str
    expires: datetime
    access: list[Access]


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def transport(r: Request) -> bool:
    secure = r.url.scheme == "https"
    check(secure or r.url.hostname in ("127.0.0.1", "testserver"))
    if r.method != "GET":
        check(r.headers.get("origin") in ORIGINS, "Untrusted origin.")
    return secure


def authenticate(s: Store, r: Request) -> Record:
    transport(r)
    row = s.find(
        """SELECT login,expires,csrf_digest FROM sessions JOIN accounts USING(login)
        WHERE digest=%s AND revoked IS NULL AND enabled AND expires>clock_timestamp() FOR SHARE""",
        digest(r.cookies.get("co_session", "")),
    )
    check(row, "Please sign in again.", 401)
    if r.method != "GET":
        check(
            secrets.compare_digest(row["csrf_digest"], digest(r.headers.get("x-csrf", ""))),
            "Refresh the session before retrying.",
        )
    return row


def identity(s: Store, login: str, expires: datetime, csrf: str) -> Identity:
    rows = s.all(
        """SELECT m.contest,c.title,m.authority,
        ARRAY(SELECT problem FROM assignments WHERE contest=m.contest AND login=m.login ORDER BY problem) problems
        FROM memberships m JOIN contests c USING(contest) WHERE m.login=%s AND enabled ORDER BY m.contest DESC""",
        login,
    )
    return Identity(login=login, csrf=csrf, expires=expires, access=[Access(**x) for x in rows])


def throttle(s: Store, bucket: str, limit: int) -> bool:
    row = s.one(
        """INSERT INTO login_limits VALUES(%s,now(),1)
        ON CONFLICT(bucket) DO UPDATE SET
        hits=CASE WHEN login_limits.since<now()-interval '1 minute' THEN 1 ELSE login_limits.hits+1 END,
        since=CASE WHEN login_limits.since<now()-interval '1 minute' THEN now() ELSE login_limits.since END RETURNING hits""",
        bucket,
    )
    return bool(row["hits"] <= limit)


@router.post("/login")
def login(request: Request, response: Response, body: Login) -> Identity:
    secure = transport(request)
    check(request.headers.get("x-csrf") == "login")
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        allowed = throttle(
            s, "host:" + digest(request.client.host if request.client else ""), 60
        ) and throttle(s, "account:" + digest(body.login), 10)
        account = s.find(
            "SELECT password_hash FROM accounts WHERE login=%s AND enabled", body.login
        )
    check(allowed, "Too many attempts. Wait a minute.", 429)
    try:
        verified: bool = HASHER.verify(account.get("password_hash", DUMMY), body.password)
    except VerificationError:
        verified = False
    check(verified and account, "Invalid account or password.", 401)
    raw, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        check(
            s.find(
                "SELECT login FROM accounts WHERE login=%s AND password_hash=%s AND enabled FOR SHARE",
                body.login,
                account["password_hash"],
            ),
            "Sign in again.",
            401,
        )
        s.execute(
            "UPDATE sessions SET revoked=now() WHERE digest=%s",
            digest(request.cookies.get("co_session", "")),
        )
        row = s.one(
            "INSERT INTO sessions(digest,login,csrf_digest,expires) VALUES(%s,%s,%s,now()+%s*interval '1 second') RETURNING expires",
            digest(raw),
            body.login,
            digest(csrf),
            TTL,
        )
        result = identity(s, body.login, row["expires"], csrf)
    for name, value in [("co_session", raw), ("co_csrf", csrf)]:
        response.set_cookie(
            name,
            value,
            path="/api/ops",
            httponly=True,
            samesite="strict",
            secure=secure,
            max_age=TTL,
        )
    return result


@router.get("/me")
def me(request: Request) -> Identity:
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        user = authenticate(s, request)
        csrf = request.cookies.get("co_csrf", "")
        check(secrets.compare_digest(digest(csrf), user["csrf_digest"]), "Sign in again.", 401)
        return identity(s, user["login"], user["expires"], csrf)


@router.post("/logout")
@router.post("/sessions/revoke")
def logout(request: Request, response: Response) -> dict[str, bool]:
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        user = authenticate(s, request)
        if request.url.path.endswith("/revoke"):
            s.execute(
                "UPDATE sessions SET revoked=now() WHERE login=%s AND revoked IS NULL",
                user["login"],
            )
        else:
            s.execute(
                "UPDATE sessions SET revoked=now() WHERE digest=%s",
                digest(request.cookies["co_session"]),
            )
    for name in ("co_session", "co_csrf"):
        response.delete_cookie(
            name, path="/api/ops", httponly=True, samesite="strict", secure=transport(request)
        )
    return {"signed_out": True}
