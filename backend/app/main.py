from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import admin, auth, guest, health, kitchen, push, waiters
from app.core.config import get_settings
from app.core.errors import AppError


def create_app() -> FastAPI:
    app = FastAPI(title="Khaatirly API", version="0.2.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for module in (health, auth, guest, kitchen, admin, waiters, push):
        app.include_router(module.router, prefix="/v1")

    @app.exception_handler(AppError)
    def on_app_error(_: Request, error: AppError) -> JSONResponse:
        return JSONResponse({"detail": error.message}, status_code=error.status)

    return app


app = create_app()
