from fastapi import FastAPI
from contextlib import asynccontextmanager
from .db import db
from .routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    await db.initialize_schema()
    yield
    await db.disconnect()

app = FastAPI(title="BDI Assessment", lifespan=lifespan)
app.include_router(router)

@app.get("/")
async def health():
    return {"status": "ok"}
