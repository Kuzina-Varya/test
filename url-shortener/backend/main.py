import os
import re
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import AnyHttpUrl, BaseModel, Field
from starlette.concurrency import run_in_threadpool

from backend.storage import PostgresLinks

DEFAULT_DATABASE_URL = "postgresql://url_shortener:url_shortener@127.0.0.1:5432/url_shortener"
DEFAULT_PUBLIC_URL = "http://localhost:8000"
HTTP_URL = re.compile(r"https?://[^/?#\s\\]+(?:[/?#][^\s\\]*)?", re.IGNORECASE)


class CreateLink(BaseModel):
    long_url: str = Field(max_length=2048)


class ShortLink(BaseModel):
    short_url: str


def create_app(links: PostgresLinks, public_url: str = DEFAULT_PUBLIC_URL) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        await run_in_threadpool(links.initialize)
        yield

    app = FastAPI(title="Сокращение ссылок", lifespan=lifespan)
    short_url_prefix = f"{public_url.rstrip('/')}/s/"

    @app.post("/api/links", response_model=ShortLink, status_code=201)
    def create_link(payload: CreateLink) -> ShortLink:
        long_url = payload.long_url.strip()
        try:
            if not HTTP_URL.fullmatch(long_url):
                raise ValueError("Expected an absolute HTTP(S) URL")
            long_url = str(AnyHttpUrl(long_url))
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Некорректный HTTP(S) URL") from error

        for _ in range(10):
            short_code = secrets.token_urlsafe(6)
            if links.insert(short_code, long_url):
                return ShortLink(short_url=f"{short_url_prefix}{short_code}")

        raise HTTPException(status_code=503, detail="Не удалось выделить короткий код")

    @app.get("/s/{short_code}", response_class=RedirectResponse, status_code=307)
    def redirect(short_code: str) -> RedirectResponse:
        long_url = links.get(short_code)
        if long_url is None:
            raise HTTPException(status_code=404, detail="Короткая ссылка не найдена")

        return RedirectResponse(long_url, status_code=307)

    return app


app = create_app(
    PostgresLinks(os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)),
    os.getenv("PUBLIC_BASE_URL", DEFAULT_PUBLIC_URL),
)
