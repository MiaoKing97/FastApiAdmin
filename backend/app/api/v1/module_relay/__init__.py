from fastapi import APIRouter

from .controller import RelayConfigRouter, RelayLogRouter, RelayProxyRouter

relay_router = APIRouter(prefix="/relay")

relay_router.include_router(RelayConfigRouter)
relay_router.include_router(RelayLogRouter)
relay_router.include_router(RelayProxyRouter)
