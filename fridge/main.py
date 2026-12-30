
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from database.db import initialize_database
from integrations.order_manager import initialize_order_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    initialize_order_tables()
    yield


app = FastAPI(
    title="Smart Grocery Shopping Agent",
    description="AI-powered grocery shopping and price comparison system",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(router)


@app.get("/")
def home():
    return {
        "message": "Smart Grocery Shopping Agent API is running"
    }
