from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, List, Any
from services.face_verification_aws import FaceVerificationService
from utils.folder_manager import FolderManager
import logging

router = APIRouter()
folder_manager = FolderManager()
verification_service = FaceVerificationService()
logger = logging.getLogger(__name__)


# Request Models
class VerificationRequest(BaseModel):
    email: str


# Response Models
class VerificationDetails(BaseModel):
    match: bool
    confidence: float
    threshold: float
    model: str
    similarity: Optional[float] = None


class DocumentResult(BaseModel):
    document_name: str
    file_type: str
    status: str
    faces_detected: int
    verification_details: Optional[VerificationDetails]
    error: Optional[str] = None


class VerificationSummary(BaseModel):
    total_documents: int
    documents_passed: int
    documents_failed: int
    faces_detected_in_live_photo: int = 0


class VerificationResponse(BaseModel):
    user_folder: str
    verification_timestamp: str
    live_photo: Optional[str]
    live_photo_status: str
    documents: List[DocumentResult]
    overall_status: str
    summary: VerificationSummary
    error: Optional[str] = None


class StatusResponse(BaseModel):
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None


@router.post("/verify", response_model=VerificationResponse)
async def verify_user(request: VerificationRequest):
    """
    Verify user's live photo against uploaded documents
    Compares the live photo with each document and returns results
    """
    try:
        # Get user folder
        folder_info = folder_manager.get_user_folder(request.email)
        if not folder_info:
            raise HTTPException(
                status_code=404, 
                detail="User not found. Please register first."
            )
        
        # Run verification
        results = verification_service.verify_user_documents(folder_info['user_folder'])
        
        # Check for critical errors
        if "error" in results and results.get("live_photo_status") in ["not_found", "no_face_detected"]:
            raise HTTPException(status_code=400, detail=results["error"])
        
        # Log results
        logger.info(f"Verification completed for {request.email}: {results['overall_status']}")
        
        return results
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Verification error for {request.email}: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Verification error: {str(e)}"
        )


@router.get("/results/{email}", response_model=VerificationResponse)
async def get_verification_results(email: str):
    """
    Get stored verification results for a user
    """
    try:
        folder_info = folder_manager.get_user_folder(email)
        if not folder_info:
            raise HTTPException(status_code=404, detail="User not found")
        
        results = verification_service.get_verification_results(folder_info['user_folder'])
        
        if not results:
            raise HTTPException(
                status_code=404, 
                detail="No verification results found. Please run verification first."
            )
        
        return results
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error loading results for {email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error loading results: {str(e)}"
        )


@router.get("/status/{email}", response_model=StatusResponse)
async def get_verification_status(email: str):
    """
    Get quick verification status for a user
    """
    try:
        folder_info = folder_manager.get_user_folder(email)
        if not folder_info:
            raise HTTPException(status_code=404, detail="User not found")
        
        results = verification_service.get_verification_results(folder_info['user_folder'])
        
        if not results:
            return StatusResponse(
                status="not_verified",
                message="Verification has not been performed yet",
                data={"email": email}
            )
        
        return StatusResponse(
            status=results["overall_status"],
            message=f"Verification {results['overall_status']}",
            data={
                "email": email,
                "overall_status": results["overall_status"],
                "documents_passed": results["summary"]["documents_passed"],
                "documents_failed": results["summary"]["documents_failed"],
                "verification_timestamp": results["verification_timestamp"]
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting status for {email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting status: {str(e)}"
        )