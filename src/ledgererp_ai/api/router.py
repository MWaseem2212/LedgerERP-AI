from fastapi import APIRouter

from ledgererp_ai.api.routes.invoices import (
    router as invoices_router
)

from ledgererp_ai.api.routes.bank_transactions import (
    router as bank_transactions_router
)


api_router = APIRouter(
    prefix="/api/v1"
)

api_router.include_router(
    invoices_router
)

api_router.include_router(
    bank_transactions_router
)