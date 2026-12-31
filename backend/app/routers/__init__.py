"""API routers package. Called by main.py via include_router().

No prior routers/ package existed (monolith in main.py).
User: "vas propre… architecture comple… données… demos".
"""

from app.routers import (
    admin,
    auth,
    catalog,
    fielddata,
    finance,
    frameworks,
    health,
    intelligence,
    ptba,
    reports,
    sync,
)

__all__ = [
    "admin",
    "auth",
    "catalog",
    "fielddata",
    "finance",
    "frameworks",
    "health",
    "intelligence",
    "ptba",
    "reports",
    "sync",
]
