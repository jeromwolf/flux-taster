"""
Flux-Fly Test Platform - FastAPI Application
"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager
from loguru import logger

from app.config import settings
from app.database import init_db

# Import all models to register them with Base before init_db()
from app.models import test_suite, test_case, test_data, test_result  # noqa: F401

# API Routers
from app.api import (
    test_suites_router,
    test_cases_router,
    test_data_router,
    execution_router,
    results_router,
    stats_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("🚀 Starting Flux-Fly Test Platform...")
    logger.info(f"📝 App Name: {settings.APP_NAME}")
    logger.info(f"🔢 Version: {settings.APP_VERSION}")
    logger.info(f"🐛 Debug Mode: {settings.DEBUG}")

    # Initialize database
    await init_db()
    logger.info("✅ Database initialized")

    yield

    # Shutdown
    logger.info("👋 Shutting down Flux-Fly Test Platform...")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Universal Test Platform for SOAP, REST, and gRPC protocols",
    lifespan=lifespan,
    docs_url=f"{settings.API_PREFIX}/docs",
    redoc_url=f"{settings.API_PREFIX}/redoc",
    openapi_url=f"{settings.API_PREFIX}/openapi.json",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================
# Health Check Endpoints
# ============================================

@app.get("/")
async def root():
    """Redirect to dashboard"""
    return RedirectResponse(url="/dashboard.html")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


@app.get(f"{settings.API_PREFIX}/info")
async def api_info():
    """API information"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "api_prefix": settings.API_PREFIX,
        "protocols": ["SOAP", "REST", "gRPC (future)"],
        "validation": ["XPath", "JSONPath", "Regex", "Exact Match", "Contains"],
    }


# ============================================
# API Routers
# ============================================

# Test Suites
app.include_router(test_suites_router)

# Test Cases
app.include_router(test_cases_router)

# Test Data
app.include_router(test_data_router)

# Execution
app.include_router(execution_router)

# Results
app.include_router(results_router)

# Statistics
app.include_router(stats_router)


# ============================================
# Static Files (Dashboard UI)
# ============================================

# Mount static files directory
static_path = Path(__file__).parent.parent / "static"
if static_path.exists():
    app.mount("/", StaticFiles(directory=str(static_path), html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
