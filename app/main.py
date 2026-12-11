"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config import get_database_url
from app.routers.transfers import router


app = FastAPI(title="Wiremit Transfer Requests", version="1.0.0")
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request,
    error: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "detail": "Invalid request",
            "errors": [
                {key: item[key] for key in ("loc", "msg", "type")}
                for item in error.errors()
            ],
        },
    )