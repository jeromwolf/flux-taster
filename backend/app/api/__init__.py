"""
API Package - FastAPI Routers
"""
from app.api.test_suites import router as test_suites_router
from app.api.test_cases import router as test_cases_router
from app.api.test_data import router as test_data_router
from app.api.execution import router as execution_router, results_router, stats_router

__all__ = [
    "test_suites_router",
    "test_cases_router",
    "test_data_router",
    "execution_router",
    "results_router",
    "stats_router",
]
