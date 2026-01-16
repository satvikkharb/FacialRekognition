from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime


class UserRegistration(BaseModel):
    username: str
    email: EmailStr
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        if len(v) < 3:
            raise ValueError('Username must be at least 3 characters long')
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username can only contain letters, numbers, hyphens and underscores')
        return v


class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    folder_path: str
    created_at: datetime


class DocumentUploadResponse(BaseModel):
    filename: str
    file_path: str
    file_size: int
    uploaded_at: datetime


class LivePhotoResponse(BaseModel):
    filename: str
    file_path: str
    captured_at: datetime


class StatusResponse(BaseModel):
    status: str
    message: str
    data: Optional[dict] = None


# New models for verification

class DocumentVerificationDetail(BaseModel):
    document_name: str
    document_path: str
    file_type: str
    status: str
    faces_detected: int
    verification_details: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class VerificationSummary(BaseModel):
    total_documents: int
    documents_passed: int
    documents_failed: int
    faces_detected_in_live_photo: int


class VerificationResponse(BaseModel):
    user_folder: str
    verification_timestamp: str
    live_photo: Optional[str]
    live_photo_status: Optional[str]
    documents: List[DocumentVerificationDetail]
    overall_status: str
    summary: VerificationSummary
    error: Optional[str] = None


class VerificationRequest(BaseModel):
    email: EmailStr