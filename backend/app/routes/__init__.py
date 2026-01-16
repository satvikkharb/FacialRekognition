from fastapi import APIRouter

router = APIRouter()

from routes.user import router as user_router
from routes.document import router as document_router
from routes.verification import router as verification_router

router.include_router(user_router, prefix="/user", tags=["user"])
router.include_router(document_router, prefix="/document", tags=["document"])
router.include_router(verification_router, prefix="/verification", tags=["verification"])