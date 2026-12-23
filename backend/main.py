"""FastAPI entry point for RouteOpt AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db
from backend.routes import analytics, customers, data_io, depots, forecast, optimize, vehicles


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RouteOpt AI API",
    description="Multi-Depot Capacitated Vehicle Routing Optimization powered by Google OR-Tools and OSRM.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(depots.router)
app.include_router(customers.router)
app.include_router(vehicles.router)
app.include_router(data_io.router)
app.include_router(optimize.router)
app.include_router(analytics.router)
app.include_router(forecast.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "status": "ok",
        "service": "RouteOpt AI",
        "version": "1.0.0",
        "health": "/health",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "RouteOpt AI",
        "version": "1.0.0",
    }
