import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from app.database import Base, make_engine
from app.routes import router
from app.seed import seed_accounts, seed_tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    secret = os.environ.get("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is required")
    demo_password = os.environ.get("DEMO_PASSWORD")
    if not demo_password:
        raise RuntimeError("DEMO_PASSWORD is required")
    engine = make_engine()
    Base.metadata.create_all(engine)
    # Preserve existing one-manager assignments when upgrading an existing DB.
    with engine.begin() as connection:
        columns = {column["name"] for column in inspect(connection).get_columns("users")}
        if "manager_id" in columns:
            connection.execute(text("""
                INSERT INTO employee_managers (employee_id, manager_id)
                SELECT id, manager_id FROM users WHERE role = 'EMPLOYEE' AND manager_id IS NOT NULL
                ON CONFLICT DO NOTHING
            """))
    with Session(engine) as session:
        seed_accounts(session, demo_password)
        seed_tasks(session)
    app.state.engine = engine
    app.state.jwt_secret = secret
    yield
    engine.dispose()


app = FastAPI(title="Liberrex Task Workflow", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(router)


@app.exception_handler(StarletteHTTPException)
async def http_error(_request: Request, error: StarletteHTTPException):
    codes = {401: "unauthorized", 403: "forbidden", 404: "not_found", 409: "conflict", 422: "validation_error"}
    return JSONResponse(
        status_code=error.status_code,
        content={"error": {"code": codes.get(error.status_code, "http_error"), "message": str(error.detail)}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "validation_error", "message": "Invalid request", "details": jsonable_encoder([
            {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
            for item in error.errors()
        ])}},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
