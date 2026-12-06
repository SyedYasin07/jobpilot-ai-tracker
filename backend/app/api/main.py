from fastapi import APIRouter

from app.api.routes import (
    applications,
    companies,
    items,
    login,
    private,
    reminders,
    resumes,
    tags,
    users,
    utils,
)
from app.core.config import settings

api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)
api_router.include_router(companies.router)
api_router.include_router(tags.router)
api_router.include_router(applications.router)
api_router.include_router(resumes.router)
api_router.include_router(reminders.router)


if settings.FASTAPI_ENV == "development":
    api_router.include_router(private.router)
