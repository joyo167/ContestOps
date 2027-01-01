import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

import psycopg
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool, PoolTimeout, TooManyRequests
from starlette.exceptions import HTTPException

from database.config import dsn
from packages.domain.models import ValidationError

from . import auth, commands, monitor, routing, workspace
from .repository import Fault
from .routes import router

log = logging.getLogger("uvicorn.error")


def create_app(connection: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        with ConnectionPool(
            connection or dsn(),
            min_size=0,
            max_size=4,
            timeout=3,
            max_waiting=12,
            kwargs={"autocommit": True},
            open=False,
        ) as pool:
            app.state.pool = pool
            yield

    app = FastAPI(title="ContestOps • synthetic console", version="0.2.0", lifespan=lifespan)
    app.include_router(router)
    app.include_router(auth.router)
    app.include_router(commands.router)
    app.include_router(workspace.router)
    app.include_router(monitor.router)
    app.include_router(routing.router)

    def failure(request: Request, status: int, code: str, message: str) -> JSONResponse:
        return JSONResponse(
            {"code": code, "message": message, "request_id": request.state.id},
            status_code=status,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> Response:
        return failure(
            request,
            422,
            "invalid_request",
            "Check request fields, pagination and private mode.",
        )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> Response:
        return failure(request, exc.status_code, "http_error", "Unsupported route or method.")

    @app.middleware("http")
    async def boundary(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.id = uuid4().hex
        start = perf_counter()
        try:
            response = await call_next(request)
        except Fault as exc:
            response = failure(request, exc.status, exc.code, exc.message)
        except ValidationError as exc:
            code = exc.diagnostics[0].code
            response = failure(
                request,
                409,
                code,
                code.replace("_", " ").capitalize() + ". Refresh the evidence.",
            )
        except (psycopg.Error, PoolTimeout, TooManyRequests):
            response = failure(
                request,
                503,
                "database_unavailable",
                "Database unavailable. Check local setup and retry.",
            )
        except Exception as exc:
            log.error(json.dumps({"id": request.state.id, "error": type(exc).__name__}))
            response = failure(request, 500, "internal_error", "Unable to process request.")
        response.headers["X-Request-ID"] = request.state.id
        response.headers["Cache-Control"] = "no-store"
        log.info(
            json.dumps(
                {
                    "request_id": request.state.id,
                    "method": request.method,
                    "route": getattr(request.scope.get("route"), "path", "unknown"),
                    "status": response.status_code,
                    "ms": round((perf_counter() - start) * 1000, 2),
                }
            )
        )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=auth.ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-CSRF", "Idempotency-Key"],
        expose_headers=["X-Request-ID"],
    )
    return app


app = create_app()
