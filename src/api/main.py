from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown

app = FastAPI(
    title="Autonomous Material Discovery",
    description="Agentic system for discovering, screening, and optimizing material candidates",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include routers
from src.api.routes import health, formulations, ingredients, sessions, ingestion, simulations, generation, agents

app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(formulations.router, prefix="/api/v1", tags=["formulations"])
app.include_router(ingredients.router, prefix="/api/v1", tags=["ingredients"])
app.include_router(sessions.router, prefix="/api/v1", tags=["sessions"])
app.include_router(ingestion.router, prefix="/api/v1", tags=["ingestion"])
app.include_router(simulations.router, prefix="/api/v1")
app.include_router(generation.router, prefix="/api/v1")
app.include_router(agents.router, prefix="/api/v1")
