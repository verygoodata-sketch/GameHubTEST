from dotenv import load_dotenv
import os
from datetime import datetime, timezone, timedelta
from typing import Literal
import httpx
import jwt
from fastapi import FastAPI, Depends, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field, field_validator
from pwdlib import PasswordHash

load_dotenv()
app = FastAPI(title="GameHub")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "FRONTEND_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(","),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
secret = os.environ["JWT_SECRET"]
bridge = os.environ["BRIDGE_SECRET"]
if len(secret) < 32 or len(bridge) < 32 or secret == bridge:
    raise RuntimeError("Нужны два разных ключа не короче 32 символов")
passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


class Game(BaseModel):
    id: int
    name: str
    date: str
    studio: str
    about: str
    requirements: str
    genres: list[str]
    rating: float
    shots: list[int]
    review: str | None


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    name: str = Field(min_length=2, max_length=32)

    @field_validator("name", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


class User(BaseModel):
    id: int
    email: EmailStr
    name: str


class Session(BaseModel):
    user: User
    token: str


class Favorite(BaseModel):
    game: int = Field(gt=0, le=2147483647)


def query(op, **values):
    try:
        response = httpx.post(
            os.getenv("DRIZZLE_URL", "http://127.0.0.1:3000/api/internal"),
            headers={"x-bridge": bridge},
            json={"op": op, **values},
            timeout=15,
            trust_env=False,
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError:
        raise HTTPException(503, "Не удалось подключиться к базе данных")


def issue(row):
    token = jwt.encode(
        {"sub": str(row["id"]), "exp": datetime.now(timezone.utc) + timedelta(hours=4)},
        secret,
        algorithm="HS256",
    )
    return Session(user=User(**row), token=token)


def current(auth: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    try:
        claims = jwt.decode(
            auth.credentials if auth else "",
            secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        row = query("user", id=int(claims["sub"]))
        if row:
            return User(**row)
    except (jwt.InvalidTokenError, ValueError):
        pass
    raise HTTPException(401, "Войдите в аккаунт снова")


@app.get("/ping")
def ping():
    return True


@app.post("/api/register", status_code=201)
def register(data: Registration) -> Session:
    row = query(
        "register",
        name=data.name,
        email=data.email.lower(),
        hash=passwords.hash(data.password),
    )
    if not row:
        raise HTTPException(409, "Этот адрес уже зарегистрирован")
    return issue(row)


@app.post("/api/login")
def login(data: Credentials) -> Session:
    row = query("user", email=data.email.lower())
    if not row or not passwords.verify(data.password, row["hash"]):
        raise HTTPException(401, "Неверная почта или пароль")
    return issue(row)


@app.get("/api/me")
def me(user: User = Depends(current)) -> User:
    return user


@app.get("/api/games")
def games(
    q: str = "",
    genre: str = "",
    sort: Literal["popular", "rating", "name", "recent"] = "popular",
) -> list[Game]:
    rows = [
        g
        for g in query("list")
        if q.strip().casefold() in g["name"].casefold()
        and (not genre or genre in g["genres"])
    ]
    if sort == "rating":
        rows.sort(key=lambda g: -g["rating"])
    if sort == "name":
        rows.sort(key=lambda g: g["name"].casefold())
    if sort == "recent":
        rows.reverse()
    return rows


@app.get("/api/games/{game}")
def detail(game: int = Path(gt=0, le=2147483647)) -> Game:
    row = query("game", game=game)
    if not row:
        raise HTTPException(404, "Игра не найдена")
    return Game(**row)


@app.get("/api/favorites")
def favorites(user: User = Depends(current)) -> list[int]:
    return query("favorites", id=user.id)


@app.post("/api/favorites")
def add(data: Favorite, user: User = Depends(current)) -> list[int]:
    detail(data.game)
    return query("add", id=user.id, game=data.game)


@app.delete("/api/favorites/{game}")
def remove(
    game: int = Path(gt=0, le=2147483647), user: User = Depends(current)
) -> list[int]:
    return query("remove", id=user.id, game=game)


@app.delete("/api/favorites")
def clear(user: User = Depends(current)) -> list[int]:
    return query("clear", id=user.id)
