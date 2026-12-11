from fastapi import APIRouter

from app.api.v1.endpoints import auth, entities, reporting_periods, roles, system, tenant, users

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(tenant.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
api_router.include_router(entities.router)
api_router.include_router(reporting_periods.router)
